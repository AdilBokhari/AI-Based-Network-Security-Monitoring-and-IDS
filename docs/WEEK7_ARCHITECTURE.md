# Week 7 monitoring architecture and API contract

The existing React/Nginx, FastAPI, PostgreSQL, authentication, prepared-flow inference, SHAP and three-service default Compose stack are preserved. A new monitoring section and three metadata tables extend it. The optional worker speaks authenticated HTTP; it has no database URL, model mounts or access to PostgreSQL credentials.

```mermaid
flowchart TD
    UI[Authenticated React monitoring controls] --> API[Existing FastAPI monitoring router]
    API --> CMD[Persisted explicit session command]
    CMD --> AGENT[Armed worker polls and claims once]
    NIC[Authorized worker interface] --> LIVE[Header capture]
    FILE[Validated private classic PCAP] --> REPLAY[Incremental paced replay]
    AGENT --> LIVE
    LIVE --> PARSE[Shared TCP UDP header parser]
    REPLAY --> PARSE
    PARSE --> FLOW[Bounded bidirectional flow table]
    FLOW --> QUEUE[Bounded batch queue and retries]
    QUEUE --> HTTP[Authenticated idempotent flow API]
    HTTP --> GATE{Training feature parity verified?}
    GATE -->|Currently no for all three datasets| BLOCK[Persist unclassified compatibility block]
    BLOCK --> DB[(Existing PostgreSQL volume)]
    DB --> UI
    PREP[Independent complete prepared-flow input] --> PRED[Existing prediction batch API]
    PRED --> ML[Actual frozen Week 5 pipeline]
    ML --> HISTORY[Existing detections alerts and SHAP cache]
    HISTORY --> DB
```

The diagram deliberately has **no enabled capture-to-model edge**. That is the central unfinished Week 7 acceptance requirement. Replaying a benchmark feature vector through the older prediction API is not presented as extracting that vector from the PCAP.

## API additions

All operations require the existing expiring/revocable JWT. Mutating sessions/workers requires the owning user. Existing trusted shared read access is retained; advanced multi-tenancy/RBAC is not added. Worker and browser credentials/tokens are never put in source, URLs, logs or packet records.

| Method | Path under `/api/monitoring` | Behavior |
| --- | --- | --- |
| GET | `/interfaces` | Registered worker interfaces, online/allowed/capture state and namespace scope |
| GET | `/compatibility` | Three exact saved input contracts, per-feature candidates/unsupported list and closed gate |
| POST | `/workers/register` | Register/update an authenticated operator-owned worker and bounded interface list |
| GET | `/workers/{id}/poll` | Heartbeat, lease and atomic pending-session claim; a duplicate poll does not claim twice |
| POST | `/start` | Explicit authorized live command with worker/interface/dataset/configuration; rejects unavailable/unarmed/duplicate capture |
| POST | `/stop` | Stop the active operator-owned session |
| GET | `/status` | Active session and actual total session/flow counts; stale leases become interrupted |
| GET | `/sessions` | Paginated persisted history, default 10/max 50 |
| GET | `/sessions/{id}` | Counters, configuration, timestamps, outcome/error, actual linked detection/alert aggregates |
| POST | `/sessions/{id}/stop` | Graceful stop or discard an unstarted upload |
| POST | `/sessions/{id}/progress` | Bounded numeric progress and terminal outcome from an owner worker |
| POST | `/sessions/{id}/flows` | Bounded header-flow batch; partial validation, idempotency and server-side compatibility assessment |
| GET | `/sessions/{id}/flows` | Sequence-ordered flow pagination, default 20/max 100 |
| GET | `/flows/{id}` | Full native feature evidence and honest nullable detection association |
| POST | `/pcap/upload?dataset=...` | Validated multipart file; returns an uploaded session, never starts capture |
| POST | `/pcap/{id}/start` | Replay with validated timeout/table/batch/queue/speed configuration |
| POST | `/pcap/{id}/stop` | Same stop semantics as session stop |
| GET | `/pcap/{id}/status` | Same persisted detail contract |

Responses use existing safe error handlers: 401 unauthenticated, 403 wrong owner, 404 unknown resource, 409 active/expired/state/content conflict, 413 limits, 422 invalid inputs and 503 database/dependency unavailability. Metadata flows are not a replacement prediction endpoint. Existing `/api/predictions`, `/batch`, `/upload`, detection and explanation endpoints retain their prepared-input behavior.

## Persistence and transactions

Alembic revision **`w7_0001`**, parent `w6_0001`, creates:

- `capture_workers`: UUID identity, owning user FK, bounded discovery JSON and last heartbeat. No passwords/tokens.
- `capture_sessions`: owner/worker FKs, live/PCAP kind, safe source name, selected dataset, state, configuration/statistics/error, UTC lifecycle timestamps. A partial unique index permits only one pending/running/stopping capture across the application.
- `capture_flows`: session FK with cascade, positive sequence, validated native feature JSON, canonical SHA-256 content hash, processing status/reason and nullable unique detection FK. `(session_id, sequence)` is unique. Retry with identical content returns the same record; conflicting content aborts its transaction. Invalid rows are rejected individually; valid rows commit together.

```mermaid
erDiagram
    USERS ||--o{ CAPTURE_WORKERS : owns
    USERS ||--o{ CAPTURE_SESSIONS : controls
    CAPTURE_WORKERS o|--o{ CAPTURE_SESSIONS : executes
    CAPTURE_SESSIONS ||--o{ CAPTURE_FLOWS : retains
    DETECTIONS o|--o| CAPTURE_FLOWS : nullable_future_association
```

No existing traffic/detection/alert rows are relabeled or deleted. Actual prediction/benign/suspicious/alert counts are SQL queries over associated detection rows; current capture associations are null because every model gate is closed. No fabricated explanation/confidence is displayed. Session metadata survives ordinary Compose restart/recreation in the same named PostgreSQL volume. Uploaded bytes and in-memory queues deliberately do not survive restart. An upgrade is applied automatically by backend startup; downgrade is defined but has not been executed against the demonstration history.

## Dashboard and deployment

The lazy `/monitoring` route adds interface and consent controls, explicit start/stop, PCAP upload/pacing/discard, live counters, throughput/delivery/queue indicators, history/pagination, native flow details and potential genuine detection links. It polls every three seconds while visible, cancels obsolete fetches and keeps response data associated with its request path. Error/loading/empty states and a 390px layout are verified. Existing model investigation/SHAP remain under their original routes. No new charting/service infrastructure or cloud deployment was introduced.

Default Compose still starts only DB/backend/frontend; `--profile capture` adds the isolated worker with `NET_RAW` only. Host capture is a separately launched native worker for the platform where the interface actually exists. Docker Desktop's VM/containers cannot be assumed to observe Windows physical NIC traffic. See [capture runbook](LIVE_TRAFFIC_CAPTURE.md) for exact commands, retention and permission limits, and [validation](WEEK7_VALIDATION.md) for measured rather than expected outcomes.
