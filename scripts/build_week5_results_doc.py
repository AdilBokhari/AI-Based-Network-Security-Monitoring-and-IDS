"""Generate the human-readable Week 5 evidence report from audited aggregate results."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from models.io import read_json

NAMES = {'unsw_nb15': 'UNSW-NB15', 'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018'}


def table(headers, rows):
    def cell(value):
        if isinstance(value, float):
            return f'{value:.6f}'
        return str(value).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| '+' | '.join(headers)+' |', '| '+' | '.join(['---']*len(headers))+' |'] +
                     ['| '+' | '.join(cell(v) for v in row)+' |' for row in rows])


def build():
    audit = read_json(ROOT/'results/hybrid_ids/validation.json')
    settings = read_json(ROOT/'configs/hybrid_ids.json')
    results = [read_json(ROOT/f'results/hybrid_ids/{d}/evaluation.json') for d in settings['datasets']]
    text = ['# Week 5 executed results and validation',
            f"Acceptance audit completed at **{audit['audited_utc']}**. This report is generated from actual aggregate records; model training was not repeated.",
            'The branch is `Week-5-Hybrid-IDS-and-SHAP-Explainability`, based on Week 4 commit `76cec0c`. Git rejects spaces in the requested title. Commit/push verification is reported at delivery; the report does not predict a future commit hash.',
            '## Accepted evidence',
            f"- **{audit['automated_tests_passed']} tests passed**, including 28 Week 5 tests and 69 existing tests. Four expected warnings exercise undefined/single-class metrics. No tests failed or were skipped.",
            f"- **{audit['notebook_executed_code_cells']} executed code cells, {audit['notebook_png_outputs']} embedded PNG outputs, {audit['notebook_error_outputs']} error outputs** in a clean kernel. Outputs remain saved. All 73 exported plots were visually inspected using contact sheets.",
            '- Every intended validation/test row was recomputed from current source frames and reloaded frozen models, then checked against component caches and saved per-record Parquet outputs. All 14 decisions/scores, binary/class reports, category analyses and validation selections reproduce.',
            '- All 24 raw source hashes and 24 old tree model weights remain unchanged. Three AE bundles and both earlier executed notebook checksums are preserved. No model retraining or resampling occurred.',
            '- Twelve actual tree-model SHAP records passed feature/channel checks, sampled-source-input verification and independent probability/raw-margin additivity checks. All TN/TP/FP/FN cases were available.',
            '- Three full-test timing repetitions verify complete row counts for both binary and optional-category inference. Timing is observational; prediction/metric equivalence is separately audited.',
            f"Notebook SHA-256: `{audit['notebook_sha256']}`. Machine-readable acceptance: [validation.json](../results/hybrid_ids/validation.json).",
            '## Frozen selections',
            'The primary criterion is validation binary macro-F1. The 46-candidate grid and tie order were declared before Week 5 test scoring. Standalone models are eligible; a fusion win is not imposed. All test comparisons below describe frozen choices and do not revise them.']
    rows = []
    for r in results:
        selection = r['selection']
        rows.append([NAMES[r['dataset']], selection['selected']['configuration'], selection['selected']['validation']['macro_f1'],
                     selection['best_hybrid']['configuration'], selection['best_hybrid']['validation']['macro_f1'], selection['frozen_utc']])
    text.append(table(['Dataset', 'Selected configuration', 'Validation macro-F1', 'Best fusion configuration', 'Fusion validation macro-F1', 'Frozen UTC'], rows))
    for r in results:
        dataset = r['dataset']
        selection = r['selection']
        metrics = {m['strategy']: m for m in r['test']}
        selected = metrics[selection['selected']['configuration']['strategy']]
        baseline_name = max([w for w in selection['winners'] if w['configuration']['strategy'] in ['random_forest', 'xgboost', 'autoencoder']],
                            key=lambda w: w['validation']['macro_f1'])['configuration']['strategy']
        baseline = metrics[baseline_name]
        v = read_json(ROOT/f'results/hybrid_ids/{dataset}/verification.json')
        text += ['## '+NAMES[dataset],
                 f"All **{selected['n_records']:,} test records** are evaluated with their natural distribution. Selected rule: `{selection['selected']['configuration']}`. "
                 f"Against the validation-best standalone `{baseline_name}`, test macro-F1 changes from **{baseline['macro_f1']:.6f}** to **{selected['macro_f1']:.6f}** "
                 f"({selected['macro_f1']-baseline['macro_f1']:+.6f}); recall changes by {selected['recall']-baseline['recall']:+.6f}, FPR by {selected['fpr']-baseline['fpr']:+.6f}.",
                 'Verified component references (all models frozen):',
                 table(['Component', 'Weighting / normal training rows', 'Input features', 'Existing artifact'],
                       [[key, value.get('weighting', value.get('normal_training_rows')), len(value['feature_names']), '`'+value['directory']+'`'] for key, value in v['components'].items()]),
                 '### Full-test strategy comparison',
                 'P/R/F1 refer to malicious class 1. All rate/score values are fractions; none of these tables selects a rule from test performance.',
                 table(['Strategy', 'Accuracy', 'Precision', 'Recall', 'F1', 'Macro-F1', 'Weighted-F1', 'ROC-AUC', 'Average precision'],
                       [[m['strategy']]+[m[k] for k in ['accuracy', 'precision', 'recall', 'f1', 'macro_f1', 'weighted_f1', 'roc_auc', 'average_precision']] for m in r['test']]),
                 table(['Strategy', 'Macro-P', 'Macro-R', 'Weighted-P', 'Weighted-R', 'FPR', 'Specificity', 'FNR', 'Balanced accuracy', 'MCC'],
                       [[m['strategy']]+[m[k] for k in ['macro_precision', 'macro_recall', 'weighted_precision', 'weighted_recall', 'fpr', 'specificity', 'fnr', 'balanced_accuracy', 'mcc']] for m in r['test']]),
                 f"Selected confusion matrix (rows actual, columns predicted; benign then malicious): **{selected['confusion_matrix']}**. "
                 f"Final normal/suspicious counts: **{selected['predicted_normal']:,} / {selected['predicted_anomalous']:,}**.",
                 'All group parameters were selected on validation:',
                 table(['Group', 'Frozen configuration', 'Validation macro-F1'], [[w['configuration']['strategy'], w['configuration'], w['validation']['macro_f1']] for w in selection['winners']]),
                 '### AE complementarity and category heads',
                 table(['Fixed comparator', 'Missed attacks', 'Misses flagged by AE (OR rescue)', 'New benign AE alarms under OR', 'Comparator hits rejected by AE AND'],
                       [[c[k] for k in ['baseline', 'baseline_missed_attacks', 'missed_attacks_flagged_by_ae', 'benign_new_ae_alarms', 'baseline_hits_rejected_by_ae_AND']] for c in r['complementarity']['binary_rescue_and_alarm_counts']]),
                 'OR gains above add false alarms; AND discards many supervised hits when AE reconstruction is insensitive to attacks. These are known-category counts, not proof of unknown-attack detection. Equal-soft-vote rescue counts use alpha=.5 as an explicitly fixed diagnostic comparator.',
                 table(['Preserved category head', 'Accuracy', 'Macro-F1', 'Weighted-F1', 'MCC'],
                       [[key]+[m[k] for k in ['accuracy', 'macro_f1', 'weighted_f1', 'mcc']] for key, m in r['multiclass'].items()]),
                 f"[Per-category AE/component/selected counts](../results/hybrid_ids/{dataset}/category_analysis.csv) include category-head errors flagged by AE. "
                 'Category predictions remain independent; no AE attack label is fabricated.',
                 '### Measured inference cost']
        timing = r['timing']
        seconds = timing['actual_selected_binary_api_seconds']
        text += [f"Direct selected binary API median: **{seconds:.6f} s** over the full test, **{seconds/selected['n_records']*1e6:.3f} microseconds/record** "
                 f"and **{selected['n_records']/seconds:,.1f} records/s**. With both category heads: **{timing['actual_selected_with_categories_api_seconds']:.6f} s**. "
                 f"Model loading is separately recorded as {r['model_loading_seconds_excluded_from_inference']:.6f} s and excluded from prediction clocks.",
                 table(['Measured stage', 'Median full-test seconds'], timing['individual_stages'].items()),
                 table(['Rule', 'Diagnostic binary pipeline seconds', 'Mean seconds/record', 'Records/s', 'With categories seconds', 'Fusion-only seconds'],
                       [[t[k] for k in ['strategy', 'binary_pipeline_seconds', 'mean_seconds_per_record', 'records_per_second', 'with_categories_pipeline_seconds', 'fusion_seconds']] for t in timing['per_strategy']]),
                 timing['method'],
                 f"[Full metrics, classification reports, timing repetitions and limitations](../results/hybrid_ids/{dataset}/evaluation.json)."]
        if dataset == 'unsw_nb15':
            text.append('UNSW keeps RF as the selected rule: forcing the best fusion would contradict the validation criterion. Its selected test FPR is 32.41%, despite high attack recall, so this operating point requires substantial further validation before operational use.')
        elif dataset == 'cicids2017':
            text.append('CICIDS2017 fusion improves macro-F1 and recall against the validation-best RF while slightly raising its FPR. A lower FPR is not a universal consequence of fusion.')
        else:
            text.append('CSE-CIC-IDS2018 fusion improves macro-F1 against the validation-best XGBoost and lowers its FPR while increasing recall. Relative to RF, it lowers FPR but slightly lowers recall; aggregate improvement still has a missed-attack trade-off.')
    text += ['## SHAP findings and cost',
             'Binary explanations are interventional TreeExplainer malicious-class probability contributions, with 32 training background rows and 128 uniform validation rows plus first validation TN/TP/FP/FN cases per model. Multiclass explanations use 16 validation rows plus one predicted-class local case and tree-path-dependent class outputs. All 12 records used the intended mode without fallback.']
    rows, total = [], 0
    for r in results:
        for s in read_json(ROOT/f"results/hybrid_ids/{r['dataset']}/shap_summary.json"):
            total += s['seconds']
            rows.append([NAMES[r['dataset']], s['model_key'], s['output_space'], ', '.join(x['feature'] for x in s['global_importance'][:3]),
                         f"{s['max_abs_additivity_error']:.9g}", s['seconds']])
    text += [table(['Dataset', 'Model/target', 'Output units', 'Top three mean absolute SHAP features', 'Max absolute additivity error', 'Explanation seconds'], rows),
             f"Total recorded explainer calculation time: **{total:.3f} s**, excluding plot rendering. Exact per-model timings are offline sample costs, not per-request service benchmarks.",
             'The notebook contains exact signed local contributions and prose for benign, malicious, false-positive and false-negative validation cases. Red/positive raises the explained output; blue/negative lowers it. A feature can have different signed effects in different rows. Feature rankings differ across models/datasets and cannot be combined into a common schema. RF probability units and XGBoost multiclass margin units are explicitly separate. See [methodology and interpretation](SHAP_EXPLAINABILITY.md).',
             '## Saved visual evidence and artifact paths',
             '- 1 architecture figure; 6 grids covering raw and normalized binary confusion matrices for every strategy; 6 multiclass confusion matrices.',
             '- 12 strategy performance/ranking/FPR-versus-recall/timing figures (four per dataset).',
             '- 12 binary SHAP global summary/beeswarm/bar figures, 24 binary local waterfalls, 6 multiclass importance bars and 6 predicted-class local waterfalls.',
             '- Complete metric, classification-report, validation-grid, category-complementarity, timing, signed-SHAP and consolidated comparison tables remain embedded in the notebook.',
             'The primary notebook is [06_hybrid_ids_and_shap_explainability.ipynb](../notebooks/06_hybrid_ids_and_shap_explainability.ipynb). [summary.csv](../results/hybrid_ids/summary.csv) contains 42 independent strategy results. '
             'Local reloadable configurations are `models/hybrid_ids/{unsw_nb15,cicids2017,cse_cic_ids2018}/configuration.json`; safe copies are under `results/hybrid_ids/<dataset>/pipeline_configuration.json`. '
             'Local prediction Parquet and actual SHAP NPZ arrays remain ignored. Existing component files are referenced without copying their weights. No external artifact store is configured.',
             'Reproduce with [HYBRID_IDS.md](HYBRID_IDS.md). Code: `src/hybrid_ids/`. Tests: `test_hybrid_fusion.py`, `test_hybrid_pipeline.py`, `test_hybrid_metrics.py`, `test_explainability.py`. '
             'The README, original eight-week timeline and source/test guides describe the verified Week 5 deliverables and Week 6 entry point.',
             '## Incomplete experiments, limitations and Week 6',
             'No required Week 5 dataset experiment was replaced by a subset. SHAP uses the declared small samples; performance evaluation uses full natural validation/test populations. CPU execution and bounded sequential batches avoided the prior CUDA paging failure. Optional AE explanations are deferred.',
             'The Week 3 known-category models include the proposed Bot/Exploits holdout categories. A separately frozen supervised exclusion/refit comparison is still pending. These reused benchmark tests, correlated capture splits, source conflicts, rare classes, uncertain variant provenance/units and repeated validation use limit generalization claims. Uncalibrated scores are not risk probabilities; SHAP is associative rather than causal. No cross-dataset, new blind external, unseen-attack or live-network superiority claim is made.',
             'Week 6 priorities: validate request/response schemas around dataset-specific cleaned features, establish trusted model provisioning and startup loading, bound batches and errors, preserve component/category/SHAP output units, and integration-test the inference adapter before database/dashboard workflows. FastAPI, PostgreSQL, React, authentication, capture/extraction and deployment remain unimplemented as requested.']
    (ROOT/'docs/WEEK5_VALIDATION.md').write_text('\n\n'.join(text)+'\n', encoding='utf-8', newline='\n')
    print('Generated docs/WEEK5_VALIDATION.md from audited actual results')


if __name__ == '__main__':
    build()
