# AI-Based Network Security Monitoring and Intrusion Detection System

University project, initialized from the included project proposal. **Status: Week 1 foundation.** No production models, API, dashboard, database or live monitoring are implemented.

Network traffic is too large to inspect manually, signature rules can miss unfamiliar attacks, and unexplained alerts are hard to investigate. The proposed system combines supervised classification of known attacks with autoencoder anomaly detection and SHAP explanations in a web monitoring platform.

```text
Traffic -> Capture -> Flow features -> Preprocessing
  -> Supervised classifier + Autoencoder -> Hybrid threat decision
  -> Risk/alerts -> Explanations -> Dashboard and historical records
```

CICIDS2017 is the primary dataset. CSE-CIC-IDS2018 and UNSW-NB15 are candidates for external validation after schema review. All three downloaded datasets remain local and unchanged; **raw dataset files are not uploaded to GitHub**. Tracked path references and a complete per-file SHA-256 inventory document them. See [dataset evidence and handling](docs/DATASETS.md).

## Technology and layout

Current environment: Python 3.12, Pandas, NumPy, SciPy, Scikit-learn, XGBoost, SHAP, PyArrow and verification tools. Planned: PyTorch autoencoder, FastAPI, React, PostgreSQL and authorized traffic capture/flow extraction.

```text
Project/
  README.md, .gitignore, .env.example, requirements.txt
  Project_Proposal_AI-Based Network Security Monitoring and IDS.pdf
  docs/                  requirements, timeline, datasets, setup, review, validation
  data/                  datasets.json, README, raw/, processed/
  notebooks/             exploration guidance
  src/                   module plan
    data_preprocessing/  Week 2
    feature_extraction/  Weeks 2 and 7
    models/              Weeks 3-5
    evaluation/          Weeks 3-8
  tests/                 future test guidance
  scripts/               bounded data inspection and environment verification
  .venv/, .python/        local only
  CSE-CIC-IDS2018/        local original data, ignored
  Network Intrusion dataset(CIC-IDS- 2017)/  local original data, ignored
  UNSW-NB15/             local original data, ignored
```

Empty planned source subdirectories exist locally but Git does not track them. They contain no placeholder implementation files.

## Development setup

From the project root on Windows, after installing uv:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
$env:UV_PYTHON_INSTALL_DIR = "$PWD/.python"
uv python install 3.12.15
uv venv --python 3.12.15 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.venv/Scripts/python.exe scripts/verify_environment.py
```

Reuse the existing `.venv` on this workstation. Read [complete environment instructions](docs/ENVIRONMENT_SETUP.md) for cloning, activation, data access, checks, optional configuration and troubleshooting.

## Documentation and next work

- [System requirements](docs/SYSTEM_REQUIREMENTS.md): proposal baseline versus suggested design decisions.
- [Exact eight-week timeline and checklist](docs/PROJECT_TIMELINE.md).
- [Dataset documentation](docs/DATASETS.md), [file inventory](docs/dataset_inventory.json), and [storage/access](data/README.md).
- [Environment setup](docs/ENVIRONMENT_SETUP.md).
- [Initial literature review](docs/LITERATURE_REVIEW.md).
- [Executed validation and remaining limitations](docs/VALIDATION.md).

Week 1 establishes documented requirements, initial literature notes, dataset accounting, dependency pins and reproducible checks. Week 2 will audit all feature values and duplicates, resolve provenance/units, normalize labels, select leakage-safe features, and create training/validation/test splits with train-only transformations. No performance claims are made before those experiments.

Repository: https://github.com/AdilBokhari/AI-Based-Network-Security-Monitoring-and-IDS

Setup branch: `Project-environment-setup-and-datasets` (user-approved replacement because Git rejects spaces).
