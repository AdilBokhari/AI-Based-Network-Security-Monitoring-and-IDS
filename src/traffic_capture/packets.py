"""Parse Ethernet/raw IP headers, discarding payloads immediately."""
from dataclasses import dataclass, asdict
import ipaddress
import math
import struct


class PacketError(ValueError):
    pass


@dataclass(frozen=True)
class Packet:
    timestamp: float
    source_ip: str
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    ip_bytes: int
    transport_header_bytes: int
    payload_bytes: int
    flags: int = 0
    window: int | None = None


def parse_packet(data, timestamp, linktype=1):
    if not math.isfinite(timestamp) or timestamp < 0:
        raise PacketError('invalid_timestamp')
    offset = 0
    if linktype == 1:
        if len(data) < 14:
            raise PacketError('short_ethernet_header')
        kind = struct.unpack_from('!H', data, 12)[0]
        offset = 14
        for _ in range(2):
            if kind not in (0x8100, 0x88a8):
                break
            if len(data) < offset+4:
                raise PacketError('short_vlan_header')
            kind = struct.unpack_from('!H', data, offset+2)[0]
            offset += 4
        if kind not in (0x0800, 0x86dd):
            raise PacketError('unsupported_network_protocol')
    elif linktype not in (101, 228, 229):
        raise PacketError('unsupported_link_type')
    ip = memoryview(data)[offset:]
    if len(ip) < 1:
        raise PacketError('short_ip_header')
    version = ip[0] >> 4
    if version == 4:
        if len(ip) < 20:
            raise PacketError('short_ipv4_header')
        header = (ip[0] & 15)*4
        total = struct.unpack_from('!H', ip, 2)[0]
        fragment = struct.unpack_from('!H', ip, 6)[0]
        if fragment & 0x3fff:
            raise PacketError('fragmented_ip_unsupported')
        if header < 20 or total < header or len(ip) < header:
            raise PacketError('invalid_ip_length')
        protocol = ip[9]
        source, destination = str(ipaddress.ip_address(bytes(ip[12:16]))), str(ipaddress.ip_address(bytes(ip[16:20])))
    elif version == 6:
        if len(ip) < 40:
            raise PacketError('short_ipv6_header')
        header, total, protocol = 40, 40+struct.unpack_from('!H', ip, 4)[0], ip[6]
        source, destination = str(ipaddress.ip_address(bytes(ip[8:24]))), str(ipaddress.ip_address(bytes(ip[24:40])))
        # Extension headers, fragmentation and jumbograms need a separate validated parser.
        if protocol not in (6, 17):
            raise PacketError('ipv6_extensions_or_protocol_unsupported')
    else:
        raise PacketError('unsupported_ip_version')
    transport = ip[header:]
    if protocol == 6:
        if len(transport) < 20:
            raise PacketError('short_tcp_header')
        size = (transport[12] >> 4)*4
        if size < 20 or total < header+size or len(transport) < size:
            raise PacketError('invalid_tcp_length')
        source_port, destination_port = struct.unpack_from('!HH', transport)
        return Packet(timestamp, source, destination, source_port, destination_port, 'tcp', total,
                      size, total-header-size, transport[13], struct.unpack_from('!H', transport, 14)[0])
    if protocol == 17:
        if len(transport) < 8:
            raise PacketError('short_udp_header')
        source_port, destination_port, size = struct.unpack_from('!HHH', transport)
        if size < 8 or size != total-header:
            raise PacketError('invalid_udp_length')
        return Packet(timestamp, source, destination, source_port, destination_port, 'udp', total, 8, size-8)
    raise PacketError('unsupported_transport_protocol')
