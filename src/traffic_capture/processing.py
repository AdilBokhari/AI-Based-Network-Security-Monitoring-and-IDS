"""Bounded extraction/submission pipeline; the capture thread never waits on HTTP."""
from queue import Queue, Empty, Full
from threading import Thread, Event
from time import monotonic, time
from .flows import FlowManager
from .packets import parse_packet, PacketError


class BatchProcessor:
    def __init__(self, submit, batch_size=16, capacity=128, retries=3, backoff=.2):
        if not 1 <= batch_size <= 64 or not batch_size <= capacity <= 4096 or not 1 <= retries <= 5:
            raise ValueError('Invalid queue limits')
        self.submit, self.batch_size = submit, batch_size
        self.queue, self.closed = Queue(capacity), Event()
        self.retries, self.backoff = retries, backoff
        self.sent = self.failed = self.dropped = self.peak = 0
        self.request_seconds = []
        self.thread = Thread(target=self._run, daemon=True)
        self.thread.start()

    def put(self, flow):
        try:
            self.queue.put_nowait(flow)
            self.peak = max(self.peak, self.queue.qsize())
        except Full:
            self.dropped += 1

    def _run(self):
        while not self.closed.is_set() or not self.queue.empty():
            try:
                batch = [self.queue.get(timeout=.1)]
            except Empty:
                continue
            while len(batch) < self.batch_size:
                try:
                    batch.append(self.queue.get_nowait())
                except Empty:
                    break
            success = False
            delivered = len(batch)
            tick = monotonic()
            for attempt in range(self.retries):
                try:
                    response = self.submit(batch)
                    if isinstance(response, dict):
                        delivered = response.get('stored', len(batch))
                        if not isinstance(delivered, int) or not 0 <= delivered <= len(batch):
                            raise ValueError('Invalid submission accounting')
                    success = True
                    break
                except Exception as error:
                    # Retry only explicit transient errors; keep raw server bodies out of logs.
                    if getattr(error, 'transient', False) is not True:
                        break
                    if attempt+1 < self.retries:
                        Event().wait(self.backoff*(2**attempt))
            self.request_seconds.append(monotonic()-tick)
            self.request_seconds = self.request_seconds[-128:]
            if success:
                self.sent += delivered
                self.failed += len(batch)-delivered
            else:
                self.failed += len(batch)

    def finish(self):
        self.closed.set()
        # HTTP transport must have a finite timeout. No new producers after finish.
        self.thread.join(timeout=120)
        if self.thread.is_alive():
            raise TimeoutError('submission_shutdown_timeout')

    def stats(self):
        return {'flows_submitted': self.sent+self.failed, 'flows_delivered': self.sent,
                'failed_submissions': self.failed, 'queue_dropped': self.dropped,
                'queue_size': self.queue.qsize(), 'queue_peak': self.peak,
                'mean_submission_seconds': sum(self.request_seconds)/len(self.request_seconds) if self.request_seconds else None}


class Extractor:
    def __init__(self, submit, config=None):
        config = config or {}
        self.manager = FlowManager(config.get('idle_timeout', 15), config.get('active_timeout', 60), config.get('max_flows', 1024))
        self.batch = BatchProcessor(submit, config.get('batch_size', 16), config.get('queue_capacity', 128))
        self.packets = self.parsed = self.errors = self.extracted = 0
        self.progress = 0
        self.error_codes = {}
        self.tick = monotonic()

    def accept(self, timestamp, data, link, progress=0):
        self.packets += 1
        self.progress = progress
        try:
            packet = parse_packet(data, timestamp, link)
            self.parsed += 1
            self.emit(self.manager.add(packet))
        except PacketError as error:
            self.errors += 1
            code = str(error)
            if len(self.error_codes) < 32 or code in self.error_codes:
                self.error_codes[code] = self.error_codes.get(code, 0)+1

    def emit(self, rows):
        for row in rows:
            self.extracted += 1
            self.batch.put(row)

    def expire_live(self):
        self.emit(self.manager.expire(time()))

    def finish(self):
        self.emit(self.manager.finish())
        self.batch.finish()

    def stats(self):
        elapsed = max(.000001, monotonic()-self.tick)
        return {'packets': self.packets, 'parsed_packets': self.parsed, 'packet_errors': self.errors,
                'out_of_order': self.manager.out_of_order, 'flows_extracted': self.extracted,
                'progress': self.progress, 'error_codes': self.error_codes, 'elapsed_seconds': elapsed,
                'packets_per_second': self.packets/elapsed, 'flows_per_second': self.extracted/elapsed,
                'active_flows': len(self.manager.flows), **self.batch.stats()}
