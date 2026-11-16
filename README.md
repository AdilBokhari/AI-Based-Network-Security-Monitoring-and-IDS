# AI-Based Network Security Monitoring and Intrusion Detection System

The project, initialized from the included project proposal. **Status: Week 7 capture/replay and flow-monitoring integration implemented; capture-derived IDS prediction remains blocked by unverified feature parity.** The Dockerized FastAPI/PostgreSQL/React application still supports all three frozen Week 5 pipelines for complete prepared flows. Explicit header-only capture, PCAP replay, persisted flow evidence and monitoring controls extend it without inventing model inputs or results. Week 8 must resolve extractor/training compatibility before claiming a live IDS prediction chain.

Network traffic is too large to inspect manually, signature rules can miss unfamiliar attacks, and unexplained alerts are hard to investigate. The proposed system combines supervised classification of known attacks with autoencoder anomaly detection and SHAP explanations in a web monitoring platform.

```text
Traffic -> Capture -> Flow features -> Preprocessing
  -> Supervised classifier + Autoencoder -> Hybrid threat decision
  -> Risk/alerts -> Explanations -> Dashboard and historical records
```

CICIDS2017 is the primary dataset. Week 3 trains CSE-CIC-IDS2018 and UNSW-NB15 independently as additional benchmarks, using each dataset's own features and splits. Cross-dataset evaluation is deferred. All three downloaded datasets remain local and unchanged; **raw dataset files are not uploaded to GitHub**. Tracked path references and a complete per-file SHA-256 inventory document them. See [dataset evidence and handling](docs/DATASETS.md).

## Technology and layout

Current environment: Python 3.12, Pandas, NumPy, SciPy, Scikit-learn, XGBoost, SHAP, PyArrow, DuckDB and notebook/verification tools. Week 3 implements RF/XGBoost, Week 4 CPU PyTorch autoencoders, and Week 5 frozen-component fusion and tree SHAP. Week 6 adds FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, Argon2/JWT authentication, React/TypeScript/Vite, Recharts, Nginx and Docker Compose. Week 7 adds explicit header capture/replay and persisted flow monitoring; capture-derived model inference remains gated.

```text
Project/
  README.md, .gitignore, .env.example, requirements.txt
  Project_Proposal_AI-Based Network Security Monitoring and IDS.pdf
  docs/                  requirements, timeline, datasets, setup, review, validation
  configs/               per-dataset preprocessing contracts
  reports/week2/         aggregate profiles, mappings, manifests and validation
  data/                  datasets.json, raw/, interim/, processed/ (data ignored)
  notebooks/             Week 2 notebooks and executed Week 3/4/5 evaluation reports
  src/                   module plan
    data_preprocessing/  implemented reusable Week 2 pipeline
    feature_extraction/  Weeks 2 and 7
    models/              implemented supervised training/evaluation
    evaluation/          Weeks 3-8
    anomaly_detection/   normal-only PyTorch training, calibration, evaluation and inference
    hybrid_ids/          frozen-component loading, fusion, inference, metrics and SHAP
  tests/                 synthetic preprocessing, training, metric and artifact tests
  results/model_evaluation/  aggregate experiment/selection/metric records
  models/supervised/     local selected supervised models and metadata (ignored)
  models/anomaly_detection/  local AE bundles and all predictions (ignored)
  results/anomaly_detection/  tracked aggregate AE results and acceptance evidence
  models/hybrid_ids/     local pipeline configurations, predictions and SHAP arrays (ignored)
  results/hybrid_ids/    tracked aggregate fusion/SHAP results and acceptance evidence
  scripts/               profiling, preparation, validation and report tools
  artifacts/             fitted preprocessing transformers, local only
  backend/               FastAPI, authentication, ORM, Alembic, model adapter and API/DB tests
  frontend/              React/Vite dashboard, UI tests and real Playwright workflows
  docker-compose.yml     PostgreSQL, backend and frontend; persistent DB volume
  results/application/   safe application/model/runtime acceptance evidence
  .venv/, .python/        local only
  CSE-CIC-IDS2018/        local original data, ignored
  Network Intrusion dataset(CIC-IDS- 2017)/  local original data, ignored
  UNSW-NB15/             local original data, ignored
```

Empty planned source subdirectories exist locally but Git does not track them. They contain no placeholder implementation files.

## Week 7 monitoring and compatibility status

