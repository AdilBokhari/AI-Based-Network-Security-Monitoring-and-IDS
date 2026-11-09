# Week 4 autoencoder anomaly detection

Each benchmark has its own normal-only dense autoencoder, feature schema, preprocessing bundle and anomaly threshold. No records or features are combined across datasets. The Week 4 branch is `Week-4-Autoencoder-Anomaly-Detection`, based on completed Week 3 commit `3423a83`; Git rejects spaces in the requested title. Earlier datasets, preprocessing artifacts and supervised models are preserved.

The primary report is [05_autoencoder_anomaly_detection.ipynb](../notebooks/05_autoencoder_anomaly_detection.ipynb). It imports `src/anomaly_detection/` and contains the full experiment, training histories, threshold comparisons, predictions accounting, metrics, classification reports, figures, category analysis and interpretations. Its saved execution is independently audited by `scripts/validate_week4.py`. See [WEEK4_VALIDATION.md](WEEK4_VALIDATION.md) for final measured results and acceptance evidence.

## Data and leakage controls

| Dataset | Normal training rows used | AE input columns | Original benign label |
|---|---:|---:|---|
| CICIDS2017 | 1,595,305 | 76 | `BENIGN` |
| CSE-CIC-IDS2018 | 4,174,617 | 79 | `Benign` |
| UNSW-NB15 | 41,744 | 56 | `Normal` |

Week 2's split files remain unchanged. Training requires `split == train AND target_binary == 0 AND group_has_attack == 0`: a benign-labeled row in a group containing an attack is excluded from fitting. Attack rows never enter autoencoder or scaler fitting. This is a conservative training eligibility rule, not resampling. Every eligible row appears once per epoch. Validation and test retain **all** original rows and their natural distributions. All verified benign validation rows, including benign members of conflicting groups, monitor reconstruction loss and calibrate thresholds; this population is explicitly recorded separately from the more restrictive training selector.

The immutable Week 2 `artifacts/preprocessing/<dataset>/autoencoder.joblib` already uses the eligible benign training population. Numeric missing values use its saved benign-training means, followed by StandardScaler fitted on those same imputed rows. Nominal features use saved benign-training one-hot categories; unknown categories encode an all-zero block. Input ordering comes from this artifact. Week 4 independently recomputes its fitting population, numeric means, scaler means/scales and categorical vocabulary before trusting it, and copies the verified artifact into each model bundle. Neither validation nor test updates any fitted parameter. Original Week 2 artifacts are never overwritten.

Week 2's documented exclusions (including labels, traceability/group fields, destination ports, and the CIC2017 repeated-header candidate) remain in force. No additional feature is dropped; numeric constants remain in the fixed contract. Encoding and feature counts differ between datasets. Missing/invalid numeric handling follows the existing cleaned-input contract; no extra clipping or winsorization is introduced. Standardization is not a robustness guarantee: heavy tails, source sentinels and constant dimensions can dominate squared error. UNSW categories absent from benign training can lose information through all-zero encoding.

Current split/manifest/preprocessor hashes must match the independently validated Week 2 records. All source labels and saved binary/multiclass mappings are checked again. Unresolved mappings, schema changes, nonfinite transformed values, attack-contaminated fitting populations or mismatched hashes stop the affected experiment.

## Architectures, training and selection

`configs/autoencoder.json` freezes the design before fitting. Two symmetric capacities are compared on the **full eligible normal training population**:

- Compact: input -> 48 -> 24 -> 8 -> 24 -> 48 -> input.
- Wide: input -> min(64, input - 8) -> 32 -> 16 -> 32 -> min(64, input - 8) -> input.

UNSW's wide first hidden layer is 48; the CIC wide first hidden layer is 64. Every hidden layer, including the bottleneck, uses ReLU; output is linear because standardized numeric values can be negative and unbounded. There is no sigmoid constraint on reconstructed one-hot values: they participate in the same MSE baseline. These small networks provide meaningful compression while bounding CPU cost. Testing two capacities does not establish a globally optimal architecture.

Settings: seed 42; two CPU threads; float32 neural operations; Adam; learning rate 0.001; MSE training loss; batch size 8,192; at most 30 epochs; early stopping patience five with absolute `min_delta=1e-5`. Batch blocks and rows within each block are shuffled without replacement, covering every eligible row once per epoch. The last batch may be smaller. Deterministic PyTorch algorithms are enabled. Bit-identical results across different software/hardware versions are not promised.

Validation loss uses **benign validation records only**. Every absolute validation minimum is checkpointed; the separate min-delta patience rule controls stopping. The lowest benign-validation MSE selects architecture and epoch; declared candidate order breaks exact ties. No attack validation or test score participates. There is no train-plus-validation refit. Histories contain every completed epoch, online training loss, benign-validation loss and duration. A separate full normal-training diagnostic scores the final selected checkpoint. Online training losses average different intermediate weights and should not be mistaken for the selected checkpoint loss.

