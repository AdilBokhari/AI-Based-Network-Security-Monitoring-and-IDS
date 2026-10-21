# Week 2 preprocessing

The pipeline profiles and prepares each local dataset independently. It does not train an IDS, balance classes, tune models or implement later application stages. The baseline is the Week 1 proposal and inventory. Source identity is supported by filenames, schemas, labels and official references; exact derivative download provenance and some units remain unresolved.

## Run on Windows

Use the existing `.venv` and project root. Added dependencies are DuckDB for disk-backed aggregate queries, and notebook execution/plotting tools. Existing packages were not upgraded. The complete environment is pinned in `requirements.txt`.

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
uv pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe scripts/profile_datasets.py --dataset cicids2017
.venv/Scripts/python.exe scripts/preprocess_datasets.py --dataset cicids2017
.venv/Scripts/python.exe scripts/validate_preprocessing.py --dataset cicids2017
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/check_notebooks.py
```

Run the first three scripts separately with `--dataset cse_cic_ids2018` and `--dataset unsw_nb15` for the other datasets. Notebooks require reports and processed outputs for all three datasets. Notebook execution creates a workspace-local kernel under `tmp/jupyter`, executes with the current interpreter, and keeps executed copies/plots in ignored `tmp/executed_notebooks`. Tracked notebooks contain no data outputs. An interactive Jupyter UI is optional and is not installed by this task.

Profiling refuses to overwrite an existing `data/interim/<dataset>`; preprocessing refuses to overwrite `data/processed/<dataset>`. Existing outputs from this execution are usable. To regenerate, archive only those generated dataset directories under a different local path first; leave the original three dataset folders untouched. Then profile, preprocess and validate again. Pipeline functions also accept a project root for isolated tests. CLI output/errors identify failed source hashes, schemas, labels or existing output directories; a failed run may leave partial generated files, which must be archived before retrying. A success manifest is written only after all processing and full transform checks pass.

## Architecture and storage

`configs/preprocessing.json` is the explicit per-dataset contract. `data/datasets.json` retains the existing raw locations. `src/data_preprocessing/` contains configuration, cleaning, label handling, full profiling, feature diagnostics, splitting, transformations and orchestration. Scripts are thin entry points. Every raw source is SHA-256 checked against Week 1's inventory before processing and checked again during output validation.

| Location | Contents | Git policy |
|---|---|---|
| Original three root dataset folders | Unchanged source CSV/Parquet | Ignored |
| `data/interim/<dataset>/part-*.parquet` | Cleaned chunked records, traceability and duplicate keys | Ignored |
| `data/processed/<dataset>/{train,validation,test}.parquet` | Separate splits, predictors, original labels and both encoded targets | Ignored |
| `data/processed/unsw_nb15/quarantine_overlap.parquet` | Original training observations overlapping supplied test groups | Ignored; never fit on this file |
| `artifacts/preprocessing/<dataset>/{supervised,autoencoder}.joblib` | Fitted means, nominal encoder and optional scaler | Ignored |
| `reports/week2/<dataset>/` | Aggregate profile, labels, features, manifest and validation | Tracked, no raw rows |

Parquet with Zstandard compression is used once per intermediate/final representation. Binary and multiclass targets share each split file rather than duplicating rows. Large transformed matrices are not redundantly stored: saved transformers produce either an unscaled tree representation or standardized numeric representation on demand. The manifest lists output bytes, rows, feature order, categories, fit populations, versions and hashes. Original source rows are identified by `source_file`, zero-based `source_row`, and `record_id` (source SHA prefix plus row index). Row order is not a split identity and may differ across regenerated Parquet files.

## Profiling and cleaning rules

Every CSV feature is parsed in 25,000-row batches with strict UTF-8/CSV parsing. Parquet uses bounded batches. Numeric summaries, invalid-cell counts and target counts cover all records. Full scans estimate numeric cardinality with DuckDB `approx_count_distinct`; categorical counts are exact. Summary means/std/min/max describe finite nonnegative measurements after marking invalid cells, not imputed data. CSV source dtypes are explicitly parsed strings followed by numeric validation; Parquet source types and original names are also recorded in the Week 1 inventory. The current resource configuration is two DuckDB threads and a 1 GB query memory limit with disk spill; this is not a whole-process memory cap.

Column names become lowercase underscore names. Normalization collisions stop processing. Targets remain exact source strings in `original_label`. Numeric missing values, failed conversions, infinities and negative measurements are marked missing. Negative TCP window values may encode unavailability; they are not interpreted as negative byte counts. No positive value is clipped, winsorized or silently corrected. Units and upper physical bounds remain unverified for some derived features; this pipeline does not claim to detect every semantically invalid positive value. `proto`, `service`, `state` and CIC2018 `protocol` are nominal categories; UNSW service `-` is retained as its source category. Missing categorical values use `__MISSING__`.

No rows are dropped for feature missingness, repetition or imbalance. All such changes preserve row counts; missing-cell counts are reported by feature. Malformed CSV structure or unknown targets stop processing. Every confirmed source attack maps to malicious, never benign. UNSW original binary labels are validated against `attack_cat` and retained as `original_binary_label`.

Mean imputation is a simple streaming baseline chosen for bounded memory, not a tuned optimum; skew and large sentinel fractions can make it unsuitable for some later experiments. Standardization is likewise optional. Compare robust alternatives using training data only in later work. No claim is made that zero null cells in UNSW proves the absence of meaningful missing-value codes.

## Labels and features

The exact allowlists and readable aliases are in the configuration and each `label_mapping.json`. Benign labels are `BENIGN` (CIC2017), `Benign` (CIC2018), and `Normal` (UNSW). Binary IDs are 0 benign and 1 malicious. Multiclass IDs are sorted canonical names and are saved explicitly. Only CIC2017 web-label separator damage/capitalization and CIC2018 `Infilteration` spelling are normalized. Attack categories are not merged. Original values remain present. Unknown values or contradictory UNSW binary/category pairs raise an explicit error; no unresolved label was automatically mapped.

Official label interpretation references: [CICIDS2017](https://www.unb.ca/cic/datasets/ids-2017.html), [CSE-CIC-IDS2018](https://www.unb.ca/cic/datasets/ids-2018.html), [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset). Conflicting valid source labels on matching predictors are reported and retained, not arbitrarily relabeled. Their groups cannot cross split boundaries and cannot enter the benign-only fitting population.

Candidate flow statistics include only observed columns. Per-column decisions are in `features.json` and the complete source-to-normalized mapping is in `profile.json`. Destination ports are reserved as metadata because these captures can associate services with scheduled attacks; protocol is retained as a nominal feature in CIC2018. Excluding ports is a documented generalization-oriented baseline, not a finding from test performance; later training-only ablations can reconsider it. No source/destination IPs, timestamps or flow identifiers exist in these downloaded feature schemas. Generated traceability, split/group fields and all targets are never predictor inputs.

CIC2017's second forward-header-length column is excluded as a repeated-header candidate and checked independently for equality. Other correlated features are retained: no correlation-based test-set selection is performed. Training-only min/max/cardinality and zero-frequency diagnostics identify constants and effectively constant features. Constant features remain in the fixed feature contract to avoid changing duplicate grouping after the split; they add no training information and StandardScaler uses unit scale for zero variance. All-missing training numerics use zero with an explicit artifact warning. Tree and neural preprocessing therefore have stable feature order without unverified assumptions about cross-dataset feature equivalence.

## Splits, duplicates and leakage

Three fingerprint notions are reported: parsed full raw record including target (`raw_key`); exact cleaned candidate predictors excluding targets/metadata (`exact_key`); and predictors rounded to three decimal places (`group_id`). Each uses two order-sensitive pandas 64-bit hashes with pinned versions. These are probabilistic fingerprints, not cryptographic proof of identical rows. Hash collisions can conservatively over-group; approximate grouping is a reproducible near-duplicate heuristic, not exhaustive similarity detection. Rounding is absolute in each feature's native units, whose equivalence across datasets is not asserted.

All rows are retained within their groups. CIC2017/CIC2018 group assignment sorts the MD5 of `group_id:42` within each label stratum, then allocates approximately 70/15/15 percent of groups. A mixed-label group's lexicographically first class defines its allocation stratum; original row targets are unchanged. With at least three groups, each stratum receives all three splits. Smaller strata stay in training and are explicitly reported. These are group quotas; repeated-row weights can change row percentages. No repeated split search or resampling is performed.

UNSW retains the supplied testing file in test. Any matching group in the supplied training file goes to an explicit overlap quarantine. Remaining original training groups are split approximately 80/20 into training/validation with seed 42, rather than re-splitting the supplied test data. This reduces contaminated training coverage substantially and limits comparability with published original-split scores; both quarantined and retained distributions are reported.

Chronological/host splits cannot be established from missing timestamps/endpoint metadata. CIC2017 capture-day files were considered, but holding entire days out prevents many scheduled attack categories from appearing in closed-set training. CIC2018's attack-organized derivative lacks verified capture provenance. The chosen splits are within-benchmark known-category evaluation with exact/rounded predictor isolation, **not independent-network, chronological or host-generalization evidence**. Source-file distributions are reported so this residual capture correlation is visible. Cross-dataset schemas remain separate; a future shared subset requires checking units and extractor definitions first.

Validation independently rebuilds group assignments, compares every record's membership, checks source/output hashes and verifies zero exact/rounded predictor group overlap across active splits. Hashes for regenerated Parquet/joblib bytes can differ because physical row order, metadata and floating-point accumulation order are not part of the deterministic membership contract. With pinned versions and source hashes, memberships are exact; floating-point artifacts should be compared within numerical tolerance.

## Transformations and Week 3 use

Numeric means are fitted only on the relevant training population in a streaming pass. The same imputation is used in all splits. StandardScaler is fitted by `partial_fit` on the imputed training data. Nominal categories come only from training; unseen categories encode to an all-zero block and their counts are reported. Targets are never scaled. Feature order is stored with the artifact. See [StandardScaler documentation](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html) and [OneHotEncoder documentation](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.OneHotEncoder.html).

```python
from pathlib import Path
import sys, joblib
root = Path.cwd()  # run from repository root
sys.path.insert(0, str(root / 'src'))
from data_preprocessing.transform import read_batches
dataset = 'cicids2017'
transformer = joblib.load(root / 'artifacts/preprocessing' / dataset / 'supervised.joblib')
for batch in read_batches(root / 'data/processed' / dataset / 'train.parquet'):
    X = transformer.transform(batch, scaled=False)  # trees
    y_binary = batch['target_binary'].to_numpy()
    y_multiclass = batch['target_multiclass_id'].to_numpy()
    # Hand these to the Week 3 training workflow; no estimator is trained here.
