# Week 3 executed validation and findings

Execution date: 2026-10-25 (Asia/Karachi project date). Branch: `Week-3-Supervised-ML-Models`, based on completed Week 2 commit `e919fe9`. The requested branch title contains spaces, which Git rejects. Week 2 work was preserved, no preprocessing was rerun, and default-branch history was not rewritten.

## Verified completion

- Inspected the proposal, Week 1/2 documentation, clean Git state, remote, all three datasets, manifests, schemas, label maps, original fitted preprocessing artifacts and resources.
- Rechecked every active split and supervised preprocessor checksum against Week 2. Scanned all current targets/split markers, verified exact saved mappings, class support, feature schema/order and training fitting population. Byte identity preserves Week 2's independently validated group isolation evidence.
- Ran 48 full-training-population candidate fits and retained 24 family/weighting winners across all six dataset/task combinations. No experiments were blocked and no rows were resampled. The fixed limited search used only validation macro-F1; the four group selections for each task preceded test evaluation.
- Evaluated full held-out tests: UNSW 82,332 rows, CIC2017 419,376 rows, CIC2018 1,424,022 rows per final model. Binary and multiclass were trained independently. No cross-dataset evaluation occurred.
- Saved and reloaded all selected model artifacts, target maps, feature order, split/preprocessor references and checksums, versions, training/validation/test records and inference timings.
- Independently re-scored every selected model over its full test split during artifact auditing and matched confusion matrices and all numeric saved metrics. Exercised prediction through the original saved transformer on cleaned schema probes.
- Executed the notebook in a fresh project kernel and retained **13 executed code cells**, **96 saved PNG plot outputs**, and **0 error outputs**. All 12 sections and required metric outputs were audited.
- Automated suite: **45 tests**, **0 failures**, **0 errors**, **0 skipped**. Small synthetic tests cover both families/tasks, weighting, reproducibility, known metric values, undefined metrics, ordering, validation selection, split/target guards, serialization and timing, alongside existing Week 2 tests.
- Updated model training/evaluation documentation, README status and the original eight-week timeline. Week 4 remains the next unimplemented stage.

The machine has 16 logical CPUs and about 16.5 GB physical RAM; available memory was limited by other applications and fluctuated. Sequential execution, two training threads, float32 memory maps, XGBoost external-memory hist and small tree budgets allowed **all full-data experiments** to finish without replacing the final population with a sample. Environment details and actual available memory at run start are in `results/model_evaluation/environment.json`.

## Final metrics

`*` Binary rows use malicious precision/recall/F1/FPR/AUC/AP. Multiclass rows use OvR macro aggregates; support-weighted and per-class values, balanced accuracy, MCC, kappa, specificity and complete timing totals are displayed in the notebook and stored in aggregate records. Recommendations use validation macro-F1, not this test table.

