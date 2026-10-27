# Week 3 supervised training

The implementation runs each dataset independently, using the completed Week 2 branch as its base. Git rejects spaces in branch names; the requested title is represented by `Week-3-Supervised-ML-Models`. The original Week 2 code, data, split assignments and fitted transformers are preserved.

## Fixed experiment design

`configs/supervised.json` is the complete declared design, saved as `results/model_evaluation/experiment_plan.json` before fitting. Seed 42 and two CPU threads are used. All three datasets support benign/malicious and their own saved multiclass mappings: CICIDS2017 15 classes, CSE-CIC-IDS2018 15 classes, UNSW-NB15 10 classes. They never share training rows, features or target encodings.

| Dataset | Training | Validation | Test | Split policy |
|---|---:|---:|---:|---|
| CICIDS2017 | 1,981,489 | 429,878 | 419,376 | Week 2 rounded-predictor-group stratification |
| CSE-CIC-IDS2018 | 6,623,747 | 1,577,379 | 1,424,022 | Week 2 rounded-predictor-group stratification |
| UNSW-NB15 | 99,248 | 24,983 | 82,332 | Supplied test retained; training-group overlap quarantined |

UNSW's 51,110 quarantined original training rows are never fitted. Hash verification ties active files to Week 2's independent exhaustive record/group checks. Every current target/split value is scanned against the explicit mapping. Unknown or inconsistent labels, missing classes or changed hashes stop the affected run. This is conservative: a class missing from an active split requires protocol review rather than silently narrowing the label map.

Models consume the saved **unscaled** `FlowTransformer`: training-mean numeric imputation and saved one-hot nominal encoding. No fitting, scaling, feature selection or category learning occurs on validation/test. Destination ports and generated traceability/target fields are not predictors. Feature order is fixed by the artifact; each model stores its exact input schema and class mapping.

## Architectures and search

Random Forest uses randomized feature choices at tree splits, `max_features="sqrt"`, `min_samples_leaf=2` and `bootstrap=False`. Capacity levels are 12 trees/depth 10 and 20 trees/depth 14. XGBoost uses CPU `hist`, 32 bins, learning rate 0.2, `min_child_weight=1`, L2=1 and full row/feature participation. Its capacity levels are 16 rounds/depth 3 and 24 rounds/depth 5. Multiclass boosting builds a class-specific tree per round. These intentionally small budgets limit compute and do not establish globally optimal configurations.

Each capacity level is crossed with **unweighted** and **balanced** training. RF uses `class_weight="balanced"`. Native XGBoost receives per-record weights `N / (K * n_class)` derived solely from training counts. This works for binary and multiclass; no binary-only `scale_pos_weight` is applied to multiclass. Validation/test distributions are unchanged. There is no oversampling, undersampling, SMOTE, RF bootstrap, or XGBoost row subsampling.

There are 48 candidate fits: 3 datasets x 2 targets x 2 families x 2 weighting strategies x 2 capacity levels. Each family/weighting group selects its highest **validation macro-F1**, with declared order breaking ties. Four group winners per dataset/task are retained (24 total), allowing direct weighting comparisons. The best validation macro-F1 among those winners defines the recommended pipeline. Every candidate and its validation accuracy, macro/weighted F1, macro/per-class recall and FPR are recorded. No test score influences selection. All four group selections are saved before test scoring for that task. There is no train+validation refit or early stopping.

## Run and resume

