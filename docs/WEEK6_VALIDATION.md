# Week 6 application execution and acceptance

Audited at **2026-11-16T08:05:51.846487+00:00** on branch **`Week-6-Backend-and-Dashboard-Development`**, based on Week 5 commit `c815eed`. Git rejects spaces in the requested branch title. Publication commit/remote verification is reported at delivery.

## Actual architecture and scope

The application is a three-service Docker Compose project: React/TypeScript/Vite built into unprivileged Nginx; FastAPI with Argon2id/JWT/revocable sessions and a bounded real-model adapter; PostgreSQL 17 with SQLAlchemy, Alembic and a named persistent volume. It uses the original Week 5 `HybridPipeline.predict` and `explain_model`, with separate dataset-specific transformations and unchanged selected strategies. No new ML training, replacement prediction rules, random results or hardcoded dashboard counts are used.

| Dataset | Frozen selected configuration | Required cleaned inputs | Real native probes | Real Linux container probes |
| --- | --- | --- | --- | --- |
| CICIDS2017 | `{'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.25, 'boundary': 0.35}` | 76 | 2 | 2 |
| CSE-CIC-IDS2018 | `{'strategy': 'confidence_aware', 'rf_weight': 0.5, 'anomaly_weight': 0.1, 'boundary': 0.5}` | 77 | 2 | 2 |
| UNSW-NB15 | `{'strategy': 'random_forest'}` | 34 | 2 | 2 |

All native and Linux probes matched the existing Week 5 RF/XGB probabilities, AE reconstruction scores and final decisions within declared numeric tolerances. All 24 prior tree weights, three AE bundles, 12 existing SHAP arrays, three earlier executed notebook checksums and frozen offline source/configuration records are preserved.

## Verified functionality

- Protected login/logout/me, expiring signed tokens, server revocation, password hashing, safe errors, explicit CORS and separate database/model health.

- Actual single-record inference, bounded JSON and CSV batches, successful-row persistence with row-level rejection accounting, exact schema/category/numeric validation and upload limits.

- PostgreSQL users/sessions, model snapshots, batches, traffic, detections, alerts and supervised explanation caches, with FKs/constraints/indexes and transactional rollback.

- Paginated/searchable/filterable history, detection details, independent component/category signals, explicit heuristic alert severity, acknowledgment/reopen and SQL aggregates.

- On-demand actual RF/XGB SHAP for each stored submitted record, correct class/output units, verified training background, additivity checks and persistent caching.

- Connected overview, ingestion, history, investigation, alerts, analytics and model registry; loading/empty/error states, login return navigation, retained date filters and a 390px layout without document overflow.

- **22 API operations** are enumerated in the [machine-readable acceptance](../results/application/validation.json); structured prediction/batch/error OpenAPI contracts are verified.

## Tests actually executed

| Suite | Passed | Scope |
| --- | --- | --- |
| Existing offline tests | 97 | Earlier preprocessing, models, AE, fusion and SHAP regressions |
| Backend / PostgreSQL / models | 45 | Isolated actual `ids_week6_test` DB, auth, validation, transactions, API, all three pipelines and both SHAP families |
| Frontend unit/network contracts | 12 | Controlled network fixtures; explicitly not real inference |
| Docker browser workflows | 3 | Real Nginx → FastAPI → frozen models → PostgreSQL → rendered UI |
| **Total** | **157** | **0 failed, 0 skipped** |

Four existing undefined/single-class metric warnings and one Starlette/httpx TestClient deprecation warning were observed. They are reported rather than represented as failures or suppressed. Python dependency compatibility passed. The React production build and both application image builds passed. Docker used the official PostgreSQL image. The workstation npm 10 resolver failure was resolved using project-scoped npm 11.6.2; the global installation was not replaced. The first image build exposed a missing CPU Torch package index; the Dockerfile now explicitly supplies it and installs Linux OpenMP. After the workstation interruption, Windows reserved the former PostgreSQL host port 55436. Compose and native configuration now use verified loopback port 15436; project containers were recreated without deleting their database volume and acceptance was rechecked.

## Genuine end-to-end workflow

The browser suite logged in, submitted a genuine CICIDS2017 feature vector through the UI, checked the actual prediction against Week 5, retrieved its stored feature representation, generated both supervised SHAP families, displayed the explanations, acknowledged its persisted alert and verified the overview count increased by one. It confirmed server token revocation after logout. A separate UI workflow submitted an UNSW JSON batch with two valid/one invalid rows and a CSE CSV with one valid/one invalid row; valid rows persisted and errors remained indexed. History pagination used 21 explicit benign benchmark replays, not invented rows. Dataset filters, date-state reload, model registry, analytics and mobile layout were checked. These are limited application/integration checks, not a new benchmark evaluation or live-network detection claim.

