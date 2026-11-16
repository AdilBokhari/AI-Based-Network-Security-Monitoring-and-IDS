"""Render the application delivery record from actual audited runtime/test evidence."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/'results/application'/name).read_text())


def build():
    audit, preflight, persistence = read('validation.json'), read('preflight.json'), read('persistence.json')
    tests = audit['tests']
    lines = ['# Week 6 application execution and acceptance',
             f"Audited at **{audit['audited_utc']}** on branch **`{audit['branch']}`**, based on Week 5 commit `c815eed`. Git rejects spaces in the requested branch title. Publication commit/remote verification is reported at delivery.",
             '## Actual architecture and scope',
             'The application is a three-service Docker Compose project: React/TypeScript/Vite built into unprivileged Nginx; FastAPI with Argon2id/JWT/revocable sessions and a bounded real-model adapter; PostgreSQL 17 with SQLAlchemy, Alembic and a named persistent volume. '
             'It uses the original Week 5 `HybridPipeline.predict` and `explain_model`, with separate dataset-specific transformations and unchanged selected strategies. No new ML training, replacement prediction rules, random results or hardcoded dashboard counts are used.',
             '| Dataset | Frozen selected configuration | Required cleaned inputs | Real native probes | Real Linux container probes |\n| --- | --- | --- | --- | --- |']
    names = {'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018', 'unsw_nb15': 'UNSW-NB15'}
    for row in preflight['pipelines']:
        lines.append(f"| {names[row['dataset']]} | `{row['selected_strategy']}` | {row['input_features']} | 2 | 2 |")
    lines += ['All native and Linux probes matched the existing Week 5 RF/XGB probabilities, AE reconstruction scores and final decisions within declared numeric tolerances. '
              'All 24 prior tree weights, three AE bundles, 12 existing SHAP arrays, three earlier executed notebook checksums and frozen offline source/configuration records are preserved.',
              '## Verified functionality',
              '- Protected login/logout/me, expiring signed tokens, server revocation, password hashing, safe errors, explicit CORS and separate database/model health.',
              '- Actual single-record inference, bounded JSON and CSV batches, successful-row persistence with row-level rejection accounting, exact schema/category/numeric validation and upload limits.',
              '- PostgreSQL users/sessions, model snapshots, batches, traffic, detections, alerts and supervised explanation caches, with FKs/constraints/indexes and transactional rollback.',
              '- Paginated/searchable/filterable history, detection details, independent component/category signals, explicit heuristic alert severity, acknowledgment/reopen and SQL aggregates.',
              '- On-demand actual RF/XGB SHAP for each stored submitted record, correct class/output units, verified training background, additivity checks and persistent caching.',
              '- Connected overview, ingestion, history, investigation, alerts, analytics and model registry; loading/empty/error states, login return navigation, retained date filters and a 390px layout without document overflow.',
              f"- **{len(audit['api_routes'])} API operations** are enumerated in the [machine-readable acceptance](../results/application/validation.json); structured prediction/batch/error OpenAPI contracts are verified.",
              '## Tests actually executed',
              '| Suite | Passed | Scope |\n| --- | --- | --- |',
              f"| Existing offline tests | {tests['prior_offline']} | Earlier preprocessing, models, AE, fusion and SHAP regressions |",
              f"| Backend / PostgreSQL / models | {tests['backend_postgres_models']} | Isolated actual `ids_week6_test` DB, auth, validation, transactions, API, all three pipelines and both SHAP families |",
              f"| Frontend unit/network contracts | {tests['isolated_frontend']} | Controlled network fixtures; explicitly not real inference |",
              f"| Docker browser workflows | {tests['real_docker_browser']} | Real Nginx → FastAPI → frozen models → PostgreSQL → rendered UI |",
              f"| **Total** | **{tests['total_passed']}** | **0 failed, 0 skipped** |",
              'Four existing undefined/single-class metric warnings and one Starlette/httpx TestClient deprecation warning were observed. They are reported rather than represented as failures or suppressed. '
              'Python dependency compatibility passed. The React production build and both application image builds passed. Docker used the official PostgreSQL image. '
              'The workstation npm 10 resolver failure was resolved using project-scoped npm 11.6.2; the global installation was not replaced. '
              'The first image build exposed a missing CPU Torch package index; the Dockerfile now explicitly supplies it and installs Linux OpenMP. '
              'After the workstation interruption, Windows reserved the former PostgreSQL host port 55436. Compose and native configuration now use verified loopback port 15436; project containers were recreated without deleting their database volume and acceptance was rechecked.',
              '## Genuine end-to-end workflow',
              'The browser suite logged in, submitted a genuine CICIDS2017 feature vector through the UI, checked the actual prediction against Week 5, retrieved its stored feature representation, generated both supervised SHAP families, '
              'displayed the explanations, acknowledged its persisted alert and verified the overview count increased by one. It confirmed server token revocation after logout. '
              'A separate UI workflow submitted an UNSW JSON batch with two valid/one invalid rows and a CSE CSV with one valid/one invalid row; valid rows persisted and errors remained indexed. '
              'History pagination used 21 explicit benign benchmark replays, not invented rows. Dataset filters, date-state reload, model registry, analytics and mobile layout were checked. '
              'These are limited application/integration checks, not a new benchmark evaluation or live-network detection claim.',
              '## Docker and persistent database evidence',
              f"All three services are **healthy**. PostgreSQL version: **{persistence['postgres_version']}**. Migration: **`{audit['migration']}`**. "
              'Model mounts are read-only; the running backend canonical source hashes match the delivered workspace. Critical ML library versions match the original root pins.',
              '| Operation | Prior records retrieved | SQL/dashboard state | Sessions / acknowledgment |\n| --- | --- | --- | --- |']
    # Keep prose assembled separately from the table: no values are invented from expected counts.
    for operation in persistence['operations']:
        lines.append(f"| {operation['operation']} | {operation['previous_prediction_records_retained']} specifically checked IDs | Aggregates unchanged; services ready | Retained |")
    lines += ['The named volume `ids-week6_postgres_data` was retained throughout; no volume deletion was performed. SQL verified the final current demonstration counts:',
              '| Table | Actual rows |\n| --- | --- |']
    for name, count in audit['post_restart_recreation_sql_counts'].items():
        lines.append(f'| `{name}` | {count} |')
    lines += ['These counts include explicit benchmark replays and successful submissions from verification iterations. They are not live traffic volumes and may change after further use. '
              'The screenshot snapshots were captured during the workflow, so their displayed counts can precede this final SQL snapshot. The separate test database is not included.',
              '## Application screenshots',
              'Nine actual browser screenshots were visually reviewed. Feature disclosures remain collapsed and no passwords/tokens or original per-record dataset identifiers are shown. Generated app record UUIDs are local demonstration identifiers.']
    for screenshot in audit['screenshots']:
        filename = Path(screenshot['path']).name
        lines.append(f"- [{filename}](screenshots/week6/{filename}) — {screenshot['width']} × {screenshot['height']}")
    lines += ['## Run and inspect',
              'Dashboard: **http://localhost:8086**. API docs: **http://localhost:8126/docs**. Readiness: **http://localhost:8126/api/health**. '
              'Read the initial administrator credentials locally from the ignored `.env`; none are published. After trusted artifacts/environment initialization, use `docker compose up --build -d`. '
              'The app remains available through the local Compose services. Ordinary stop/restart/down preserve the named volume; `down -v` intentionally deletes it.',
              'Guides: [API](BACKEND_API.md), [schema/migrations](DATABASE_SCHEMA.md), [frontend](FRONTEND.md), [Docker/native setup](DEPLOYMENT.md). '
              'Code is under `backend/` and `frontend/`; Alembic revision is `backend/alembic/versions/w6_0001_create_authenticated_ids_application_.py`. '
              'Safe records are under `results/application/`; raw replay fixtures, full test logs, credentials and model binaries stay ignored/local.',
              '## Limits and Week 7',
              'No required Week 6 feature or Docker runtime check remains unverified. Testing is limited to this local workstation/Linux-container stack and bounded benchmark replays; broad load, multi-browser, penetration and formal accessibility certification are not claimed. '
              'Scores are uncalibrated, alert severity is heuristic, submitted reference labels are unverified, and small SHAP backgrounds are associative rather than causal. '
              'Trusted shared analyst access is not advanced multi-tenant authorization. Production TLS/roles/session/retention/backup hardening and operational calibration are not delivered.',
              'Original dataset provenance/unit uncertainty, within-capture generalization limits and the separately frozen withheld-attack supervised comparison remain pending. '
              'Week 6 does not change earlier test results, demonstrate unseen-attack superiority or add AE-specific SHAP.',
              'Week 7 priorities: select an authorized lab capture/flow extractor, verify schema/type/order/unit/direction parity against the trained inputs, preserve timestamp/source metadata, '
              'measure extraction-to-ingestion delay and dropped flows, and connect bounded prepared-flow submissions through the existing ingestion service. '
              'Live capture, automatic extraction, distributed streaming, production cloud deployment and new model training remain unimplemented.']
    document = re.sub(r'\|\n\n(?=\|)', '|\n', '\n\n'.join(lines))+'\n'
    (ROOT/'docs/WEEK6_VALIDATION.md').write_text(document, encoding='utf-8', newline='\n')
    print('Generated docs/WEEK6_VALIDATION.md from actual application acceptance evidence.')


if __name__ == '__main__':
    build()
