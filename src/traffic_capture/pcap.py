"""Incremental bounded classic-PCAP reader, with interruptible timestamp pacing."""
from pathlib import Path
import struct
import time


class PcapError(ValueError):
    pass


class PcapReader:
    def __init__(self, path, max_bytes=1_500_000):
        self.path, self.max_bytes = Path(path), max_bytes
        size = self.path.stat().st_size
        if not 24 <= size <= max_bytes:
            raise PcapError('pcap_size_out_of_bounds')
        self.size = size

    def records(self):
        with self.path.open('rb') as handle:
            header = handle.read(24)
            formats = {b'\xd4\xc3\xb2\xa1': ('<', 1e6), b'\xa1\xb2\xc3\xd4': ('>', 1e6),
                       b'\x4d\x3c\xb2\xa1': ('<', 1e9), b'\xa1\xb2\x3c\x4d': ('>', 1e9)}
            if header[:4] not in formats:
                raise PcapError('classic_pcap_required_pcapng_unsupported')
            endian, resolution = formats[header[:4]]
            major, minor, _, _, snaplen, link = struct.unpack(endian+'HHIIII', header[4:])
            if (major, minor) != (2, 4) or not 1 <= snaplen <= 262144 or link not in (1, 101, 228, 229):
                raise PcapError('unsupported_pcap_header_or_link_type')
            count = 0
            while True:
                raw = handle.read(16)
                if not raw:
                    break
                if len(raw) != 16:
                    raise PcapError('truncated_record_header')
                seconds, fraction, captured, original = struct.unpack(endian+'IIII', raw)
                if fraction >= resolution or captured > snaplen or captured > original or captured == 0:
                    raise PcapError('invalid_record_length_or_timestamp')
                data = handle.read(captured)
                if len(data) != captured or handle.tell() > self.max_bytes:
                    raise PcapError('truncated_or_oversized_record')
                count += 1
                yield seconds+fraction/resolution, data, link, handle.tell()/self.size
            if not count:
                raise PcapError('empty_capture')

    def validate(self):
        return sum(1 for _ in self.records())


def replay(reader, stop, speed=0):
    if not 0 <= speed <= 100:
        raise ValueError('Replay speed must be between 0 (fast) and 100')
    previous = None
    for timestamp, data, link, progress in reader.records():
        if stop.is_set():
            break
        if speed and previous is not None and stop.wait(max(0, timestamp-previous)/speed):
            break
        previous = timestamp
        yield timestamp, data, link, progress