## Docker and persistent database evidence

All three services are **healthy**. PostgreSQL version: **17.11 (Debian 17.11-1.pgdg13+2)**. Migration: **`w6_0001`**. Model mounts are read-only; the running backend canonical source hashes match the delivered workspace. Critical ML library versions match the original root pins.

| Operation | Prior records retrieved | SQL/dashboard state | Sessions / acknowledgment |
| --- | --- | --- | --- |
| restart | 7 specifically checked IDs | Aggregates unchanged; services ready | Retained |
| recreate | 7 specifically checked IDs | Aggregates unchanged; services ready | Retained |

The named volume `ids-week6_postgres_data` was retained throughout; no volume deletion was performed. SQL verified the final current demonstration counts:

| Table | Actual rows |
| --- | --- |
| `traffic_records` | 83 |
| `detections` | 83 |
| `alerts` | 14 |
| `explanations` | 8 |

These counts include explicit benchmark replays and successful submissions from verification iterations. They are not live traffic volumes and may change after further use. The screenshot snapshots were captured during the workflow, so their displayed counts can precede this final SQL snapshot. The separate test database is not included.

## Application screenshots

Nine actual browser screenshots were visually reviewed. Feature disclosures remain collapsed and no passwords/tokens or original per-record dataset identifiers are shown. Generated app record UUIDs are local demonstration identifiers.

- [01-login.png](screenshots/week6/01-login.png) — 1440 × 1000

- [02-overview.png](screenshots/week6/02-overview.png) — 1440 × 1750

- [03-detection-explanation.png](screenshots/week6/03-detection-explanation.png) — 1440 × 2104

- [04-alerts.png](screenshots/week6/04-alerts.png) — 1440 × 1249

- [05-flow-history.png](screenshots/week6/05-flow-history.png) — 1440 × 1954

- [06-model-registry.png](screenshots/week6/06-model-registry.png) — 1440 × 1283

- [07-mobile-overview.png](screenshots/week6/07-mobile-overview.png) — 390 × 2817

- [08-batch-upload.png](screenshots/week6/08-batch-upload.png) — 1440 × 1470

- [09-analytics.png](screenshots/week6/09-analytics.png) — 1440 × 1184

## Run and inspect

Dashboard: **http://localhost:8086**. API docs: **http://localhost:8126/docs**. Readiness: **http://localhost:8126/api/health**. Read the initial administrator credentials locally from the ignored `.env`; none are published. After trusted artifacts/environment initialization, use `docker compose up --build -d`. The app remains available through the local Compose services. Ordinary stop/restart/down preserve the named volume; `down -v` intentionally deletes it.

Guides: [API](BACKEND_API.md), [schema/migrations](DATABASE_SCHEMA.md), [frontend](FRONTEND.md), [Docker/native setup](DEPLOYMENT.md). Code is under `backend/` and `frontend/`; Alembic revision is `backend/alembic/versions/w6_0001_create_authenticated_ids_application_.py`. Safe records are under `results/application/`; raw replay fixtures, full test logs, credentials and model binaries stay ignored/local.

## Limits and Week 7

No required Week 6 feature or Docker runtime check remains unverified. Testing is limited to this local workstation/Linux-container stack and bounded benchmark replays; broad load, multi-browser, penetration and formal accessibility certification are not claimed. Scores are uncalibrated, alert severity is heuristic, submitted reference labels are unverified, and small SHAP backgrounds are associative rather than causal. Trusted shared analyst access is not advanced multi-tenant authorization. Production TLS/roles/session/retention/backup hardening and operational calibration are not delivered.

Original dataset provenance/unit uncertainty, within-capture generalization limits and the separately frozen withheld-attack supervised comparison remain pending. Week 6 does not change earlier test results, demonstrate unseen-attack superiority or add AE-specific SHAP.

Week 7 priorities: select an authorized lab capture/flow extractor, verify schema/type/order/unit/direction parity against the trained inputs, preserve timestamp/source metadata, measure extraction-to-ingestion delay and dropped flows, and connect bounded prepared-flow submissions through the existing ingestion service. Live capture, automatic extraction, distributed streaming, production cloud deployment and new model training remain unimplemented.
