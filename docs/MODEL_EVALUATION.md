# Week 3 evaluation contract

The primary report is [the executed Week 3 notebook](../notebooks/04_supervised_model_training_and_evaluation.ipynb). Its saved outputs display all final metrics, candidate validation scores, reports, figures and written interpretations. Aggregate JSON/CSV records under `results/model_evaluation/` support the notebook and preserve numeric precision. Test results are reporting evidence only; selection uses validation macro-F1.

## Metric definitions and ordering

The saved Week 2 mapping determines class IDs and probability-column order. Binary ID 0 is benign; ID 1 is malicious. Multiclass benign is not assumed to be ID 0: UNSW `Normal` is ID 6. Classification reports and confusion matrices use the entire saved class order, with actual rows and predicted columns. A row-normalized matrix displays class recall.

For each one-vs-rest (OvR) class, TP is the diagonal, FN the rest of its actual row, FP the rest of its predicted column, and TN all remaining records.

| Metric | Definition / convention |
|---|---|
| Accuracy | Sum diagonal / all records |
| Precision | TP / (TP+FP) |
| Recall / detection rate | TP / (TP+FN); malicious=1 in binary |
| F1 | Harmonic mean of precision and recall |
| FPR | FP / (FP+TN); binary malicious predictions on genuinely benign records |
| Specificity | TN / (TN+FP) |
| Macro | Arithmetic mean over saved classes, equal class weight |
| Weighted | Average using the evaluated split's per-class support |
| Multiclass macro FPR | Arithmetic mean of every class OvR FPR, not the benign alarm rate |
| Balanced accuracy | Arithmetic mean recall of classes actually present in the evaluated population |
| MCC | Scikit-learn binary/multiclass Matthews correlation coefficient |
| Cohen's kappa | Observed agreement adjusted by expected marginal agreement |
| Binary ROC-AUC | Ranking area using malicious probabilities, never hard labels |
| Multiclass ROC-AUC | Per-class OvR AUC, macro and support-weighted aggregates |
| Average precision (AP) | Stepwise sum of precision weighted by recall increments; differs from trapezoidal PR area |
| Multiclass AP | Per-class OvR AP, macro and support-weighted aggregates |

Precision, recall and F1 with zero denominator are reported as 0, matching the explicit `zero_division=0` convention. This penalizes undetected classes rather than quietly dropping them. FPR/specificity with no negative records are null. ROC-AUC/AP require both positive and negative examples; otherwise they are null with a reason. Full-class AUC/AP/macro-FPR aggregates are null if any required component is undefined, rather than averaging a favorable subset. Kappa may be undefined in a degenerate single-label case. JSON serializes unavailable nonfinite metrics as `null`; notebook tables may show NaN. Columns specific to binary classification are not applicable to multiclass rows. Actual final splits have every mapped class.

The notebook reports **all** per-class support, precision, recall, F1, FPR, specificity, AUC and AP, plus TP/FP/TN/FN. It keeps binary, macro and weighted columns distinct. Multiclass interpretations separately calculate the fraction of benign rows assigned to any attack category from the benign confusion-matrix row; that operational alarm fraction is not macro OvR FPR.

## Timing

The selected model predicts probabilities over the entire transformed test split in fixed batches of 25,000. One initial batch warms up the estimator. Each of three repeats traverses the entire test set. Each input batch is copied/touched **before** the timer, then `perf_counter` measures `predict_proba` only. The median sum of batch call durations is total model prediction time. Mean time per record is that duration divided by the full test count; throughput is the inverse rate. All repeat totals and the exact test count are saved and displayed.

Data loading, common preprocessing, memory-map copying and model training are excluded. Probability scoring includes estimator validation and probability construction inside the call; it is more than a hard-label lookup. Preprocessing latency is not measured. The report records host/environment information and threads. The result is a batched, host-specific measurement, not single-flow latency or proof of end-to-end real-time capability. Concurrent workload and cache behavior affect timings.

## Visible notebook evidence

The notebook has 12 sections and displays: dataset/split/schema verification; per-target class distributions (counts and percentages); every attempted configuration; ranked validation scores and selected configurations; all required/additional metrics; raw and row-normalized confusion heatmaps for all 24 final models; full classification reports; binary and multiclass OvR ROC/PR curves; per-class recall/F1 comparisons; family/weighting comparisons; search plots; inference-time comparisons; top feature importances; detailed and concise result tables; result-derived interpretations and validation-based recommendations.

Each ROC/PR curve's metrics are calculated from **every test score**. Only display coordinates are thinned to at most 600 points per class to keep the notebook manageable. This can hide fine visual steps but never changes AUC/AP. RF impurity and XGBoost normalized gain importances describe fitted split usage, have different scales/definitions, favor some correlated/cardinality patterns and are not causal/SHAP explanations.

## Reproduce and verify

Use the commands in [MODEL_TRAINING.md](MODEL_TRAINING.md). `scripts/validate_week3.py` reloads every selected artifact, checks feature/target contracts and validation decisions, independently recomputes full-test metrics from model probabilities, compares confusion matrices and numeric metrics, exercises the saved-preprocessor inference entry point, verifies test support and timing counts, and checks notebook execution counts, absence of errors, required sections and saved image outputs. It writes `results/model_evaluation/validation.json`. Routine tests use small synthetic datasets; the large local data are needed only for actual experiment execution and artifact auditing.

All 24 test evaluations follow the frozen selection protocol. An audit re-scores final models to check saved evidence; it never changes candidates, recommendations or thresholds. Cached notebook execution reloads the verified completed run and presents its recorded results; it does not silently pretend to fit new models. The runner refuses design mismatches, so a future experiment needs its own archived protocol/result identity.

## Limits and future use

These are within-benchmark known-category experiments with grouped predictor isolation. They do not demonstrate independent network, capture-time, host or live-traffic generalization. Raw download provenance and some feature units remain unresolved. Conflicting valid source labels were preserved within split groups; extremely small class supports make rare-class metrics unstable. CIC repeated groups create row-distribution shifts between splits. UNSW's retained test/quarantined training distributions differ substantially. Accuracy and ROC ranking can conceal poor hard-decision minority recall, so macro and per-class metrics govern interpretation.

The limited tree budgets and search cover only two capacity levels, and default argmax decisions have no probability calibration or validation threshold tuning. Comparing selected weighted/unweighted groups also compares their independently selected capacities; same-capacity validation rows permit more controlled inspection. No result establishes that weighting universally improves detection. Interpretations report measured changes in recall, macro-F1 and false positives.

The proposed Week 4 held-out attack appears in the current supervised known-class training. A genuinely unseen-attack study therefore requires a separately frozen protocol that removes that category from supervised fitting/tuning, including preprocessing statistics and category fitting, and prevents predictor-group contamination. Reusing these known-class results as unseen-attack evidence would be invalid. Autoencoder fitting, threshold calibration, hybrid integration and cross-dataset evaluation remain future work.