Open **http://localhost:8086/monitoring**. Monitoring never starts automatically. Select an explicitly armed worker/interface or upload a classic PCAP, then separately start capture/replay. Header flows are stored with `blocked_feature_parity`: **unclassified, not benign**. None of the 76/77/34-field CICIDS2017, CSE-CIC-IDS2018 or UNSW-NB15 contracts has verified extractor parity. Complete prepared-flow inference and real supervised SHAP remain under Analyze flows.

```powershell
docker compose up --build -d
# Optional isolated Linux worker: arms only its own loopback, without starting capture:
docker compose --profile capture up -d capture-worker
# Synthetic header-only fixture; sends no packets:
.venv/Scripts/python.exe -m src.traffic_capture.demo tmp/week7_demo.pcap --flows 3
# Enumerate native interfaces without login, arming or capture:
.venv/Scripts/python.exe -m src.traffic_capture.worker --list
```

The optional worker uses `NET_RAW` only, authenticated HTTP, and no privileged/host-network mode. Docker Desktop capture is not Windows physical-NIC capture. Native Windows capture requires separately provisioned Scapy/Npcap and appropriate permissions; this workstation lacks that stack. Bounded aggregation/expiry/queues/retries, partial/idempotent persistence, explicit stop, session history and a responsive monitoring page are implemented. Live payloads are not inspected or stored; uploaded PCAP bytes are private and temporary. No durable queue spool or high-rate/real-time guarantee is claimed.

Guides: [capture and permissions](docs/LIVE_TRAFFIC_CAPTURE.md), [flow calculations](docs/FLOW_EXTRACTION.md), [all 187 input-field findings](docs/LIVE_FEATURE_COMPATIBILITY.md), [architecture/API/schema](docs/WEEK7_ARCHITECTURE.md), and [actual validation/screenshots and unfinished requirements](docs/WEEK7_VALIDATION.md). Original offline model source/configuration, dataset artifacts and prior notebooks remain unchanged.

## Run the Week 6 application

Restore the trusted existing Week 2-5 model/preprocessing artifacts first; their binaries and original datasets remain local. On this workstation those artifacts are present and verified. Then, from the repository root:

```powershell
# Generates unique credentials in ignored .env; never overwrites an existing file.
.venv/Scripts/python.exe scripts/init_week6_env.py
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

The initializer uses Python's standard library, so any suitable Python 3 can run it. If `.env` already exists, preserve it and review it against `.env.example`. The backend waits for PostgreSQL, applies `w6_0001`, creates the initial account only if absent, verifies frozen artifacts and loads the default pipeline. Read the configured username/password locally from `.env`; credentials are not published. Additional users can be created with the documented interactive CLI.

- Dashboard: **http://localhost:8086**
- API documentation: **http://localhost:8126/docs**
- Readiness: **http://localhost:8126/api/health**

The app supports protected single-record prediction, partial JSON/CSV batches, paginated/filterable flow history, detection details, controlled actual RF/XGB SHAP generation/cache, alert acknowledgment, database-backed analytics and model/schema inspection. It retains independent supervised/category/AE/final signals and the exact Week 5 selected rules. One dataset pipeline is cached at a time; request/batch sizes and CPU concurrency are bounded. Model folders are read-only mounts, not copied into images.

```text
React / Nginx -> authenticated FastAPI -> original Week 5 HybridPipeline
  -> dataset-specific RF + XGBoost + AE -> frozen selected decision
  -> SQLAlchemy / PostgreSQL -> history, alerts, analytics and cached tree SHAP
