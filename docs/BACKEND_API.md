# Week 6 backend API

Week 7 adds the authenticated monitoring router described in [WEEK7_ARCHITECTURE.md](WEEK7_ARCHITECTURE.md). Its flow endpoint stores native header metadata and explicit compatibility blocks; it does not replace the prepared-flow prediction API or enable unverified live inference. The original Week 6 scope below remains historical.

The FastAPI service accepts prepared, dataset-specific flow features and calls the actual frozen `HybridPipeline.predict` from Week 5. SQLAlchemy transactions persist traffic, detections, model snapshots and alerts in PostgreSQL. The React dashboard uses these endpoints through an Nginx same-origin proxy. There is no packet capture, feature extraction, model retraining or new fusion selection.

## Architecture and lifecycle

`backend/app/main.py` configures lifecycle, bounded request bodies, explicit development CORS origins, safe error handlers and request timing. `api/` holds HTTP routes and public views, `schemas.py` validates envelopes, `services/ingestion.py` handles row validation and transactional persistence, `ml/hybrid_service.py` owns model lifecycle and explanations, `db/` holds ORM models/session setup, and `core/` holds configuration/security/dependencies.

The container startup checks database connectivity, runs `alembic upgrade head`, optionally creates the initial administrator if absent, and starts one Uvicorn worker. Tables are never dropped/recreated on application startup. Startup verifies model configurations against published Week 5 selections, canonical implementation hashes, weights, metadata, preprocessing and SHAP background hashes. The configured default dataset (`cicids2017`) loads once. One pipeline is retained in memory; requests for another verified dataset replace that cache under a lock. Subsequent requests reuse it until eviction. No model is deserialized for every record. The API accepts bounded synchronous batches; it does not promise real-time throughput.

Public health reports application, PostgreSQL connectivity/migration status and actual model readiness separately. Missing/incompatible model artifacts produce unavailable status and no fabricated prediction. Full metadata endpoints require authentication and omit filesystem locations, connection strings and secrets.

## Authentication

Login takes JSON `{"username": "your-user", "password": "your-password"}`. Passwords are hashed with Argon2id using `pwdlib`; only hashes are stored. JWTs use an environment-supplied signing secret, HS256, fixed issuer/audience, UUID subject/session IDs and a default 30-minute expiration. A server-side `auth_sessions` row stores a SHA-256 digest of the session ID. Every protected call validates token signature, claims, expiration, active account and non-revoked database session. Logout revokes that session. There is no public account-registration route.

Five failed logins per username in ten minutes trigger a bounded per-process throttle. This is suitable for the documented single-worker local application, not a distributed brute-force defense. Unknown usernames also perform Argon2 verification. All provisioned accounts are trusted workspace analysts with shared visibility; multi-tenant isolation/complex RBAC remain out of scope.

The frontend stores its bearer in tab-scoped sessionStorage and clears it on logout/401. JavaScript storage remains exposed to a successful same-origin script injection; React escaping, the Nginx CSP and absence of raw HTML injection reduce this risk. Use HTTPS and reassess session transport/security before any remote production deployment. Only explicit local frontend CORS origins are allowed; credentialed wildcard origins are rejected. No passwords, token values or submitted flow bodies are logged by application request logging.

## Endpoint reference

API docs: `http://localhost:8126/docs`; OpenAPI schema: `/openapi.json`. Use the login JSON endpoint, then paste the returned bearer into Swagger's Authorize dialog. Endpoint schemas expose authentication, validated query/body fields, structured prediction/batch responses and sanitized error contracts.