| Dataset | Task | Family | Weights | Val macro-F1 | Test accuracy | Precision* | Recall* | F1* | FPR* | AUC* | AP* | us/record |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cicids2017 | binary | random_forest | balanced | 0.99289 | 0.99701 | 0.98884 | 0.99668 | 0.99274 | 0.002908 | 0.99983 | 0.99934 | 1.212 |
| cicids2017 | binary | random_forest | unweighted | 0.99334 | 0.99662 | 0.99603 | 0.98746 | 0.99173 | 0.001017 | 0.99981 | 0.99931 | 1.131 |
| cicids2017 | binary | xgboost | balanced | 0.99165 | 0.99544 | 0.98503 | 0.99289 | 0.98895 | 0.003898 | 0.99951 | 0.99805 | 0.579 |
| cicids2017 | binary | xgboost | unweighted | 0.98646 | 0.99240 | 0.98056 | 0.98248 | 0.98152 | 0.005032 | 0.99941 | 0.99791 | 0.559 |
| cicids2017 | multiclass | random_forest | balanced | 0.61869 | 0.95567 | 0.62755 | 0.87489 | 0.65635 | 0.003058 | 0.98618 | 0.82971 | 1.589 |
| cicids2017 | multiclass | random_forest | unweighted | 0.77861 | 0.99709 | 0.87068 | 0.75837 | 0.78351 | 0.000704 | 0.98455 | 0.84488 | 1.477 |
| cicids2017 | multiclass | xgboost | balanced | 0.66416 | 0.97683 | 0.64386 | 0.89653 | 0.69094 | 0.001603 | 0.99377 | 0.80874 | 3.142 |
| cicids2017 | multiclass | xgboost | unweighted | 0.73702 | 0.99159 | 0.73248 | 0.66712 | 0.68578 | 0.001471 | 0.90722 | 0.71048 | 3.062 |
| cse_cic_ids2018 | binary | random_forest | balanced | 0.97727 | 0.97775 | 0.96860 | 0.94593 | 0.95713 | 0.010920 | 0.99151 | 0.98553 | 1.041 |
| cse_cic_ids2018 | binary | random_forest | unweighted | 0.97918 | 0.97931 | 0.98146 | 0.93894 | 0.95973 | 0.006315 | 0.99122 | 0.98527 | 1.029 |
| cse_cic_ids2018 | binary | xgboost | balanced | 0.97845 | 0.97930 | 0.97713 | 0.94326 | 0.95989 | 0.007862 | 0.98826 | 0.98062 | 0.520 |
| cse_cic_ids2018 | binary | xgboost | unweighted | 0.97975 | 0.97919 | 0.99175 | 0.92847 | 0.95907 | 0.002749 | 0.98761 | 0.98000 | 0.534 |
| cse_cic_ids2018 | multiclass | random_forest | balanced | 0.61553 | 0.71407 | 0.65819 | 0.86934 | 0.63802 | 0.019823 | 0.98648 | 0.78132 | 4.264 |
| cse_cic_ids2018 | multiclass | random_forest | unweighted | 0.75230 | 0.97850 | 0.93268 | 0.73822 | 0.75870 | 0.004628 | 0.98723 | 0.79554 | 3.862 |
| cse_cic_ids2018 | multiclass | xgboost | balanced | 0.63019 | 0.69511 | 0.65050 | 0.86848 | 0.64197 | 0.021116 | 0.98731 | 0.77904 | 4.410 |
| cse_cic_ids2018 | multiclass | xgboost | unweighted | 0.62630 | 0.95854 | 0.73523 | 0.62417 | 0.60990 | 0.006573 | 0.86822 | 0.63524 | 2.474 |
| unsw_nb15 | binary | random_forest | balanced | 0.92987 | 0.84400 | 0.78766 | 0.98118 | 0.87383 | 0.324081 | 0.97225 | 0.97928 | 2.578 |
| unsw_nb15 | binary | random_forest | unweighted | 0.92396 | 0.82390 | 0.76108 | 0.99137 | 0.86110 | 0.381297 | 0.97211 | 0.97907 | 1.483 |
| unsw_nb15 | binary | xgboost | balanced | 0.92226 | 0.82159 | 0.76329 | 0.97984 | 0.85811 | 0.372297 | 0.95928 | 0.96900 | 1.016 |
| unsw_nb15 | binary | xgboost | unweighted | 0.92039 | 0.80643 | 0.74374 | 0.98930 | 0.84913 | 0.417622 | 0.95947 | 0.96924 | 0.993 |
| unsw_nb15 | multiclass | random_forest | balanced | 0.52004 | 0.65672 | 0.43668 | 0.59095 | 0.41411 | 0.036037 | 0.93309 | 0.47117 | 1.857 |
| unsw_nb15 | multiclass | random_forest | unweighted | 0.48753 | 0.74218 | 0.46291 | 0.40575 | 0.37752 | 0.029499 | 0.94566 | 0.46084 | 1.880 |
| unsw_nb15 | multiclass | xgboost | balanced | 0.52192 | 0.64111 | 0.44203 | 0.59688 | 0.41203 | 0.037572 | 0.94635 | 0.47629 | 2.852 |
| unsw_nb15 | multiclass | xgboost | unweighted | 0.52021 | 0.70163 | 0.42537 | 0.42225 | 0.36574 | 0.034210 | 0.94707 | 0.43509 | 3.172 |

## Evidence-supported interpretation

### cicids2017: binary

