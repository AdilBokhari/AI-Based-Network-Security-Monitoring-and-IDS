# Header-only network-flow extraction

Implementation: `src/traffic_capture/packets.py`, `flows.py`, `pcap.py`, `capture.py`, `processing.py`. The engine has no model/database dependency. It accepts the same header records for live and replay; a separate HTTP transport submits finalized flows.

## Protocol and direction contract

Ethernet (with up to two VLAN tags), raw IPv4 and raw IPv6 are parsed. TCP and UDP headers are supported. ARP/other transports, IP fragmentation, IPv6 extension headers/jumbograms and unsupported links are counted as rejected packets. Checks reject short/impossible headers and non-finite timestamps. Payload bytes are never inspected. A snap-truncated record is usable only if its complete required IP/transport headers remain present; declared IP/UDP lengths provide byte counts.

The bidirectional key is `(protocol, sorted((source IP, source port), (destination IP, destination port)))`. The first **observed** packet sets forward direction; it need not be the original TCP initiator. Reverse traffic contributes to backward statistics. An identical 5-tuple after expiry starts a new sequence. Source/destination metadata is preserved on finalization. TCP RST finalizes immediately; FIN/half-close alone remains subject to timeout/stop, avoiding premature truncation of the opposite direction.

## Native feature contract `header-flow-v1`

| Field/group | Calculation and units |
| --- | --- |
| `start`, `end` | Packet timestamps, Unix seconds; no wall-clock interpolation for replay |
| `duration_us` | `(end - start) × 1e6`; a genuine single-packet duration is zero |
| Directional/total packets | Count accepted packet observations; rejected/unsupported packets are tracked separately |
| `ip_bytes` | Sum IPv4 total length / IPv6 fixed header + declared payload length, excluding L2 bytes |
| Directional `payload_bytes` | Sum declared transport payload lengths; counts only, no content inspection |
| `transport_header_bytes` | Sum TCP data-offset lengths or UDP eight-byte headers, excluding IP headers |
| `ip_length` | Online count/sum/min/max/mean and population/sample standard deviation of IP lengths |
| `iat_us` | Consecutive accepted timestamp differences, overall and per direction, in microseconds |
| `initial_tcp_window` | First observed TCP window in each direction; null when unavailable, including UDP/no reverse packet |
| `tcp_flags` | Overall FIN/SYN/RST/PSH/ACK/URG/ECE/CWR bit observation counts; not a TCP state or attack label |
| Rates | Total packet/IP-byte count divided by duration in seconds; null when duration is zero |
| `finish_reason` | `idle_timeout`, `active_timeout`, `capacity_eviction`, `tcp_reset` or `capture_stopped` |

Welford's online moments avoid storing length/IAT arrays. Population deviation uses `sqrt(M2/n)`; sample deviation uses `sqrt(M2/(n-1))` and is null below two observations. Empty moments have null min/max/mean/deviation. No missing measurement is fabricated as zero. Actual observed zero counters are legitimate. Out-of-order packet timestamps are rejected/count-reported to avoid negative IAT; no reordering buffer is claimed.

## Expiry, bounds and shutdown

Defaults: idle 15 s, active 60 s, table 1,024 flows, API batch 16 flows, queue 128, live capture duration 30 s. API bounds are idle .1–300 s, active 1–3,600 s with idle <= active, table 1–10,000, batch 1–64, queue 16–4,096 with batch fitting the queue; duration 0 explicitly requests continuous mode. PCAP speed 0–100 controls timestamp gaps independently of live duration.

Every accepted packet expires idle/active flows using packet time. The live receive loop also expires idle flows during quiet intervals using wall time. At table capacity the least recently active flow is finalized, not silently discarded. Expiry currently scans a bounded table; it is O(table size) per packet, appropriate to the measured lab scope rather than high-rate deployment. On stop/interruption, remaining flows are finalized and the submission queue is drained with a finite shutdown bound. The receive loop wakes every .2 seconds to honor stop even on quiet interfaces. Linux loopback outbound duplicates are filtered so the tested request/reply datagrams are counted once each.

Completed flows enter a nonblocking bounded queue. A separate submission thread groups at most the configured batch size. Transient requests retry up to three attempts with .2/.4-second backoff; permanent failures are counted without retrying invalid rows. Queue saturation increments explicit drops, preserving bounded capture memory. No disk spool is provided; forced termination/prolonged failure can lose undelivered records. The persisted session is retained with delivery/error counters rather than represented as a complete capture.

## Model boundary and reproducibility

Native IP-length/rate/IAT statistics are not declared equivalent to CICFlowMeter or Argus feature definitions. The [complete 187-field analysis](LIVE_FEATURE_COMPATIBILITY.md) identifies candidates and unsupported predictors for all three datasets. Dataset adapters fail closed and emit no model vector. No model/preprocessing is fitted, modified or replaced.

Generate a header fixture with `python -m src.traffic_capture.demo tmp/week7_demo.pcap --flows 3`. It contains three synthetic TCP header sequences and one bidirectional UDP flow on documentation-only addresses. It has no attack labels or expected IDS decisions and sends no traffic. Tests independently verify counters, bytes, direction, IAT/deviation/flags, expiry, bounds, unsupported protocols, pacing, interruption and idempotent persistence. [Performance evidence](../results/monitoring/performance.json) records an actual bounded synthetic workload with its sink and memory-measurement limitations.
