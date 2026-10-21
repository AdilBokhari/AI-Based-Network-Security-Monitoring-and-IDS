# AI-Based Network Security Monitoring and Intrusion Detection System

The project, initialized from the included project proposal. **Status: Week 2 data preprocessing.** No detection models, API, dashboard, database or live monitoring are implemented.

Network traffic is too large to inspect manually, signature rules can miss unfamiliar attacks, and unexplained alerts are hard to investigate. The proposed system combines supervised classification of known attacks with autoencoder anomaly detection and SHAP explanations in a web monitoring platform.

```text
Traffic -> Capture -> Flow features -> Preprocessing
  -> Supervised classifier + Autoencoder -> Hybrid threat decision
  -> Risk/alerts -> Explanations -> Dashboard and historical records
```

CICIDS2017 is the primary dataset. CSE-CIC-IDS2018 and UNSW-NB15 are candidates for external validation after schema review. All three downloaded datasets remain local and unchanged; **raw dataset files are not uploaded to GitHub**. Tracked path references and a complete per-file SHA-256 inventory document them. See [dataset evidence and handling](docs/DATASETS.md).

## Technology and layout

Current environment: Python 3.12, Pandas, NumPy, SciPy, Scikit-learn, XGBoost, SHAP, PyArrow, DuckDB and notebook/verification tools. XGBoost/SHAP remain installed for later stages; no IDS estimator is trained by Week 2 preprocessing. Planned: PyTorch autoencoder, FastAPI, React, PostgreSQL and authorized traffic capture/flow extraction.

```text
Project/
  README.md, .gitignore, .env.example, requirements.txt
  Project_Proposal_AI-Based Network Security Monitoring and IDS.pdf
  docs/                  requirements, timeline, datasets, setup, review, validation
  configs/               per-dataset preprocessing contracts
  reports/week2/         aggregate profiles, mappings, manifests and validation
  data/                  datasets.json, raw/, interim/, processed/ (data ignored)
  notebooks/             three functional exploration notebooks
  src/                   module plan
    data_preprocessing/  implemented reusable Week 2 pipeline
    feature_extraction/  Weeks 2 and 7
    models/              Weeks 3-5
    evaluation/          Weeks 3-8
  tests/                 synthetic preprocessing tests
  scripts/               profiling, preparation, validation and report tools
  artifacts/             fitted preprocessing transformers, local only
  .venv/, .python/        local only
  CSE-CIC-IDS2018/        local original data, ignored
  Network Intrusion dataset(CIC-IDS- 2017)/  local original data, ignored
  UNSW-NB15/             local original data, ignored
```

Empty planned source subdirectories exist locally but Git does not track them. They contain no placeholder implementation files.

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

Week 1 established requirements, initial literature notes, dataset accounting and the environment. Week 2 adds complete scans under documented validation rules, label mappings, grouped splits and training-only transformations. Exact derivative provenance and some units remain unresolved. Week 3 will train and compare supervised models using these saved splits; no detection-performance claim is made yet.

Repository: https://github.com/AdilBokhari/AI-Based-Network-Security-Monitoring-and-IDS

Setup branch: `Project-environment-setup-and-datasets` (user-approved replacement because Git rejects spaces).

Week 2 branch: `Week-2-Data-Preprocessing` (spaces replaced with hyphens because Git rejects them), based on merged Week 1 work in `main`.