The validation recommendation is **random_forest / unweighted**, configuration 1, with validation macro-F1 0.9933. Its full-test accuracy is 0.9966, macro-F1 0.9948, and macro recall 0.9932. The accuracy-minus-macro-F1 gap is +0.0018; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by -0.0005; test macro-F1 by +0.0006; and malicious binary FPR from 0.001017 to 0.002908. For the least-supported test class **malicious** (support 86,112), recall changes from 0.9875 to 0.9967. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by +0.0052; test macro-F1 by +0.0047; and malicious binary FPR from 0.005032 to 0.003898. For the least-supported test class **malicious** (support 86,112), recall changes from 0.9825 to 0.9929. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

Lowest-recall classes in the recommended pipeline: malicious recall=0.9875, F1=0.9917, n=86,112; benign recall=0.9990, F1=0.9979, n=333,264. Highest-recall classes: malicious recall=0.9875, n=86,112; benign recall=0.9990, n=333,264.

The largest off-diagonal confusion by count is **malicious -> benign**, 1,080 records. This count ranking is affected by class prevalence.

Selected-model training took 121.28s; total candidate fitting for this family/weighting group took 185.89s. Median full-test probability scoring took 0.4744s (1.131 microseconds/record). Training macro-F1 is 0.9950, versus validation 0.9933; the signed gap is +0.0017. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

### cicids2017: multiclass

The validation recommendation is **random_forest / unweighted**, configuration 1, with validation macro-F1 0.7786. Its full-test accuracy is 0.9971, macro-F1 0.7835, and macro recall 0.7584. The accuracy-minus-macro-F1 gap is +0.2136; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by -0.1599; test macro-F1 by -0.1272; and mean class OvR FPR from 0.000704 to 0.003058. For the least-supported test class **Heartbleed** (support 2), recall changes from 1.0000 to 1.0000. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For random_forest, genuinely benign records assigned to any attack category change from 0.000882 to 0.055109. This operational benign alarm rate differs from multiclass macro OvR FPR.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by -0.0729; test macro-F1 by +0.0052; and mean class OvR FPR from 0.001471 to 0.001603. For the least-supported test class **Heartbleed** (support 2), recall changes from 0.5000 to 1.0000. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For xgboost, genuinely benign records assigned to any attack category change from 0.005692 to 0.028506. This operational benign alarm rate differs from multiclass macro OvR FPR.

Lowest-recall classes in the recommended pipeline: Web Attack - SQL Injection recall=0.0000, F1=0.0000, n=4; Web Attack - XSS recall=0.0204, F1=0.0392, n=98; Bot recall=0.3511, F1=0.5114, n=319. Highest-recall classes: BENIGN recall=0.9991, n=333,264; PortScan recall=0.9993, n=24,798; Heartbleed recall=1.0000, n=2.

The largest off-diagonal confusion by count is **DoS Hulk -> BENIGN**, 235 records. This count ranking is affected by class prevalence.

Selected-model training took 166.17s; total candidate fitting for this family/weighting group took 243.52s. Median full-test probability scoring took 0.6193s (1.477 microseconds/record). Training macro-F1 is 0.8124, versus validation 0.7786; the signed gap is +0.0338. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

### cse_cic_ids2018: binary

The validation recommendation is **xgboost / unweighted**, configuration 1, with validation macro-F1 0.9797. Its full-test accuracy is 0.9792, macro-F1 0.9726, and macro recall 0.9629. The accuracy-minus-macro-F1 gap is +0.0066; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by -0.0019; test macro-F1 by -0.0019; and malicious binary FPR from 0.006315 to 0.010920. For the least-supported test class **malicious** (support 373,905), recall changes from 0.9389 to 0.9459. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by -0.0013; test macro-F1 by +0.0004; and malicious binary FPR from 0.002749 to 0.007862. For the least-supported test class **malicious** (support 373,905), recall changes from 0.9285 to 0.9433. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

Lowest-recall classes in the recommended pipeline: malicious recall=0.9285, F1=0.9591, n=373,905; benign recall=0.9973, F1=0.9861, n=1,050,117. Highest-recall classes: malicious recall=0.9285, n=373,905; benign recall=0.9973, n=1,050,117.

The largest off-diagonal confusion by count is **malicious -> benign**, 26,744 records. This count ranking is affected by class prevalence.

Selected-model training took 73.61s; total candidate fitting for this family/weighting group took 122.70s. Median full-test probability scoring took 0.7609s (0.534 microseconds/record). Training macro-F1 is 0.9727, versus validation 0.9797; the signed gap is -0.0071. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

### cse_cic_ids2018: multiclass

