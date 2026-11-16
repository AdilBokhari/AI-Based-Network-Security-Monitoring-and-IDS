import struct
import pytest
from traffic_capture.demo import frame
from traffic_capture.packets import parse_packet, PacketError


def test_tcp_header_metadata_excludes_payload():
    packet = parse_packet(frame(flags=18), 1)
    assert (packet.protocol, packet.source_port, packet.destination_port, packet.flags, packet.window) == ('tcp', 12000, 443, 18, 64240)
    assert packet.ip_bytes == 40 and packet.transport_header_bytes == 20 and packet.payload_bytes == 0
    assert not hasattr(packet, 'payload')


def test_udp_header_metadata():
    packet = parse_packet(frame(protocol=17), 1)
    assert (packet.ip_bytes, packet.transport_header_bytes, packet.protocol) == (28, 8, 'udp')


@pytest.mark.parametrize('length', [0, 10, 14, 20, 33, 40, 50])
def test_truncated_headers_rejected(length):
    with pytest.raises(PacketError):
        parse_packet(frame()[:length], 1)


@pytest.mark.parametrize('timestamp', [-1, float('nan'), float('inf')])
def test_invalid_timestamps(timestamp):
    with pytest.raises(PacketError):
        parse_packet(frame(), timestamp)


def test_ipv6_udp_headers():
    ip = struct.pack('!IHBB16s16s', 6 << 28, 8, 17, 64, b'\0'*15+b'\1', b'\0'*15+b'\2')
    packet = parse_packet(ip+struct.pack('!HHHH', 1000, 53, 8, 0), 1, 101)
    assert packet.source_ip == '::1' and packet.ip_bytes == 48


def test_vlan_tag():
    raw = frame()
    tagged = raw[:12]+b'\x81\x00\x00\x01\x08\x00'+raw[14:]
    assert parse_packet(tagged, 1).source_port == 12000


@pytest.mark.parametrize('patch,reason', [((20,b'\x20\x00'),'fragmented'), ((23,b'\x01'),'unsupported_transport')])
def test_unsupported_protocol_and_fragments(patch, reason):
    index, data = patch
    raw = bytearray(frame())
    raw[index:index+len(data)] = data
    with pytest.raises(PacketError, match=reason):
        parse_packet(raw, 1)
