from threading import Event
import struct
import pytest
from traffic_capture.demo import demo_records, write_pcap
from traffic_capture.pcap import PcapReader, PcapError, replay


@pytest.mark.parametrize('endian,nano', [('<',False), ('>',False), ('<',True), ('>',True)])
def test_supported_pcap_timestamp_formats(tmp_path, endian, nano):
    path = tmp_path/'demo.pcap'
    records = demo_records()
    write_pcap(path, records, endian, nano)
    parsed = list(PcapReader(path).records())
    assert len(parsed) == 5
    assert parsed[1][0]-parsed[0][0] == pytest.approx(.001, abs=1e-6)
    assert parsed[-1][3] == 1


@pytest.mark.parametrize('content', [b'', b'bad format'*5, b'\x0a\x0d\x0d\x0a'+b'\0'*30])
def test_invalid_file_formats(tmp_path, content):
    path = tmp_path/'bad.pcap';path.write_bytes(content)
    with pytest.raises(PcapError):
        list(PcapReader(path).records())


def test_empty_and_truncated_pcaps(tmp_path):
    path = tmp_path/'empty.pcap';write_pcap(path, [])
    with pytest.raises(PcapError, match='empty'):
        PcapReader(path).validate()
    write_pcap(path, demo_records());path.write_bytes(path.read_bytes()[:-1])
    with pytest.raises(PcapError, match='truncated'):
        PcapReader(path).validate()


def test_replay_pacing_progress_and_interruption(tmp_path):
    path = tmp_path/'demo.pcap';write_pcap(path,demo_records())
    class Stop:
        stopped=False
        waits=[]
        def is_set(self):return self.stopped
        def wait(self, delay):self.waits.append(delay);self.stopped=True;return True
    stop=Stop()
    assert len(list(replay(PcapReader(path),stop,10))) == 1
    assert stop.waits[0] == pytest.approx(.0001, abs=1e-6)
    assert len(list(replay(PcapReader(path),Event(),0))) == 5


def test_large_file_is_streamed_and_size_bounded(tmp_path):
    path=tmp_path/'large.pcap';write_pcap(path,demo_records(2000))
    iterator=PcapReader(path).records()
    assert iter(iterator) is iterator
    assert sum(1 for _ in iterator)==6002
    with pytest.raises(PcapError,match='size'):
        PcapReader(path,max_bytes=100)