| Method and route | Behavior |
| --- | --- |
| `POST /api/auth/login` | Verify credentials; issue expiring bearer and public user information |
| `POST /api/auth/logout` | Revoke current session; requires authentication |
| `GET /api/auth/me` | Current active user |
| `GET /api/health` | Public minimal readiness; 503 when DB/migration/models are not ready |
| `GET /api/models`, `/api/models/status` | Verified dataset components, selected rules, versions, availability and explanation support |
| `GET /api/models/{dataset}/schema` | Exact required numeric/categorical feature names, saved vocabularies and validation policy |
| `POST /api/predictions` | Validate, infer and atomically persist one flow; returns 201 |
| `POST /api/predictions/batch` | Bounded JSON batch; successful rows plus indexed rejection errors |
| `POST /api/predictions/upload?dataset=...` | UTF-8 CSV multipart upload, same model/row validation |
| `GET /api/batches/{id}` | Persisted synchronous batch accounting/errors |
| `GET /api/traffic`, `/api/traffic/{id}` | Paginated traffic context; detail includes submitted features |
| `GET /api/detections`, `/api/detections/{id}` | Paginated predictions; detail includes model signals, original feature representation and category outputs |
| `GET /api/detections/{id}/explanation?family=random_forest` | Generate/cache actual supervised SHAP for this stored flow; also supports `xgboost` |
| `GET /api/alerts`, `/api/alerts/{id}` | Persisted suspicious-decision alerts |
| `PATCH /api/alerts/{id}` | `{"acknowledged": true}` or false; records/clears reviewer and UTC timestamp |
| `GET /api/dashboard/summary` | Actual SQL counts, prediction share and separately labeled reference metrics |
| `GET /api/dashboard/trends?bucket=day` | Latest 366 UTC hour/day buckets of traffic, suspicious decisions and alerts |
| `GET /api/dashboard/attack-distribution` | Separate RF-predicted categories among suspicious decisions, labeled by dataset |

Every route above except login/health requires a valid bearer. Documentation contains no traffic history or secret configuration.

## Feature and ingestion contract

Supported dataset IDs: `cicids2017`, `cse_cic_ids2018`, `unsw_nb15`. Their cleaned input counts are 76, 77 and 34, respectively; expanded tree/AE dimensions remain those frozen in Week 5. Numeric and categorical schemas are separate. The CSE `protocol` field is a saved category string, not an inferred packet protocol.

Single-record envelope:

```json
{
  "dataset": "cicids2017",
  "features": {"<every name from the selected schema>": "<value with the required type>"},
  "metadata": {"source_ip": "192.0.2.10", "destination_ip": "192.0.2.20", "sensor": "lab-replay"},
  "ground_truth": null
}
```

This is a schematic envelope, not a complete predictor vector. Obtain the full field list from the schema endpoint or download CSV headers in Analyze flows. No arbitrary zeros, defaults or invented features are inserted. All feature keys must match exactly; JSON numeric values must be finite int/float, excluding booleans, nulls and numeric strings, with absolute value <= 1e15 as an application resource/input guard. Categories must be strings from the saved supervised vocabulary. This stricter application boundary rejects unseen categories rather than silently mapping them to an all-zero encoding. Ordering is reconstructed by the original saved transformers. Schema validation does not establish correct physical units or real-extractor compatibility.

Optional metadata accepts valid source/destination IP addresses, protocol label (32 characters) and sensor (128 characters). These fields and optional strict 0/1 reference label remain separate from predictors. Original features are stored as JSONB to reproduce inference. They are visible only to authenticated workspace analysts; no packet payload is ingested.

JSON batches use `{"dataset": "...", "records": [{"features": {...}, "metadata": {...}}, ...]}`. The default limit is **64 rows** and **2 MiB for the entire request**, including multipart framing. Limits are exposed by `/api/models`. No background queue is required for this bounded synchronous workload. Valid rows are inferred together; invalid rows retain one-based data-row errors without echoing feature values. Related successful records/results/alerts and batch accounting commit atomically. A database/inference failure aborts that write; one row-level validation error does not discard other valid rows. Batch responses contain received/accepted/rejected counts, batch ID, errors and stored detections. A fully invalid but structurally valid batch records its rejection accounting with zero detections. Requests are not automatically retried/idempotent; intentional resubmission creates new records.