```

**Verified:** 97 existing offline tests, 45 backend/PostgreSQL/model tests, 12 isolated frontend tests and 3 actual Docker browser workflows pass (**157 total**). Linux container predictions match Week 5 component signals for six genuine probes across all three datasets. Both application images build; all three services become healthy. Restart and force-recreation retain records, sessions, SHAP cache and acknowledgments. Nine reviewed screenshots and detailed evidence are in [WEEK6_VALIDATION.md](docs/WEEK6_VALIDATION.md).

```powershell
.venv/Scripts/python.exe -m pytest tests -q
.venv/Scripts/python.exe -X utf8 scripts/inspect_week6_models.py
.venv/Scripts/python.exe scripts/export_week6_demo.py
.venv/Scripts/python.exe -X utf8 scripts/run_week6_backend_tests.py
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run build
# Requires the running Compose app and ignored local fixtures; creates benchmark replays:
.venv/Scripts/python.exe -X utf8 scripts/validate_week6_runtime.py models
npm.cmd --prefix frontend run test:e2e
.venv/Scripts/python.exe -X utf8 scripts/validate_week6_runtime.py persistence
```

Read [deployment and troubleshooting](docs/DEPLOYMENT.md), [API contracts](docs/BACKEND_API.md), [database schema](docs/DATABASE_SCHEMA.md), and [frontend workflows](docs/FRONTEND.md). `tmp/week6_demo/` contains ignored ready-to-use benchmark replay inputs after export; choose the matching dataset. UI counts describe submitted lab records, not live captured traffic or new accuracy results. Unlabeled flows do not acquire assumed false-positive/recall metrics; severity is explicitly heuristic.

PostgreSQL uses the named volume `ids-week6_postgres_data`. `docker compose stop`, `restart`, recreation and ordinary `down` preserve it. **`down -v` deletes it and is not normal shutdown.** Native development instructions preserve the original ML constraints and use the existing CPU environment. Live capture/extraction, new model training, cross-dataset inference and production cloud deployment are not implemented.

## Week 2 workflow

Full-dataset reports and separate training/validation/test Parquet files are generated independently for each dataset. Raw rows are preserved; invalid numeric measurements become missing for training-fitted imputation. Matching predictor groups stay in one split. UNSW's supplied test partition is retained and overlapping training observations are quarantined. Labels are preserved alongside explicit binary/multiclass targets. No resampling is performed.

```powershell
# Existing outputs are protected from overwrite. See regeneration instructions first.
.venv/Scripts/python.exe scripts/profile_datasets.py --dataset cicids2017
.venv/Scripts/python.exe scripts/preprocess_datasets.py --dataset cicids2017
.venv/Scripts/python.exe scripts/validate_preprocessing.py --dataset cicids2017
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/check_notebooks.py
```

Use `cse_cic_ids2018` or `unsw_nb15` for the other datasets. Week 3 should load `data/processed/<dataset>/train.parquet` through `artifacts/preprocessing/<dataset>/supervised.joblib`, with `target_binary` or `target_multiclass_id`. Use validation for model selection and reserve test for final evaluation. The separate benign-only artifact and selector prepare Week 4 data without training an autoencoder. See [full instructions and the loader example](docs/DATA_PREPROCESSING.md).

Processed data and fitted artifacts are **not uploaded**. A clone includes reproducible code and aggregate manifests, but requires the original local datasets to regenerate outputs. Within-capture correlation, conflicting source labels, rare classes, missing provenance and unverified feature units remain limitations; these splits do not prove cross-network generalization.

## Week 3 supervised workflow

`configs/supervised.json` defines the fixed full-data search: binary and multiclass classification independently on all three datasets; Random Forest and XGBoost; two capacity levels crossed with unweighted and training-frequency-balanced configurations; seed 42; two CPU threads. There is no resampling. Selection uses validation macro-F1; test data are used only after the four family/weighting group selections are fixed. Memory maps and XGBoost external-memory hist limit RAM use.

The primary report is [04_supervised_model_training_and_evaluation.ipynb](notebooks/04_supervised_model_training_and_evaluation.ipynb). It was executed in a fresh project kernel with 13 executed code cells, 96 saved plot outputs and zero error outputs. All 48 full-data candidate fits and 24 selected models are complete; 45 automated tests pass. Final test metrics were independently reproduced from every reloaded model. Outputs remain embedded in the notebook. The report imports `src/models`, displays all required metrics, per-class reports, tables and plots, and supports verified resume from completed local experiments.

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/train_supervised.py
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -X utf8 scripts/execute_week3_notebook.py
.venv/Scripts/python.exe -X utf8 scripts/validate_week3.py
```

Read [MODEL_TRAINING.md](docs/MODEL_TRAINING.md) for the experiment design, exact configurations, artifact paths, resume behavior and fresh-clone reproduction. [MODEL_EVALUATION.md](docs/MODEL_EVALUATION.md) defines metrics, averaging, timing and limitations. Selected model binaries and original preprocessors stay local under the existing storage policy; safe aggregate metadata and the Week 3 notebook's saved outputs belong in Git. The output-free notebook policy applies only to Week 2 notebooks.

## Week 4 anomaly-detection workflow

