# Week 4 executed validation and findings

User-facing execution record: 2026-11-09 (Asia/Karachi). Branch `Week-4-Autoencoder-Anomaly-Detection`, based on Week 3 commit `3423a83`. Git rejects spaces in branch names. All numbers below come from the completed CPU experiments and their independent audit; the interrupted CUDA development run is excluded.

All three independent normal-only experiments are complete: six full eligible-population candidate fits, three selected/reloaded bundles, full natural validation/test predictions, five frozen threshold methods per dataset, and 69 passing synthetic tests. The primary notebook has 14 executed code cells, 31 embedded PNG plots and zero error outputs. No outputs were cleared.

## Training and validation

Adam, learning rate 0.001, batch 8,192, seed 42, two CPU threads, MSE, ReLU hidden layers and linear output. Epoch limit 30; early stopping patience five/min-delta 1e-5; lowest benign-validation MSE selects architecture and checkpoint. Every eligible benign training row is used once per epoch, without replacement.

| Dataset | Benign train | Benign validation | Dimensions | Epochs / best | Checkpoint train MSE | Best val MSE | Selected fit s | All search s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| unsw_nb15 | 41744 | 10381 | 56-48-32-16-32-48-56 | 30 / 30 | 0.231039 | 0.229308 | 1.76652 | 3.54924 |
| cicids2017 | 1595305 | 343653 | 76-64-32-16-32-64-76 | 30 / 27 | 0.0313246 | 0.0300187 | 80.437 | 147.669 |
| cse_cic_ids2018 | 4174617 | 1028823 | 79-64-32-16-32-64-79 | 26 / 21 | 0.028114 | 0.0196399 | 203.528 | 358.903 |

Both full candidate histories are retained in the notebook and `results/anomaly_detection/<dataset>/training_history.json`. Train-history loss is online during updates; checkpoint training MSE is a separate final full-normal diagnostic. An epoch-limit minimum does not establish convergence or an optimal architecture.

## Primary thresholds and full test metrics

Primary strategy is predeclared benign-validation P99 with linear interpolation, predicting anomalous only when MSE > T. All architecture/epoch and threshold choices are frozen before test scoring.

| Dataset | Threshold | Calibration benign N | Validation FPR | Test N | Accuracy | Precision | Detection recall | Anomalous F1 | Macro F1 | Weighted F1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| unsw_nb15 | 2.81184 | 10381 | 0.00992197 | 82332 | 0.492057 | 0.8591 | 0.0926718 | 0.167297 | 0.400936 | 0.377292 |
| cicids2017 | 0.382305 | 343653 | 0.0100014 | 419376 | 0.86989 | 0.911486 | 0.405751 | 0.561533 | 0.742572 | 0.849264 |
| cse_cic_ids2018 | 0.206591 | 1028823 | 0.0100007 | 1424022 | 0.737853 | 0.511505 | 0.0357898 | 0.0668988 | 0.457202 | 0.642542 |

| Dataset | fpr | specificity | roc_auc | average_precision | balanced_accuracy | mcc | cohen_kappa |
| --- | --- | --- | --- | --- | --- | --- | --- |
| unsw_nb15 | 0.0186216 | 0.981378 | 0.740039 | 0.75721 | 0.537025 | 0.155843 | 0.0672909 |
| cicids2017 | 0.0101811 | 0.989819 | 0.835885 | 0.666215 | 0.697785 | 0.554467 | 0.498035 |
| cse_cic_ids2018 | 0.0121701 | 0.98783 | 0.827798 | 0.553539 | 0.51181 | 0.0773941 | 0.0337156 |

All precision/recall/F1 values above refer to anomalous class 1 unless labeled macro/weighted. Normal-class metrics, full reports/support, raw/normalized confusion matrices and every supported additional metric appear in saved notebook output. AUC/AP use continuous reconstruction errors from every test record. AP is stepwise average precision.

## Validation threshold comparison

### unsw_nb15

