# Week 5 hybrid intrusion detection

The implementation reuses the frozen Week 3 Random Forest/XGBoost models and Week 4 normal-only autoencoders. Each of the three datasets has its own model references, feature schemas, transforms, validation selection and full-test evaluation. No estimator is retrained, no records are resampled, and no datasets are pooled. The primary report is the [executed notebook](../notebooks/06_hybrid_ids_and_shap_explainability.ipynb); [measured results and acceptance evidence](WEEK5_VALIDATION.md) cover the actual runs.

## Components and input contract

`src/hybrid_ids/loader.py` verifies component weights, metadata, class order, preprocessing checksums and feature order before loading. For each binary/multiclass target and tree family, it chooses the existing Week 3 weighting variant with highest **old validation macro-F1**; unweighted precedes balanced on an exact tie. It does not choose components from test results. The AE retains the saved Week 4 benign-validation P99 threshold.

| Dataset | Train / validation / test records | Tree / AE expanded features | Frozen AE threshold |
| --- | --- | --- | --- |
| UNSW-NB15 | 99,248 / 24,983 / 82,332 | 185 / 56 | 2.8118372274539682 |
| CICIDS2017 | 1,981,489 / 429,878 / 419,376 | 76 / 76 | 0.38230543210489526 |
| CSE-CIC-IDS2018 | 6,623,747 / 1,577,379 / 1,424,022 | 79 / 79 | 0.20659109342036786 |

The input is a nonempty Pandas frame with the matching **Week 2 cleaned feature columns**. It is not a packet, arbitrary numeric array or already standardized frame. `FlowTransformer` selects the saved names and order regardless of input-column order. Extra target/provenance fields are ignored by feature transformation. Missing required predictors, nonfinite transformed inputs, incompatible metadata and changed artifacts raise errors. Label allowlists and exact schemas are in each dataset's `results/hybrid_ids/<dataset>/verification.json` and original preprocessing manifest.

The supervised branch applies its saved training-fitted imputation/one-hot transform, with numeric values unscaled. The AE applies its separate benign-only imputation, vocabulary and numeric standardization. Even equal dimensions do not make those inputs interchangeable. UNSW's tree vocabulary has 185 columns versus the AE's 56. The AE scaler was fitted only on benign training groups without attack conflicts. No validation/test data fit those transforms.

The binary target is 0 = benign, 1 = malicious/anomalous. The RF/XGBoost multiclass heads preserve their original mappings separately (10 classes for UNSW, 15 for each CIC dataset). The AE produces a reconstruction error and binary anomaly flag; it does not identify an attack category.

## Rules and selection

Let `pR` and `pX` be malicious-class RF/XGBoost probabilities, `E` be float64 mean squared reconstruction error, and `T > 0` the frozen AE threshold. Define `a = E/(E+T)` and `q = alpha*pR + (1-alpha)*pX`. The API also returns the unbounded distance `E/T`. Since `a > .5` exactly when `E > T`, OR/AND rules preserve the saved AE decision. The bounded transform anchors on benign validation calibration; it does not turn anomaly distance into an attack probability.

All comparisons below use strict `>`; an exact boundary tie is benign. A two-model majority needs a tie policy, so both policies are evaluated.

| Strategy | Continuous ranking score | Boundary | Purpose and limitation |
| --- | --- | --- | --- |
| `random_forest` | `pR` | .5 | Frozen supervised baseline; known-category training |
| `xgboost` | `pX` | .5 | Frozen supervised baseline; known-category training |
| `autoencoder` | `E` | T | Normal-only anomaly baseline; low detection of some known attacks |
| `rf_or_ae`, `xgb_or_ae` | `max(pR,a)` or `max(pX,a)` | .5 | Rescue some supervised misses; add benign alarms |
| `rf_and_ae`, `xgb_and_ae` | `min(pR,a)` or `min(pX,a)` | .5 | Suppress alarms; reject attacks missed by AE |
| `vote_tie_benign` | `min(pR,pX)` | .5 | Both supervised voters must flag |
| `vote_tie_alert` | `max(pR,pX)` | .5 | Either supervised voter can flag |
| `soft_vote` | `q` | .5 | Validation-weighted supervised combination |
| `soft_or_ae` | `max(q,a)` | .5 | Soft ensemble plus OR anomaly signal |
| `soft_and_ae` | `min(q,a)` | .5 | Soft ensemble plus AND anomaly signal |
| `majority_three` | `median(pR,pX,a)` | .5 | At least two of three components flag |
| `confidence_aware` | `(1-w)*q + w*a` | b | Validation-selected soft trade-off; uncalibrated score |