The primary report is [05_autoencoder_anomaly_detection.ipynb](notebooks/05_autoencoder_anomaly_detection.ipynb): **14 executed code cells, 31 saved plot outputs, zero errors**. Six full benign-population capacity fits produced three selected autoencoders. All natural validation/test records were scored. The primary threshold is the predeclared benign-validation 99th percentile; P95/P97.5, mean-plus-three-std and a separately labeled validation-F1 threshold are also compared. The complete suite has **69 passing tests**.

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/train_autoencoders.py
.venv/Scripts/python.exe -X utf8 scripts/execute_week4_notebook.py
.venv/Scripts/python.exe -m pytest -q --basetemp=tmp/tests-autoencoder
.venv/Scripts/python.exe -X utf8 scripts/validate_week4.py
```

Read [the design and reproduction guide](docs/AUTOENCODER_ANOMALY_DETECTION.md), [actual results and audit](docs/WEEK4_VALIDATION.md), and [consolidated metrics](results/anomaly_detection/summary.csv). Reuse the CPU-pinned environment: CUDA encountered Windows memory/paging failures, and final experiments were rerun consistently on CPU. Local `models/anomaly_detection/<dataset>/` bundles include weights, copied benign-only preprocessing, ordered features, mappings, histories and frozen thresholds; binaries and per-record prediction files remain ignored. Safe aggregate records and executed notebook outputs are tracked. No external artifact store is configured.

`anomaly_detection.save_artifacts.predict_cleaned` accepts the matching Week 2 cleaned feature schema and returns error, threshold and a binary anomaly flag; it does not predict an attack category. Full-test results expose weak attack detection as well as successful categories. Week 5 reuses these frozen models through the separate normal-only transform described below.

## Week 5 hybrid IDS and SHAP workflow

The primary report is [06_hybrid_ids_and_shap_explainability.ipynb](notebooks/06_hybrid_ids_and_shap_explainability.ipynb): **13 executed code cells, 73 embedded plots, zero error outputs**. Fourteen strategy groups cover standalone models, OR/AND, explicit supervised voting ties, soft voting, three-way majority and confidence-aware fusion. Each dataset selects among 46 predeclared configurations using validation binary macro-F1, then evaluates every intended test record. All **97 automated tests pass**; reloaded models independently reproduce all validation/test predictions, selections, metrics and SHAP additivity checks.

| Independent dataset | Validation-selected rule | Full-test records | Test macro-F1 | Attack recall | FPR |
| --- | --- | --- | --- | --- | --- |
| UNSW-NB15 | Random Forest alone | 82,332 | 0.834756 | 0.981183 | 0.324081 |
| CICIDS2017 | Confidence fusion: RF weight .75, AE weight .25, boundary .35 | 419,376 | 0.996175 | 0.992579 | 0.001221 |
| CSE-CIC-IDS2018 | Confidence fusion: RF weight .5, AE weight .1, boundary .5 | 1,424,022 | 0.976410 | 0.937088 | 0.001909 |

Fusion is not forced to win: UNSW retains its validation-best standalone rule and has a high test false-alarm rate. RF/XGBoost categories remain separate from the binary hybrid flag; the AE indicates anomaly suspicion. Both preprocessing branches preserve their own fitted feature order/scaling/vocabulary. Scores are uncalibrated ranking scores, and the reused benchmark tests do not establish unseen-attack or live-network superiority.

SHAP explains the actual selected RF/XGBoost binary probabilities and separate multiclass outputs, with named features and checked probability/margin units. Binary global plots use 128 uniform validation rows and 32 training background rows; local TN/TP/FP/FN cases use predeclared validation selection. Multiclass explanations use 16 validation rows. Performance metrics use the full test populations. Optional AE explanations remain deferred.

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/inspect_week5.py
.venv/Scripts/python.exe -X utf8 -u scripts/evaluate_hybrid_ids.py
.venv/Scripts/python.exe -X utf8 scripts/execute_week5_notebook.py
.venv/Scripts/python.exe -m pytest -q --basetemp=tmp/week5_final_tests --junitxml=tmp/week5_tests.xml
.venv/Scripts/python.exe -X utf8 -u scripts/validate_week5.py
.venv/Scripts/python.exe -X utf8 scripts/build_week5_results_doc.py
```

Read [HYBRID_IDS.md](docs/HYBRID_IDS.md) for rules, inputs/outputs, timing boundaries, artifact dependencies, resume and fresh-clone reproduction; [SHAP_EXPLAINABILITY.md](docs/SHAP_EXPLAINABILITY.md) for explanation methodology; and [WEEK5_VALIDATION.md](docs/WEEK5_VALIDATION.md) for every strategy's actual results, trade-offs, timings and acceptance evidence. [summary.csv](results/hybrid_ids/summary.csv) contains 42 independent binary strategy results. Local `models/hybrid_ids/<dataset>/configuration.json` references verified component files without duplicating weights; per-record predictions and SHAP arrays remain ignored. `HybridPipeline.load(root, directory)` and `predict(cleaned_frame)` provide the Week 6 integration interface. No backend/database/dashboard/capture service is implemented.

