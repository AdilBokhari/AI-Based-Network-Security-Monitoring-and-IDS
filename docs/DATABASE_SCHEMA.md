# PostgreSQL schema and migrations

Week 7 adds `capture_workers`, `capture_sessions` and `capture_flows` under Alembic `w7_0001`. See [WEEK7_ARCHITECTURE.md](WEEK7_ARCHITECTURE.md) for their constraints, relationships and closed model-association gate. The eight-table description below remains the original Week 6 schema.

The Week 6 application uses PostgreSQL, SQLAlchemy 2 ORM and explicit Alembic migrations. It does not substitute SQLite for application/database acceptance tests. The initial revision is `w6_0001`, under `backend/alembic/versions/`. It creates the schema once, supports downgrade, and records migration state in `alembic_version`. Runtime startup only upgrades; it never drops/recreates tables.

```mermaid
erDiagram
    USERS ||--o{ AUTH_SESSIONS : authenticates
    USERS ||--o{ SUBMISSION_BATCHES : submits
    USERS ||--o{ TRAFFIC_RECORDS : owns_submission
    USERS o|--o{ ALERTS : acknowledges
    SUBMISSION_BATCHES ||--o{ TRAFFIC_RECORDS : contains
    TRAFFIC_RECORDS ||--|| DETECTIONS : produces
    MODEL_VERSIONS ||--o{ DETECTIONS : identifies
    DETECTIONS ||--o| ALERTS : raises
    DETECTIONS ||--o{ EXPLANATIONS : explains
    USERS {
        uuid id PK
        string username UK
        text password_hash
        boolean active
        timestamptz created_at
    }
    AUTH_SESSIONS {
        uuid id PK
        uuid user_id FK
        string token_digest UK
        timestamptz expires_at
        boolean revoked
    }
    MODEL_VERSIONS {
        string id PK
        string dataset
        jsonb selected_strategy
        jsonb components
        jsonb feature_schema
        float threshold
        boolean active
    }
    SUBMISSION_BATCHES {
        uuid id PK
        uuid user_id FK
        string dataset
        int received
        int accepted
        int rejected
        jsonb errors
    }
    TRAFFIC_RECORDS {
        uuid id PK
        uuid batch_id FK
        uuid user_id FK
        string dataset
        jsonb features
        jsonb source_metadata
        int ground_truth
    }
    DETECTIONS {
        uuid id PK
        uuid traffic_id FK
        string model_version_id FK
        int final_decision
        float rf_probability
        float xgb_probability
        float ae_error
        float ae_threshold
        string strategy
        timestamptz created_at
    }
    ALERTS {
        uuid id PK
        uuid detection_id FK
        string severity
        boolean acknowledged
        uuid acknowledged_by FK
        timestamptz acknowledged_at
    }
    EXPLANATIONS {
        uuid id PK
        uuid detection_id FK
        string family
        jsonb payload
        timestamptz created_at
    }
```

## Tables and constraints

| Table | Purpose and important fields |
| --- | --- |
| `users` | UUID, unique normalized username, Argon2id hash, active status, creation and last-login timestamps. No plaintext password or public user-registration endpoint. |
| `auth_sessions` | User FK, unique session-ID SHA-256 digest, expiry, revocation and creation timestamps. JWT credentials themselves are not stored. |
| `model_versions` | SHA-256 configuration fingerprint PK, dataset/protocol, selected configuration, safe component hashes/types, exact feature schema, frozen AE threshold and activation metadata. Artifact paths/secrets are excluded. |
| `submission_batches` | Submitter, dataset, source type, received/accepted/rejected counters, row errors and creation time. Check constraint enforces received = accepted + rejected. Single submissions also get a one-row batch. |
| `traffic_records` | Submitter and batch FKs, one-based batch row, original validated feature JSONB, optional source metadata JSONB, optional separate 0/1 reference label and creation timestamp. Batch/row pair is unique; labels have a check constraint. |
| `detections` | Unique traffic FK, model-version FK, dataset/strategy, final binary flag/event type, score/boundary/units, RF/XGB probability and binary decisions, independent category outputs, AE error/threshold/flag/ratio, inference timings and UTC creation time. Checks constrain binary values/probabilities. |
| `alerts` | Unique detection FK, heuristic severity/type/description, acknowledged flag, reviewer FK and timestamp. Consistency constraint requires reviewer/time exactly when acknowledged. Only final suspicious detections raise alerts. |
| `explanations` | Detection FK, family and actual supervised explanation JSONB, with a unique detection/family pair. Includes output units, baseline, signed contributions, provenance and numerical check. |

