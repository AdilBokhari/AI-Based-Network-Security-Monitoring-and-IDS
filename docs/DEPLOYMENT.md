# Week 6 local Docker and native setup

Week 7 retains these base services and ports, adds migration `w7_0001` and an opt-in capture-worker profile. See [LIVE_TRAFFIC_CAPTURE.md](LIVE_TRAFFIC_CAPTURE.md) for explicit arming, PCAP replay, platform/permission restrictions and the closed capture-to-model compatibility gate. The verified isolated-loopback demonstration uses no privileged or host-network container.

The primary supported demonstration is Docker Compose with PostgreSQL 17, the FastAPI backend and the built React frontend served by unprivileged Nginx. All host service ports bind to loopback. This is local development/demonstration; production cloud deployment, live capture/extraction and distributed infrastructure remain out of scope.

## Prerequisites and artifact access

Install/use Docker Desktop with Linux containers and Docker Compose, and Git. A native alternative also needs the existing Python 3.12 environment and Node.js 22. Keep sufficient disk space for the CPU ML image. The observed backend runs within its 2 GiB limit with one dataset cached; PostgreSQL and Nginx have smaller explicit limits. Other local projects are not stopped or modified by this Compose project.

Restore the **trusted exact Week 2-5 artifacts** documented in [HYBRID_IDS.md](HYBRID_IDS.md). Required folders under the artifact root are:

```text
models/supervised/<dataset>/...              selected RF/XGB binary and category heads
models/anomaly_detection/<dataset>/         model.pt, metadata.json, preprocessing.joblib
models/hybrid_ids/<dataset>/                configuration.json and explanations/*.npz
artifacts/preprocessing/<dataset>/          supervised.joblib and original transform references
results/hybrid_ids/<dataset>/               frozen verification/configuration/evaluation/SHAP summaries
```

All three dataset pipelines are verified, with one default pipeline loaded. Configuration references, hashes, schemas and saved thresholds must agree; an arbitrary replacement file is rejected. No model retraining happens at startup. Joblib files are deserialized only from trusted operator-provided artifacts. No external artifact store is configured. A fresh Git clone includes source/aggregate evidence, not these model binaries or original datasets; restore local artifacts or reproduce earlier weeks first. Optional benchmark checks need local processed data too; ordinary API inference does not read the raw/processed dataset directories.

Compose mounts `models/`, `artifacts/` and `results/hybrid_ids/` read-only from `IDS_ARTIFACT_ROOT` (default `.`). Adjust that root in the ignored `.env` if artifacts are elsewhere while preserving relative reference structure. Large model files are not copied into images. The root Docker context uses an allowlist `.dockerignore`; raw/processed datasets, secrets, environments, Git and node_modules are excluded. Frontend and backend also carry their own ignore guidance. Nginx serves only built frontend files, not artifact directories.

## First startup

From the repository root:

```powershell
# Uses only Python's standard library; preserves an existing .env instead of overwriting it.
python scripts/init_week6_env.py
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

The initializer creates random database/JWT/admin secrets in the ignored `.env`. If `python` is not your project interpreter, use `.venv/Scripts/python.exe` on this workstation. Alternatively copy `.env.example` to `.env` and replace every placeholder with unique generated values. Never commit `.env` or print an interpolated Compose configuration into a shared report. `config --quiet` validates without displaying credentials.

| Variable | Meaning |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Initial local PostgreSQL database/owner credentials; generated password is URL-safe |
| `DATABASE_URL` | Native SQLAlchemy `postgresql+psycopg://...@127.0.0.1:15436/...` URL; Compose constructs its internal `db:5432` URL from PostgreSQL variables |
| `JWT_SECRET` | At least 32 generated characters; no source default |
| `IDS_ADMIN_USERNAME`, `IDS_ADMIN_PASSWORD` | Optional first-start account bootstrap; password must have 12-256 characters |
| `DEFAULT_DATASET` | Initially loaded pipeline, default `cicids2017` |
| `IDS_ARTIFACT_ROOT` | Host root of the existing model/transform/result folders |
| `CORS_ORIGINS` | Explicit native development frontend origins, comma separated |
| `MAX_BATCH_RECORDS`, `MAX_REQUEST_BYTES`, `ACCESS_TOKEN_MINUTES` | Optional native backend limits. To override in Compose, also add the corresponding environment mapping; shipped defaults are 64, 2 MiB and 30 minutes. |

The DB health check gates backend startup. The backend additionally waits for connectivity, applies Alembic migrations, preserves any existing administrator, verifies/loads models and reports readiness. Frontend startup depends on healthy backend status. A cold ML startup can take time; inspect service health/logs before using the UI.

| Service | Local URL |
| --- | --- |
| React/Nginx dashboard | `http://localhost:8086` |
| FastAPI | `http://localhost:8126/api/health` |
| Interactive API docs | `http://localhost:8126/docs` |
| OpenAPI schema | `http://localhost:8126/openapi.json` |
| PostgreSQL | `127.0.0.1:15436` (native tools/tests only) |

Sign in with the locally configured administrator username and password from your ignored `.env`. Do not place them in source, screenshots, shell history or the final report. The initial account is created only if absent; changing the bootstrap password variable does not reset an existing account.

Additional account setup uses an interactive password prompt:

```text
docker compose exec backend python -m backend.app.cli create-admin --username analyst
```

The CLI also supports `--password-stdin` for controlled automation; never pass a password as a command-line argument. All accounts currently share trusted workspace access.