The final runtime is **PyTorch 2.9.1+cpu** on Windows/Python 3.12.15. An RTX 3060 Laptop GPU with 6 GB was detected initially, and a CUDA development run completed UNSW. Under severe system RAM pressure, preparation failed with a 14.5 MiB allocation error and CUDA subsequently failed to import (`WinError 1455`, paging-file exhaustion). The laptop then crashed. That GPU development run was archived under ignored `tmp/week4_gpu_development/`; final results use a consistent CPU rerun. No sampled development result substitutes for a final full-data experiment. The smaller CPU wheel, 4,096-row single-threaded Arrow preparation batches, memory maps and released temporary pools reduce memory pressure. Datasets/candidates run sequentially. No other applications or OS memory settings are changed.

## Reconstruction error and thresholds

For every row, `E(x) = mean((x - decoder(encoder(x)))**2)` over **all transformed columns**. Model input and reconstruction are float32; subtraction, squaring and the feature mean used for recorded anomaly scores are float64. This avoids unnecessary score-aggregation overflow. Higher error is treated as more anomalous; it is not a calibrated probability or proof of maliciousness.

Normal-only calibration compares the benign validation error percentiles 95, 97.5 and 99 using NumPy's linear quantile interpolation, plus `mean + 3 * population_std` (`ddof=0`). Error skewness, excess kurtosis, quantiles, histograms and category box summaries are displayed. No Gaussian distribution or Gaussian tail probability is assumed for the statistical rule. Outliers can inflate its threshold substantially.

The **predeclared primary threshold is benign-validation P99**, aiming for approximately 1% empirical benign validation false alarms; ties and interpolation affect the exact rate. It is not selected to maximize test performance. Reusing benign validation for model selection and calibration can make this estimate optimistic, and it is not an operational false-alarm guarantee.

A separate **labeled-validation maximum anomalous F1** analysis uses verified benign and attack validation labels. It considers all distinct validation error boundaries, with ascending boundary order breaking ties. Scikit-learn PR boundaries use `>=`; the saved boundary is moved one float64 representable value downward to implement the deployment convention `error > T`. This secondary threshold is explicitly labeled and never substituted silently for the primary normal-only baseline. Its precision/recall trade-off depends on validation prevalence.

Architecture/epoch selection and all thresholds are written to selection/calibration records **before any test reconstruction is scored**. Test performance of every already-frozen alternative is shown descriptively. No test value chooses a threshold or architecture. Decisions are `0` normal for `error <= T` and `1` anomalous for `error > T`.

## Evaluation and performance

Every validation/test row is scored in source split order. Local prediction Parquet files preserve record ID, original category, binary truth, score, threshold and binary prediction. The notebook gives complete population accounting and confusion matrices, plus an explicitly illustrative 20-row preview. The preview is never used as evaluation evidence for the full population.

Metrics include accuracy, anomalous precision/recall/F1, normal precision/recall/F1/support, macro and weighted precision/recall/F1, FPR `FP/(FP+TN)`, specificity, continuous-error ROC-AUC and average precision, balanced accuracy, MCC and Cohen's kappa. AP is stepwise average precision, not trapezoidal PR area. Class order is always `[normal, anomalous]`. Undefined rank metrics with missing truth classes, undefined FPR without benign rows and undefined kappa are null with explanations; zero-denominator precision/recall/F1 and degenerate MCC use the documented sklearn zero convention. Curves are thinned to at most 600 displayed coordinates; metrics use all records.

Attack categories are used **only for ground-truth analysis**: detected/missed counts, support, detection rate and reconstruction-error summaries. The network does not predict the attack category. Histograms use every record; box summaries use exact full-population quantiles, suppress individual outlier points and label whiskers min/P95. All three benchmarks are evaluated independently; a side-by-side table is not cross-dataset evaluation.

Training duration includes the candidate optimizer loop, benign validation monitoring and best-checkpoint writes; common feature preparation is excluded. Reported search duration sums both full candidate fits. Inference uses batched forward passes over the entire test split, after warmup. The median of three summed pass durations is reported with mean time/row and throughput; GPU synchronization is supported if a future compatible protocol uses CUDA. Loading, preprocessing, host/device copies, error aggregation, thresholding and serialization are excluded. These are model-only throughput figures, not live system latency. Full-scoring wall duration is separately recorded. Hardware, available resources at run start and software versions are saved with each experiment.

## Artifacts and inference contract

| Path | Contents | Policy |
|---|---|---|
| `models/anomaly_detection/<dataset>/model.pt` | Selected model state dictionary | Local, ignored |
| Same directory, `preprocessing.joblib` | Verified copy of benign-only scaler/imputer/encoder | Local, ignored |
| Same directory, `metadata.json` | Architecture, ordered features, dataset/mapping, threshold, settings, training history, environment and checksums | Local copy |
| Same directory, `candidates/<id>/{best.pt,training.json}` | Full candidate checkpoints and histories | Local, ignored |
| Same directory, `{validation,test}_predictions.parquet` | All per-record scores, decisions, source IDs and original labels | Local, ignored |
| `results/anomaly_detection/<dataset>/` | Safe aggregate verification, frozen selection/calibration, histories, evaluation and category CSV | Tracked |
| `results/anomaly_detection/{experiment_plan.json,summary.csv,validation.json}` | Fixed design, consolidated results and independent audit | Tracked |
| `tmp/week4_arrays/<dataset>/` | Disposable standardized float32 memory maps | Local, ignored |
| `notebooks/05_autoencoder_anomaly_detection.ipynb` | Primary report, **all executed outputs retained** | Tracked |