CSV headers must contain every feature exactly once; permitted additional columns are `source_ip`, `destination_ip`, `metadata_protocol`, `sensor`, `ground_truth`. Numeric feature strings are explicitly parsed before the same finite/type checks. Empty values, duplicate/missing/unknown headers, invalid UTF-8 and inconsistent row widths are rejected or reported at row level. Data row 1 is the first row after the header. Uploads are bounded before inference; no client filename is used as a server filesystem path.

## Prediction meaning, filtering and timing

Responses identify traffic, detection, batch, dataset and model fingerprint. They preserve binary RF/XGB decisions and probabilities, independent category heads, AE MSE/error threshold/flag and `E/T`, selected strategy/configuration, continuous score/boundary/semantics and final decision. The saved model snapshot supplies historical selected parameters. No AE attack category is fabricated. A fusion/AE signal can disagree with a benign category head. Probabilities and fusion scores are uncalibrated; a suspicious result requires investigation.

One alert is created for each final suspicious decision. Severity is **high when at least two of RF/XGB/AE binary flags are positive, otherwise medium**. This is a signal-agreement heuristic, not verified threat severity. Acknowledgment records review and does not change the prediction or establish ground truth.

History supports `page`, `page_size` (1-100), `sort=newest|oldest`, dataset, 0/1 decision, exact RF category, selected strategy, timezone-aware start/end and bounded search (`q`) for record/detection IDs, endpoint metadata and RF category. Alerts add acknowledged/severity filters. Queries are parameterized ORM expressions; sorting is allowlisted. List responses include totals/pages; full feature vectors are confined to detail responses. Analytics count actual database rows, with dataset/configuration labels and bounded time buckets.

`suspicious_share` is a prediction fraction, **not recall**. False-positive counts/rate and reference recall are null without the corresponding submitted benign/malicious reference population. Unlabeled rows are excluded. Supplied labels are not independently verified, so these reference metrics do not establish operational accuracy or substitute for Week 5 test evaluation.

`inference_seconds` is complete Week 5 batch prediction time divided by accepted rows. `batch_inference_seconds` retains the measured batch cost. These include both preprocessing branches, all three binary components and the category heads, while excluding model loading/cache switches, SHAP, database and HTTP work. `Server-Timing: api` measures API request handling separately. These are observed local timings, not a latency SLA.

## Explanations and safe failures

On-demand explanations invoke Week 5 `explain_model` for the stored submitted features using the verified 32-row training background from the original SHAP arrays. Binary class 1 is explained, including benign decisions. Both RF/XGB are supported, with explicit probability/raw-margin units, signed named contributions, baseline, model output, runtime and independently checked additivity. Full results are cached by detection/family in PostgreSQL. One inference/explanation lock controls CPU use; busy requests return 429 rather than queueing unbounded work. A cold dataset switch may add model-loading overhead.

Missing/incompatible backgrounds or historical versions without current matching components return explanation unavailable (409/503); no surrogate contributions or unrelated validation-case explanation is substituted. Cached valid explanations remain retrievable. SHAP is associative, not causal, and does not explain AE error or the entire fusion decision.

Errors use `{"error":{"code":"...","message":"...","details":...}}` and meaningful HTTP statuses: 401 authentication, 404 unknown record, 409 unavailable explanation, 413 request/batch size, 422 input/schema/CSV validation, 429 login/inference contention, 503 DB/model/inference unavailability, 500 sanitized unexpected failure. Validation omits input values; stack traces, credentials and paths are not returned. A request ID and separate API timing support diagnosis. Direct API logs avoid traffic bodies and authentication headers. See [deployment](DEPLOYMENT.md), [schema](DATABASE_SCHEMA.md), [frontend](FRONTEND.md) and [executed acceptance evidence](WEEK6_VALIDATION.md).