| Method | Threshold | Primary | Attack validation labels | Val fpr | Val recall | Val precision | Val f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| percentile_95 | 0.883349 | False | False | 0.0499952 | 0.236201 | 0.869204 | 0.371459 |
| percentile_97.5 | 0.944288 | False | False | 0.0250458 | 0.234351 | 0.929386 | 0.374316 |
| percentile_99 | 2.81184 | True | False | 0.00992197 | 0.0669771 | 0.904718 | 0.124721 |
| mean_plus_3std | 3.38294 | False | False | 0.0083807 | 0.0365018 | 0.859677 | 0.0700302 |
| labeled_validation_max_anomaly_f1 | 0.0509602 | False | True | 0.628841 | 0.884947 | 0.66437 | 0.758957 |

### cicids2017

| Method | Threshold | Primary | Attack validation labels | Val fpr | Val recall | Val precision | Val f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| percentile_95 | 0.102311 | False | False | 0.050001 | 0.462105 | 0.698692 | 0.556289 |
| percentile_97.5 | 0.202525 | False | False | 0.025002 | 0.427695 | 0.81104 | 0.560052 |
| percentile_99 | 0.382305 | True | False | 0.0100014 | 0.409684 | 0.911331 | 0.565259 |
| mean_plus_3std | 1.63164 | False | False | 0.000936992 | 0.228913 | 0.983948 | 0.371416 |
| labeled_validation_max_anomaly_f1 | 0.337049 | False | True | 0.0126494 | 0.418939 | 0.892587 | 0.570236 |

### cse_cic_ids2018

| Method | Threshold | Primary | Attack validation labels | Val fpr | Val recall | Val precision | Val f1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| percentile_95 | 0.0616604 | False | False | 0.0500008 | 0.368878 | 0.797306 | 0.504395 |
| percentile_97.5 | 0.107704 | False | False | 0.0250004 | 0.337386 | 0.877982 | 0.487455 |
| percentile_99 | 0.206591 | True | False | 0.0100007 | 0.279837 | 0.937184 | 0.430984 |
| mean_plus_3std | 3.30288 | False | False | 0.000276044 | 0.000685436 | 0.569697 | 0.00136922 |
| labeled_validation_max_anomaly_f1 | 0.00756233 | False | True | 0.228113 | 0.914401 | 0.681255 | 0.780795 |

Mean + 3 population std is descriptive; the displayed skew/kurtosis do not justify assuming Gaussian reconstruction errors. The secondary maximum anomalous-F1 threshold explicitly uses labeled validation attacks. No test result promotes an alternative over the primary normal-only P99 baseline. Reused benign validation for early stopping/selection/calibration can make nominal FPR optimistic.

## Attack-category detection

These are detected/missed counts of a binary anomaly model, not predicted attack types. Full category tables, including benign false alarms, and category error distributions appear in the notebook.