RF/XGBoost probabilities, anomaly transforms and fusion scores are not calibrated risk estimates. ROC-AUC and average precision use the documented continuous score in this table, never the hard prediction. Average precision is the reported PR summary; it is not labeled as trapezoidal PR-AUC.

The committed `configs/hybrid_ids.json` freezes seed 42, CPU threads 2, strategy order and the complete grid. There are **46 candidates per dataset**: ten fixed configurations, three soft-vote groups crossed with alpha in {.25, .5, .75}, and 27 confidence configurations crossed with alpha in {.25, .5, .75}, w in {.1, .25, .5} and b in {.35, .5, .65}. Primary selection is validation **binary macro-F1**; ties retain declared candidate order. Each of 14 group winners is evaluated on the full test. The overall selected configuration includes standalone baselines as eligible choices, and the best fusion is reported separately.

The runner writes the experiment plan and component/source identity, computes validation signals, freezes `selection.json`, saves the pipeline, and generates explanations from training/validation before Week 5 test scoring. Test performance never changes the grid, weights, thresholds or selected rule. The old benchmark tests were already published in Weeks 3/4, so this is a fixed reused-benchmark comparison rather than a newly blind external study. Reuse of validation for earlier component selection and fusion may introduce selection optimism.

## Reloadable inference

```python
from pathlib import Path
import sys
import pyarrow.parquet as pq

root = Path.cwd()
sys.path.insert(0, str(root / "src"))
from hybrid_ids.pipeline import HybridPipeline

dataset = "cicids2017"
pipeline = HybridPipeline.load(root, root / "models/hybrid_ids" / dataset)
frame = next(pq.ParquetFile(root / "data/processed" / dataset / "test.parquet")
             .iter_batches(batch_size=32, use_threads=False)).to_pandas()
output = pipeline.predict(frame, include_multiclass=True)
print(output["prediction"], output["score"])
```

Load once per service lifecycle, then predict bounded batches. `predict(frame, strategy=None, include_multiclass=True)` defaults to the saved validation-selected rule. A supported alternative configuration may be supplied explicitly for analysis. Outputs include:

- Final `prediction`, continuous `score`, `boundary`, `score_semantics`, dataset and selected configuration.
- `rf_probability`, `xgb_probability`, independent binary component flags.
- `reconstruction_error`, `anomaly_threshold`, `normalized_anomaly_ratio` (`E/T`) and `ae_prediction`.
- `event_type`: `normal_by_selected_rule`, `supervised_attack_signal`, `anomaly_suspicion` or `fusion_suspicion`. This describes the decision/component relationship; it is not a calibrated severity scale.
- Optional RF/XGBoost multiclass probabilities, class IDs, category names and maximum probabilities, returned independently.
- Measured preprocessing, model, reconstruction-error, fusion/output and complete-call times.

The routine interface always computes all three binary component signals so diagnostics remain available, including when the selected decision is RF alone. `include_multiclass=False` omits both category-head predictions. SHAP is an explicit separate analysis operation, not part of routine prediction latency. A benign final decision can coexist with a flagged component under AND or weighted fusion; consumers should preserve that distinction. An anomaly-only event remains a suspicion.

## Metrics and timing

`evaluate.py` reports record counts, accuracy, malicious precision/recall/F1, macro/weighted precision/recall/F1, per-class classification reports, confusion matrices, FPR, specificity, FNR, balanced accuracy, MCC, kappa, ROC-AUC and average precision. Class order is fixed as benign then anomalous. Undefined denominators/ranking metrics return null with a note. Existing multiclass reports remain separate; metrics are not pooled across datasets.

Timing uses three full-test repetitions after a warmup. Dataset iteration, Parquet loading/to-Pandas, model loading, training and SHAP are excluded from prediction clocks. Each repetition directly times the selected complete API with and without category heads over every test row. Individual RF, XGB, AE-forward and MSE stages exclude preprocessing; both preprocessing branches are reported separately. Per-rule pipeline times combine the shared measured three-model interface with that rule's measured decision. These are diagnostic-interface costs, not optimized single-model execution times. Throughput is records divided by median full-test time; mean time per record is batch time divided by records, not single-request latency. CPU timings vary with workload and are not a live-network performance guarantee.

## Artifacts, reproduction and resume

