# Environment setup

## Week 2 update (2026-10-21)

The Week 1 commands and observations below are retained as historical setup notes. Current preprocessing instructions are in [DATA_PREPROCESSING.md](DATA_PREPROCESSING.md). The Week 2 branch is `Week-2-Data-Preprocessing`; Git cannot accept the spaces in the requested title. It starts from remote `main` after the Week 1 merge.

DuckDB, nbformat, nbclient, ipykernel and Matplotlib were added for full-data profiling and functional notebooks. Their transitive dependencies are pinned; all Week 1 versions remain unchanged. An interactive Jupyter UI is not installed. Use `scripts/check_notebooks.py` to execute the notebooks with this environment. Do not rerun `verify_environment.py` as a Week 2 check: its historical synthetic estimator fits are unnecessary; use `python -m pytest -q`, `uv pip check`, and the preprocessing validator instead.

Host inspection outside the failing sandbox helper reports Windows 11, about 15.4 GiB RAM and 566.6 GiB free disk at inspection. Dataset processing is chunked. The process helper still requires approved external execution in this automation session; this does not change the commands a normal local terminal uses.

## Verified host and scope

Windows PowerShell; workspace `D:\Navtcc\Project`. Git 2.55.0.windows.5, Git LFS 3.7.1, uv 0.13.0, Node 22.20.0, npm 10.9.3 were detected. No usable Python was initially on PATH; the `py` launcher reported no installed runtimes. A workspace-local uv-managed CPython 3.12.15 and `.venv` were created. `gh`, `psql`, `tshark` and Poppler executables were not on PATH; this does not prove they are absent elsewhere. PDF inspection used pypdf and PyMuPDF. Git Credential Manager lists AdilBokhari. Hardware memory/GPU discovery was unavailable in the sandbox; no capacity claim is made.

## Clone and select branch

For a new checkout (clone instructions have not been tested as a separate checkout):

```powershell
git clone --branch Project-environment-setup-and-datasets https://github.com/AdilBokhari/AI-Based-Network-Security-Monitoring-and-IDS.git Project
Set-Location Project
```

Git forbids spaces in branch names. The user approved `Project-environment-setup-and-datasets` instead of the original phrase. Never push to the default branch for this setup.

## Reproduce the Python environment

Prerequisites: Git, uv, network access to Python/package distribution services, and sufficient local storage for the datasets plus environment. These commands were executed on Windows (initial installation resolved packages; pinned installation was subsequently checked):

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
$env:UV_PYTHON_INSTALL_DIR = "$PWD/.python"
uv python install 3.12.15
uv venv --python 3.12.15 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
uv pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe scripts/verify_environment.py
```

Do not recreate an existing environment blindly; reuse it or choose a new path. Activation is optional and was not needed for verification:

```powershell
.\.venv\Scripts\Activate.ps1
```

If execution policy blocks activation, use the explicit interpreter path above; do not relax machine-wide policy. For optional future configuration (not consumed by an application yet):

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Keep real database credentials only in ignored local configuration. The example connection string is a placeholder, not a running database.

## Data and checks

The existing datasets remain in the three root folders mapped by `data/datasets.json`. A clone contains references and hashes only. Consult DATASETS.md before acquiring data; no automatic downloads are provided because the exact local variants' source URLs are unknown.

```powershell
.venv/Scripts/python.exe scripts/inspect_datasets.py --output tmp/dataset_inventory.json
git status --short
```

Create `tmp` first if absent (`New-Item -ItemType Directory -Force tmp`). Compare the regenerated JSON against `docs/dataset_inventory.json`; it should agree for unchanged files and pinned packages. Inspection streams labels and hashes and samples feature rows; it does not preprocess or mutate raw data. Verify_environment exercises imports and tiny synthetic Random Forest/XGBoost fits with finite SHAP outputs; it is not IDS model training.

## Dependency choices

`requirements.txt` freezes all 24 installed direct/transitive packages for this Windows Python 3.12 environment. Direct dependencies: NumPy, Pandas, SciPy (numerical operations), Scikit-learn, XGBoost (supervised stage), SHAP (explanations), PyArrow (existing Parquet files), pytest (future checks), pypdf and PyMuPDF (proposal inspection). Remaining pins are runtime dependencies. Installed versions and verification results are in VALIDATION.md. uv resolved compatible wheels; `uv pip check` and numerical/import checks passed. The file pins versions but does not provide package hashes or guarantee future package-index availability.

PyTorch is deferred to Week 4 pending CPU/GPU choice; Jupyter is optional for Week 2 and is not installed. Do not install the full stack without a concrete need.

## Later services (not operational)

| Stage | Prerequisites / planned work |
|---|---|
| Week 4 | Choose PyTorch CPU/CUDA build compatible with verified hardware; pin and test it before autoencoder development |
| Week 6 backend | Add FastAPI, ASGI server and PostgreSQL driver; define API, migrations and local configuration; verify service health and persistence |
| Week 6 frontend | Node/npm detected; select a supported Node version and React build tool at implementation time; create package lock and verify build. No React app exists |
| Week 6 database | Install PostgreSQL or choose an authorized container setup; verify service, least-privilege development user, migrations and backup policy. No database was installed |
| Week 7 capture | Choose Wireshark/tshark with appropriate Windows capture driver/permissions, Scapy or a pinned CICFlowMeter implementation. Verify Java/dependencies if required by that implementation, flow schema/units and authorized lab interface |

## Troubleshooting and platform limits

- uv default cache was inaccessible in sandbox: use the workspace `UV_CACHE_DIR` above.
- Network access was blocked inside the sandbox; approved external execution enabled Python/package downloads and GitHub access.
- Mixed sandbox/user Git ownership: commands used `git -c safe.directory=D:/Navtcc/Project ...`, scoped to this known workspace. Do not globally trust arbitrary directories.
- Sandbox helper later failed to start processes; authorized external commands were used. This is an automation limitation, not a project dependency.
- Unicode console output: set `$env:PYTHONIOENCODING='utf-8'`; raw CIC2017 web-label replacement characters are already in source bytes and require a documented mapping.
- Missing datasets: the inspection script fails explicitly. Restore the expected original folders or update manifest paths; do not claim a fresh official download is identical without hash checks.
- Linux/macOS: not verified. Use `.venv/bin/python` and `source .venv/bin/activate`; resolve/test platform-specific wheels before declaring support. Windows commands above are the validated baseline.