The validation recommendation is **random_forest / unweighted**, configuration 1, with validation macro-F1 0.7523. Its full-test accuracy is 0.9785, macro-F1 0.7587, and macro recall 0.7382. The accuracy-minus-macro-F1 gap is +0.2198; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by -0.1368; test macro-F1 by -0.1207; and mean class OvR FPR from 0.004628 to 0.019823. For the least-supported test class **SQL Injection** (support 12), recall changes from 0.1667 to 0.6667. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For random_forest, genuinely benign records assigned to any attack category change from 0.001557 to 0.378145. This operational benign alarm rate differs from multiclass macro OvR FPR.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by +0.0039; test macro-F1 by +0.0321; and mean class OvR FPR from 0.006573 to 0.021116. For the least-supported test class **SQL Injection** (support 12), recall changes from 0.1667 to 0.5833. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For xgboost, genuinely benign records assigned to any attack category change from 0.023283 to 0.404681. This operational benign alarm rate differs from multiclass macro OvR FPR.

Lowest-recall classes in the recommended pipeline: Infiltration recall=0.0277, F1=0.0535, n=23,311; SQL Injection recall=0.1667, F1=0.2857, n=12; FTP-BruteForce recall=0.2096, F1=0.3382, n=6,101. Highest-recall classes: DoS attacks-GoldenEye recall=0.9997, n=6,227; SSH-Bruteforce recall=0.9998, n=24,041; DoS attacks-Hulk recall=1.0000, n=68,980.

The largest off-diagonal confusion by count is **Infiltration -> Benign**, 22,609 records. This count ranking is affected by class prevalence.

Selected-model training took 471.94s; total candidate fitting for this family/weighting group took 698.92s. Median full-test probability scoring took 5.4993s (3.862 microseconds/record). Training macro-F1 is 0.8366, versus validation 0.7523; the signed gap is +0.0843. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

### unsw_nb15: binary

The validation recommendation is **random_forest / balanced**, configuration 1, with validation macro-F1 0.9299. Its full-test accuracy is 0.8440, macro-F1 0.8348, and macro recall 0.8286. The accuracy-minus-macro-F1 gap is +0.0092; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by +0.0059; test macro-F1 by +0.0245; and malicious binary FPR from 0.381297 to 0.324081. For the least-supported test class **benign** (support 37,000), recall changes from 0.6187 to 0.6759. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by +0.0019; test macro-F1 by +0.0193; and malicious binary FPR from 0.417622 to 0.372297. For the least-supported test class **benign** (support 37,000), recall changes from 0.5824 to 0.6277. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

Lowest-recall classes in the recommended pipeline: benign recall=0.6759, F1=0.7957, n=37,000; malicious recall=0.9812, F1=0.8738, n=45,332. Highest-recall classes: benign recall=0.6759, n=37,000; malicious recall=0.9812, n=45,332.

The largest off-diagonal confusion by count is **benign -> malicious**, 11,991 records. This count ranking is affected by class prevalence.

Selected-model training took 3.23s; total candidate fitting for this family/weighting group took 5.42s. Median full-test probability scoring took 0.2123s (2.578 microseconds/record). Training macro-F1 is 0.9391, versus validation 0.9299; the signed gap is +0.0092. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

### unsw_nb15: multiclass

The validation recommendation is **xgboost / balanced**, configuration 1, with validation macro-F1 0.5219. Its full-test accuracy is 0.6411, macro-F1 0.4120, and macro recall 0.5969. The accuracy-minus-macro-F1 gap is +0.2291; per-class results must accompany accuracy when assessing minority coverage.

For **random_forest**, balanced versus unweighted selection changes validation macro-F1 by +0.0325; test macro-F1 by +0.0366; and mean class OvR FPR from 0.029499 to 0.036037. For the least-supported test class **Worms** (support 44), recall changes from 0.0000 to 0.5909. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For random_forest, genuinely benign records assigned to any attack category change from 0.275270 to 0.422081. This operational benign alarm rate differs from multiclass macro OvR FPR.

For **xgboost**, balanced versus unweighted selection changes validation macro-F1 by +0.0017; test macro-F1 by +0.0463; and mean class OvR FPR from 0.034210 to 0.037572. For the least-supported test class **Worms** (support 44), recall changes from 0.0000 to 0.8182. Each weighting group tunes its own capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.

