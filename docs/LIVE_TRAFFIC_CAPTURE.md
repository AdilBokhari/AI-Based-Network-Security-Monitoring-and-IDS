# Explicit live capture and PCAP replay

Week 7 extends the existing local application. Open **http://localhost:8086/monitoring** with a configured analyst account. Captured/replayed flows remain **unclassified** because model feature parity is not established; see [the complete compatibility analysis](LIVE_FEATURE_COMPATIBILITY.md). This is not a claim of a completed live IDS prediction chain.

## Technology and actual environment

The inspected workstation is Windows 11 Home, Python 3.12.15, Node 22.20.0, Docker Desktop/Linux containers. The current operator is not a Windows administrator. Npcap, Scapy, TShark and dumpcap were unavailable. Ethernet, WSL/Hyper-V, VMware and VirtualBox interfaces exist; their presence does not grant capture permission.

Classic-PCAP replay uses a bounded Python standard-library reader, avoiding driver/JVM/new ML dependency changes. Linux live capture uses `AF_PACKET`, an explicitly bound interface, no promiscuous membership and at most a 256-byte transient prefix. [Linux packet socket documentation](https://man7.org/linux/man-pages/man7/packet.7.html) specifies the `NET_RAW` capability requirement. An optional Windows path calls Scapy with `store=False`, `promisc=False`, short receive intervals and immediate header extraction. [Scapy's installation guide](https://scapy.readthedocs.io/en/stable/installation.html) requires the appropriate Windows capture driver. That path needs separate authorized provisioning and is **not runtime verified here**. No driver installation or administrator escalation was performed.

The default three services remain unprivileged application/backend/DB services. Capture runs in a separate optional worker with only `NET_RAW`; no `privileged` mode, host networking, host interface mounts or extra main-backend capabilities are used. The demonstrated worker captures **its own Linux loopback namespace**, not Windows Ethernet/Wi-Fi. It sends only flow JSON and counters through authenticated API requests.

## Start the application and arm the isolated lab worker

Keep the existing ignored `.env` and trusted Week 2–5 artifacts. From the repository root:

```powershell
docker compose up --build -d
docker compose --profile capture up -d capture-worker
docker compose ps
```

The optional profile reuses the backend image, supplies analyst credentials through environment variables, uses a stable worker ID, a read-only filesystem, a small temporary filesystem, 128 MiB memory limit and only the `lo` interface allowlist. It registers/heartbeats, but **does not begin capture**. In Live Monitoring, select `isolated-linux-lab / lo`, select a dataset contract, choose duration (0 means continuous), confirm authorization, then press **Start monitoring**. Press **Stop session** to finalize active flows and drain the bounded queue. Only one capture/replay can be active across this local deployment. Start/stop/worker mutation requires authentication and the owning operator.

No process sends traffic merely because the worker starts. Browser verification generated four benign UDP request/reply pairs solely inside this container's loopback namespace. It did not contact public or unauthorized hosts and did not label those packets as attacks. Their flows have no model prediction.

```text
docker compose logs --tail 50 capture-worker
docker compose stop capture-worker
```

Do not use `down -v`; that removes PostgreSQL history. Main dashboard/API/DB host ports remain 8086 / 8126 / 15436 respectively.

## Native host execution

Enumerate without login, arming or capture:

```powershell
.venv/Scripts/python.exe -m src.traffic_capture.worker --list
```

Run the host worker against the Dockerized backend. It prompts for credentials unless `IDS_CAPTURE_USERNAME` / `IDS_CAPTURE_PASSWORD` are supplied privately in its environment; never put a password/token in command arguments:

```powershell
.venv/Scripts/python.exe -m src.traffic_capture.worker --api http://127.0.0.1:8126 --name host-worker --worker-id 8ed345b7-9e1a-4fb1-8b5f-7717aab70002
```

With no `--allow-live --interface <name>`, no interface is armed. On an authorized Linux host with the required capture capability, add those two flags for the specific interface, then separately press Start in the UI. On Windows, provision and test Npcap/Scapy and its exact interface identifiers first; the current workstation cannot verify this path. Do not grant a general Python interpreter broad capture capability casually or assume administrator status from a connected interface. A remote worker must use HTTPS; plain HTTP is restricted to the configured local API/Compose backend names. This project supplies no public worker endpoint or production TLS configuration.

## PCAP replay

Create a deterministic **synthetic header-only** fixture; this sends no packets:

```powershell
.venv/Scripts/python.exe -m src.traffic_capture.demo tmp/week7_demo.pcap --flows 3
```

Choose the dataset contract, upload the file in Live Monitoring, select replay speed, then press Start replay. Supported: classic PCAP 2.4, little/big endian, micro/nanosecond timestamps, Ethernet (including up to two VLAN tags) and raw IPv4/IPv6 link types. Maximum file size is 1,500,000 bytes; the existing request ceiling is 2 MiB. Files are validated incrementally, including record lengths; empty/malformed/truncated/unsupported files are rejected. PCAPNG, Linux cooked capture and radiotap are unsupported. Convert trusted files with a separately installed suitable tool or split larger captures before upload; changing the extension does not convert a file.

Speed 0 means no pacing; 1 uses original timestamp gaps; 10 and 100 accelerate gaps. Waiting is interruptible. Replay and live capture use the identical parser, `FlowManager` and bounded `BatchProcessor`. Paused gaps do not falsely count as additional packets. Stop flushes incomplete flows. Progress is consumed file bytes, not an accuracy metric.

## Reliability, privacy and cleanup

The worker polls at one-second intervals; browser polling is three seconds and pauses when the document is hidden. A worker stops after losing its control lease for 30 seconds; the API marks stale sessions interrupted after 45 seconds when monitoring status is queried. Backend restart marks prior active/uploaded sessions interrupted rather than silently resuming capture. A stopped/restarted worker must be explicitly started again by the operator. A short stale-interface discovery window can occur after an ungraceful worker exit.

Flow batches use finite five-second HTTP timeouts, at most three attempts and exponential backoff for transient network/429/502/503/504 failures. Authentication renews only when a credential-owning worker receives 401; replay uses the initiating browser token and stops if control is repeatedly unavailable. Owner checks and unique flow sequence/content hashes make retries idempotent. Partial validation rejects only invalid records. Queue overflow and failed deliveries are counted; queued records are **memory-only**, not durably spooled. A forced exit or prolonged outage can lose undelivered flows. No exactly-once network delivery, complete wire capture or real-time guarantee is claimed.

No captured payload bytes are written to PostgreSQL or logs. Uploaded PCAP bytes may contain payload supplied by the operator; they live in a backend-private temporary directory with generated names and restrictive permissions. They are removed after replay, discard, shutdown, or expiry (24 hours, checked on monitoring actions). Restart invalidates remaining uploads. At most 32 pending uploads are admitted. Filenames never select filesystem paths. Capture metadata (addresses, ports, timings, statistics) is visible to authenticated trusted analysts and retained in the named PostgreSQL volume. Before operational use, establish a retention/backup policy; no automatic history deletion or production encryption policy is claimed. `.pcap`/`.pcapng` files are Git-ignored.

## Troubleshooting

- No interfaces: explicitly start/register a worker; the API intentionally does not impersonate the Windows host from a container.
- Interface disabled/permission denied: inspect the worker's platform, allowlist, driver/capability and namespace. Do not enable privileged containers as a shortcut.
- 409 on Start: stop the current session, or wait for a disconnected worker lease to expire. Re-upload a PCAP after backend restart/expiry; replay bytes are deliberately temporary.
- No classifications/alerts: expected while compatibility is blocked. Inspect extracted metadata and the feature report; do not insert zeros or port-guessed categories.
- 413/422: check classic format, size, truncation, supported link type and exact API fields.
- Queue drops/failed submissions: inspect counters, lower the workload and restore API connectivity. Capture and HTTP submission have separate threads, but bounded queues deliberately shed excess work.
- Timing/packet loss: there is no libpcap/kernel-drop counter, NIC offload normalization or high-rate guarantee. Throughput measurements are bounded local observations only.

See [architecture](WEEK7_ARCHITECTURE.md), [flow calculations](FLOW_EXTRACTION.md), and [actual validation](WEEK7_VALIDATION.md).
