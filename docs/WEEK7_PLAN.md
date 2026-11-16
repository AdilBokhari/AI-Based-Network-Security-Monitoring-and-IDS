# Week 7 implementation plan and safety gate

Baseline: verified Week 6 commit `603293e`, three healthy Compose services, clean worktree. Git branch names cannot contain spaces; this work uses `Week-7-Live-Traffic-Capture-and-Flow-Extraction`.

The current Windows operator is not an administrator and has neither Npcap nor Scapy/TShark installed. Docker Desktop runs Linux containers; its interfaces are not Windows physical interfaces. Use incremental classic-PCAP parsing without new dependencies, Linux AF_PACKET header capture in an explicitly armed optional worker, and an optional Scapy/Npcap path for a separately provisioned Windows host. No automatic capture, privileged containers, payload inspection, model training or cloud deployment.

1. Implement bounded packet parsing, bidirectional flow statistics, expiry, PCAP replay and an API batch worker. Use the same extraction engine for live and replay.
2. Inspect all 76/77/34 cleaned input fields and record per-feature candidate mappings. Preserve native explicit units and fail closed where extractor/training parity is unverified. In particular CIC bulk/subflow/active semantics and UNSW application/history fields are not established by ordinary packet-header statistics. Existing provenance/unit uncertainty in Week 2 remains relevant. Do not manufacture missing inputs or predictions.
3. Add authenticated monitoring/session/worker/flow APIs to FastAPI, PostgreSQL ORM models and Alembic migration. Native workers communicate only through authenticated API requests, with bounded retries and duplicate-safe flow IDs. Persist blocked compatibility outcomes separately from actual detections.
4. Extend the existing dashboard with monitoring controls, replay upload, polling, session history, per-flow evidence and explicit compatibility status. Reuse investigation links only where a genuine detection exists.
5. Preserve the three-service default Compose application; add an opt-in isolated Linux capture-worker profile with only NET_RAW, an interface allowlist and explicit arming. Test loopback capture of self-generated benign lab traffic; do not claim Windows physical capture.
6. Execute deterministic extraction/replay/queue/compatibility/API/database/UI/browser checks and existing regressions. Verify restart persistence, real model baseline inference separately, measure bounded workloads and report every unsupported prediction requirement accurately.
7. Complete architecture, extraction, compatibility, runbook and actual validation documentation, review secrets/artifact preservation, commit, push and verify the remote.

The primary user story is authenticated monitoring control → explicit capture/replay → header-only flows → compatibility assessment → persisted session/flow evidence → React monitoring. A capture-to-model prediction is permitted only after full trained-feature semantics are established; a blocked result must remain visibly unclassified, never benign.