## Migrations, logs and lifecycle

Startup migrations are automatic after DB readiness. Manual status/retry:

```text
docker compose exec backend python -m alembic -c backend/alembic.ini current
docker compose exec backend python -m alembic -c backend/alembic.ini upgrade head
docker compose logs --tail 100 backend
docker compose logs --tail 100 db
docker compose logs --tail 100 frontend
docker compose restart
docker compose stop
docker compose start
docker compose down
```

`docker compose up --build` also works in foreground. Restart policies are `unless-stopped`. The internal Compose network connects frontend → backend → database; browser requests use Nginx `/api`, not Docker-only hostnames. Readiness includes actual database/migration/model availability, so container existence alone does not establish a working application.

The named PostgreSQL volume is **`ids-week6_postgres_data`**. Ordinary restart, recreation, stop and `down` preserve it. **Do not use `down -v` unless you intentionally want to delete database history.** The acceptance workflow tests both restart and force-recreation while retaining submitted features, detections, explanations, authenticated sessions and alert acknowledgments. No volume deletion is used. See [actual evidence](WEEK6_VALIDATION.md).

## Native development alternative

Keep Docker PostgreSQL running, then use the existing CPU-pinned environment. Preserve earlier ML constraints:

```powershell
uv pip install --python .venv/Scripts/python.exe -c requirements.txt -r backend/requirements.in
.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head
# Only if the chosen account has not already been created by container startup:
.venv/Scripts/python.exe -m backend.app.cli create-admin --username analyst
.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8126
```

Stop the Compose backend first if it already occupies 8126: `docker compose stop frontend backend`. This does not stop PostgreSQL or remove history. In a separate terminal:

```text
cd frontend
npm exec --yes --package=npm@11.6.2 -- npm ci
npm run dev
```

The native frontend is `http://localhost:5176`; Vite proxies `/api` to 8126. Container builds use `backend/requirements.txt`, the pinned Linux resolution of `requirements.in`, and the explicit CPU PyTorch package index. The native installation preserves the root experiment constraints; no GPU replacement is required. Do not unnecessarily reinstall CUDA.

## Tests and demonstration

```powershell
.venv/Scripts/python.exe -X utf8 scripts/inspect_week6_models.py
.venv/Scripts/python.exe scripts/export_week6_demo.py
.venv/Scripts/python.exe -X utf8 scripts/run_week6_backend_tests.py
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run build
# Running all three Compose services and ignored local fixtures is required below:
.venv/Scripts/python.exe -X utf8 scripts/validate_week6_runtime.py models
npm.cmd --prefix frontend run test:e2e
.venv/Scripts/python.exe -X utf8 scripts/validate_week6_runtime.py persistence
```

The model/runtime/browser commands create genuine benchmark-replay detections in the demo DB. Browser pagination deliberately submits 21 benign benchmark replays. These are labeled local test submissions, not captured network traffic or new benchmark accuracy results. Original feature fixtures stay under ignored `tmp/`. The persistence phase intentionally restarts and recreates **this project's** containers, retains the named volume and verifies prior records/acknowledgment; run it when no other operator is using this local demonstration. Backend tests use the separate `ids_week6_test` DB and refuse the demonstration DB. Frontend unit tests use isolated network fixtures; browser tests separately use actual containers/models/PostgreSQL. Playwright defaults to installed Edge and suppresses credential-bearing trace/video capture.

## Troubleshooting and limits

- Missing artifacts/not-ready models: check `/api/health`, protected model status and backend logs; restore matching trusted Week 5 artifacts without changing selected strategies or hashes. Only the matching dataset schema can be submitted.
- DB connection/migration failure: check DB health, host port and credentials. An existing volume retains its initial role password; editing environment values alone does not alter it. Do not erase the volume to hide a migration problem.
- Windows port access denied after Docker Desktop restart: inspect `netsh interface ipv4 show excludedportrange protocol=tcp`. During recovery, Windows reserved the previous host port 55436; the verified Compose mapping now uses loopback port 15436. Keep the native `DATABASE_URL` port in your existing ignored `.env` consistent with Compose. Recreate project containers with `docker compose up -d --force-recreate` while retaining the named volume; do not delete the volume or change database credentials.
- CPU Torch package not found: retain `--extra-index-url https://download.pytorch.org/whl/cpu` in the backend image install command. Slim Linux also needs `libgomp1` for the verified numeric/ML stack; the Dockerfile installs it.
- Frontend install resolver error on npm 10: use the documented project-scoped npm 11.6.2 command and committed lockfile. The global npm installation remains unchanged.
- 413/422 errors: inspect request size, exact header/feature names, category strings and finite numeric values. One batch validation error does not discard valid rows. Do not fill missing fields with arbitrary values.
- 429 inference busy: let the current bounded inference/SHAP operation finish, then retry deliberately. There is no distributed task queue or automatic resubmission.
- Sign-in failure: use the configured local account. Existing passwords are preserved on restart. Sessions expire and can be revoked; repeated bad logins are throttled.
- Resource pressure: one model cache, two model CPU threads, one API worker and explicit container limits are intentional. Other applications can affect timings; no throughput guarantee is claimed.

The local DB initialization role owns the development cluster. Production use would require reviewed least-privilege roles, TLS/session hardening, retention/backup policy, threat/severity calibration, broader security/load/accessibility testing and reliable feature parity. Those are not implied by a passing local demonstration. No live capture, automatic extraction, distributed ingestion or production deployment is implemented.
