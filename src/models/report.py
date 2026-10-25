"""Readable notebook tables, figures, and interpretations from executed results."""
from pathlib import Path
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Markdown, display

from .experiment import summary_row
from .io import read_json

COLORS = ['#2266aa', '#59a89c', '#e08c3c', '#9b6bb0']


def heading(text, level=3):
    display(Markdown('#' * level + ' ' + text))


def table(frame, precision=6):
    def number(value):
        if np.isfinite(value) and float(value).is_integer():
            return f'{value:.0f}'
        return f'{value:.{precision}g}'
    with pd.option_context('display.max_rows', None, 'display.max_columns', None,
                           'display.max_colwidth', None, 'display.precision', precision,
                           'display.float_format', number):
        display(frame)


def title(e):
    return f"{e['dataset']} / {e['task']} / {e['family']} / {e['weighting']}"


def show_verification(root, datasets):
    for dataset in datasets:
        v = read_json(Path(root) / 'results/model_evaluation' / dataset / 'verification.json')
        heading(dataset)
        table(pd.DataFrame([{'dataset': dataset, 'features_after_transform': len(v['feature_names']),
                             'numeric_inputs': len(v['numeric_features']),
                             'categorical_inputs': ', '.join(v['categorical_features']) or 'none',
                             'split_strategy': v['split_strategy'], 'split_seed': v['seed'],
                             **v['split_rows']}]))
        display(Markdown('Targets: `target_binary` (0 benign, 1 malicious), `target_multiclass_id` '
                         '(saved Week 2 ID order below). Features use the saved training-fitted mean imputer '
                         'and one-hot encoder, **without scaling or refitting**. Destination port is excluded; '
                         'CIC2017 also excludes its duplicate header feature. Hashes match the Week 2 validation.'))
        heading('Original labels and saved target mapping', 4)
        table(pd.DataFrame(v['label_mapping']).T.rename_axis('original_label').reset_index())
        table(pd.DataFrame({'feature_order': range(len(v['feature_names'])),
                            'transformed_feature': v['feature_names']}))
        table(pd.DataFrame([{'input': k, 'parquet_type': t} for k,t in v['feature_schema'].items()]))
        for task, classes in v['classes'].items():
            heading(f'{dataset}: {task} distributions', 4)
            rows = []
            for split, counts in v['counts'].items():
                for i, count in enumerate(counts[task]):
                    rows.append({'split': split, 'class_id': i, 'class': classes[i], 'count': count,
                                 'percent': 100*count/sum(counts[task])})
            frame = pd.DataFrame(rows)
            table(frame)
            plot = frame.pivot(index='class', columns='split', values='count').reindex(classes)
            ax = plot.plot.bar(figsize=(13, 5), color=COLORS[:3], logy=True)
            ax.set(title=f'{dataset}: {task} class distribution (all rows)', xlabel='Saved class order',
                   ylabel='Records (log scale)')
            ax.tick_params(axis='x', labelrotation=55)
            plt.tight_layout(); plt.show(); plt.close()
        display(Markdown('Limitations: ' + '; '.join(v['limitations']) + '. No task is blocked. '
                         'UNSW retains its supplied test set and excludes 51,110 overlapping original training '
                         'rows from fitting. CIC splits allocate predictor groups, so row proportions differ from group quotas.'))


def search_table(results):
    rows = []
    for e in results:
        for candidate in e['candidates']:
            rows.append({'dataset': e['dataset'], 'task': e['task'], 'model': e['family'],
                         'weighting': e['weighting'], 'configuration': candidate['configuration_id'],
                         'hyperparameters': json.dumps(candidate['hyperparameters']),
                         'training_seconds': candidate['training_seconds'],
                         'selected_in_group': candidate['configuration_id'] == e['selected']['configuration_id'],
                         **{k:v for k,v in candidate['validation'].items() if k != 'per_class_recall'}})
    frame = pd.DataFrame(rows)
    frame['rank_in_dataset_task'] = frame.groupby(['dataset','task']).macro_f1.rank(method='min', ascending=False)
    return frame.sort_values(['dataset','task','macro_f1'], ascending=[True,True,False])


