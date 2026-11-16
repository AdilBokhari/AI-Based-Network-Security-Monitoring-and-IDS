"""Generate deterministic synthetic HEADER-ONLY PCAP fixtures, never send packets."""
from pathlib import Path
import socket
import struct


def frame(source='192.0.2.10', destination='192.0.2.20', sport=12000, dport=443, protocol=6, flags=2):
    transport = struct.pack('!HHIIBBHHH', sport, dport, 1, 0, 5 << 4, flags, 64240, 0, 0) if protocol == 6 else struct.pack('!HHHH', sport, dport, 8, 0)
    header = struct.pack('!BBHHHBBH4s4s', 0x45, 0, 20+len(transport), 1, 0, 64, protocol, 0,
                         socket.inet_aton(source), socket.inet_aton(destination))
    return b'\x02\x00\x00\x00\x00\x02\x02\x00\x00\x00\x00\x01\x08\x00'+header+transport


def write_pcap(path, records, endian='<', nano=False):
    magic = 0xa1b23c4d if nano else 0xa1b2c3d4
    resolution = 10**9 if nano else 10**6
    with Path(path).open('wb') as handle:
        handle.write(struct.pack(endian+'IHHIIII', magic, 2, 4, 0, 0, 65535, 1))
        for timestamp, data in records:
            seconds = int(timestamp)
            handle.write(struct.pack(endian+'IIII', seconds, round((timestamp-seconds)*resolution), len(data), len(data)))
            handle.write(data)


def demo_records(flows=1):
    records = []
    for index in range(flows):
        stamp = 1700000000+index*.01
        records.extend([(stamp, frame(sport=12000+index)),
                        (stamp+.001, frame('192.0.2.20', '192.0.2.10', 443, 12000+index, flags=18)),
                        (stamp+.002, frame(sport=12000+index, flags=16))])
    records.extend([(1700000000+flows*.01+.01, frame(sport=53000, dport=53, protocol=17)),
                    (1700000000+flows*.01+.02, frame('192.0.2.20', '192.0.2.10', 53, 53000, protocol=17))])
    return sorted(records)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    parser.add_argument('--flows', type=int, default=3, choices=range(1, 2001))
    args = parser.parse_args()
    write_pcap(args.output, demo_records(args.flows))
    print('Created synthetic header-only PCAP; no network traffic generated; no attack labels or expected model decisions.')