## Development setup

From the project root on Windows, after installing uv:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
$env:UV_PYTHON_INSTALL_DIR = "$PWD/.python"
uv python install 3.12.15
uv venv --python 3.12.15 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.venv/Scripts/python.exe -m pytest -q
```

Reuse the existing `.venv` on this workstation. Read [complete environment instructions](docs/ENVIRONMENT_SETUP.md) for cloning, activation, data access, checks, optional configuration and troubleshooting.

## Documentation and next work

- [System requirements](docs/SYSTEM_REQUIREMENTS.md): proposal baseline versus suggested design decisions.
- [Exact eight-week timeline and checklist](docs/PROJECT_TIMELINE.md).
- [Dataset documentation](docs/DATASETS.md), [file inventory](docs/dataset_inventory.json), and [storage/access](data/README.md).
- [Environment setup](docs/ENVIRONMENT_SETUP.md).
- [Initial literature review](docs/LITERATURE_REVIEW.md).
- [Executed validation and remaining limitations](docs/VALIDATION.md).
- [Week 2 preprocessing and regeneration](docs/DATA_PREPROCESSING.md).
- [Full-data quality and class/split distributions](docs/DATA_QUALITY_REPORT.md).
- [Per-feature selection decisions](docs/FEATURE_SELECTION.md).
- [Week 2 execution and acceptance checks](docs/WEEK2_VALIDATION.md).
- [Week 3 training and artifact reproduction](docs/MODEL_TRAINING.md).
- [Week 3 metric definitions and evaluation](docs/MODEL_EVALUATION.md).
- [Week 3 executed results and acceptance evidence](docs/WEEK3_VALIDATION.md).
- [Week 4 autoencoder design](docs/AUTOENCODER_ANOMALY_DETECTION.md) and [validation](docs/WEEK4_VALIDATION.md).
- [Week 5 hybrid design](docs/HYBRID_IDS.md), [SHAP methodology](docs/SHAP_EXPLAINABILITY.md), and [executed results/validation](docs/WEEK5_VALIDATION.md).
- [Week 6 API](docs/BACKEND_API.md), [database](docs/DATABASE_SCHEMA.md), [frontend](docs/FRONTEND.md), [deployment](docs/DEPLOYMENT.md), and [executed evidence/screenshots](docs/WEEK6_VALIDATION.md).

Week 1 established requirements, initial literature notes, dataset accounting and the environment. Week 2 adds complete scans under documented validation rules, label mappings, grouped splits and training-only transformations. Exact derivative provenance and some units remain unresolved. Week 3 implements supervised comparison; Week 4 the normal-only anomaly baseline; Week 5 frozen-component fusion and supervised SHAP; Week 6 the authenticated web application; Week 7 capture/replay and flow evidence with a closed model-compatibility gate. Known-category benchmarks and application tests do not establish unseen-attack or live-network performance. Capture-to-model parity and the separately frozen withheld-attack supervised comparison remain pending.

Repository: https://github.com/AdilBokhari/AI-Based-Network-Security-Monitoring-and-IDS

Setup branch: `Project-environment-setup-and-datasets` (user-approved replacement because Git rejects spaces).

Week 2 branch: `Week-2-Data-Preprocessing` (spaces replaced with hyphens because Git rejects them), based on merged Week 1 work in `main`.

Week 3 branch: `Week-3-Supervised-ML-Models`, based on the completed Week 2 implementation; Git rejects spaces in the requested branch title.

Week 4 branch: `Week-4-Autoencoder-Anomaly-Detection`, based on verified Week 3 commit `3423a83`; spaces replaced because Git rejects them.

Week 5 branch: `Week-5-Hybrid-IDS-and-SHAP-Explainability`, based on verified Week 4 commit `76cec0c`; spaces replaced because Git rejects them.

Week 6 branch: `Week-6-Backend-and-Dashboard-Development`, based on verified Week 5 commit `c815eed`; spaces replaced because Git rejects them.

Week 7 branch: `Week-7-Live-Traffic-Capture-and-Flow-Extraction`, based on verified Week 6 commit `603293e`; spaces replaced because Git rejects them.