Only trusted locally produced artifacts may be loaded. PyTorch stores state dictionaries, loaded with explicit `weights_only=True`, rather than whole pickled model objects ([official serialization guidance](https://docs.pytorch.org/docs/stable/notes/serialization)). The copied preprocessor uses joblib/pickle; its checksum detects accidental changes but is not a trust boundary against an author controlling the metadata. The bundle loader verifies model/preprocessor checksums and feature order. CPU binaries follow the [official PyTorch installation channel](https://pytorch.org/get-started/locally/).

```python
from anomaly_detection.save_artifacts import predict_cleaned

# frame obeys Week 2 CLEANED feature names, semantics and units for this dataset.
# Columns may arrive in a different order; required fields must all be present.
# No target/label column is required and none enters the transformer.
result = predict_cleaned('models/anomaly_detection/unsw_nb15', frame, device='cpu')
# result: reconstruction_error array, prediction array, frozen scalar threshold
```

Matching feature counts alone cannot establish extractor or unit compatibility. This interface prepares Week 5 integration without implementing fusion, alerts, SHAP or an application backend.

## Reproduce, resume and validate

From the project root, reuse the current environment and matching Week 2 artifacts:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
uv pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe -X utf8 -u scripts/train_autoencoders.py
# Or one independent benchmark:
.venv/Scripts/python.exe -X utf8 -u scripts/train_autoencoders.py --dataset unsw_nb15
.venv/Scripts/python.exe -X utf8 scripts/execute_week4_notebook.py
.venv/Scripts/python.exe -m pytest -q --basetemp=tmp/tests-autoencoder
.venv/Scripts/python.exe -X utf8 scripts/validate_week4.py
```

The notebook can also initiate training from scratch. Its executor creates a fresh workspace-local kernel using the current interpreter, executes every cell, and saves outputs even if a cell fails; a partial failed report does not pass the audit. The builder/executor and a notebook-specific `.gitattributes` rule preserve LF newlines, so the audited notebook SHA-256 matches Git's published bytes on Windows. **Do not rebuild the final notebook with `build_week4_notebook.py` unless you then re-execute it**: the authoring script creates empty source cells. Week 2's output-clearing policy applies only to its three original notebooks.

Resume requires identical settings, split/manifest/preprocessor identities, software versions and checkpoint checksums. Completed candidates and final evaluations can resume; an interrupted candidate restarts its optimizer loop and does not masquerade as completed. A different design fails rather than overwriting existing results. Cache identity is written only after every split is prepared; partial preparation is rebuilt. The full audit independently verifies every cached feature/target against source rows, every saved source ID/label, all validation/test scores and decisions, threshold calculations, metrics/category counts, schema/reload inference, source hashes, Week 3 artifact preservation, summary agreement and saved notebook execution.

Models, data and fitted preprocessors are ignored under the existing project policy; no external artifact store is configured. This workstation has the usable bundles at the listed paths. A fresh clone must obtain the original local data and regenerate Week 2 outputs first. Archive the clone's published `results/anomaly_detection/` records before a new run because those records cannot resume without their matching ignored models. Keep that archive as evidence; never mix new data/preprocessor bytes with published old selections. Physical Parquet order/metadata and floating-point fitting order can change byte hashes across regeneration; each new run must use its own matching manifests, bundles, results and executed notebook. The exact current dependencies are pinned, including the CPU PyTorch wheel/index. No fresh checkout is claimed to have been executed unless explicitly recorded.

## Limits and Week 5 priorities

Normal reconstruction quality does not establish maliciousness detection: benign outliers may trigger alarms and attacks resembling normal behavior may reconstruct well. Heavy-tailed measurements, sparse categories, correlated dimensions, scarce rare-class support, source-label conflicts and missing capture provenance limit interpretation. Epoch limits can stop before convergence; histories report that without claiming optimality. Within-capture grouped splits do not establish time/host/network generalization or live readiness.

All attack categories are absent from AE/scaler fitting. Current Week 3 supervised models include those categories; they cannot be reused unchanged for a comparative unseen-attack claim. The earlier proposed Bot/Exploits supervised holdouts remain pending: a valid comparison must exclude every group containing a withheld category from supervised fitting/tuning and refit preprocessing, under a new frozen protocol. Week 4's current deliverable is the requested independent normal-only anomaly baseline, not that comparative supervised experiment. Cross-dataset evaluation is deferred.

Week 5 should evaluate fusion against standalone baselines, set explicit false-alarm/detection costs, preserve each model's preprocessing contract, define conflict handling and score semantics, and assess classifier explanations separately from anomaly explanations. Hybrid decisions, SHAP, FastAPI, React, PostgreSQL and live capture are not implemented here.
