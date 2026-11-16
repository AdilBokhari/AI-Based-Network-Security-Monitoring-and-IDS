import math
from typing import Literal
from typing import Any
from uuid import UUID
from pydantic import Field, IPvAnyAddress, field_validator, model_validator
from .schemas import StrictModel, Dataset


class CaptureConfig(StrictModel):
    idle_timeout: float = Field(default=15, ge=.1, le=300, allow_inf_nan=False)
    active_timeout: float = Field(default=60, ge=1, le=3600, allow_inf_nan=False)
    max_flows: int = Field(default=1024, ge=1, le=10000)
    batch_size: int = Field(default=16, ge=1, le=64)
    queue_capacity: int = Field(default=128, ge=16, le=4096)
    duration: int = Field(default=30, ge=0, le=3600, description='0 is continuous, requiring explicit stop')
    speed: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)

    @model_validator(mode='after')
    def bounded(self):
        if self.idle_timeout > self.active_timeout or self.batch_size > self.queue_capacity:
            raise ValueError('Idle timeout must not exceed active timeout; batch must fit queue')
        return self


class LiveStart(StrictModel):
    worker_id: UUID
    interface: str = Field(min_length=1, max_length=128)
    dataset: Dataset = 'cicids2017'
    authorized: Literal[True]
    configuration: CaptureConfig = Field(default_factory=CaptureConfig)


class InterfaceInfo(StrictModel):
    name: str = Field(min_length=1, max_length=128)
    index: int = Field(ge=0)
    platform: str = Field(max_length=32)
    allowed: bool
    capture_available: bool
    reason: str | None = Field(default=None, max_length=300)
    scope: str = Field(max_length=160)


class WorkerRegistration(StrictModel):
    id: UUID
    name: str = Field(min_length=1, max_length=80, pattern=r'^[a-zA-Z0-9_. -]+$')
    interfaces: list[InterfaceInfo] = Field(max_length=128)


class Progress(StrictModel):
    status: Literal['running', 'completed', 'stopped', 'failed'] = 'running'
    statistics: dict = Field(default_factory=dict)
    error_code: Literal['capture_permission_denied', 'interface_unavailable', 'capture_failed', 'worker_interrupted', 'submission_shutdown_timeout'] | None = None

    @field_validator('statistics')
    @classmethod
    def safe_stats(cls, value):
        allowed = {'packets', 'parsed_packets', 'packet_errors', 'out_of_order', 'flows_extracted', 'progress',
                   'elapsed_seconds', 'packets_per_second', 'flows_per_second', 'active_flows', 'flows_submitted',
                   'flows_delivered', 'failed_submissions', 'queue_dropped', 'queue_size', 'queue_peak', 'mean_submission_seconds'}
        if set(value)-allowed or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 or v > 1e15 for v in value.values() if v is not None):
            raise ValueError('Only bounded numeric monitoring counters are accepted')
        return value


class Moment(StrictModel):
    count: int = Field(ge=0, le=10**12)
    sum: float = Field(ge=0, le=1e15, allow_inf_nan=False)
    min: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    max: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    mean: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    std_population: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    std_sample: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)


class Direction(StrictModel):
    packets: int = Field(ge=0, le=10**12)
    ip_bytes: int = Field(ge=0, le=10**15)
    payload_bytes: int = Field(ge=0, le=10**15)
    transport_header_bytes: int = Field(ge=0, le=10**15)
    ip_length: Moment
    iat_us: Moment
    initial_tcp_window: int | None = Field(ge=0, le=65535)


class NativeFlow(StrictModel):
    sequence: int = Field(ge=1, le=2**31-1)
    start: float = Field(ge=0, le=4e9, allow_inf_nan=False)
    end: float = Field(ge=0, le=4e9, allow_inf_nan=False)
    duration_us: float = Field(ge=0, le=1e15, allow_inf_nan=False)
    source_ip: IPvAnyAddress
    destination_ip: IPvAnyAddress
    source_port: int = Field(ge=0, le=65535)
    destination_port: int = Field(ge=0, le=65535)
    protocol: Literal['tcp', 'udp']
    finish_reason: Literal['capture_stopped', 'active_timeout', 'idle_timeout', 'capacity_eviction', 'tcp_reset']
    forward: Direction
    backward: Direction
    ip_length: Moment
    iat_us: Moment
    tcp_flags: dict[str, int]
    packets: int = Field(ge=1, le=10**12)
    ip_bytes: int = Field(ge=0, le=10**15)
    packets_per_second: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    ip_bytes_per_second: float | None = Field(ge=0, le=1e15, allow_inf_nan=False)
    feature_contract: Literal['header-flow-v1; IP lengths in bytes; IAT/duration in microseconds; first observed direction']

    @model_validator(mode='after')
    def consistent(self):
        if self.end < self.start or self.packets != self.forward.packets+self.backward.packets or self.ip_bytes != self.forward.ip_bytes+self.backward.ip_bytes:
            raise ValueError('Inconsistent flow counters or timestamps')
        if set(self.tcp_flags) != {'fin', 'syn', 'rst', 'psh', 'ack', 'urg', 'ece', 'cwr'} or any(type(v) is not int or not 0 <= v <= self.packets for v in self.tcp_flags.values()):
            raise ValueError('Invalid TCP flag counters')
        return self


class FlowBatch(StrictModel):
    records: list[Any] = Field(min_length=1, max_length=64)