| Dataset | Category | Support | Detected | Missed | Detection rate |
| --- | --- | --- | --- | --- | --- |
| unsw_nb15 | Analysis | 677 | 15 | 662 | 0.0221566 |
| unsw_nb15 | Backdoor | 583 | 10 | 573 | 0.0171527 |
| unsw_nb15 | DoS | 4089 | 145 | 3944 | 0.035461 |
| unsw_nb15 | Exploits | 11132 | 316 | 10816 | 0.0283866 |
| unsw_nb15 | Fuzzers | 6062 | 188 | 5874 | 0.0310129 |
| unsw_nb15 | Generic | 18871 | 3466 | 15405 | 0.183668 |
| unsw_nb15 | Reconnaissance | 3496 | 53 | 3443 | 0.0151602 |
| unsw_nb15 | Shellcode | 378 | 8 | 370 | 0.021164 |
| unsw_nb15 | Worms | 44 | 0 | 44 | 0 |
| cicids2017 | Bot | 319 | 6 | 313 | 0.0188088 |
| cicids2017 | DDoS | 19203 | 11169 | 8034 | 0.581628 |
| cicids2017 | DoS GoldenEye | 1543 | 832 | 711 | 0.539209 |
| cicids2017 | DoS Hulk | 36437 | 22175 | 14262 | 0.608585 |
| cicids2017 | DoS Slowhttptest | 802 | 269 | 533 | 0.335411 |
| cicids2017 | DoS slowloris | 857 | 470 | 387 | 0.548425 |
| cicids2017 | FTP-Patator | 1029 | 4 | 1025 | 0.00388727 |
| cicids2017 | Heartbleed | 2 | 2 | 0 | 1 |
| cicids2017 | Infiltration | 6 | 4 | 2 | 0.666667 |
| cicids2017 | PortScan | 24798 | 7 | 24791 | 0.000282281 |
| cicids2017 | SSH-Patator | 786 | 0 | 786 | 0 |
| cicids2017 | Web Attack - Brute Force | 228 | 0 | 228 | 0 |
| cicids2017 | Web Attack - SQL Injection | 4 | 0 | 4 | 0 |
| cicids2017 | Web Attack - XSS | 98 | 2 | 96 | 0.0204082 |
| cse_cic_ids2018 | Bot | 49755 | 128 | 49627 | 0.00257261 |
| cse_cic_ids2018 | Brute Force -Web | 90 | 17 | 73 | 0.188889 |
| cse_cic_ids2018 | Brute Force -XSS | 35 | 14 | 21 | 0.4 |
| cse_cic_ids2018 | DDOS attack-HOIC | 101268 | 0 | 101268 | 0 |
| cse_cic_ids2018 | DDOS attack-LOIC-UDP | 260 | 260 | 0 | 1 |
| cse_cic_ids2018 | DDoS attacks-LOIC-HTTP | 86432 | 117 | 86315 | 0.00135367 |
| cse_cic_ids2018 | DoS attacks-GoldenEye | 6227 | 248 | 5979 | 0.0398266 |
| cse_cic_ids2018 | DoS attacks-Hulk | 68980 | 300 | 68680 | 0.00434909 |
| cse_cic_ids2018 | DoS attacks-SlowHTTPTest | 5875 | 5328 | 547 | 0.906894 |
| cse_cic_ids2018 | DoS attacks-Slowloris | 1518 | 1122 | 396 | 0.73913 |
| cse_cic_ids2018 | FTP-BruteForce | 6101 | 4340 | 1761 | 0.711359 |
| cse_cic_ids2018 | Infiltration | 23311 | 1505 | 21806 | 0.0645618 |
| cse_cic_ids2018 | SQL Injection | 12 | 0 | 12 | 0 |
| cse_cic_ids2018 | SSH-Bruteforce | 24041 | 3 | 24038 | 0.000124787 |

## Measured inference and resources

| Dataset | Model-only total s | Mean microseconds / row | Records / second | Test records |
| --- | --- | --- | --- | --- |
| unsw_nb15 | 0.0177216 | 0.215246 | 4.64586e+06 | 82332 |
| cicids2017 | 0.121508 | 0.289735 | 3.45142e+06 | 419376 |
| cse_cic_ids2018 | 0.455788 | 0.320071 | 3.12431e+06 | 1424022 |

Timing is the median of three summed full-test forward passes after warmup, batch size 16,384. Copies, preprocessing, loading, reconstruction-error aggregation and thresholding are excluded. This is model-only throughput, not end-to-end IDS latency. Per-run CPU, RAM/disk context and pinned versions are stored with results.

Final runs use PyTorch 2.9.1+cpu, Python 3.12.15 and two CPU threads. Initial CUDA execution on the detected 6 GB RTX 3060 completed only a development UNSW run. RAM allocation and Windows paging-file errors prevented continuation; the laptop crashed. The CPU switch, smaller single-threaded Arrow batches and memory-map caches allowed complete final experiments. Development outputs remain archived under ignored `tmp/week4_gpu_development/`; they are not mixed into these final metrics.

## Audit, artifacts and notebook

