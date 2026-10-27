"""Write result-derived documentation only after all experiments and audits succeed."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from models.io import read_json
from models.report import interpretation_markdown

result_root = ROOT/'results/model_evaluation'
results = [read_json(path) for path in sorted(result_root.glob('*/*/*/*/evaluation.json'))]
assert len(results)==24
validation = read_json(result_root/'validation.json')
assert all(e['full_test_metrics_recomputed'] for e in validation['experiments'])
tests = ET.parse(ROOT/'tmp/week3_tests.xml').getroot()
suites = list(tests) if tests.tag=='testsuites' else [tests]
counts = {key:sum(int(suite.attrib.get(key,0)) for suite in suites)
          for key in ['tests','failures','errors','skipped']}
assert counts['failures']==counts['errors']==0

def markdown_table(headers,rows):
    def escape(value):
        return str(value).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+
                     ['| '+' | '.join(escape(v) for v in row)+' |' for row in rows])

rows=[]
for e in results:
    m=e['test']; binary=e['task']=='binary'
    rows.append([e['dataset'],e['task'],e['family'],e['weighting'],
                 f"{e['selected']['validation']['macro_f1']:.5f}",f"{m['accuracy']:.5f}",
                 f"{m['binary_precision'] if binary else m['macro_precision']:.5f}",
                 f"{m['binary_recall'] if binary else m['macro_recall']:.5f}",
                 f"{m['binary_f1'] if binary else m['macro_f1']:.5f}",
                 f"{m['binary_fpr'] if binary else m['macro_fpr']:.6f}",
                 f"{m['binary_roc_auc'] if binary else m['macro_roc_auc']:.5f}",
                 f"{m['binary_average_precision'] if binary else m['macro_average_precision']:.5f}",
                 f"{e['inference']['prediction_seconds_per_record']*1e6:.3f}"])
table=markdown_table(['Dataset','Task','Family','Weights','Val macro-F1','Test accuracy',
                      'Precision*','Recall*','F1*','FPR*','AUC*','AP*','us/record'],rows)
text=f'''# Week 3 executed validation and findings

Execution date: 2026-10-25 (Asia/Karachi project date). Branch: `Week-3-Supervised-ML-Models`, based on completed Week 2 commit `e919fe9`. The requested branch title contains spaces, which Git rejects. Week 2 work was preserved, no preprocessing was rerun, and default-branch history was not rewritten.

## Verified completion

- Inspected the proposal, Week 1/2 documentation, clean Git state, remote, all three datasets, manifests, schemas, label maps, original fitted preprocessing artifacts and resources.
- Rechecked every active split and supervised preprocessor checksum against Week 2. Scanned all current targets/split markers, verified exact saved mappings, class support, feature schema/order and training fitting population. Byte identity preserves Week 2's independently validated group isolation evidence.
- Ran 48 full-training-population candidate fits and retained 24 family/weighting winners across all six dataset/task combinations. No experiments were blocked and no rows were resampled. The fixed limited search used only validation macro-F1; the four group selections for each task preceded test evaluation.
- Evaluated full held-out tests: UNSW 82,332 rows, CIC2017 419,376 rows, CIC2018 1,424,022 rows per final model. Binary and multiclass were trained independently. No cross-dataset evaluation occurred.
- Saved and reloaded all selected model artifacts, target maps, feature order, split/preprocessor references and checksums, versions, training/validation/test records and inference timings.
- Independently re-scored every selected model over its full test split during artifact auditing and matched confusion matrices and all numeric saved metrics. Exercised prediction through the original saved transformer on cleaned schema probes.
- Executed the notebook in a fresh project kernel and retained **{validation['notebook_code_cells_executed']} executed code cells**, **{validation['notebook_png_outputs']} saved PNG plot outputs**, and **0 error outputs**. All 12 sections and required metric outputs were audited.
- Automated suite: **{counts['tests']} tests**, **{counts['failures']} failures**, **{counts['errors']} errors**, **{counts['skipped']} skipped**. Small synthetic tests cover both families/tasks, weighting, reproducibility, known metric values, undefined metrics, ordering, validation selection, split/target guards, serialization and timing, alongside existing Week 2 tests.
- Updated model training/evaluation documentation, README status and the original eight-week timeline. Week 4 remains the next unimplemented stage.

The machine has 16 logical CPUs and about 16.5 GB physical RAM; available memory was limited by other applications and fluctuated. Sequential execution, two training threads, float32 memory maps, XGBoost external-memory hist and small tree budgets allowed **all full-data experiments** to finish without replacing the final population with a sample. Environment details and actual available memory at run start are in `results/model_evaluation/environment.json`.

## Final metrics

`*` Binary rows use malicious precision/recall/F1/FPR/AUC/AP. Multiclass rows use OvR macro aggregates; support-weighted and per-class values, balanced accuracy, MCC, kappa, specificity and complete timing totals are displayed in the notebook and stored in aggregate records. Recommendations use validation macro-F1, not this test table.

{table}

## Evidence-supported interpretation

{interpretation_markdown(results)}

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
'''
(ROOT/'docs/WEEK3_VALIDATION.md').write_text(text,encoding='utf-8')
readme_path = ROOT/'README.md'
readme = readme_path.read_text(encoding='utf-8')
readme = readme.replace('**Status: Week 3 supervised learning - full-data experiments in progress.**',
                        '**Status: Week 3 supervised learning completed and validated.**')
readme = readme.replace('Week 3 execution is in progress; final notebook outputs and full artifact auditing are pending.',
    f"It was executed in a fresh project kernel with {validation['notebook_code_cells_executed']} executed code cells, "
    f"{validation['notebook_png_outputs']} saved plot outputs and zero error outputs. All 48 full-data candidate fits "
    f"and 24 selected models are complete; {counts['tests']} automated tests pass. Final test metrics were "
    'independently reproduced from every reloaded model. Outputs remain embedded in the notebook.')
readme = readme.replace('tests/                 synthetic preprocessing tests',
                        'tests/                 synthetic preprocessing, training, metric and artifact tests')
link = '- [Week 3 executed results and acceptance evidence](docs/WEEK3_VALIDATION.md).'
if link not in readme:
    readme = readme.replace('- [Week 3 metric definitions and evaluation](docs/MODEL_EVALUATION.md).',
                            '- [Week 3 metric definitions and evaluation](docs/MODEL_EVALUATION.md).\n'+link)
readme_path.write_text(readme,encoding='utf-8')

timeline_path = ROOT/'docs/PROJECT_TIMELINE.md'
timeline = timeline_path.read_text(encoding='utf-8')
timeline = timeline.replace('Weeks 3-8 remain unimplemented.',
    'At the end of Week 2, Weeks 3-8 were unimplemented; current Week 3 completion is recorded below.')
status = '**Execution status (2026-10-25): Week 3 completed.**'
if status not in timeline:
    insert = f'''

{status} All three datasets support separately verified binary/multiclass experiments. The fixed validation-only search ran 48 full-training-population fits, retaining 24 Random Forest/XGBoost family/weighting models. No resampling or cross-dataset evaluation was performed. Full held-out tests, all required/additional/per-class metrics, class-weight comparisons, inference timings, artifacts and result-derived interpretations were verified. The primary notebook has {validation['notebook_code_cells_executed']} executed code cells and {validation['notebook_png_outputs']} saved plot outputs, with no error outputs. All {counts['tests']} automated tests pass. Reloaded models reproduce their full-test metrics. See [training](MODEL_TRAINING.md), [evaluation](MODEL_EVALUATION.md) and [executed evidence](WEEK3_VALIDATION.md).

- [x] Reuse verified Week 2 splits, feature contracts and training-fitted preprocessing.
- [x] Train RF/XGBoost on all supported binary/multiclass tasks and compare unweighted/balanced configurations.
- [x] Select capacity and weighting with validation macro-F1; preserve natural evaluation distributions.
- [x] Evaluate full held-out tests and retain all metrics, reports, tables, plots and findings inside the executed notebook.
- [x] Save/reload models with schemas, mappings and reproducible metadata; complete synthetic and full-artifact audits.
- [x] Update documentation from measured results.

**Next stage: Week 4 autoencoder anomaly detection.** Weeks 4-8 remain unimplemented. A separately frozen withheld-attack protocol is required: current Week 3 known-class models include the proposed holdout categories and cannot serve unchanged as unseen-attack baselines. Benign-only training, threshold calibration and unknown-attack evaluation are Week 4 priorities; hybrid/SHAP and application work remain later stages.
'''
    anchor = 'Risks: imbalance, overfitting and misleading aggregate accuracy.'
    assert anchor in timeline
    timeline = timeline.replace(anchor,anchor+insert,1)
timeline_path.write_text(timeline,encoding='utf-8')
print('Wrote result-derived validation report and verified README/timeline status')
