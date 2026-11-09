"""Visible notebook tables, full-population aggregate plots and measured interpretations."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown
from models.io import read_json, sha256, write_json
from .autoencoder import DenseAutoencoder
from .experiment import summary_table

NAMES = {'unsw_nb15': 'UNSW-NB15', 'cicids2017': 'CICIDS2017', 'cse_cic_ids2018': 'CSE-CIC-IDS2018'}
FIGURE_INVENTORY = []


def heading(dataset):
    display(Markdown('### ' + NAMES[dataset]))


def show(figure):
    figure.tight_layout()
    root = Path(__file__).resolve().parents[2]
    path = root / 'tmp/week4_figures' / f'{len(FIGURE_INVENTORY)+1:02d}.png'
    path.parent.mkdir(parents=True,exist_ok=True)
    figure.savefig(path,dpi=140,bbox_inches='tight')
    FIGURE_INVENTORY.append({'figure':len(FIGURE_INVENTORY)+1,'path':path.relative_to(root).as_posix(),
                             'panel_titles':[a.get_title() for a in figure.axes if a.get_title()],
                             'sha256':sha256(path)})
    write_json(root/'results/anomaly_detection/figure_inventory.json',FIGURE_INVENTORY)
    display(figure)
    plt.close(figure)


def inspect_datasets(root, settings):
    rows = []
    for dataset in settings['datasets']:
        m = read_json(root / 'reports/week2' / dataset / 'manifest.json')
        normal = m['transformations']['autoencoder']
        benign = [k for k, v in m['label_mapping'].items() if v['binary'] == 0]
        rows.append({'dataset': NAMES[dataset], **{k: m['split']['split_rows'][k] for k in ['train','validation','test']},
                     'AE_features': len(normal['output_columns']), 'benign_train_used': normal['fit_rows'],
                     'original_label_column': 'attack_cat (binary label also verified)' if dataset == 'unsw_nb15' else 'Label',
                     'benign_source_labels': ', '.join(benign), 'raw_files': len(m['sources'])})
    display(pd.DataFrame(rows))
    for dataset in settings['datasets']:
        heading(dataset)
        m = read_json(root / 'reports/week2' / dataset / 'manifest.json')
        display(pd.DataFrame([{'original_label': k, **v} for k, v in m['label_mapping'].items()]))
        # Counts already independently audited in Week 3; Week 4 verifies all current targets again.
        v = read_json(root / 'results/model_evaluation' / dataset / 'verification.json')
        counts = pd.DataFrame({split: v['counts'][split]['multiclass'] for split in ['train','validation','test']},
                              index=v['classes']['multiclass'])
        counts.index.name = 'category'
        display(counts)
        fig, ax = plt.subplots(figsize=(12, 5))
        counts.plot.bar(ax=ax, logy=True)
        ax.set(title=f'{NAMES[dataset]}: unchanged natural split distributions', ylabel='Records (log scale)', xlabel='Source category')
        show(fig)
        display(Markdown(f"Source location: `{read_json(root/'data/datasets.json')[dataset]}`. "
                         f"{len(m['sources'])} files; source hashes and exact names are recorded in the Week 2 manifest. "
                         f"Split method: **{m['split']['method']}**. No cross-dataset mixing or resampling."))
    display(Markdown('Limitations: within-benchmark predictor-group splits; capture/host/time independence is unproven. '
                     'Source-label conflicts, rare categories, derivative provenance and some units remain unresolved. '
                     'UNSW preserves its supplied test and excludes 51,110 overlapping original training rows.'))


def features(root, settings):
    for dataset in settings['datasets']:
        heading(dataset)
        m = read_json(root / 'reports/week2' / dataset / 'manifest.json')
        spec = m['transformations']['autoencoder']
        assert sha256(root / spec['path']) == spec['sha256']
        transformer = joblib.load(root / spec['path'])
        display(pd.DataFrame({'position': range(len(transformer.output_columns_)), 'model_input': transformer.output_columns_}))
        display(pd.DataFrame([{'feature': key, **value} for key, value in m['features']['decisions'].items()
                              if value['action'] != 'retain']))
        display(Markdown(f"**Benign-only fitted rows: {transformer.fit_rows_:,}.** Artifact `{spec['path']}` matches its manifest SHA-256. "
                         'Selection is `split=train AND target_binary=0 AND group_has_attack=0`. '
                         'Numeric missing values use benign-training means, followed by benign-training StandardScaler; '
                         'categorical blocks use the benign-training vocabulary and remain 0/1. '
                         'Unseen categories encode all zeros. Constants remain in the stable Week 2 schema; no clipping or new feature selection. '
                         'Labels, split/group markers and identifiers are excluded. The experiment independently recomputes fitting statistics.'))
        if transformer.categorical:
            display(pd.DataFrame([{'feature': k, 'benign_training_categories': ', '.join(v)} for k, v in transformer.categories_.items()]))


def architecture(root, settings):
    rows = []
    for dataset in settings['datasets']:
        m = read_json(root / 'reports/week2' / dataset / 'manifest.json')
        dimension = len(m['transformations']['autoencoder']['output_columns'])
        for spec in settings['architectures']:
            hidden = [min(spec['hidden'][0], dimension - 8), spec['hidden'][1]]
            model = DenseAutoencoder(dimension, hidden, spec['bottleneck'])
            rows.append({'dataset': NAMES[dataset], 'candidate': spec['id'],
                         'dimensions': ' -> '.join(map(str, model.dimensions)),
                         'input_dim': dimension, 'bottleneck_dim': spec['bottleneck'],
                         'parameters': sum(p.numel() for p in model.parameters())})
    display(pd.DataFrame(rows))
    display(Markdown('Symmetric fully connected networks: ReLU after every hidden layer, including the bottleneck; linear output '
                     'because standardized numeric values are unbounded and may be negative. The first hidden layer is capped at input dimension minus eight. '
                     'Both capacities are fitted on the full eligible normal population; selection minimizes benign validation MSE. '
                     'This compares two resource-bounded baselines and does not establish an optimal architecture.'))
    display(pd.DataFrame([{'setting': k, 'value': str(settings[k])} for k in
                         ['seed','device','cpu_threads','optimizer','loss','learning_rate','batch_size','max_epochs','patience','min_delta','selection']]))


def training(results):
    for r in results:
        heading(r['dataset'])
        display(pd.DataFrame([{k: c[k] for k in ['architecture_id','dimensions','normal_training_rows','normal_validation_rows',
                                                'epochs_completed','best_epoch','best_validation_mse','training_seconds','parameter_count','device']}
                              for c in r['candidates']]))
        fig, ax = plt.subplots(figsize=(10, 4))
        for c in r['candidates']:
            history = pd.DataFrame(c['history'])
            display(Markdown(f"**{c['architecture_id']} epoch history (every completed epoch):**"))
            display(history)
            ax.plot(history.epoch, history.train_mse, label=c['architecture_id'] + ' train (online)')
            ax.plot(history.epoch, history.validation_mse, '--', label=c['architecture_id'] + ' benign validation')
        ax.set(title=NAMES[r['dataset']] + ': full normal-only training histories', xlabel='Epoch', ylabel='Mean squared reconstruction error', yscale='log')
        ax.legend()
        show(fig)
        display(Markdown(f"Selected **{r['selected']['architecture_id']}**, best epoch **{r['selected']['best_epoch']}**. "
                         f"Reloaded checkpoint normal-training MSE: **{r['selected_checkpoint_normal_training_statistics']['mean']:.6g}**; "
                         f"best benign-validation MSE: **{r['selected']['best_validation_mse']:.6g}**. "
                         'Training history loss is accumulated during parameter updates; the checkpoint training diagnostic is a separate final full normal pass. '
                         'Both optimizer and normal-validation monitoring time are included in training duration.'))


def error_analysis(results):
    for r in results:
        heading(r['dataset'])
        distribution = r['validation_distribution']
        display(pd.DataFrame([{'validation_group': name, **g['statistics']} for name, g in distribution['groups'].items()]))
        bins = np.asarray(distribution['histogram_log1p_mse_bin_edges'])
        fig, ax = plt.subplots(figsize=(9,3.8))
        ax.stairs(distribution['groups']['benign']['histogram_counts'],bins,label='All benign validation records')
        ax.axvline(np.log1p(r['primary_threshold']['value']),color='tab:red',linestyle='--',label='Primary benign P99 threshold')
        ax.set(title=NAMES[r['dataset']]+': benign validation reconstruction error',
               xlabel='log(1 + per-record MSE)',ylabel='Records (log count)',yscale='log')
        ax.legend()
        show(fig)
        fig, axes = plt.subplots(1, 2, figsize=(13, 4))
        for name, g in distribution['groups'].items():
            counts = np.asarray(g['histogram_counts'])
            axes[0].stairs(counts, bins, label=name)
            axes[1].stairs(counts / counts.sum(), bins, label=name)
        axes[0].set(title='Validation error counts (all records)', xlabel='log(1 + per-record MSE)', ylabel='Records', yscale='log')
        axes[1].set(title='Benign versus attack validation errors', xlabel='log(1 + per-record MSE)', ylabel='Fraction per bin', yscale='log')
        for row in r['threshold_comparison']:
            if not row['threshold']['uses_attack_validation_labels']:
                axes[1].axvline(np.log1p(row['threshold']['value']), linestyle='--', alpha=.65, label=row['threshold']['method'])
        for ax in axes:
            ax.legend(fontsize=8)
        show(fig)
        stats = []
        for row in distribution['categories']:
            # bxp shows exact full-data quantiles; extreme outlier points intentionally suppressed.
            stats.append({'label': row['category'], 'q1': np.log1p(row['p25']), 'med': np.log1p(row['median']),
                          'q3': np.log1p(row['p75']), 'whislo': np.log1p(row['min']), 'whishi': np.log1p(row['p95'])})
        fig, ax = plt.subplots(figsize=(12, 5))
        ax.bxp(stats, showfliers=False)
        ax.tick_params(axis='x', rotation=65)
        ax.set(title=NAMES[r['dataset']] + ': validation category reconstruction errors',
               ylabel='log(1 + MSE); boxes Q1-Q3, whiskers min-P95', xlabel='Verified source category (evaluation only)')
        show(fig)
        display(pd.DataFrame(distribution['categories']))


def threshold_selection(results):
    for r in results:
        heading(r['dataset'])
        rows = []
        for c in r['threshold_comparison']:
            t = c['threshold']
            rows.append({**t, **{f'validation_{k}': c['validation'][k] for k in ['precision','recall','f1','macro_f1','fpr','accuracy']}})
        display(pd.DataFrame(rows))
        fig, axes = plt.subplots(1,2,figsize=(13,4))
        for row in r['threshold_comparison']:
            t,v=row['threshold'],row['validation']
            label=t['method']+(' [primary]' if t['primary'] else '')
            size=100 if t['primary'] else 50
            axes[0].scatter(v['fpr'],v['recall'],s=size,label=label)
            axes[1].scatter(v['recall'],v['precision'],s=size,label=label)
        axes[0].set(title=NAMES[r['dataset']]+': validation threshold trade-off',
                    xlabel='Benign false-positive rate',ylabel='Attack detection recall',ylim=(0,1.05))
        axes[1].set(title='Validation precision versus recall',xlabel='Attack detection recall',
                    ylabel='Anomalous precision',xlim=(0,1.05),ylim=(0,1.05))
        axes[1].legend(fontsize=7,loc='best')
        show(fig)
        normal = r['validation_distribution']['groups']['benign']['statistics']
        stat = next(c['threshold'] for c in r['threshold_comparison'] if c['threshold']['method'] == 'mean_plus_3std')
        display(Markdown(f"Statistical threshold: mean + 3 population standard deviations = {stat['mean']:.6g} + 3 x {stat['population_std']:.6g} "
                         f"= **{stat['value']:.6g}**. Benign-error skewness **{normal['skewness']:.4g}**, excess kurtosis **{normal['excess_kurtosis']:.4g}**. "
                         'These distribution diagnostics and plots must be considered before using a Gaussian-tail interpretation; none is assumed. '
                         'The mean-plus-standard-deviation rule is a descriptive alternative, not a guaranteed false-alarm bound.'))
        t = r['primary_threshold']
        display(Markdown(f"**Primary: {t['method']}, T = {t['value']:.9g}**, calibrated on {t['benign_calibration_rows']:,} benign validation records. "
                         f"Observed benign validation FPR: **{t['observed_benign_validation_fpr']:.3%}**. "
                         'The predeclared P99 baseline aims for roughly 1% empirical benign validation alarms (ties and linear quantile interpolation can change this). '
                         'P95/P97.5 explore greater sensitivity at more false alarms. '
                         'The labeled maximum-anomaly-F1 threshold uses attack validation labels and is a separate secondary analysis. '
                         'Its recall/F1 cannot be presented as normal-only threshold calibration. '
                         'Architecture, epoch and all thresholds are frozen before test scoring. Reusing benign validation for selection and calibration can make the nominal FPR optimistic.'))


def predictions(results):
    for r in results:
        heading(r['dataset'])
        display(pd.DataFrame([{'split': name, 'total_records': r[name]['n_records'],
                              'predicted_normal': r[name]['predicted_normal'], 'predicted_anomalous': r[name]['predicted_anomalous'],
                              'threshold': r['primary_threshold']['value'], 'full_predictions': r['prediction_artifacts'][name]['path']}
                             for name in ['validation','test']]))
        display(Markdown('The following 20 rows illustrate scores and decisions only. Every validation/test record is scored, '
                         'saved in the checksummed local Parquet files above, and included in the confusion matrix, metrics and category tables. '
                         'Prediction is 0 when error <= T and 1 when error > T. The model produces no attack-category prediction.'))
        display(pd.DataFrame(r['prediction_preview']))


def metrics(results):
    display(summary_table(results))
    for r in results:
        heading(r['dataset'])
        display(pd.DataFrame([{'metric': k, 'test_value': v} for k, v in r['test'].items()
                              if k not in ['curves','confusion_matrix','classification_report','metric_notes','class_order']]))
        display(pd.DataFrame([r['inference']]))
        display(Markdown(' '.join(r['test']['metric_notes'])))
    display(Markdown('Positive class = anomalous (1). FPR = benign predicted anomalous / all benign; specificity = 1 - FPR. '
                     'ROC-AUC and AP use every continuous reconstruction score. AP is not trapezoidal PR area. '
                     'Inference is reconstruction forward time only, after warmup, measured over all test records in batches with GPU synchronization. '
                     'The median of three summed passes excludes loading, preprocessing, transfers, error aggregation and thresholding. '
                     'Training/search durations and hardware are recorded separately. These figures are not end-to-end live IDS latency.'))


def confusion_and_reports(results):
    for r in results:
        heading(r['dataset'])
        cm = np.asarray(r['test']['confusion_matrix'])
        display(pd.DataFrame(cm, index=['actual normal','actual anomalous'], columns=['predicted normal','predicted anomalous']))
        report = r['test']['classification_report']
        display(pd.DataFrame({k:v for k,v in report.items() if isinstance(v,dict)}).T)
        fig, axes = plt.subplots(1, 2, figsize=(10, 4))
        normalized = np.divide(cm, cm.sum(axis=1,keepdims=True), out=np.zeros_like(cm,dtype=float), where=cm.sum(axis=1,keepdims=True)>0)
        for ax, values, title in zip(axes, [cm,normalized], ['Raw counts','Row-normalized']):
            im = ax.imshow(values, cmap='Blues', vmin=0)
            for (i,j), value in np.ndenumerate(values):
                ax.text(j,i, f'{value:,}' if title=='Raw counts' else f'{value:.3f}',ha='center',va='center',
                        color='white' if value > values.max() * .55 else 'black')
            ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['normal','anomalous'],yticklabels=['normal','anomalous'],
                   xlabel='Predicted class',ylabel='Actual class',title=NAMES[r['dataset']] + '\n' + title)
            fig.colorbar(im,ax=ax,shrink=.75)
        show(fig)


def curves_and_categories(results):
    for r in results:
        heading(r['dataset'])
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        axes[0].plot(*r['test']['curves']['roc'],label=f"AUC={r['test']['roc_auc']:.4f}")
        axes[0].plot([0,1],[0,1],'--',color='grey',label='Chance')
        axes[0].set(title='Test ROC: reconstruction score',xlabel='False-positive rate',ylabel='True-positive rate',xlim=(0,1),ylim=(0,1))
        axes[1].plot(*r['test']['curves']['pr'],label=f"AP={r['test']['average_precision']:.4f}")
        cm = np.asarray(r['test']['confusion_matrix'])
        axes[1].axhline(cm[1].sum()/cm.sum(),linestyle='--',color='grey',label='Attack prevalence')
        axes[1].set(title='Test precision-recall',xlabel='Recall',ylabel='Anomalous precision',xlim=(0,1),ylim=(0,1))
        for ax in axes:
            ax.legend()
        show(fig)
        attack = [c for c in r['category_analysis'] if not c['benign']]
        display(pd.DataFrame([{k:v for k,v in c.items() if k != 'error_statistics'} for c in r['category_analysis']]))
        fig, ax = plt.subplots(figsize=(12, 4))
        ax.bar([c['category'] for c in attack],[c['detection_rate'] for c in attack])
        ax.set(title=NAMES[r['dataset']] + ': attack-category detection by binary anomaly model',xlabel='Actual category',ylabel='Detected / category support',ylim=(0,1))
        ax.tick_params(axis='x',rotation=65)
        show(fig)
        display(Markdown('Category names come from ground truth for analysis. Anomalous/normal counts mean detected/missed for attack rows; '
                         'for benign rows they mean false alarms/correct normals. No attack type is predicted. '
                         'ROC/PR plot coordinates are thinned to at most 600 points; AUC/AP and all metrics use every test score.'))
        stats=[]
        for row in r['test_distribution']['categories']:
            stats.append({'label':row['category'],'q1':np.log1p(row['p25']),'med':np.log1p(row['median']),
                          'q3':np.log1p(row['p75']),'whislo':np.log1p(row['min']),'whishi':np.log1p(row['p95'])})
        fig,ax=plt.subplots(figsize=(12,5))
        ax.bxp(stats,showfliers=False)
        ax.axhline(np.log1p(r['primary_threshold']['value']),linestyle='--',color='tab:red',label='Frozen primary threshold')
        ax.set(title=NAMES[r['dataset']]+': held-out test category reconstruction errors',
               xlabel='Actual source category (evaluation only)',ylabel='log(1 + MSE); boxes Q1-Q3, whiskers min-P95')
        ax.tick_params(axis='x',rotation=65)
        ax.legend()
        show(fig)


def consolidated(results):
    table = summary_table(results)
    display(table)
    display(pd.concat([pd.DataFrame([{'dataset': NAMES[r['dataset']], **{k:v for k,v in row.items() if k!='error_statistics'}}
                                    for row in r['category_analysis'] if not row['benign']]) for r in results],ignore_index=True))
    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    table.set_index('dataset')[['accuracy','precision','recall','f1','macro_f1','fpr','roc_auc','average_precision']].plot.bar(ax=axes[0])
    axes[0].set(title='Independent full-test metrics at benign P99',ylabel='Metric value',xlabel='Dataset',ylim=(0,1.05))
    axes[0].legend(fontsize=7,ncol=2)
    axes[0].tick_params(axis='x',rotation=20)
    axes[1].bar(table.dataset,table.mean_seconds_per_record*1e6)
    axes[1].set(title='Model-only test inference time',xlabel='Dataset',ylabel='Mean microseconds per record')
    axes[1].tick_params(axis='x',rotation=20)
    show(fig)
    display(Markdown('Datasets have different schemas, class proportions and capture conditions. These side-by-side results are independent benchmark summaries, '
                     'not cross-dataset generalization experiments. See saved environment records for timing hardware and versions.'))


def interpretations(results):
    for r in results:
        heading(r['dataset'])
        t = r['test']
        attacks = sorted([c for c in r['category_analysis'] if not c['benign'] and c['support']],key=lambda c:c['detection_rate'])
        best, worst = attacks[-1], attacks[0]
        primary = r['primary_threshold']
        chosen = r['selected']
        train_mse = r['selected_checkpoint_normal_training_statistics']['mean']
        validation_mse = chosen['best_validation_mse']
        normal_med = r['test_distribution']['groups']['benign']['statistics']['median']
        attack_med = r['test_distribution']['groups']['attack']['statistics']['median']
        val_best = max(r['threshold_comparison'],key=lambda c:c['validation']['f1'])
        comparison = pd.DataFrame([{'method':c['threshold']['method'],'primary':c['threshold']['primary'],
                                   'labeled_calibration':c['threshold']['uses_attack_validation_labels'],
                                   **{f'validation_{k}':c['validation'][k] for k in ['fpr','recall','f1']},
                                   **{f'test_{k}':c['test'][k] for k in ['fpr','recall','f1']}}
                                  for c in r['threshold_comparison']])
        display(comparison)
        validation_categories={c['category']:c for c in r['validation_distribution']['categories']}
        validation_attack_n=sum(validation_categories[c['category']]['n'] for c in attacks)
        test_attack_n=sum(c['support'] for c in attacks)
        display(pd.DataFrame([{'actual_category':c['category'],
                               'validation_support':validation_categories[c['category']]['n'],
                               'test_support':c['support'],
                               'validation_attack_share':validation_categories[c['category']]['n']/validation_attack_n,
                               'test_attack_share':c['support']/test_attack_n,
                               'test_detection_rate':c['detection_rate']} for c in attacks]))
        display(Markdown(f"Primary-threshold attack recall is **{r['validation']['recall']:.2%} on validation** and **{t['recall']:.2%} on test**; "
                         f"benign FPR is **{r['validation']['fpr']:.2%}** and **{t['fpr']:.2%}**, respectively. "
                         'The category-support table shows the actual attack-mixture differences under the preserved split policies. '
                         'Changes in category mixture and within-category scores can change overall detection substantially even when benign FPR is similar. '
                         'This comparison alone does not establish overfitting of the normal reconstruction model, and no test result is used to change its threshold.'))
        display(Markdown(f"The selected checkpoint has normal training MSE **{train_mse:.5g}** and benign validation MSE **{validation_mse:.5g}**. "
                         f"Its best epoch is {chosen['best_epoch']} of {chosen['epochs_completed']} completed; "
                         f"{'the best epoch precedes the final epoch, so further training did not improve the selected validation minimum' if chosen['best_epoch']<chosen['epochs_completed'] else 'the validation minimum occurs at the epoch limit, so convergence is not established'}. "
                         'Inspect the loss curves for sustained divergence; a low training error alone does not establish attack separation. '
                         f"Test median errors are benign **{normal_med:.5g}**, attack **{attack_med:.5g}**. "
                         f"Continuous-score ROC-AUC is **{t['roc_auc']:.4f}**, AP **{t['average_precision']:.4f}**. "
                         f"At the predeclared **{primary['method']}** threshold, attack recall is **{t['recall']:.2%}**, "
                         f"FPR **{t['fpr']:.2%}**, anomalous F1 **{t['f1']:.4f}**, macro-F1 **{t['macro_f1']:.4f}**. "
                         f"Highest category detection: **{best['category']}**, {best['detection_rate']:.2%} ({best['anomalous']:,}/{best['support']:,}); "
                         f"lowest: **{worst['category']}**, {worst['detection_rate']:.2%} ({worst['anomalous']:,}/{worst['support']:,}). "
                         'Missed attacks have errors at or below T; unusualness is an imperfect proxy for maliciousness.'))
        display(Markdown(f"On labeled validation data, **{val_best['threshold']['method']}** has the highest anomalous F1 "
                         f"({val_best['validation']['f1']:.4f}) among these candidates. This criterion favors the displayed precision/recall trade-off, "
                         'whereas P99 keeps a predeclared normal-only calibration baseline. No deployment-optimal threshold is established without a false-alarm/detection cost target. '
                         'Lower percentile thresholds flag a superset of records and therefore trade more false alarms for equal or greater detection. '
                         f"Selected-candidate training took **{chosen['training_seconds']:.2f} s**, the two-candidate search **{r['total_search_training_seconds']:.2f} s**; "
                         f"model-only inference is **{r['inference']['records_per_second']:,.0f} records/s** in the recorded batches."))
        display(Markdown(' '.join(r['limitations'])))


def readiness(results):
    rows = []
    for r in results:
        rows.append({'dataset': NAMES[r['dataset']], 'model': r['model_directory']+'/model.pt',
                     'preprocessor': r['model_directory']+'/preprocessing.joblib',
                     'configuration_schema_threshold_mapping_history': r['model_directory']+'/metadata.json',
                     'threshold_record': 'results/anomaly_detection/'+r['dataset']+'/thresholds.json',
                     'model_sha256':r['model_sha256'], 'reload_verified':r['reload_validation_verified']})
    display(pd.DataFrame(rows))
    display(Markdown('Week 5 can call `anomaly_detection.save_artifacts.predict_cleaned` with a Week 2 cleaned, dataset-specific feature frame. '
                     'It returns continuous reconstruction error, the frozen threshold and a binary decision; it does not return probabilities or attack types. '
                     'Next: evaluate fusion with the supervised baselines against standalone performance and false alarms; '
                     'define score semantics and conflict handling; develop classifier explanations without calling them anomaly explanations. '
                     'All attack categories were absent from autoencoder/scaler fitting. Existing Week 3 models saw those categories, so a comparative unseen-attack claim '
                     'requires a separately frozen, group-aware supervised exclusion protocol with refitted preprocessing. That experiment is pending, '
                     'as are hybrid integration, SHAP, API, dashboard, database, live capture and cross-dataset evaluation. '
                     'Model/data binaries remain local and ignored; tracked code, configurations, aggregate records and this executed notebook support reproduction.'))
