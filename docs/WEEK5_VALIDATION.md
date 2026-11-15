# Week 5 executed results and validation

Acceptance audit completed at **2026-11-15T14:42:59.011383+00:00**. This report is generated from actual aggregate records; model training was not repeated.

The branch is `Week-5-Hybrid-IDS-and-SHAP-Explainability`, based on Week 4 commit `76cec0c`. Git rejects spaces in the requested title. Commit/push verification is reported at delivery; the report does not predict a future commit hash.

## Accepted evidence

- **97 tests passed**, including 28 Week 5 tests and 69 existing tests. Four expected warnings exercise undefined/single-class metrics. No tests failed or were skipped.

- **13 executed code cells, 73 embedded PNG outputs, 0 error outputs** in a clean kernel. Outputs remain saved. All 73 exported plots were visually inspected using contact sheets.

- Every intended validation/test row was recomputed from current source frames and reloaded frozen models, then checked against component caches and saved per-record Parquet outputs. All 14 decisions/scores, binary/class reports, category analyses and validation selections reproduce.

- All 24 raw source hashes and 24 old tree model weights remain unchanged. Three AE bundles and both earlier executed notebook checksums are preserved. No model retraining or resampling occurred.

- Twelve actual tree-model SHAP records passed feature/channel checks, sampled-source-input verification and independent probability/raw-margin additivity checks. All TN/TP/FP/FN cases were available.

- Three full-test timing repetitions verify complete row counts for both binary and optional-category inference. Timing is observational; prediction/metric equivalence is separately audited.

Notebook SHA-256: `024597a2f0e35d08538bcaa2bde2827d544eee1fac4a4bef6de3101e78eba174`. Machine-readable acceptance: [validation.json](../results/hybrid_ids/validation.json).

## Frozen selections

The primary criterion is validation binary macro-F1. The 46-candidate grid and tie order were declared before Week 5 test scoring. Standalone models are eligible; a fusion win is not imposed. All test comparisons below describe frozen choices and do not revise them.