```text
models/hybrid_ids/<dataset>/                  local, ignored
  configuration.json                         references existing model/transform files
  validation_predictions.parquet
  test_predictions.parquet                   IDs/labels, signals, 14 scores/decisions
  explanations/{binary,multiclass}_{random_forest,xgboost}.npz
results/hybrid_ids/                           safe tracked aggregate evidence
  experiment_plan.json, preflight.json, summary.csv, validation.json
  figure_inventory.json
  <dataset>/verification.json, selection.json, pipeline_configuration.json
  <dataset>/evaluation.json, category_analysis.csv, shap_summary.json
```

Configuration references include weights/metadata/transform checksums, feature names, class mappings, threshold, software versions and implementation hashes. It does not duplicate the large existing component weights. Local NPZ files hold actual SHAP values, baselines and sampled inputs; aggregate JSON contains named importance/contribution summaries without raw feature vectors. Individual record IDs and full prediction data stay local. No external artifact store is configured.

Reuse the CPU-pinned `.venv` and existing Week 2-4 artifacts. All Week 5 dependencies were already pinned; none were newly installed. The workstation has 16 logical CPUs, about 16.5 GB RAM and a 6 GB RTX 3060 laptop GPU, but final experiments use CPU PyTorch because the earlier CUDA attempt exceeded Windows paging/memory limits. Datasets run sequentially with bounded batches/memmaps and two CPU threads. SHAP sampling is explained separately in [SHAP_EXPLAINABILITY.md](SHAP_EXPLAINABILITY.md).

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/inspect_week5.py
.venv/Scripts/python.exe -X utf8 -u scripts/evaluate_hybrid_ids.py
.venv/Scripts/python.exe -X utf8 scripts/execute_week5_notebook.py
.venv/Scripts/python.exe -m pytest -q --basetemp=tmp/week5_final_tests --junitxml=tmp/week5_tests.xml
.venv/Scripts/python.exe -X utf8 -u scripts/validate_week5.py
.venv/Scripts/python.exe -X utf8 scripts/build_week5_results_doc.py
```

The preflight independently verifies original raw hashes, processed splits, all 24 prior tree weights, three AE bundles and both earlier executed notebooks. The experiment resumes only matching settings, data/component identities and canonical LF implementation hashes. Completed prediction/SHAP artifacts are checksummed. Changed identities cause an error; archive the completed experiment before a deliberately new run. An interrupted signal file is valid only after its matching completion marker exists.

The notebook imports reusable code and can resume completed verified experiments without model refitting. `build_week5_notebook.py` is an authoring tool that replaces the notebook with unexecuted source; after using it, execute the notebook again and retain its outputs. The execution script always saves available output, including on failure. `.gitattributes` and explicit LF writing keep its audited bytes stable in Windows and Git.

`validate_week5.py` requires local data, models, signal caches, SHAP arrays, plot exports and the pytest XML above. It recomputes every validation/test prediction from current source rows and reloaded models, compares saved identities/labels/rules/metrics, redoes validation selection, verifies earlier standalone results, and checks sampled SHAP inputs/additivity plus notebook outputs. It is a full artifact acceptance audit; routine synthetic pytest needs no downloaded datasets.

A fresh clone includes the executed report, code and aggregate records, not original data, fitted preprocessors, model binaries or local caches. Restore the exact trusted local artifacts, or follow Weeks 2-4 reproduction first. For a genuinely new reproduction, preserve the published Week 5 records in a separate archive before generating new metadata/checksums; do not mix a regenerated model with the published component references. Joblib model files must come from a trusted source.

## Boundaries and Week 6 integration

The evaluation retains the original natural splits. Group isolation reduces direct predictor duplication across splits but does not prove chronological, host, capture-independent or cross-network generalization. Source conflicts, rare classes, uncertain derivative provenance/feature units and UNSW training overlap quarantine remain documented. All supervised models saw the known categories. The separately frozen withheld-attack supervised refit experiment remains pending; these results cannot establish unseen-attack superiority.

Week 6 should define validated FastAPI request/response schemas around the cleaned-frame contract, load models once, bound batches, preserve component/category/explanation units, handle missing/invalid features, and test complete adapter behavior. Dataset-specific extractor feature parity and reliable artifact provisioning must precede any real traffic use. Severity/risk calibration remains a later product decision. Backend, PostgreSQL, React, authentication, live capture/extraction, deployment and cross-dataset evaluation are outside this implementation.
