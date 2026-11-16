"""Opt-in Linux raw-socket capture, or optional Scapy/Npcap on Windows."""
import importlib.util
import platform
import socket
import time


def interfaces(allow=()):
    system = platform.system()
    names = socket.if_nameindex()
    available = system == 'Linux' and hasattr(socket, 'AF_PACKET')
    if system == 'Windows':
        # Merely installing Scapy does not establish a usable Npcap driver.
        available = False
        try:
            if importlib.util.find_spec('scapy'):
                from scapy.all import conf
                available = bool(conf.use_pcap)
                if available:
                    from scapy.interfaces import get_if_list
                    # Use names understood by Scapy, not Windows socket aliases.
                    names = list(enumerate(get_if_list(), 1))
        except Exception:
            pass
    return [{'name': name, 'index': index, 'platform': system,
             'allowed': name in allow, 'capture_available': available and name in allow,
             'reason': None if available else 'Linux AF_PACKET or a separately provisioned Scapy/Npcap installation is required',
             'scope': 'worker network namespace; never assumed to be the Docker Desktop Windows host'}
            for index, name in names]


def capture(interface, stop, duration, callback, allow, tick=lambda: None):
    names = {row['name'] for row in interfaces(allow)}
    if interface not in names:
        raise ValueError('interface_unavailable')
    if interface not in allow:
        raise PermissionError('interface_not_armed')
    deadline = time.monotonic()+duration if duration else float('inf')
    if platform.system() == 'Linux':
        with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as sock:
            sock.bind((interface, 0))
            sock.settimeout(.2)
            while not stop.is_set() and time.monotonic() < deadline:
                try:
                    data, address = sock.recvfrom(256)
                    # AF_PACKET loopback delivers outbound and inbound copies. Keep inbound once.
                    if interface == 'lo' and len(address) > 2 and address[2] == getattr(socket, 'PACKET_OUTGOING', 4):
                        continue
                    callback(time.time(), data, 1, 0)
                except socket.timeout:
                    tick()
    elif platform.system() == 'Windows':
        from scapy.all import sniff
        while not stop.is_set() and time.monotonic() < deadline:
            sniff(iface=interface, timeout=.2, store=False, promisc=False,
                  prn=lambda packet: callback(float(packet.time), bytes(packet)[:256], 1, 0))
            tick()
    else:
        raise PermissionError('capture_platform_unsupported')