```

Load only trusted locally generated joblib artifacts. The example is a bounded batch loader, not a claim that Random Forest supports incremental fitting. Week 3 must choose a resource-appropriate full-fit or external-memory training strategy without changing the held-out splits.

## Autoencoder and unseen-attack preparation

`read_batches(..., benign_only=True)` selects `target_binary == 0 AND group_has_attack == 0`. This selection is already implemented and used to fit the separate `autoencoder.joblib` from training only. The same selector on validation supplies normal calibration data; the mixed test split supplies benign and malicious evaluation. Counts and present attack classes are saved in manifests. No duplicate physical copies of benign rows are necessary. Numeric scaling and categorical vocabularies in this artifact are learned only from eligible benign training rows.

The current supervised splits contain known classes and are not an unseen-attack experiment. Proposed later holdouts are Bot for each CIC dataset and Exploits for UNSW. Before that experiment, exclude **every group containing the held-out category** from supervised training and tuning, refit supervised preprocessing without those groups, keep the category out of threshold selection, and report a reserved held-out-category test evaluation. Normal-only training must still exclude mixed-label groups. No model, threshold or anomaly score has been trained or tuned in Week 2.

## Limits

No raw or processed dataset is uploaded. Existing license/provenance restrictions still apply to derived data. Per-feature time units and derivative origins remain open, so no forced schema harmonization or live-flow compatibility is claimed. Rare-class metrics will be unstable; report support, per-class precision/recall/F1, confusion matrices and FPR. Class weighting or training-only resampling can be considered in Week 3, but neither was performed here. Exact target conflicts, capture dependence, group-size-induced split imbalance and the narrow near-duplicate heuristic are material limitations, not hidden preprocessing successes.