For xgboost, genuinely benign records assigned to any attack category change from 0.350595 to 0.454189. This operational benign alarm rate differs from multiclass macro OvR FPR.

Lowest-recall classes in the recommended pipeline: Analysis recall=0.0015, F1=0.0007, n=677; Backdoor recall=0.4425, F1=0.1178, n=583; Reconnaissance recall=0.4888, F1=0.5936, n=3,496. Highest-recall classes: Worms recall=0.8182, n=44; Generic recall=0.9669, n=18,871; Shellcode recall=0.9683, n=378.

The largest off-diagonal confusion by count is **Normal -> Fuzzers**, 8,535 records. This count ranking is affected by class prevalence.

Selected-model training took 13.88s; total candidate fitting for this family/weighting group took 20.35s. Median full-test probability scoring took 0.2348s (2.852 microseconds/record). Training macro-F1 is 0.5371, versus validation 0.5219; the signed gap is +0.0152. A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.

For cicids2017, validation-selected binary macro-F1 on test is 0.9948 and multiclass macro-F1 is 0.7835. Binary scoring combines every attack into one class; it cannot establish attack-category identification performance.

For cse_cic_ids2018, validation-selected binary macro-F1 on test is 0.9726 and multiclass macro-F1 is 0.7587. Binary scoring combines every attack into one class; it cannot establish attack-category identification performance.

For unsw_nb15, validation-selected binary macro-F1 on test is 0.8348 and multiclass macro-F1 is 0.4120. Binary scoring combines every attack into one class; it cannot establish attack-category identification performance.

### Scope and limitations

All experiments use full original active splits and no resampling. The small tree budgets constrain capacity and search coverage. Group-isolated benchmark splits cannot establish chronological, host-independent, or cross-network performance. Source-label conflicts and extremely rare classes limit inference. UNSW quarantine and CIC group multiplicities change class proportions. Macro ROC-AUC can remain high while rare-class recall is poor; score ranking does not guarantee a useful hard decision at the default argmax threshold. No threshold was tuned on test. Timing varies with cache, concurrent load and hardware.

## Outputs and reproduction

- Primary report: `notebooks/04_supervised_model_training_and_evaluation.ipynb`, executed with outputs retained. It calls reusable modules; this report execution resumed checksummed completed full-data experiments rather than retraining them.
- Models: `models/supervised/<dataset>/<task>/<family>/<weighting>/model.joblib` (RF) or `model.ubj` (XGBoost), plus `metadata.json`.
- Preprocessors: unchanged `artifacts/preprocessing/<dataset>/supervised.joblib`, referenced by SHA-256, never refitted on evaluation splits.
- Tracked safe aggregate evidence: `results/model_evaluation/`, including detailed group JSON, `summary.csv`, fixed plan, environment and `validation.json`.
- Commands and artifact storage: [MODEL_TRAINING.md](MODEL_TRAINING.md). Metric/timing definitions and limitations: [MODEL_EVALUATION.md](MODEL_EVALUATION.md).

Large artifacts, original/processed data and disposable transformed caches remain local under the existing ignore policy. There is no remote model store; reproduce artifacts with the tracked runner and original Week 2 inputs. No secrets, virtual environment or raw records belong in the commit.

## Local Week 3 acceptance checks

- [x] Three datasets, schemas, supported binary/multiclass tasks and split/preprocessor contracts verified.
- [x] RF and XGBoost, unweighted/balanced variants and limited fixed validation search completed.
- [x] Full held-out test metrics, additional/per-class metrics, reports and all required plot categories displayed.
- [x] Executed notebook outputs retained, artifact reloads and full-test metric reproduction verified.
- [x] Automated tests and documentation completed.

Publication follows these checks. This file describes verified execution; the final user-facing report supplies actual commit hashes, repository status and remote verification results.

## Week 4 priorities

Define a separately frozen withheld-attack protocol and compatible supervised baseline; current Week 3 models include all known categories. Verify benign-only training selector and mixed-label group exclusion, select the autoencoder runtime, train on normal training records, calibrate reconstruction thresholds on validation only, and evaluate withheld attacks with detection rate/FPR/latency. Do not reuse known-class Week 3 scores as unseen-attack evidence. Hybrid integration, SHAP and web application work remain later stages.