- Verified all 24 original source hashes unchanged, current Week 2 split/preprocessor identities, all 24 Week 3 model checksums and the original Week 3 executed-notebook checksum.
- Independently transformed every cached training/validation/test row from the processed sources, checked target/feature order, and independently verified the benign-only fitting statistics.
- Reloaded all three final bundles; rescored every validation/test record; matched source IDs/labels, saved errors/decisions, all primary/alternative test metrics and category counts; recalculated thresholds from validation only.
- Full synthetic suite: **69 passed, 0 failed, 0 errors, 0 skipped**. Aggregate evidence: `results/anomaly_detection/test_validation.json`.
- Notebook: `notebooks/05_autoencoder_anomaly_detection.ipynb`; **14 executed code cells, 31 saved PNG outputs, zero errors**; checksum in `results/anomaly_detection/validation.json`.
- Figures: natural class distributions; all candidate train/validation loss curves; benign/attack error histograms with frozen threshold lines; category error boxes; ROC and precision-recall; raw and normalized confusion heatmaps; attack-category detection; independent dataset metric and inference-time comparisons.
- Tables: original label mappings, split/category distributions, complete feature order/exclusions/vocabularies, architecture/configuration, all epoch histories, error statistics, five-method validation/test threshold comparisons, full prediction accounting plus illustrative scores, every required metric/classification report, consolidated results and Week 5 artifact paths.
- Local bundles: `models/anomaly_detection/<dataset>/{model.pt,preprocessing.joblib,metadata.json}`; candidate checkpoints/history in `candidates/`; every per-record validation/test prediction in adjacent Parquet files. Model/data/preprocessor binaries remain ignored under existing policy.
- Tracked aggregates: `results/anomaly_detection/summary.csv`, per-dataset `evaluation.json`, `verification.json`, `selection.json`, `thresholds.json`, `training_history.json`, `attack_category_detection.csv`; independent acceptance evidence in `validation.json`.
- Source: `src/anomaly_detection/`; frozen design: `configs/autoencoder.json`; workflow: [AUTOENCODER_ANOMALY_DETECTION.md](AUTOENCODER_ANOMALY_DETECTION.md). No external artifact store is configured; current local bundles are usable and fresh clones must reproduce them.

## Evidence-supported findings and Week 5

- **unsw_nb15**: at the fixed P99 threshold, detection recall 9.27%, FPR 1.86% and macro-F1 0.4009. Highest category detection: Generic (18.37%); lowest: Worms (0.00%, support 44).
- **cicids2017**: at the fixed P99 threshold, detection recall 40.58%, FPR 1.02% and macro-F1 0.7426. Highest category detection: Heartbleed (100.00%); lowest: SSH-Patator (0.00%, support 786).
- **cse_cic_ids2018**: at the fixed P99 threshold, detection recall 3.58%, FPR 1.22% and macro-F1 0.4572. Highest category detection: DDOS attack-LOIC-UDP (100.00%); lowest: DDOS attack-HOIC (0.00%, support 101,268).

CSE-CIC-IDS2018 primary-threshold recall drops from 27.98% on validation to 3.58% on test. Its natural attack mixture changes substantially: FTP-BruteForce support is 93,395 validation versus 6,101 test; DoS attacks-SlowHTTPTest is 67,434 versus 5,875. Their test detection rates are 71.14% and 90.69%. These relatively detectable categories occupy much less of the test attack population. Mixture and within-category score changes can both affect recall; this observation alone does not establish normal-model overfitting or justify test-based recalibration.

Reconstruction is an imperfect maliciousness score. Interpret weak recall, false alarms and category failures alongside prevalence and supports rather than calling a low reconstruction loss successful intrusion detection. Heavy tails/outliers, unknown-category encoding, scarce attack supports, source-label conflicts and absent time/host independence remain limitations.

The requested three-dataset normal-only baseline, notebook, artifacts and audits are complete. No final dataset experiment or supported metric is omitted. Comparative unseen-attack testing remains pending: existing Week 3 supervised models saw the proposed Bot/Exploits holdouts and need a separately frozen, group-aware exclusion/refit protocol before an unseen-attack claim. Cross-dataset evaluation is deferred. No hybrid, SHAP, API, dashboard, database or live capture was implemented.

Week 5 priorities: compare hybrid fusion with standalone baselines under explicit false-alarm/detection costs; preserve dataset-specific transformations and frozen thresholds; define conflict handling and score semantics; evaluate classifier explanations separately from anomaly explanations.
