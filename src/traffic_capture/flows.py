"""Online constant-space moments per bounded bidirectional flow."""
from dataclasses import dataclass, field
import math


@dataclass
class Moments:
    n: int = 0
    total: float = 0
    mean: float = 0
    m2: float = 0
    minimum: float | None = None
    maximum: float | None = None

    def add(self, value):
        self.n += 1
        self.total += value
        delta = value-self.mean
        self.mean += delta/self.n
        self.m2 += delta*(value-self.mean)
        self.minimum = value if self.minimum is None else min(self.minimum, value)
        self.maximum = value if self.maximum is None else max(self.maximum, value)

    def view(self):
        return {'count': self.n, 'sum': self.total, 'min': self.minimum, 'max': self.maximum,
                'mean': self.mean if self.n else None,
                'std_population': math.sqrt(max(0, self.m2/self.n)) if self.n else None,
                'std_sample': math.sqrt(max(0, self.m2/(self.n-1))) if self.n > 1 else None}


@dataclass
class Direction:
    packets: int = 0
    ip_bytes: int = 0
    payload_bytes: int = 0
    headers: int = 0
    lengths: Moments = field(default_factory=Moments)
    iat: Moments = field(default_factory=Moments)
    last: float | None = None
    initial_window: int | None = None

    def add(self, packet):
        self.packets += 1
        self.ip_bytes += packet.ip_bytes
        self.payload_bytes += packet.payload_bytes
        self.headers += packet.transport_header_bytes
        self.lengths.add(packet.ip_bytes)
        if self.last is not None:
            self.iat.add((packet.timestamp-self.last)*1e6)
        self.last = packet.timestamp
        if self.initial_window is None and packet.window is not None:
            self.initial_window = packet.window

    def view(self):
        return {'packets': self.packets, 'ip_bytes': self.ip_bytes, 'payload_bytes': self.payload_bytes,
                'transport_header_bytes': self.headers, 'ip_length': self.lengths.view(),
                'iat_us': self.iat.view(), 'initial_tcp_window': self.initial_window}


class Flow:
    def __init__(self, packet, sequence):
        self.source, self.destination = (packet.source_ip, packet.source_port), (packet.destination_ip, packet.destination_port)
        self.protocol, self.sequence = packet.protocol, sequence
        self.start = self.end = packet.timestamp
        self.forward, self.backward = Direction(), Direction()
        self.lengths, self.iat = Moments(), Moments()
        self.flags = dict.fromkeys(['fin', 'syn', 'rst', 'psh', 'ack', 'urg', 'ece', 'cwr'], 0)

    def add(self, packet):
        if self.lengths.n:
            self.iat.add((packet.timestamp-self.end)*1e6)
        self.end = packet.timestamp
        direction = self.forward if (packet.source_ip, packet.source_port) == self.source else self.backward
        direction.add(packet)
        self.lengths.add(packet.ip_bytes)
        for i, name in enumerate(self.flags):
            self.flags[name] += int(bool(packet.flags & (1 << i)))

    def view(self, reason):
        duration = self.end-self.start
        return {'sequence': self.sequence, 'start': self.start, 'end': self.end, 'duration_us': duration*1e6,
                'source_ip': self.source[0], 'source_port': self.source[1], 'destination_ip': self.destination[0],
                'destination_port': self.destination[1], 'protocol': self.protocol, 'finish_reason': reason,
                'forward': self.forward.view(), 'backward': self.backward.view(), 'ip_length': self.lengths.view(),
                'iat_us': self.iat.view(), 'tcp_flags': self.flags, 'packets': self.lengths.n,
                'ip_bytes': self.forward.ip_bytes+self.backward.ip_bytes,
                'packets_per_second': self.lengths.n/duration if duration else None,
                'ip_bytes_per_second': self.lengths.total/duration if duration else None,
                'feature_contract': 'header-flow-v1; IP lengths in bytes; IAT/duration in microseconds; first observed direction'}


class FlowManager:
    def __init__(self, idle=15, active=60, max_flows=1024):
        if not 0 < idle <= active or not 1 <= max_flows <= 10000:
            raise ValueError('Invalid flow limits')
        self.idle, self.active, self.max_flows = idle, active, max_flows
        self.flows, self.sequence = {}, 0
        self.last_timestamp = None
        self.out_of_order = 0

    def expire(self, timestamp):
        output = []
        for key, flow in list(self.flows.items()):
            reason = 'active_timeout' if timestamp-flow.start >= self.active else 'idle_timeout' if timestamp-flow.end >= self.idle else None
            if reason:
                output.append(self.flows.pop(key).view(reason))
        return output

    def add(self, packet):
        if self.last_timestamp is not None and packet.timestamp < self.last_timestamp:
            self.out_of_order += 1
            return []
        self.last_timestamp = packet.timestamp
        output = self.expire(packet.timestamp)
        key = (packet.protocol, *sorted([(packet.source_ip, packet.source_port), (packet.destination_ip, packet.destination_port)]))
        if key not in self.flows:
            if len(self.flows) >= self.max_flows:
                oldest = min(self.flows, key=lambda k: self.flows[k].end)
                output.append(self.flows.pop(oldest).view('capacity_eviction'))
            self.sequence += 1
            self.flows[key] = Flow(packet, self.sequence)
        self.flows[key].add(packet)
        if packet.protocol == 'tcp' and packet.flags & 4:
            output.append(self.flows.pop(key).view('tcp_reset'))
        return output

    def finish(self, reason='capture_stopped'):
        output = [flow.view(reason) for flow in self.flows.values()]
        self.flows.clear()
        return output
