"""Publish completion documentation only after successful real-artifact and test audits."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from models.io import read_json, write_json
from anomaly_detection.experiment import summary_table


def table(rows):
    if not rows:
        return ''
    names = list(rows[0])
    def fmt(value):
        if value is None:
            return 'unavailable'
        if isinstance(value,float):
            return f'{value:.6g}'
        return str(value).replace('|','/').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(names)+' |','| '+' | '.join(['---']*len(names))+' |']+
                     ['| '+' | '.join(fmt(row.get(k)) for k in names)+' |' for row in rows])


def build():
    audit = read_json(ROOT/'results/anomaly_detection/validation.json')
    assert audit['selected_models']==3 and audit['trained_candidates']==6
    assert audit['notebook_executed_code_cells']==14 and audit['notebook_error_outputs']==0
    suite = ET.parse(ROOT/'tmp/week4_tests.xml').getroot().find('testsuite')
    assert suite is not None
    test = {key:int(suite.attrib.get(key,0)) for key in ['tests','failures','errors','skipped']}
    assert test['tests']>=69 and not test['failures'] and not test['errors'] and not test['skipped']
    write_json(ROOT/'results/anomaly_detection/test_validation.json',test)
    settings=read_json(ROOT/'configs/autoencoder.json')
    results=[read_json(ROOT/'results/anomaly_detection'/d/'evaluation.json') for d in settings['datasets']]
    summary=summary_table(results)
    lines=['# Week 4 executed validation and findings','',
           'User-facing execution record: 2026-11-09 (Asia/Karachi). Branch `Week-4-Autoencoder-Anomaly-Detection`, based on Week 3 commit `3423a83`. Git rejects spaces in branch names. All numbers below come from the completed CPU experiments and their independent audit; the interrupted CUDA development run is excluded.','',
           f"All three independent normal-only experiments are complete: six full eligible-population candidate fits, three selected/reloaded bundles, full natural validation/test predictions, five frozen threshold methods per dataset, and {test['tests']} passing synthetic tests. The primary notebook has {audit['notebook_executed_code_cells']} executed code cells, {audit['notebook_png_outputs']} embedded PNG plots and zero error outputs. No outputs were cleared.",'',
           '## Training and validation','',
           'Adam, learning rate 0.001, batch 8,192, seed 42, two CPU threads, MSE, ReLU hidden layers and linear output. Epoch limit 30; early stopping patience five/min-delta 1e-5; lowest benign-validation MSE selects architecture and checkpoint. Every eligible benign training row is used once per epoch, without replacement.','',
           table([{'Dataset':r['dataset'],'Benign train':r['selected']['normal_training_rows'],
                   'Benign validation':r['selected']['normal_validation_rows'],
                   'Dimensions':'-'.join(map(str,r['selected']['dimensions'])),
                   'Epochs / best':f"{r['selected']['epochs_completed']} / {r['selected']['best_epoch']}",
                   'Checkpoint train MSE':r['selected_checkpoint_normal_training_statistics']['mean'],
                   'Best val MSE':r['selected']['best_validation_mse'],
                   'Selected fit s':r['selected']['training_seconds'],'All search s':r['total_search_training_seconds']} for r in results]),'',
           'Both full candidate histories are retained in the notebook and `results/anomaly_detection/<dataset>/training_history.json`. Train-history loss is online during updates; checkpoint training MSE is a separate final full-normal diagnostic. An epoch-limit minimum does not establish convergence or an optimal architecture.','',
           '## Primary thresholds and full test metrics','',
           'Primary strategy is predeclared benign-validation P99 with linear interpolation, predicting anomalous only when MSE > T. All architecture/epoch and threshold choices are frozen before test scoring.','',
           table([{'Dataset':r['dataset'],'Threshold':r['primary_threshold']['value'],
                   'Calibration benign N':r['primary_threshold']['benign_calibration_rows'],
                   'Validation FPR':r['primary_threshold']['observed_benign_validation_fpr'],
                   'Test N':r['test']['n_records'],'Accuracy':r['test']['accuracy'],'Precision':r['test']['precision'],
                   'Detection recall':r['test']['recall'],'Anomalous F1':r['test']['f1'],'Macro F1':r['test']['macro_f1'],
                   'Weighted F1':r['test']['weighted_f1']} for r in results]),'',
           table([{'Dataset':r['dataset'],**{k:r['test'][k] for k in ['fpr','specificity','roc_auc','average_precision',
                                                                     'balanced_accuracy','mcc','cohen_kappa']}} for r in results]),'',
           'All precision/recall/F1 values above refer to anomalous class 1 unless labeled macro/weighted. Normal-class metrics, full reports/support, raw/normalized confusion matrices and every supported additional metric appear in saved notebook output. AUC/AP use continuous reconstruction errors from every test record. AP is stepwise average precision.','',
           '## Validation threshold comparison','']
    for r in results:
        lines += ['### '+r['dataset'],'',table([{'Method':c['threshold']['method'],'Threshold':c['threshold']['value'],
                   'Primary':c['threshold']['primary'],'Attack validation labels':c['threshold']['uses_attack_validation_labels'],
                   **{f'Val {k}':c['validation'][k] for k in ['fpr','recall','precision','f1']}}
                   for c in r['threshold_comparison']]),'']
    lines += ['Mean + 3 population std is descriptive; the displayed skew/kurtosis do not justify assuming Gaussian reconstruction errors. The secondary maximum anomalous-F1 threshold explicitly uses labeled validation attacks. No test result promotes an alternative over the primary normal-only P99 baseline. Reused benign validation for early stopping/selection/calibration can make nominal FPR optimistic.','',
              '## Attack-category detection','',
              'These are detected/missed counts of a binary anomaly model, not predicted attack types. Full category tables, including benign false alarms, and category error distributions appear in the notebook.','',
              table([{'Dataset':r['dataset'],'Category':c['category'],'Support':c['support'],'Detected':c['anomalous'],
                      'Missed':c['normal'],'Detection rate':c['detection_rate']}
                     for r in results for c in r['category_analysis'] if not c['benign']]),'',
              '## Measured inference and resources','',
              table([{'Dataset':r['dataset'],'Model-only total s':r['inference']['total_seconds'],
                      'Mean microseconds / row':r['inference']['mean_seconds_per_record']*1e6,
                      'Records / second':r['inference']['records_per_second'],
                      'Test records':r['inference']['n_records']} for r in results]),'',
              'Timing is the median of three summed full-test forward passes after warmup, batch size 16,384. Copies, preprocessing, loading, reconstruction-error aggregation and thresholding are excluded. This is model-only throughput, not end-to-end IDS latency. Per-run CPU, RAM/disk context and pinned versions are stored with results.','',
              'Final runs use PyTorch 2.9.1+cpu, Python 3.12.15 and two CPU threads. Initial CUDA execution on the detected 6 GB RTX 3060 completed only a development UNSW run. RAM allocation and Windows paging-file errors prevented continuation; the laptop crashed. The CPU switch, smaller single-threaded Arrow batches and memory-map caches allowed complete final experiments. Development outputs remain archived under ignored `tmp/week4_gpu_development/`; they are not mixed into these final metrics.','',
              '## Audit, artifacts and notebook','',
              f"- Verified all {len(audit['raw_files'])} original source hashes unchanged, current Week 2 split/preprocessor identities, all 24 Week 3 model checksums and the original Week 3 executed-notebook checksum.",
              '- Independently transformed every cached training/validation/test row from the processed sources, checked target/feature order, and independently verified the benign-only fitting statistics.',
              '- Reloaded all three final bundles; rescored every validation/test record; matched source IDs/labels, saved errors/decisions, all primary/alternative test metrics and category counts; recalculated thresholds from validation only.',
              f"- Full synthetic suite: **{test['tests']} passed, {test['failures']} failed, {test['errors']} errors, {test['skipped']} skipped**. Aggregate evidence: `results/anomaly_detection/test_validation.json`.",
              f"- Notebook: `notebooks/05_autoencoder_anomaly_detection.ipynb`; **14 executed code cells, {audit['notebook_png_outputs']} saved PNG outputs, zero errors**; checksum in `results/anomaly_detection/validation.json`.",
              '- Figures: natural class distributions; all candidate train/validation loss curves; benign/attack error histograms with frozen threshold lines; category error boxes; ROC and precision-recall; raw and normalized confusion heatmaps; attack-category detection; independent dataset metric and inference-time comparisons.',
              '- Tables: original label mappings, split/category distributions, complete feature order/exclusions/vocabularies, architecture/configuration, all epoch histories, error statistics, five-method validation/test threshold comparisons, full prediction accounting plus illustrative scores, every required metric/classification report, consolidated results and Week 5 artifact paths.',
              '- Local bundles: `models/anomaly_detection/<dataset>/{model.pt,preprocessing.joblib,metadata.json}`; candidate checkpoints/history in `candidates/`; every per-record validation/test prediction in adjacent Parquet files. Model/data/preprocessor binaries remain ignored under existing policy.',
              '- Tracked aggregates: `results/anomaly_detection/summary.csv`, per-dataset `evaluation.json`, `verification.json`, `selection.json`, `thresholds.json`, `training_history.json`, `attack_category_detection.csv`; independent acceptance evidence in `validation.json`.',
              '- Source: `src/anomaly_detection/`; frozen design: `configs/autoencoder.json`; workflow: [AUTOENCODER_ANOMALY_DETECTION.md](AUTOENCODER_ANOMALY_DETECTION.md). No external artifact store is configured; current local bundles are usable and fresh clones must reproduce them.','',
              '## Evidence-supported findings and Week 5','']
    for r in results:
        attacks=sorted([c for c in r['category_analysis'] if not c['benign']],key=lambda c:c['detection_rate'])
        lines += [f"- **{r['dataset']}**: at the fixed P99 threshold, detection recall {r['test']['recall']:.2%}, FPR {r['test']['fpr']:.2%} and macro-F1 {r['test']['macro_f1']:.4f}. Highest category detection: {attacks[-1]['category']} ({attacks[-1]['detection_rate']:.2%}); lowest: {attacks[0]['category']} ({attacks[0]['detection_rate']:.2%}, support {attacks[0]['support']:,})."]
    cse=next(r for r in results if r['dataset']=='cse_cic_ids2018')
    val_categories={c['category']:c for c in cse['validation_distribution']['categories']}
    test_categories={c['category']:c for c in cse['category_analysis']}
    lines += ['', f"CSE-CIC-IDS2018 primary-threshold recall drops from {cse['validation']['recall']:.2%} on validation to {cse['test']['recall']:.2%} on test. Its natural attack mixture changes substantially: FTP-BruteForce support is {val_categories['FTP-BruteForce']['n']:,} validation versus {test_categories['FTP-BruteForce']['support']:,} test; DoS attacks-SlowHTTPTest is {val_categories['DoS attacks-SlowHTTPTest']['n']:,} versus {test_categories['DoS attacks-SlowHTTPTest']['support']:,}. Their test detection rates are {test_categories['FTP-BruteForce']['detection_rate']:.2%} and {test_categories['DoS attacks-SlowHTTPTest']['detection_rate']:.2%}. These relatively detectable categories occupy much less of the test attack population. Mixture and within-category score changes can both affect recall; this observation alone does not establish normal-model overfitting or justify test-based recalibration.",'',
              'Reconstruction is an imperfect maliciousness score. Interpret weak recall, false alarms and category failures alongside prevalence and supports rather than calling a low reconstruction loss successful intrusion detection. Heavy tails/outliers, unknown-category encoding, scarce attack supports, source-label conflicts and absent time/host independence remain limitations.','',
              'The requested three-dataset normal-only baseline, notebook, artifacts and audits are complete. No final dataset experiment or supported metric is omitted. Comparative unseen-attack testing remains pending: existing Week 3 supervised models saw the proposed Bot/Exploits holdouts and need a separately frozen, group-aware exclusion/refit protocol before an unseen-attack claim. Cross-dataset evaluation is deferred. No hybrid, SHAP, API, dashboard, database or live capture was implemented.','',
              'Week 5 priorities: compare hybrid fusion with standalone baselines under explicit false-alarm/detection costs; preserve dataset-specific transformations and frozen thresholds; define conflict handling and score semantics; evaluate classifier explanations separately from anomaly explanations.','']
    (ROOT/'docs/WEEK4_VALIDATION.md').write_text('\n'.join(lines),encoding='utf-8')
    readme_path=ROOT/'README.md'
    readme=readme_path.read_text(encoding='utf-8')
    readme=readme.replace('**Status: Week 3 supervised learning completed and validated.** Reusable supervised training and evaluation are implemented. Autoencoder anomaly detection, hybrid integration, API, dashboard, database and live monitoring remain future stages.',
                          '**Status: Week 4 normal-only autoencoder anomaly detection completed and validated.** Three independent dataset-specific models, frozen validation thresholds, full test evaluation, executed notebook outputs and reloadable artifacts are available. Week 5 hybrid integration and SHAP are next; API, dashboard, database and live monitoring remain later stages.')
    readme=readme.replace('Planned: PyTorch autoencoder, FastAPI, React, PostgreSQL and authorized traffic capture/flow extraction.',
                          'Week 4 adds CPU PyTorch autoencoders. Planned: hybrid fusion/SHAP, FastAPI, React, PostgreSQL and authorized traffic capture/flow extraction.')
    readme=readme.replace('three Week 2 notebooks and the primary Week 3 evaluation report','Week 2 notebooks and executed Week 3/4 evaluation reports')
    readme=readme.replace('supervised training/evaluation; later anomaly/hybrid stages','supervised training/evaluation; hybrid remains later')
    readme=readme.replace('  tests/                 synthetic preprocessing, training, metric and artifact tests',
                          '    anomaly_detection/   normal-only PyTorch training, calibration, evaluation and inference\n  tests/                 synthetic preprocessing, training, metric and artifact tests')
    readme=readme.replace('  models/supervised/     local selected models and metadata (ignored)',
                          '  models/supervised/     local selected supervised models and metadata (ignored)\n  models/anomaly_detection/  local AE bundles and all predictions (ignored)\n  results/anomaly_detection/  tracked aggregate AE results and acceptance evidence')
    readme=readme.replace('Week 4 is the next stage: benign-only autoencoder training under a separately frozen withheld-attack protocol.',
                          'Week 4 adds the complete normal-only anomaly baseline. Week 5 hybrid integration is next. A comparative unseen-attack supervised experiment remains pending under a separately frozen withheld-attack protocol.')
    if '## Week 4 anomaly-detection workflow' not in readme:
        block=f'''## Week 4 anomaly-detection workflow

The primary report is [05_autoencoder_anomaly_detection.ipynb](notebooks/05_autoencoder_anomaly_detection.ipynb): **14 executed code cells, {audit['notebook_png_outputs']} saved plot outputs, zero errors**. Six full benign-population capacity fits produced three selected autoencoders. All natural validation/test records were scored. The primary threshold is the predeclared benign-validation 99th percentile; P95/P97.5, mean-plus-three-std and a separately labeled validation-F1 threshold are also compared. The complete suite has **{test['tests']} passing tests**.

```powershell
.venv/Scripts/python.exe -X utf8 -u scripts/train_autoencoders.py
.venv/Scripts/python.exe -X utf8 scripts/execute_week4_notebook.py
.venv/Scripts/python.exe -m pytest -q --basetemp=tmp/tests-autoencoder
.venv/Scripts/python.exe -X utf8 scripts/validate_week4.py
```

Read [the design and reproduction guide](docs/AUTOENCODER_ANOMALY_DETECTION.md), [actual results and audit](docs/WEEK4_VALIDATION.md), and [consolidated metrics](results/anomaly_detection/summary.csv). Reuse the CPU-pinned environment: CUDA encountered Windows memory/paging failures, and final experiments were rerun consistently on CPU. Local `models/anomaly_detection/<dataset>/` bundles include weights, copied benign-only preprocessing, ordered features, mappings, histories and frozen thresholds; binaries and per-record prediction files remain ignored. Safe aggregate records and executed notebook outputs are tracked. No external artifact store is configured.

Week 5 can use `anomaly_detection.save_artifacts.predict_cleaned` on the matching Week 2 cleaned feature schema. It returns error, threshold and a binary anomaly flag; it does not predict an attack category. Full-test results expose weak attack detection as well as successful categories. No hybrid, SHAP, application or cross-dataset evaluation is claimed.

'''
        readme=readme.replace('## Development setup',block+'## Development setup')
    if 'Week 4 branch:' not in readme:
        readme+='\nWeek 4 branch: `Week-4-Autoencoder-Anomaly-Detection`, based on verified Week 3 commit `3423a83`; spaces replaced because Git rejects them.\n'
    readme_path.write_text(readme,encoding='utf-8')
    timeline_path=ROOT/'docs/PROJECT_TIMELINE.md'
    timeline=timeline_path.read_text(encoding='utf-8')
    timeline=timeline.replace('**Next stage: Week 4 autoencoder anomaly detection.** Weeks 4-8 remain unimplemented. A separately frozen withheld-attack protocol is required: current Week 3 known-class models include the proposed holdout categories and cannot serve unchanged as unseen-attack baselines. Benign-only training, threshold calibration and unknown-attack evaluation are Week 4 priorities; hybrid/SHAP and application work remain later stages.',
                              'At Week 3 completion, autoencoder training was the next stage. Its completed normal-only baseline is recorded below. Current Week 3 known-class models include proposed holdout categories and cannot serve unchanged as unseen-attack baselines; a separately frozen supervised exclusion/refit protocol remains pending.')
    if '**Execution status (2026-11-09):' not in timeline:
        block=f'''**Execution status (2026-11-09): requested Week 4 normal-only anomaly baseline completed and audited.** All three datasets were independently verified; six full eligible-normal candidate fits produced three selected CPU autoencoders. Validation-only thresholds were frozen before full natural test evaluation. The report retains 14 executed cells, {audit['notebook_png_outputs']} plots and zero errors; all {test['tests']} tests pass. Every validation/test prediction and metric was reproduced from reloaded models. See [design/reproduction](AUTOENCODER_ANOMALY_DETECTION.md) and [measured results/acceptance](WEEK4_VALIDATION.md).

- [x] Verify all datasets, labels, stable schemas and benign-only scaler fitting.
- [x] Train independent dense models with normal validation early stopping and checkpoint selection.
- [x] Compare normal-only percentile/statistical thresholds and separately labeled secondary calibration.
- [x] Evaluate every natural test row, including binary metrics, false alarms, category breakdowns and timing.
- [x] Retain complete executed notebook output, reloadable bundles, tests and independent artifact audits.
- [ ] Complete a comparative withheld-attack supervised experiment: current Week 3 models include Bot/Exploits; group-aware exclusion and preprocessing refit are still required. The normal-only AE results do not establish this comparison.

**Next stage: Week 5 hybrid detection and Explainable AI.** Preserve the original eight-week schedule. Hybrid fusion/SHAP, application/database/live capture and cross-dataset evaluation have not been implemented. CPU runtime replaced the memory-failing CUDA development attempt; final dataset experiments are complete, without sampling substitutes.

'''
        timeline=timeline.replace('## Week 5 - Hybrid detection and Explainable AI',block+'## Week 5 - Hybrid detection and Explainable AI')
    timeline_path.write_text(timeline,encoding='utf-8')
    print('Built result-derived Week 4 documentation after successful audit and tests.')


if __name__=='__main__':
    build()