| Dataset | Selected configuration | Validation macro-F1 | Best fusion configuration | Fusion validation macro-F1 | Frozen UTC |
| --- | --- | --- | --- | --- | --- |
| UNSW-NB15 | {'strategy': 'random_forest'} | 0.929867 | {'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.1, 'boundary': 0.5} | 0.928782 | 2026-11-09T14:51:57.154980+00:00 |
| CICIDS2017 | {'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.25, 'boundary': 0.35} | 0.995204 | {'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.25, 'boundary': 0.35} | 0.995204 | 2026-11-09T14:52:14.376896+00:00 |
| CSE-CIC-IDS2018 | {'strategy': 'confidence_aware', 'rf_weight': 0.5, 'anomaly_weight': 0.1, 'boundary': 0.5} | 0.982041 | {'strategy': 'confidence_aware', 'rf_weight': 0.5, 'anomaly_weight': 0.1, 'boundary': 0.5} | 0.982041 | 2026-11-09T14:53:22.170838+00:00 |

## UNSW-NB15

All **82,332 test records** are evaluated with their natural distribution. Selected rule: `{'strategy': 'random_forest'}`. Against the validation-best standalone `random_forest`, test macro-F1 changes from **0.834756** to **0.834756** (+0.000000); recall changes by +0.000000, FPR by +0.000000.

Verified component references (all models frozen):

| Component | Weighting / normal training rows | Input features | Existing artifact |
| --- | --- | --- | --- |
| rf | balanced | 185 | `models/supervised/unsw_nb15/binary/random_forest/balanced` |
| xgb | balanced | 185 | `models/supervised/unsw_nb15/binary/xgboost/balanced` |
| rf_multiclass | balanced | 185 | `models/supervised/unsw_nb15/multiclass/random_forest/balanced` |
| xgb_multiclass | balanced | 185 | `models/supervised/unsw_nb15/multiclass/xgboost/balanced` |
| autoencoder | 41744 | 56 | `models/anomaly_detection/unsw_nb15` |

### Full-test strategy comparison

P/R/F1 refer to malicious class 1. All rate/score values are fractions; none of these tables selects a rule from test performance.

| Strategy | Accuracy | Precision | Recall | F1 | Macro-F1 | Weighted-F1 | ROC-AUC | Average precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.843997 | 0.787657 | 0.981183 | 0.873834 | 0.834756 | 0.838711 | 0.972249 | 0.979279 |
| xgboost | 0.821588 | 0.763288 | 0.979838 | 0.858112 | 0.808928 | 0.813905 | 0.959281 | 0.968995 |
| autoencoder | 0.492057 | 0.859100 | 0.092672 | 0.167297 | 0.400936 | 0.377292 | 0.740039 | 0.757210 |
| rf_or_ae | 0.840597 | 0.783521 | 0.981735 | 0.871500 | 0.830812 | 0.834929 | 0.971617 | 0.978863 |
| rf_and_ae | 0.495457 | 0.915789 | 0.092120 | 0.167402 | 0.402733 | 0.378918 | 0.859069 | 0.851024 |
| xgb_or_ae | 0.819402 | 0.760621 | 0.980610 | 0.856719 | 0.806260 | 0.811367 | 0.958932 | 0.968802 |
| xgb_and_ae | 0.494243 | 0.897845 | 0.091900 | 0.166733 | 0.401837 | 0.378045 | 0.823456 | 0.817782 |
| vote_tie_benign | 0.849998 | 0.799553 | 0.970992 | 0.876972 | 0.842422 | 0.845919 | 0.968497 | 0.976113 |
| vote_tie_alert | 0.815588 | 0.752881 | 0.990029 | 0.855321 | 0.800545 | 0.806088 | 0.966879 | 0.975534 |
| soft_vote | 0.838046 | 0.779478 | 0.984338 | 0.870011 | 0.827622 | 0.831912 | 0.971655 | 0.978785 |
| soft_or_ae | 0.834754 | 0.775537 | 0.984955 | 0.867791 | 0.823749 | 0.828206 | 0.971046 | 0.978379 |
| soft_and_ae | 0.495324 | 0.915586 | 0.091878 | 0.166997 | 0.402501 | 0.378668 | 0.830673 | 0.827945 |
| majority_three | 0.848516 | 0.797289 | 0.972007 | 0.876021 | 0.840674 | 0.844251 | 0.968191 | 0.975908 |
| confidence_aware | 0.862642 | 0.816499 | 0.968102 | 0.885861 | 0.856712 | 0.859661 | 0.969778 | 0.976374 |

| Strategy | Macro-P | Macro-R | Weighted-P | Weighted-R | FPR | Specificity | FNR | Balanced accuracy | MCC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.877337 | 0.828551 | 0.868262 | 0.843997 | 0.324081 | 0.675919 | 0.018817 | 0.828551 | 0.704200 |
| xgboost | 0.862712 | 0.803770 | 0.852650 | 0.821588 | 0.372297 | 0.627703 | 0.020162 | 0.803770 | 0.663871 |
| autoencoder | 0.663990 | 0.537025 | 0.683735 | 0.492057 | 0.018622 | 0.981378 | 0.907328 | 0.537025 | 0.155843 |
| rf_or_ae | 0.875546 | 0.824705 | 0.866233 | 0.840597 | 0.332324 | 0.667676 | 0.018265 | 0.824705 | 0.698403 |
| rf_and_ae | 0.693301 | 0.540871 | 0.715817 | 0.495457 | 0.010378 | 0.989622 | 0.907880 | 0.540871 | 0.177768 |
| xgb_or_ae | 0.861913 | 0.801251 | 0.851662 | 0.819402 | 0.378108 | 0.621892 | 0.019390 | 0.801251 | 0.660384 |
| xgb_and_ae | 0.683992 | 0.539544 | 0.705634 | 0.494243 | 0.012811 | 0.987189 | 0.908100 | 0.539544 | 0.170597 |
| vote_tie_benign | 0.875675 | 0.836374 | 0.867971 | 0.849998 | 0.298243 | 0.701757 | 0.029008 | 0.836374 | 0.710964 |
| vote_tie_alert | 0.866494 | 0.795947 | 0.854996 | 0.815588 | 0.398135 | 0.601865 | 0.009971 | 0.795947 | 0.658674 |
| soft_vote | 0.875588 | 0.821574 | 0.865861 | 0.838046 | 0.341189 | 0.658811 | 0.015662 | 0.821574 | 0.695066 |
| soft_or_ae | 0.873996 | 0.817843 | 0.864032 | 0.834754 | 0.349270 | 0.650730 | 0.015045 | 0.817843 | 0.689556 |
| soft_and_ae | 0.693166 | 0.540750 | 0.715675 | 0.495324 | 0.010378 | 0.989622 | 0.908122 | 0.540750 | 0.177442 |
| majority_three | 0.875202 | 0.834611 | 0.867317 | 0.848516 | 0.302784 | 0.697216 | 0.027993 | 0.834611 | 0.708652 |
| confidence_aware | 0.882955 | 0.850767 | 0.876229 | 0.862642 | 0.266568 | 0.733432 | 0.031898 | 0.850767 | 0.733016 |

Selected confusion matrix (rows actual, columns predicted; benign then malicious): **[[25009, 11991], [853, 44479]]**. Final normal/suspicious counts: **25,862 / 56,470**.

All group parameters were selected on validation:

| Group | Frozen configuration | Validation macro-F1 |
| --- | --- | --- |
| random_forest | {'strategy': 'random_forest'} | 0.929867 |
| xgboost | {'strategy': 'xgboost'} | 0.922263 |
| autoencoder | {'strategy': 'autoencoder'} | 0.362159 |
| rf_or_ae | {'strategy': 'rf_or_ae'} | 0.927045 |
| rf_and_ae | {'strategy': 'rf_and_ae'} | 0.363299 |
| xgb_or_ae | {'strategy': 'xgb_or_ae'} | 0.919805 |
| xgb_and_ae | {'strategy': 'xgb_and_ae'} | 0.362991 |
| vote_tie_benign | {'strategy': 'vote_tie_benign'} | 0.928539 |
| vote_tie_alert | {'strategy': 'vote_tie_alert'} | 0.923519 |
| soft_vote | {'strategy': 'soft_vote', 'rf_weight': 0.75} | 0.928192 |
| soft_or_ae | {'strategy': 'soft_or_ae', 'rf_weight': 0.75} | 0.925399 |
| soft_and_ae | {'strategy': 'soft_and_ae', 'rf_weight': 0.5} | 0.363335 |
| majority_three | {'strategy': 'majority_three'} | 0.928033 |
| confidence_aware | {'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.1, 'boundary': 0.5} | 0.928782 |

### AE complementarity and category heads

| Fixed comparator | Missed attacks | Misses flagged by AE (OR rescue) | New benign AE alarms under OR | Comparator hits rejected by AE AND |
| --- | --- | --- | --- | --- |
| random_forest | 853 | 25 | 305 | 40303 |
| xgboost | 914 | 35 | 215 | 40252 |
| equal_soft_vote | 777 | 36 | 305 | 40390 |

OR gains above add false alarms; AND discards many supervised hits when AE reconstruction is insensitive to attacks. These are known-category counts, not proof of unknown-attack detection. Equal-soft-vote rescue counts use alpha=.5 as an explicitly fixed diagnostic comparator.

| Preserved category head | Accuracy | Macro-F1 | Weighted-F1 | MCC |
| --- | --- | --- | --- | --- |
| rf_multiclass | 0.656719 | 0.414110 | 0.717867 | 0.593581 |
| xgb_multiclass | 0.641112 | 0.412033 | 0.705602 | 0.580331 |

[Per-category AE/component/selected counts](../results/hybrid_ids/unsw_nb15/category_analysis.csv) include category-head errors flagged by AE. Category predictions remain independent; no AE attack label is fabricated.

### Measured inference cost

Direct selected binary API median: **0.589277 s** over the full test, **7.157 microseconds/record** and **139,716.9 records/s**. With both category heads: **0.904532 s**. Model loading is separately recorded as 0.208549 s and excluded from prediction clocks.

| Measured stage | Median full-test seconds |
| --- | --- |
| supervised_preprocessing_seconds | 0.169627 |
| ae_preprocessing_seconds | 0.130532 |
| rf_seconds | 0.153147 |
| xgb_seconds | 0.056279 |
| ae_forward_seconds | 0.021484 |
| ae_error_seconds | 0.041931 |
| fusion_and_output_seconds | 0.005727 |
| complete_pipeline_seconds | 0.589277 |

| Rule | Diagnostic binary pipeline seconds | Mean seconds/record | Records/s | With categories seconds | Fusion-only seconds |
| --- | --- | --- | --- | --- | --- |
| random_forest | 0.584435 | 0.000007 | 140874.495731 | 0.890745 | 0.000922 |
| xgboost | 0.584299 | 0.000007 | 140907.309443 | 0.890609 | 0.000713 |
| autoencoder | 0.584275 | 0.000007 | 140912.976841 | 0.890585 | 0.000645 |
| rf_or_ae | 0.584323 | 0.000007 | 140901.449592 | 0.890633 | 0.000693 |
| rf_and_ae | 0.584320 | 0.000007 | 140902.269459 | 0.890629 | 0.000699 |
| xgb_or_ae | 0.584295 | 0.000007 | 140908.346422 | 0.890604 | 0.000657 |
| xgb_and_ae | 0.584306 | 0.000007 | 140905.597254 | 0.890616 | 0.000634 |
| vote_tie_benign | 0.584297 | 0.000007 | 140907.719409 | 0.890607 | 0.000637 |
| vote_tie_alert | 0.584272 | 0.000007 | 140913.748607 | 0.890582 | 0.000640 |
| soft_vote | 0.584406 | 0.000007 | 140881.606884 | 0.890715 | 0.000767 |
| soft_or_ae | 0.584414 | 0.000007 | 140879.485516 | 0.890724 | 0.000776 |
| soft_and_ae | 0.584408 | 0.000007 | 140881.076536 | 0.890717 | 0.000749 |
| majority_three | 0.587914 | 0.000007 | 140041.009434 | 0.894223 | 0.004277 |
| confidence_aware | 0.584625 | 0.000007 | 140828.736369 | 0.890935 | 0.000987 |

Three full-test repetitions after warmup. Individual stages exclude preprocessing/loading. Each rule pipeline time sums measured shared preprocessing/three-model stages and its timed decision; optional-category time includes both multiclass heads. The selected predict API is also directly timed end-to-end over every record. Model loading, Parquet I/O/to_pandas, training and SHAP excluded. All signals are computed even for standalone decision rules; these diagnostic interface costs differ from isolated component timing.

[Full metrics, classification reports, timing repetitions and limitations](../results/hybrid_ids/unsw_nb15/evaluation.json).

UNSW keeps RF as the selected rule: forcing the best fusion would contradict the validation criterion. Its selected test FPR is 32.41%, despite high attack recall, so this operating point requires substantial further validation before operational use.

## CICIDS2017

All **419,376 test records** are evaluated with their natural distribution. Selected rule: `{'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.25, 'boundary': 0.35}`. Against the validation-best standalone `random_forest`, test macro-F1 changes from **0.994799** to **0.996175** (+0.001375); recall changes by +0.005121, FPR by +0.000204.

Verified component references (all models frozen):

| Component | Weighting / normal training rows | Input features | Existing artifact |
| --- | --- | --- | --- |
| rf | unweighted | 76 | `models/supervised/cicids2017/binary/random_forest/unweighted` |
| xgb | balanced | 76 | `models/supervised/cicids2017/binary/xgboost/balanced` |
| rf_multiclass | unweighted | 76 | `models/supervised/cicids2017/multiclass/random_forest/unweighted` |
| xgb_multiclass | unweighted | 76 | `models/supervised/cicids2017/multiclass/xgboost/unweighted` |
| autoencoder | 1595305 | 76 | `models/anomaly_detection/cicids2017` |

### Full-test strategy comparison

P/R/F1 refer to malicious class 1. All rate/score values are fractions; none of these tables selects a rule from test performance.

| Strategy | Accuracy | Precision | Recall | F1 | Macro-F1 | Weighted-F1 | ROC-AUC | Average precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.996616 | 0.996029 | 0.987458 | 0.991725 | 0.994799 | 0.996611 | 0.999813 | 0.999308 |
| xgboost | 0.995443 | 0.985034 | 0.992893 | 0.988948 | 0.993039 | 0.995450 | 0.999512 | 0.998052 |
| autoencoder | 0.869890 | 0.911486 | 0.405751 | 0.561533 | 0.742572 | 0.849264 | 0.835885 | 0.666215 |
| rf_or_ae | 0.988538 | 0.957969 | 0.987505 | 0.972512 | 0.982636 | 0.988602 | 0.998993 | 0.996725 |
| rf_and_ae | 0.877969 | 0.999971 | 0.405704 | 0.577221 | 0.752957 | 0.856524 | 0.990742 | 0.964462 |
| xgb_or_ae | 0.987660 | 0.949236 | 0.993009 | 0.970629 | 0.981409 | 0.987762 | 0.999088 | 0.996955 |
| xgb_and_ae | 0.877673 | 0.996605 | 0.405635 | 0.576588 | 0.752549 | 0.856248 | 0.945568 | 0.862705 |
| vote_tie_benign | 0.996247 | 0.997329 | 0.984358 | 0.990801 | 0.994222 | 0.996238 | 0.999776 | 0.999084 |
| vote_tie_alert | 0.995813 | 0.983815 | 0.995994 | 0.989867 | 0.993614 | 0.995822 | 0.999761 | 0.999077 |
| soft_vote | 0.997527 | 0.996603 | 0.991337 | 0.993963 | 0.996204 | 0.997525 | 0.999813 | 0.999293 |
| soft_or_ae | 0.989449 | 0.958643 | 0.991383 | 0.974738 | 0.984035 | 0.989514 | 0.999244 | 0.997424 |
| soft_and_ae | 0.877969 | 0.999971 | 0.405704 | 0.577221 | 0.752957 | 0.856524 | 0.977599 | 0.929970 |
| majority_three | 0.995985 | 0.995923 | 0.984474 | 0.990166 | 0.993821 | 0.995976 | 0.999682 | 0.998806 |
| confidence_aware | 0.997506 | 0.995261 | 0.992579 | 0.993918 | 0.996175 | 0.997505 | 0.999698 | 0.998890 |

| Strategy | Macro-P | Macro-R | Weighted-P | Weighted-R | FPR | Specificity | FNR | Balanced accuracy | MCC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.996398 | 0.993220 | 0.996615 | 0.996616 | 0.001017 | 0.998983 | 0.012542 | 0.993220 | 0.989613 |
| xgboost | 0.991597 | 0.994498 | 0.995465 | 0.995443 | 0.003898 | 0.996102 | 0.007107 | 0.994498 | 0.986090 |
| autoencoder | 0.888596 | 0.697785 | 0.875106 | 0.869890 | 0.010181 | 0.989819 | 0.594249 | 0.697785 | 0.554467 |
| rf_or_ae | 0.977357 | 0.988155 | 0.988783 | 0.988538 | 0.011195 | 0.988805 | 0.012495 | 0.988155 | 0.965451 |
| rf_and_ae | 0.933426 | 0.702851 | 0.894209 | 0.877969 | 0.000003 | 0.999997 | 0.594296 | 0.702851 | 0.593029 |
| xgb_or_ae | 0.973704 | 0.989644 | 0.988124 | 0.987660 | 0.013722 | 0.986278 | 0.006991 | 0.989644 | 0.963216 |
| xgb_and_ae | 0.931716 | 0.702639 | 0.893475 | 0.877673 | 0.000357 | 0.999643 | 0.594365 | 0.702639 | 0.591548 |
| vote_tie_benign | 0.996650 | 0.991838 | 0.996250 | 0.996247 | 0.000681 | 0.999319 | 0.015642 | 0.991838 | 0.988477 |
| vote_tie_alert | 0.991388 | 0.995880 | 0.995851 | 0.995813 | 0.004234 | 0.995766 | 0.004006 | 0.995880 | 0.987258 |
| soft_vote | 0.997184 | 0.995232 | 0.997526 | 0.997527 | 0.000873 | 0.999127 | 0.008663 | 0.995232 | 0.992414 |
| soft_or_ae | 0.978198 | 0.990166 | 0.989723 | 0.989449 | 0.011051 | 0.988949 | 0.008617 | 0.990166 | 0.968290 |
| soft_and_ae | 0.933426 | 0.702851 | 0.894209 | 0.877969 | 0.000003 | 0.999997 | 0.594296 | 0.702851 | 0.593029 |
| majority_three | 0.995962 | 0.991716 | 0.995984 | 0.995985 | 0.001041 | 0.998959 | 0.015526 | 0.991716 | 0.987669 |
| confidence_aware | 0.996672 | 0.995679 | 0.997504 | 0.997506 | 0.001221 | 0.998779 | 0.007421 | 0.995679 | 0.992351 |

Selected confusion matrix (rows actual, columns predicted; benign then malicious): **[[332857, 407], [639, 85473]]**. Final normal/suspicious counts: **333,496 / 85,880**.

All group parameters were selected on validation:

| Group | Frozen configuration | Validation macro-F1 |
| --- | --- | --- |
| random_forest | {'strategy': 'random_forest'} | 0.993338 |
| xgboost | {'strategy': 'xgboost'} | 0.991652 |
| autoencoder | {'strategy': 'autoencoder'} | 0.745654 |
| rf_or_ae | {'strategy': 'rf_or_ae'} | 0.981157 |
| rf_and_ae | {'strategy': 'rf_and_ae'} | 0.756130 |
| xgb_or_ae | {'strategy': 'xgb_or_ae'} | 0.980104 |
| xgb_and_ae | {'strategy': 'xgb_and_ae'} | 0.755614 |
| vote_tie_benign | {'strategy': 'vote_tie_benign'} | 0.993154 |
| vote_tie_alert | {'strategy': 'vote_tie_alert'} | 0.991838 |
| soft_vote | {'strategy': 'soft_vote', 'rf_weight': 0.75} | 0.995180 |
| soft_or_ae | {'strategy': 'soft_or_ae', 'rf_weight': 0.75} | 0.982977 |
| soft_and_ae | {'strategy': 'soft_and_ae', 'rf_weight': 0.75} | 0.756130 |
| majority_three | {'strategy': 'majority_three'} | 0.992635 |
| confidence_aware | {'strategy': 'confidence_aware', 'rf_weight': 0.75, 'anomaly_weight': 0.25, 'boundary': 0.35} | 0.995204 |

### AE complementarity and category heads

| Fixed comparator | Missed attacks | Misses flagged by AE (OR rescue) | New benign AE alarms under OR | Comparator hits rejected by AE AND |
| --- | --- | --- | --- | --- |
| random_forest | 1080 | 4 | 3392 | 50096 |
| xgboost | 612 | 10 | 3274 | 50570 |
| equal_soft_vote | 519 | 6 | 3387 | 50659 |

OR gains above add false alarms; AND discards many supervised hits when AE reconstruction is insensitive to attacks. These are known-category counts, not proof of unknown-attack detection. Equal-soft-vote rescue counts use alpha=.5 as an explicitly fixed diagnostic comparator.

| Preserved category head | Accuracy | Macro-F1 | Weighted-F1 | MCC |
| --- | --- | --- | --- | --- |
| rf_multiclass | 0.997086 | 0.783514 | 0.996841 | 0.991784 |
| xgb_multiclass | 0.991588 | 0.685785 | 0.991377 | 0.976381 |

[Per-category AE/component/selected counts](../results/hybrid_ids/cicids2017/category_analysis.csv) include category-head errors flagged by AE. Category predictions remain independent; no AE attack label is fabricated.

### Measured inference cost

Direct selected binary API median: **2.109296 s** over the full test, **5.030 microseconds/record** and **198,822.7 records/s**. With both category heads: **3.825470 s**. Model loading is separately recorded as 0.087253 s and excluded from prediction clocks.

| Measured stage | Median full-test seconds |
| --- | --- |
| supervised_preprocessing_seconds | 0.269807 |
| ae_preprocessing_seconds | 0.339924 |
| rf_seconds | 0.696337 |
| xgb_seconds | 0.173853 |
| ae_forward_seconds | 0.158846 |
| ae_error_seconds | 0.392785 |
| fusion_and_output_seconds | 0.030736 |
| complete_pipeline_seconds | 2.109296 |

| Rule | Diagnostic binary pipeline seconds | Mean seconds/record | Records/s | With categories seconds | Fusion-only seconds |
| --- | --- | --- | --- | --- | --- |
| random_forest | 2.083183 | 0.000005 | 201315.055210 | 3.756355 | 0.005071 |
| xgboost | 2.082293 | 0.000005 | 201401.061301 | 3.754903 | 0.003620 |
| autoencoder | 2.082136 | 0.000005 | 201416.218593 | 3.754793 | 0.003509 |
| rf_or_ae | 2.082391 | 0.000005 | 201391.544423 | 3.754815 | 0.003532 |
| rf_and_ae | 2.082408 | 0.000005 | 201389.910009 | 3.754895 | 0.003577 |
| xgb_or_ae | 2.082260 | 0.000005 | 201404.282156 | 3.754781 | 0.003498 |
| xgb_and_ae | 2.082197 | 0.000005 | 201410.366273 | 3.754757 | 0.003441 |
| vote_tie_benign | 2.082182 | 0.000005 | 201411.768864 | 3.754732 | 0.003412 |
| vote_tie_alert | 2.082148 | 0.000005 | 201415.106143 | 3.754758 | 0.003331 |
| soft_vote | 2.082746 | 0.000005 | 201357.207963 | 3.755372 | 0.004049 |
| soft_or_ae | 2.082820 | 0.000005 | 201350.082996 | 3.755395 | 0.003980 |
| soft_and_ae | 2.082755 | 0.000005 | 201356.376530 | 3.755210 | 0.003927 |
| majority_three | 2.100703 | 0.000005 | 199636.026606 | 3.774241 | 0.022958 |
| confidence_aware | 2.083927 | 0.000005 | 201243.133757 | 3.756429 | 0.005146 |

Three full-test repetitions after warmup. Individual stages exclude preprocessing/loading. Each rule pipeline time sums measured shared preprocessing/three-model stages and its timed decision; optional-category time includes both multiclass heads. The selected predict API is also directly timed end-to-end over every record. Model loading, Parquet I/O/to_pandas, training and SHAP excluded. All signals are computed even for standalone decision rules; these diagnostic interface costs differ from isolated component timing.

[Full metrics, classification reports, timing repetitions and limitations](../results/hybrid_ids/cicids2017/evaluation.json).

CICIDS2017 fusion improves macro-F1 and recall against the validation-best RF while slightly raising its FPR. A lower FPR is not a universal consequence of fusion.

## CSE-CIC-IDS2018

All **1,424,022 test records** are evaluated with their natural distribution. Selected rule: `{'strategy': 'confidence_aware', 'rf_weight': 0.5, 'anomaly_weight': 0.1, 'boundary': 0.5}`. Against the validation-best standalone `xgboost`, test macro-F1 changes from **0.972560** to **0.976410** (+0.003850); recall changes by +0.008614, FPR by -0.000840.

Verified component references (all models frozen):

| Component | Weighting / normal training rows | Input features | Existing artifact |
| --- | --- | --- | --- |
| rf | unweighted | 79 | `models/supervised/cse_cic_ids2018/binary/random_forest/unweighted` |
| xgb | unweighted | 79 | `models/supervised/cse_cic_ids2018/binary/xgboost/unweighted` |
| rf_multiclass | unweighted | 79 | `models/supervised/cse_cic_ids2018/multiclass/random_forest/unweighted` |
| xgb_multiclass | balanced | 79 | `models/supervised/cse_cic_ids2018/multiclass/xgboost/balanced` |
| autoencoder | 4174617 | 79 | `models/anomaly_detection/cse_cic_ids2018` |

### Full-test strategy comparison

P/R/F1 refer to malicious class 1. All rate/score values are fractions; none of these tables selects a rule from test performance.

| Strategy | Accuracy | Precision | Recall | F1 | Macro-F1 | Weighted-F1 | ROC-AUC | Average precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.979311 | 0.981462 | 0.938942 | 0.959731 | 0.972906 | 0.979162 | 0.991217 | 0.985270 |
| xgboost | 0.979192 | 0.991753 | 0.928474 | 0.959071 | 0.972560 | 0.978966 | 0.987608 | 0.980000 |
| autoencoder | 0.737853 | 0.511505 | 0.035790 | 0.066899 | 0.457202 | 0.642542 | 0.827798 | 0.553539 |
| rf_or_ae | 0.971356 | 0.947984 | 0.942630 | 0.945300 | 0.962949 | 0.971330 | 0.985039 | 0.978347 |
| rf_and_ae | 0.745809 | 0.994037 | 0.032102 | 0.062195 | 0.457587 | 0.645343 | 0.939664 | 0.862770 |
| xgb_or_ae | 0.971447 | 0.957170 | 0.933004 | 0.944933 | 0.962830 | 0.971328 | 0.982590 | 0.975036 |
| xgb_and_ae | 0.745598 | 0.995147 | 0.031259 | 0.060615 | 0.456746 | 0.644853 | 0.914678 | 0.837727 |
| vote_tie_benign | 0.980320 | 0.997331 | 0.927530 | 0.961165 | 0.973993 | 0.980084 | 0.990575 | 0.983904 |
| vote_tie_alert | 0.978184 | 0.976140 | 0.939886 | 0.957670 | 0.971487 | 0.978049 | 0.989617 | 0.983390 |
| soft_vote | 0.981134 | 0.989857 | 0.937757 | 0.963103 | 0.975215 | 0.980966 | 0.990671 | 0.984708 |
| soft_or_ae | 0.973194 | 0.955665 | 0.941592 | 0.948576 | 0.965224 | 0.973130 | 0.984807 | 0.977918 |
| soft_and_ae | 0.745808 | 0.996421 | 0.032022 | 0.062049 | 0.457516 | 0.645307 | 0.931740 | 0.854576 |
| majority_three | 0.980487 | 0.997005 | 0.928474 | 0.961520 | 0.974225 | 0.980258 | 0.989629 | 0.983107 |
| confidence_aware | 0.982073 | 0.994310 | 0.937088 | 0.964852 | 0.976410 | 0.981899 | 0.989384 | 0.983428 |

| Strategy | Macro-P | Macro-R | Weighted-P | Weighted-R | FPR | Specificity | FNR | Balanced accuracy | MCC |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | 0.980026 | 0.966314 | 0.979344 | 0.979311 | 0.006315 | 0.993685 | 0.061058 | 0.966314 | 0.946240 |
| xgboost | 0.983425 | 0.962862 | 0.979471 | 0.979192 | 0.002749 | 0.997251 | 0.071526 | 0.962862 | 0.946064 |
| autoencoder | 0.626797 | 0.511810 | 0.681545 | 0.737853 | 0.012170 | 0.987830 | 0.964210 | 0.511810 | 0.077394 |
| rf_or_ae | 0.963799 | 0.962107 | 0.971309 | 0.971356 | 0.018416 | 0.981584 | 0.057370 | 0.962107 | 0.925904 |
| rf_and_ae | 0.868862 | 0.516017 | 0.809421 | 0.745809 | 0.000069 | 0.999931 | 0.967898 | 0.516017 | 0.153726 |
| xgb_or_ae | 0.966764 | 0.959070 | 0.971320 | 0.971447 | 0.014865 | 0.985135 | 0.066996 | 0.959070 | 0.925802 |
| xgb_and_ae | 0.869335 | 0.515602 | 0.809592 | 0.745598 | 0.000054 | 0.999946 | 0.968741 | 0.515602 | 0.151823 |
| vote_tie_benign | 0.986077 | 0.963323 | 0.980733 | 0.980320 | 0.000884 | 0.999116 | 0.072470 | 0.963323 | 0.949128 |
| vote_tie_alert | 0.977508 | 0.965853 | 0.978157 | 0.978184 | 0.008180 | 0.991820 | 0.060114 | 0.965853 | 0.943288 |
| soft_vote | 0.984051 | 0.967168 | 0.981294 | 0.981134 | 0.003422 | 0.996578 | 0.062243 | 0.967168 | 0.951069 |
| soft_or_ae | 0.967488 | 0.963019 | 0.973103 | 0.973194 | 0.015554 | 0.984446 | 0.058408 | 0.963019 | 0.930497 |
| soft_and_ae | 0.870048 | 0.515990 | 0.810039 | 0.745808 | 0.000041 | 0.999959 | 0.967978 | 0.515990 | 0.153846 |
| majority_three | 0.986073 | 0.963740 | 0.980882 | 0.980487 | 0.000993 | 0.999007 | 0.071526 | 0.963740 | 0.949550 |
| confidence_aware | 0.986180 | 0.967589 | 0.982319 | 0.982073 | 0.001909 | 0.998091 | 0.062912 | 0.967589 | 0.953588 |

Selected confusion matrix (rows actual, columns predicted; benign then malicious): **[[1048112, 2005], [23523, 350382]]**. Final normal/suspicious counts: **1,071,635 / 352,387**.

All group parameters were selected on validation:

| Group | Frozen configuration | Validation macro-F1 |
| --- | --- | --- |
| random_forest | {'strategy': 'random_forest'} | 0.979177 |
| xgboost | {'strategy': 'xgboost'} | 0.979748 |
| autoencoder | {'strategy': 'autoencoder'} | 0.632513 |
| rf_or_ae | {'strategy': 'rf_or_ae'} | 0.972448 |
| rf_and_ae | {'strategy': 'rf_and_ae'} | 0.637507 |
| xgb_or_ae | {'strategy': 'xgb_or_ae'} | 0.973229 |
| xgb_and_ae | {'strategy': 'xgb_and_ae'} | 0.637045 |
| vote_tie_benign | {'strategy': 'vote_tie_benign'} | 0.981025 |
| vote_tie_alert | {'strategy': 'vote_tie_alert'} | 0.977906 |
| soft_vote | {'strategy': 'soft_vote', 'rf_weight': 0.5} | 0.980996 |
| soft_or_ae | {'strategy': 'soft_or_ae', 'rf_weight': 0.5} | 0.974251 |
| soft_and_ae | {'strategy': 'soft_and_ae', 'rf_weight': 0.75} | 0.637493 |
| majority_three | {'strategy': 'majority_three'} | 0.981199 |
| confidence_aware | {'strategy': 'confidence_aware', 'rf_weight': 0.5, 'anomaly_weight': 0.1, 'boundary': 0.5} | 0.982041 |

### AE complementarity and category heads

| Fixed comparator | Missed attacks | Misses flagged by AE (OR rescue) | New benign AE alarms under OR | Comparator hits rejected by AE AND |
| --- | --- | --- | --- | --- |
| random_forest | 22830 | 1379 | 12708 | 339072 |
| xgboost | 26744 | 1694 | 12723 | 335473 |
| equal_soft_vote | 23273 | 1434 | 12740 | 338684 |

OR gains above add false alarms; AND discards many supervised hits when AE reconstruction is insensitive to attacks. These are known-category counts, not proof of unknown-attack detection. Equal-soft-vote rescue counts use alpha=.5 as an explicitly fixed diagnostic comparator.

| Preserved category head | Accuracy | Macro-F1 | Weighted-F1 | MCC |
| --- | --- | --- | --- | --- |
| rf_multiclass | 0.978504 | 0.758698 | 0.970474 | 0.951143 |
| xgb_multiclass | 0.695111 | 0.641968 | 0.790617 | 0.630696 |

[Per-category AE/component/selected counts](../results/hybrid_ids/cse_cic_ids2018/category_analysis.csv) include category-head errors flagged by AE. Category predictions remain independent; no AE attack label is fabricated.

### Measured inference cost

Direct selected binary API median: **11.229467 s** over the full test, **7.886 microseconds/record** and **126,811.2 records/s**. With both category heads: **18.029994 s**. Model loading is separately recorded as 0.163654 s and excluded from prediction clocks.

| Measured stage | Median full-test seconds |
| --- | --- |
| supervised_preprocessing_seconds | 2.290131 |
| ae_preprocessing_seconds | 2.765955 |
| rf_seconds | 2.478236 |
| xgb_seconds | 0.713604 |
| ae_forward_seconds | 0.758717 |
| ae_error_seconds | 1.550333 |
| fusion_and_output_seconds | 0.133129 |
| complete_pipeline_seconds | 11.229467 |

| Rule | Diagnostic binary pipeline seconds | Mean seconds/record | Records/s | With categories seconds | Fusion-only seconds |
| --- | --- | --- | --- | --- | --- |
| random_forest | 11.114526 | 0.000008 | 128122.605105 | 17.736120 | 0.018188 |
| xgboost | 11.110109 | 0.000008 | 128173.542279 | 17.731704 | 0.013771 |
| autoencoder | 11.109296 | 0.000008 | 128182.923423 | 17.730890 | 0.012958 |
| rf_or_ae | 11.110212 | 0.000008 | 128172.347092 | 17.731807 | 0.013875 |
| rf_and_ae | 11.109893 | 0.000008 | 128176.028477 | 17.731488 | 0.013556 |
| xgb_or_ae | 11.109630 | 0.000008 | 128179.065116 | 17.731225 | 0.013293 |
| xgb_and_ae | 11.110139 | 0.000008 | 128173.199641 | 17.731733 | 0.013801 |
| vote_tie_benign | 11.109055 | 0.000008 | 128185.696148 | 17.730650 | 0.012718 |
| vote_tie_alert | 11.109233 | 0.000008 | 128183.648036 | 17.730828 | 0.012895 |
| soft_vote | 11.111581 | 0.000008 | 128156.564872 | 17.733175 | 0.015243 |
| soft_or_ae | 11.111317 | 0.000008 | 128159.604049 | 17.732912 | 0.014980 |
| soft_and_ae | 11.111508 | 0.000008 | 128157.398757 | 17.733103 | 0.015171 |
| majority_three | 11.188274 | 0.000008 | 127278.081580 | 17.809868 | 0.091936 |
| confidence_aware | 11.116361 | 0.000008 | 128101.459106 | 17.737955 | 0.020023 |

Three full-test repetitions after warmup. Individual stages exclude preprocessing/loading. Each rule pipeline time sums measured shared preprocessing/three-model stages and its timed decision; optional-category time includes both multiclass heads. The selected predict API is also directly timed end-to-end over every record. Model loading, Parquet I/O/to_pandas, training and SHAP excluded. All signals are computed even for standalone decision rules; these diagnostic interface costs differ from isolated component timing.

[Full metrics, classification reports, timing repetitions and limitations](../results/hybrid_ids/cse_cic_ids2018/evaluation.json).

CSE-CIC-IDS2018 fusion improves macro-F1 against the validation-best XGBoost and lowers its FPR while increasing recall. Relative to RF, it lowers FPR but slightly lowers recall; aggregate improvement still has a missed-attack trade-off.

## SHAP findings and cost

Binary explanations are interventional TreeExplainer malicious-class probability contributions, with 32 training background rows and 128 uniform validation rows plus first validation TN/TP/FP/FN cases per model. Multiclass explanations use 16 validation rows plus one predicted-class local case and tree-path-dependent class outputs. All 12 records used the intended mode without fallback.

| Dataset | Model/target | Output units | Top three mean absolute SHAP features | Max absolute additivity error | Explanation seconds |
| --- | --- | --- | --- | --- | --- |
| UNSW-NB15 | rf | probability | ackdat, synack, state_INT | 3.96739339e-08 | 0.309312 |
| UNSW-NB15 | xgb | probability | dload, ackdat, sloss | 7.28875629e-08 | 0.027198 |
| UNSW-NB15 | rf_multiclass | probability | sbytes, ct_src_dport_ltm, dmean | 7.23865412e-14 | 0.237311 |
| UNSW-NB15 | xgb_multiclass | raw_margin | sbytes, ct_src_dport_ltm, smean | 7.05997081e-07 | 0.035965 |
| CICIDS2017 | rf | probability | init_win_bytes_backward, bwd_packet_length_std, bwd_packet_length_mean | 5.2347952e-08 | 0.347977 |
| CICIDS2017 | xgb | probability | init_win_bytes_backward, average_packet_size, bwd_packet_length_min | 1.04529538e-07 | 0.024426 |
| CICIDS2017 | rf_multiclass | probability | packet_length_variance, total_length_of_fwd_packets, average_packet_size | 3.21964677e-15 | 0.157361 |
| CICIDS2017 | xgb_multiclass | raw_margin | min_seg_size_forward, flow_duration, bwd_header_length | 0.000193912536 | 0.048365 |
| CSE-CIC-IDS2018 | rf | probability | fwd_seg_size_min, init_fwd_win_byts, totlen_fwd_pkts | 4.19948697e-08 | 0.685608 |
| CSE-CIC-IDS2018 | xgb | probability | fwd_pkt_len_max, init_fwd_win_byts, fwd_seg_size_min | 6.90435609e-08 | 0.034473 |
| CSE-CIC-IDS2018 | rf_multiclass | probability | init_fwd_win_byts, fwd_seg_size_min, subflow_fwd_byts | 1.55431223e-15 | 0.526607 |
| CSE-CIC-IDS2018 | xgb_multiclass | raw_margin | init_fwd_win_byts, fwd_seg_size_min, fwd_header_len | 6.16892066e-07 | 0.049164 |

Total recorded explainer calculation time: **2.484 s**, excluding plot rendering. Exact per-model timings are offline sample costs, not per-request service benchmarks.

The notebook contains exact signed local contributions and prose for benign, malicious, false-positive and false-negative validation cases. Red/positive raises the explained output; blue/negative lowers it. A feature can have different signed effects in different rows. Feature rankings differ across models/datasets and cannot be combined into a common schema. RF probability units and XGBoost multiclass margin units are explicitly separate. See [methodology and interpretation](SHAP_EXPLAINABILITY.md).

## Saved visual evidence and artifact paths

- 1 architecture figure; 6 grids covering raw and normalized binary confusion matrices for every strategy; 6 multiclass confusion matrices.

- 12 strategy performance/ranking/FPR-versus-recall/timing figures (four per dataset).

- 12 binary SHAP global summary/beeswarm/bar figures, 24 binary local waterfalls, 6 multiclass importance bars and 6 predicted-class local waterfalls.

- Complete metric, classification-report, validation-grid, category-complementarity, timing, signed-SHAP and consolidated comparison tables remain embedded in the notebook.

The primary notebook is [06_hybrid_ids_and_shap_explainability.ipynb](../notebooks/06_hybrid_ids_and_shap_explainability.ipynb). [summary.csv](../results/hybrid_ids/summary.csv) contains 42 independent strategy results. Local reloadable configurations are `models/hybrid_ids/{unsw_nb15,cicids2017,cse_cic_ids2018}/configuration.json`; safe copies are under `results/hybrid_ids/<dataset>/pipeline_configuration.json`. Local prediction Parquet and actual SHAP NPZ arrays remain ignored. Existing component files are referenced without copying their weights. No external artifact store is configured.

Reproduce with [HYBRID_IDS.md](HYBRID_IDS.md). Code: `src/hybrid_ids/`. Tests: `test_hybrid_fusion.py`, `test_hybrid_pipeline.py`, `test_hybrid_metrics.py`, `test_explainability.py`. The README, original eight-week timeline and source/test guides describe the verified Week 5 deliverables and Week 6 entry point.

## Incomplete experiments, limitations and Week 6

No required Week 5 dataset experiment was replaced by a subset. SHAP uses the declared small samples; performance evaluation uses full natural validation/test populations. CPU execution and bounded sequential batches avoided the prior CUDA paging failure. Optional AE explanations are deferred.

The Week 3 known-category models include the proposed Bot/Exploits holdout categories. A separately frozen supervised exclusion/refit comparison is still pending. These reused benchmark tests, correlated capture splits, source conflicts, rare classes, uncertain variant provenance/units and repeated validation use limit generalization claims. Uncalibrated scores are not risk probabilities; SHAP is associative rather than causal. No cross-dataset, new blind external, unseen-attack or live-network superiority claim is made.

Week 6 priorities: validate request/response schemas around dataset-specific cleaned features, establish trusted model provisioning and startup loading, bound batches and errors, preserve component/category/SHAP output units, and integration-test the inference adapter before database/dashboard workflows. FastAPI, PostgreSQL, React, authentication, capture/extraction and deployment remain unimplemented as requested.