Relationships use foreign keys. Batch deletion cascades to its traffic, detections, alerts and explanations; the UI deliberately provides no history deletion endpoint. User/model-version deletion is restricted where historical references must survive. Record IDs are UUIDs, model IDs are hashes, and all timestamps use PostgreSQL timezone-aware types with UTC generation.

Indexes cover dataset/submission time, dataset/final decision/detection time, strategy, RF category, batch/user/model references, alert acknowledgment/time, severity, session user/expiry and unique identifiers. List queries use offset pagination with deterministic timestamp/ID sorting and a maximum page size of 100. At much larger volumes, cursor pagination, JSONB search indexing and explicit retention/archival would need new evaluation.

## Transactions and persistence

Validation happens before storage. Accepted rows are inferred as one bounded batch. A single transaction writes the model snapshot, batch counters/errors, accepted feature records, corresponding detections and any alerts. Any inference/DB failure prevents partial successful-record storage. Validation failures are retained separately and do not discard valid rows. Alert acknowledgment and explanation caching each use their own transaction; unique explanation keys prevent duplicate cache rows.

The ORM engine uses a small pool, `pool_pre_ping`, connection timeouts and statement timeouts. Error responses omit SQL/connection secrets. Health checks report DB availability independently of model readiness. Statistics are SQL aggregates over actual persisted rows; reference-label metrics exclude unlabeled rows. No full history is sent to the browser for client-side aggregation.

## Setup and migration commands

Generate ignored credentials, start the database, and apply migrations:

```powershell
.venv/Scripts/python.exe scripts/init_week6_env.py
docker compose up -d db
.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head
```

For Docker, the backend startup runs that migration automatically after database readiness. A manual repeat is safe:

```text
docker compose exec backend python -m alembic -c backend/alembic.ini upgrade head
docker compose exec backend python -m alembic -c backend/alembic.ini current
```

For a future reviewed schema change, modify ORM definitions, generate an Alembic revision against an appropriate development DB, inspect upgrade/downgrade operations, and test the migration before applying it to valued data. Do not autogenerate or downgrade the demonstration DB casually. Back up needed data before destructive schema/retention work.

Compose uses the named volume `ids-week6_postgres_data` mounted at PostgreSQL 17's data directory. Ordinary stop/start, restart, recreation and `docker compose down` preserve it. **`docker compose down -v` deletes it and is not part of normal shutdown.** Original model/data folders are independent read-only mounts, not DB storage. Credentials must match an already initialized volume; changing environment passwords alone does not change an existing database role.

## Verified test isolation

`scripts/run_week6_backend_tests.py` creates/uses the explicitly named **`ids_week6_test`** database on the local project PostgreSQL instance and runs the same Alembic upgrade. Backend test fixtures refuse the demonstration DB. They clear only their test batch records (with dependent cascades), preserving production/demo history. Tests exercise migration state, constraints/FKs/indexes, rollback, user/auth behavior, real inference persistence, pagination/filtering, alerts, aggregates and actual SHAP caching. Restart/recreation persistence is separately verified against the Docker demonstration DB. Actual results are in [WEEK6_VALIDATION.md](WEEK6_VALIDATION.md).

Traffic features may contain sensitive operational information. Access is restricted to authenticated trusted analysts, but no automatic retention/deletion job, field-level encryption or multi-tenant isolation is implemented. Set a lab retention policy and avoid submitting unnecessary identifying metadata. This is a local demonstration, not an established production storage policy.