From the project root, reuse the pinned `.venv` and original Week 2 files:

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/train_supervised.py
# Optional: one independent dataset, preserving the same fixed protocol
.venv/Scripts/python.exe -X utf8 -u scripts/train_supervised.py --dataset unsw_nb15
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -X utf8 scripts/execute_week3_notebook.py
.venv/Scripts/python.exe -X utf8 scripts/validate_week3.py
```

The notebook calls `models.experiment.run_all` and can train from scratch when no results exist. A completed run resumes verified models and recorded prediction-derived evaluations, and displays every report in saved notebook output. `execute_week3_notebook.py` uses the current interpreter in a fresh local kernel and saves outputs to the tracked notebook. **Do not run `build_week3_notebook.py` on the final executed report unless you intend to execute it again**: the builder creates the source notebook with empty outputs. Week 2's separate notebook-check script does not govern Week 3's output retention.

Resume requires matching settings, Week 2 manifest/split/preprocessor identity and checksummed saved models. Changing a design after results exist fails rather than overwriting evidence. To conduct a new protocol, archive that protocol's local models/results/cache first; do not overwrite the fixed Week 3 evidence or touch raw data. A partially failed configuration has no success selection record and can be rerun. Completed group selections and final evaluations are reused.

## Resource management

Datasets and task/model groups run sequentially. Full transformed inputs are disposable float32 `.npy` memory maps in `tmp/week3_arrays/<dataset>/`. They preserve all rows in the original split order. No training sample substitutes for a full run. The Week 2 transformer is applied in 25,000-row batches; no transformation state changes. XGBoost uses a 250,000-row iterator and `ExtMemQuantileDMatrix` disk caching, following the [official external-memory interface](https://xgboost.readthedocs.io/en/stable/tutorials/external_memory.html). Quantile cuts are constructed from training only. The installed 3.4.1 interface was exercised in synthetic and full-data runs. Cache files are temporary and excluded from Git.

The environment record stores Python/library versions, CPU description, logical CPUs, total/available memory and free disk at run start. Available RAM fluctuates with other applications, so full arrays are not materialized in RAM and parallel candidate fits are avoided. Reported fit duration includes XGBoost training-matrix construction, separately recorded in metadata, and excludes earlier common transformation. Training diagnostics score all training records in batches.

## Artifacts and inference

| Path | Contents | Tracking |
|---|---|---|
| `models/supervised/<dataset>/<task>/<family>/<weighting>/model.joblib` | Selected RF | Ignored, local only |
| Same directory, `model.ubj` | Selected native XGBoost | Ignored, local only |
| Same directory, `metadata.json` | Model checksum, configuration, mapping, feature order, splits, environment, train/validation/test metrics and timing | Local copy |
| `results/model_evaluation/<dataset>/<task>/<family>/<weighting>/` | Candidate records, selection, small metadata copy, final metrics and plot coordinates | Tracked aggregates |
| `artifacts/preprocessing/<dataset>/supervised.joblib` | Original Week 2 transformer, referenced by checksum | Ignored, local only |
| `notebooks/04_supervised_model_training_and_evaluation.ipynb` | Executed primary report, with tables, plots and interpretations | Tracked with outputs |

No large models, raw data, transformed matrices, virtual environments or secrets are uploaded. The repository's existing storage policy excludes `models/`, `artifacts/` and processed data. There is no approved remote artifact store in this project, so model retrieval means reproducing with the tracked code/config and pinned requirements; current workstation artifacts are directly usable at the paths above.

For a **fresh clone**, obtain the original local datasets and regenerate Week 2 outputs first. Archive the clone's tracked `results/model_evaluation/` report copies to a separate local directory before launching a fresh Week 3 run: the published aggregate records describe the original run and cannot resume without its ignored model files. Preserve that archive as comparison evidence. Regenerated Parquet/joblib byte hashes and timing can differ because physical row order and floating-point accumulation order are not deterministic membership identities; the fresh run verifies against its newly generated Week 2 manifests. Use its newly produced results, models and notebook together. Do not mix published original-run selections with new data/preprocessing bytes, or delete the original Week 2 documentation. On this workstation the original matching models and inputs are available, so normal execution safely resumes them.

`save_models.save_model` checks reload probability equality; `load_model` verifies checksums and optional explicit feature/class order before loading. Joblib uses Python pickle internally: load only trusted locally generated artifacts. Checksums detect accidental changes, not a malicious author who controls metadata. Native XGBoost uses UBJSON. The preprocessing artifact is referenced, not redundantly copied into every model directory.

```python
from pathlib import Path
import sys

root = Path.cwd()
sys.path.insert(0, str(root / 'src'))
from models.save_models import predict_raw
directory = root / 'models/supervised/unsw_nb15/binary/random_forest/balanced'
# frame must already obey the Week 2 CLEANED schema, not arbitrary packets/flow extracts.
probabilities = predict_raw(root, directory, frame)
```

All input features must be present; the saved transformer enforces their order even if frame columns arrive in a different order. Matching feature counts alone cannot validate units or extractor parity. Later integration must retain those constraints. No anomaly model, hybrid policy, SHAP, backend, dashboard, live capture or cross-dataset evaluation is implemented here.