def show_search(results, settings):
    display(Markdown(settings['rationale']))
    for family in ['random_forest', 'xgboost']:
        heading(f'{family}: declared capacity levels')
        table(pd.DataFrame(settings[family]))
    heading('Every attempted configuration, ranked by validation macro-F1')
    frame = search_table(results)
    table(frame)
    for (dataset, task), group in frame.groupby(['dataset', 'task'], sort=False):
        ordered = group.sort_values(['model','weighting','configuration'])
        labels = [f'{r.model}\n{r.weighting} / cfg {r.configuration}' for r in ordered.itertuples()]
        fig, ax = plt.subplots(figsize=(13,4))
        ax.bar(np.arange(len(ordered)), ordered.macro_f1, color=[COLORS[i//2] for i in range(len(ordered))])
        ax.set_xticks(np.arange(len(ordered)), labels, rotation=25, ha='right')
        ax.set(title=f'{dataset}: {task} validation search (test excluded)', ylabel='Validation macro-F1', ylim=(0,1.04))
        plt.tight_layout(); plt.show(); plt.close(fig)
    heading('Selected configurations and recommendations')
    table(pd.DataFrame([{'dataset':e['dataset'], 'task':e['task'], 'model':e['family'],
                         'weighting':e['weighting'], 'configuration':e['selected']['configuration_id'],
                         'validation_macro_f1':e['selected']['validation']['macro_f1'],
                         'recommended_by_validation':e['recommended_by_validation'],
                         'hyperparameters':json.dumps(e['selected']['hyperparameters'])} for e in results]))
    display(Markdown('Within each family/weighting group, the highest validation macro-F1 wins. '
                     'The recommendation uses the highest validation macro-F1 across these group winners. '
                     'Exact ties keep declared order. No training+validation refit or test-based revision is performed.'))


def show_metrics(results, additional=False):
    common = ['dataset','task','model','weighting']
    summary = pd.DataFrame([summary_row(e) for e in results])
    if additional:
        columns = ['balanced_accuracy','mcc','cohen_kappa','macro_specificity',
                   'macro_average_precision','weighted_average_precision','binary_specificity','binary_average_precision']
    else:
        columns = ['accuracy','binary_precision','binary_recall','binary_f1','binary_fpr','binary_roc_auc',
                   'macro_precision','macro_recall','macro_f1','weighted_precision','weighted_recall','weighted_f1',
                   'macro_fpr','macro_roc_auc','weighted_roc_auc','prediction_total_seconds',
                   'prediction_seconds_per_record','throughput_records_per_second','test_records']
    table(summary[common+[c for c in columns if c in summary]])
    if additional:
        for e in results:
            heading(title(e), 4)
            table(pd.DataFrame(e['test']['per_class']))
            display(Markdown('Metric availability: ' + ' '.join(e['test']['metric_notes'])))
        heading('Repeated model-only timing procedure')
        table(pd.DataFrame([{'experiment': title(e), **e['inference']} for e in results]))


def show_confusion(results):
    for e in results:
        names = e['test']['class_order']; cm = np.asarray(e['test']['confusion_matrix'])
        norm = np.divide(cm, cm.sum(axis=1, keepdims=True), out=np.zeros(cm.shape, dtype=float),
                         where=cm.sum(axis=1, keepdims=True) != 0)
        fig, axes = plt.subplots(1,2,figsize=(17,8 if len(names)>2 else 4))
        for ax, values, normalized in zip(axes, [cm,norm], [False,True]):
            im = ax.imshow(values, cmap='Blues', vmin=0, vmax=1 if normalized else None)
            ax.set_xticks(range(len(names)), names, rotation=75, ha='right', fontsize=8)
            ax.set_yticks(range(len(names)), names, fontsize=8)
            ax.set(xlabel='Predicted class', ylabel='Actual class',
                   title='Row-normalized recall' if normalized else 'Raw counts')
            for i in range(len(names)):
                for j in range(len(names)):
                    text = f'{values[i,j]:.2f}' if normalized else str(cm[i,j])
                    ax.text(j,i,text,ha='center',va='center',fontsize=6 if len(names)>2 else 11,
                            color='white' if values[i,j] > values.max()/2 else '#222222')
            fig.colorbar(im, ax=ax, shrink=.65)
        fig.suptitle(title(e), y=1.01)
        plt.tight_layout(); plt.show(); plt.close(fig)


def show_classification_reports(results):
    for e in results:
        heading(title(e), 4)
        report = e['test']['classification_report']
        rows = {name:value for name,value in report.items() if isinstance(value,dict)}
        table(pd.DataFrame(rows).T)
        display(Markdown(f"Accuracy: **{e['test']['accuracy']:.6f}**, test support: **{e['test']['n_records']:,}**."))


def show_curves(results):
    for e in results:
        fig, axes = plt.subplots(1,2,figsize=(17,8 if e['task']=='multiclass' else 6))
        names = e['test']['class_order'] if e['task'] == 'multiclass' else ['malicious']
        for index, name in enumerate(names):
            if name not in e['test']['curves']:
                display(Markdown(f'{title(e)} / {name}: ROC/PR unavailable; see metric notes.'))
                continue
            curve = e['test']['curves'][name]
            row = next(r for r in e['test']['per_class'] if r['class'] == name)
            color = plt.get_cmap('tab20')(index)
            axes[0].plot(curve['fpr'],curve['tpr'],label=f"{name} ({row['roc_auc']:.3f})",linewidth=1.3,color=color)
            axes[1].plot(curve['recall'],curve['precision'],label=f"{name} ({row['average_precision']:.3f})",linewidth=1.3,color=color)
        axes[0].plot([0,1],[0,1],'--',color='gray')
        axes[0].set(title='One-vs-rest ROC (legend: AUC)',xlabel='False-positive rate',ylabel='True-positive rate',xlim=(0,1),ylim=(0,1.02))
        axes[1].set(title='One-vs-rest precision-recall (legend: AP)',xlabel='Recall',ylabel='Precision',xlim=(0,1),ylim=(0,1.02))
        for ax in axes:
            if len(names)>2:
                ax.legend(loc='upper center',bbox_to_anchor=(.5,-.16),fontsize=8,ncol=2)
            else:
                ax.legend(loc='lower left',fontsize=8)
            ax.grid(alpha=.2)
        fig.suptitle(title(e))
        plt.tight_layout(); plt.show(); plt.close(fig)


def show_comparisons(results):
    summary = pd.DataFrame([summary_row(e) for e in results])
    for (dataset,task), group in summary.groupby(['dataset','task'],sort=False):
        fig, axes = plt.subplots(1,2,figsize=(14,4))
        labels = [f'{r.model}\n{r.weighting}' for r in group.itertuples()]
        x = np.arange(len(group))
        for i,metric in enumerate(['accuracy','macro_f1','macro_recall']):
            axes[0].bar(x+(i-1)*.23, group[metric], .23, label=metric, color=COLORS[i])
        axes[0].set_xticks(x,labels,fontsize=8)
        axes[0].set(title=f'{dataset}: {task} full-test metrics',ylabel='Score',ylim=(0,1.05))
        axes[0].legend(fontsize=8)
        axes[1].bar(x, group.prediction_seconds_per_record*1e6,color=COLORS)
        axes[1].set_xticks(x,labels,fontsize=8)
        axes[1].set(title='Median batched probability latency',ylabel='Microseconds per record')
        plt.tight_layout(); plt.show(); plt.close(fig)
        experiments = [e for e in results if e['dataset']==dataset and e['task']==task]
        names = experiments[0]['test']['class_order']
        fig, axes = plt.subplots(2,1,figsize=(15,9),sharex=True)
        for i,e in enumerate(experiments):
            for ax,metric in zip(axes,['recall','f1-score']):
                ax.bar(np.arange(len(names))+(i-1.5)*.19,
                       [r[metric] for r in e['test']['per_class']], .19,
                       label=f"{e['family']} / {e['weighting']}",color=COLORS[i])
                ax.set(ylabel=metric,ylim=(0,1.05))
        axes[0].set_title(f'{dataset}: {task} per-class performance, full test')
        axes[0].legend(fontsize=8,ncol=2)
        axes[1].set_xticks(np.arange(len(names)),names,rotation=55,ha='right')
        plt.tight_layout(); plt.show(); plt.close(fig)
    for e in results:
        idx = np.argsort(e['feature_importance'])[-15:]
        fig,ax = plt.subplots(figsize=(10,5))
        ax.barh(np.asarray(e['feature_names'])[idx],np.asarray(e['feature_importance'])[idx],color=COLORS[0])
        ax.set(title=title(e)+' - top 15 features',xlabel=e['importance_kind'])
        plt.tight_layout(); plt.show(); plt.close(fig)
    display(Markdown('Tree importance measures fitted split usage and can favor correlated/high-cardinality '
                     'features. RF impurity and XGBoost gain use different definitions and are not causal effects '
                     'or SHAP explanations. Latency is batched scoring on this host, separate from preprocessing.'))


def show_consolidated(results):
    frame = pd.DataFrame([summary_row(e) for e in results])
    heading('Detailed final test results (binary, macro, weighted kept distinct)')
    table(frame)
    heading('Concise comparison; recommendation fixed by validation')
    table(frame[['dataset','task','model','weighting','recommended_by_validation',
                 'validation_macro_f1','accuracy','macro_f1','macro_recall','macro_fpr',
                 'macro_roc_auc','training_seconds','prediction_seconds_per_record','test_records']])
    return frame


def interpretation_markdown(results):
    paragraphs = []
    groups = {}
    for e in results:
        groups.setdefault((e['dataset'],e['task']),[]).append(e)
    for (dataset,task), experiments in groups.items():
        best = next(e for e in experiments if e['recommended_by_validation'])
        test = best['test']; sel = best['selected']
        paragraphs.append(f"### {dataset}: {task}\n\nThe validation recommendation is **{best['family']} / "
                          f"{best['weighting']}**, configuration {sel['configuration_id']}, with validation macro-F1 "
                          f"{sel['validation']['macro_f1']:.4f}. Its full-test accuracy is {test['accuracy']:.4f}, "
                          f"macro-F1 {test['macro_f1']:.4f}, and macro recall {test['macro_recall']:.4f}. "
                          f"The accuracy-minus-macro-F1 gap is {test['accuracy']-test['macro_f1']:+.4f}; "
                          'per-class results must accompany accuracy when assessing minority coverage.')
        for family in ['random_forest','xgboost']:
            a = next(e for e in experiments if e['family']==family and e['weighting']=='unweighted')
            b = next(e for e in experiments if e['family']==family and e['weighting']=='balanced')
            fpr_key = 'binary_fpr' if task=='binary' else 'macro_fpr'
            fpr_name = 'malicious binary FPR' if task=='binary' else 'mean class OvR FPR'
            rare = min(a['test']['per_class'], key=lambda row:row['support'])
            rare_b = next(row for row in b['test']['per_class'] if row['class']==rare['class'])
            paragraphs.append(f"For **{family}**, balanced versus unweighted selection changes validation macro-F1 "
                              f"by {b['selected']['validation']['macro_f1']-a['selected']['validation']['macro_f1']:+.4f}; "
                              f"test macro-F1 by {b['test']['macro_f1']-a['test']['macro_f1']:+.4f}; and {fpr_name} "
                              f"from {a['test'][fpr_key]:.6f} to {b['test'][fpr_key]:.6f}. For the least-supported "
                              f"test class **{rare['class']}** (support {rare['support']:,}), recall changes from "
                              f"{rare['recall']:.4f} to {rare_b['recall']:.4f}. Each weighting group tunes its own "
                              'capacity level, so these are comparisons of selected pipelines, not isolated causal weighting effects.')
            if task == 'multiclass':
                benign_name = 'Normal' if dataset == 'unsw_nb15' else 'BENIGN' if dataset == 'cicids2017' else 'Benign'
                benign = a['test']['class_order'].index(benign_name)
                def benign_alarm(e):
                    cm = np.asarray(e['test']['confusion_matrix'])
                    return 1 - cm[benign,benign]/cm[benign].sum()
                paragraphs.append(f"For {family}, genuinely benign records assigned to any attack category change "
                                  f"from {benign_alarm(a):.6f} to {benign_alarm(b):.6f}. This operational benign "
                                  'alarm rate differs from multiclass macro OvR FPR.')
        ordered = sorted(test['per_class'],key=lambda row:row['recall'])
        paragraphs.append('Lowest-recall classes in the recommended pipeline: '+ '; '.join(
            f"{r['class']} recall={r['recall']:.4f}, F1={r['f1-score']:.4f}, n={r['support']:,}"
            for r in ordered[:min(3,len(ordered))])+'. Highest-recall classes: '+ '; '.join(
            f"{r['class']} recall={r['recall']:.4f}, n={r['support']:,}" for r in ordered[-min(3,len(ordered)):])+'.')
        cm = np.asarray(test['confusion_matrix']).copy(); np.fill_diagonal(cm,0)
        if cm.max():
            i,j = np.unravel_index(cm.argmax(),cm.shape)
            paragraphs.append(f"The largest off-diagonal confusion by count is **{test['class_order'][i]} -> "
                              f"{test['class_order'][j]}**, {cm[i,j]:,} records. This count ranking is affected by class prevalence.")
        paragraphs.append(f"Selected-model training took {sel['training_seconds']:.2f}s; total candidate fitting "
                          f"for this family/weighting group took {sum(r['training_seconds'] for r in best['candidates']):.2f}s. "
                          f"Median full-test probability scoring took {best['inference']['prediction_total_seconds']:.4f}s "
                          f"({best['inference']['prediction_seconds_per_record']*1e6:.3f} microseconds/record). "
                          f"Training macro-F1 is {best['training']['macro_f1']:.4f}, versus validation "
                          f"{sel['validation']['macro_f1']:.4f}; the signed gap is "
                          f"{best['training']['macro_f1']-sel['validation']['macro_f1']:+.4f}. "
                          'A positive gap can indicate overfitting, but split prevalence and small class supports also affect it.')
    for dataset in dict.fromkeys(e['dataset'] for e in results):
        binary = next(e for e in results if e['dataset']==dataset and e['task']=='binary' and e['recommended_by_validation'])
        multi = next(e for e in results if e['dataset']==dataset and e['task']=='multiclass' and e['recommended_by_validation'])
        paragraphs.append(f"For {dataset}, validation-selected binary macro-F1 on test is {binary['test']['macro_f1']:.4f} "
                          f"and multiclass macro-F1 is {multi['test']['macro_f1']:.4f}. Binary scoring combines every "
                          'attack into one class; it cannot establish attack-category identification performance.')
    paragraphs.append('### Scope and limitations\n\nAll experiments use full original active splits and no resampling. '
                      'The small tree budgets constrain capacity and search coverage. Group-isolated benchmark splits '
                      'cannot establish chronological, host-independent, or cross-network performance. Source-label '
                      'conflicts and extremely rare classes limit inference. UNSW quarantine and CIC group multiplicities '
                      'change class proportions. Macro ROC-AUC can remain high while rare-class recall is poor; '
                      'score ranking does not guarantee a useful hard decision at the default argmax threshold. '
                      'No threshold was tuned on test. Timing varies with cache, concurrent load and hardware.')
    return '\n\n'.join(paragraphs)


def show_interpretation(results):
    display(Markdown(interpretation_markdown(results)))


def show_conclusion(results):
    table(pd.DataFrame([{'dataset':e['dataset'],'task':e['task'],'recommended_model':e['family'],
                         'weighting':e['weighting'],'validation_macro_f1':e['selected']['validation']['macro_f1'],
                         'test_macro_f1':e['test']['macro_f1'],'artifact':e['model_directory']}
                        for e in results if e['recommended_by_validation']]))
    display(Markdown('All 24 family/weighting winners are stored locally with native XGBoost or trusted-local '
                     'joblib serialization, checksums, label maps, feature order, software versions, split hashes, '
                     'validation decisions and test metrics. The original Week 2 transformer is referenced by path '
                     'and SHA-256. Large artifacts and transformed caches are ignored by Git; tracked metadata and '
                     'the full-data runner reproduce them. `models.save_models.predict_raw` predicts from cleaned '
                     'Week 2-schema frames.\n\n**Week 4:** establish a separate, leakage-controlled unseen-attack '
                     'protocol before training the benign-only autoencoder. Current supervised models have seen '
                     'all known categories, including the proposed holdout; they are not unseen-attack baselines. '
                     'Anomaly detection, hybrid integration, SHAP, API/dashboard work and cross-dataset evaluation '
                     'remain future stages.'))
