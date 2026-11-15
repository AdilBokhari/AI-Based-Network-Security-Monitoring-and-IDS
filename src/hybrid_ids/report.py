"""Saved notebook evidence: independent strategy metrics, measured timing and direct tree SHAP."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from IPython.display import display,Markdown
from models.io import read_json,write_json,sha256
from .experiment import summary_table

ROOT=Path(__file__).resolve().parents[2]
NAMES={'unsw_nb15':'UNSW-NB15','cicids2017':'CICIDS2017','cse_cic_ids2018':'CSE-CIC-IDS2018'}
FIGURES=[]
METRICS=['accuracy','precision','recall','f1','macro_precision','macro_recall','macro_f1',
         'weighted_precision','weighted_recall','weighted_f1','fpr','specificity','fnr',
         'balanced_accuracy','mcc','cohen_kappa','roc_auc','average_precision','n_records']


def heading(dataset):
    display(Markdown('### '+NAMES[dataset]))


def show(figure):
    figure.tight_layout()
    path=ROOT/'tmp/week5_figures'/f'{len(FIGURES)+1:03d}.png'
    path.parent.mkdir(parents=True,exist_ok=True)
    figure.savefig(path,dpi=140,bbox_inches='tight')
    FIGURES.append({'figure':len(FIGURES)+1,'path':path.relative_to(ROOT).as_posix(),
                    'titles':[a.get_title() for a in figure.axes if a.get_title()],'sha256':sha256(path)})
    write_json(ROOT/'results/hybrid_ids/figure_inventory.json',FIGURES)
    display(figure)
    plt.close(figure)


def metric_table(records):
    return pd.DataFrame([{'strategy':r['strategy'],**{k:r.get(k) for k in METRICS}} for r in records])


def artifact_verification(root,settings):
    preflight=read_json(root/'results/hybrid_ids/preflight.json')
    display(pd.DataFrame([{k:v for k,v in preflight['environment'].items() if k!='versions'}]))
    display(pd.DataFrame([{'package':k,'version':v} for k,v in preflight['environment']['versions'].items()]))
    display(pd.DataFrame(preflight['notebooks']))
    for dataset in settings['datasets']:
        heading(dataset)
        v=read_json(root/f'results/hybrid_ids/{dataset}/verification.json')
        display(pd.DataFrame([{'split':s,'records':n,'benign':v['counts'][s]['binary'][0],
                              'attack':v['counts'][s]['binary'][1]} for s,n in v['split_rows'].items()]))
        display(pd.DataFrame([{'component':key,'directory':value['directory'],
                              'target':value.get('task','normal-only reconstruction'),
                              'input_columns':len(value['feature_names']),
                              'weighting':value.get('weighting'),
                              'validation_macro_f1':value.get('validation_macro_f1'),
                              'configuration':value.get('configuration',value.get('architecture')),
                              'saved_threshold':value.get('threshold',{}).get('value'),
                              'preprocessing':value.get('preprocessing',{}).get('path','copied benign-only preprocessing.joblib')}
                             for key,value in v['components'].items()]))
        display(pd.DataFrame([{'original_label':key,**value} for key,value in v['label_mapping'].items()]))
        display(Markdown('**Exact expanded feature ordering:** supervised and normal-only branches are separate. '
                         'Numeric imputation and one-hot vocabularies remain frozen; only the AE branch standardizes numeric features.'))
        display(pd.DataFrame({'position':range(len(v['feature_names'])),'supervised_feature':v['feature_names']}))
        display(pd.DataFrame({'position':range(len(v['ae_feature_names'])),'AE_feature':v['ae_feature_names']}))
    display(Markdown(f"Preflight verified **{len(preflight['raw_files'])} original source hashes**, **24 prior supervised model files**, "
                     '**three autoencoder bundles**, and the Week 3/4 executed-notebook checksums. '
                     'The selected components are one validation-best RF and XGBoost per binary/multiclass target plus the frozen benign-P99 AE. '
                     'There is no retraining, resampling, dataset pooling or cross-dataset evaluation.'))


def architecture():
    fig,ax=plt.subplots(figsize=(13,5.8))
    ax.set(xlim=(0,13),ylim=(0,6));ax.axis('off')
    boxes=[(4.5,5,4,0.7,'Week 2 cleaned feature frame'),
           (1,3.7,5,0.8,'Saved supervised imputation + encoding\nunscaled; stable feature order'),
           (8,3.7,4,0.8,'Saved benign-only AE transform\nstandardized; own vocabulary'),
           (.5,2,3,0.8,'RF binary probability\n+ separate RF category head'),
           (4.2,2,3,0.8,'XGBoost binary probability\n+ separate category head'),
           (8.5,2,3,0.8,'AE reconstruction error E\nfrozen normal P99 threshold T'),
           (3.6,.3,6.1,.8,'Validation-selected transparent fusion\nbinary flag + score + independent component/category signals')]
    for x,y,w,h,label in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.08',facecolor='#e8f0fb',edgecolor='#41668d'))
        ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=9)
    for start,end in [((6.5,5),(3.5,4.5)),((6.5,5),(10,4.5)),((3.5,3.7),(2,2.8)),
                      ((3.5,3.7),(5.7,2.8)),((10,3.7),(10,2.8)),((2,2),(5,1.1)),((5.7,2),(6.5,1.1)),((10,2),(8,1.1))]:
        ax.annotate('',xy=end,xytext=start,arrowprops={'arrowstyle':'->','color':'#41668d'})
    ax.set_title('Dataset-specific frozen-component hybrid IDS',fontsize=14)
    show(fig)
    display(Markdown('The primary decision is binary. RF/XGBoost multiclass predictions remain separate known-category outputs; '
                     'an AE-only signal is an anomaly suspicion and never an invented attack category. '
                     'The cleaned-frame interface always computes all three binary components; optional category heads add diagnostic classification cost. '
                     'SHAP explains tree outputs separately from the transparent fusion rule.'))


def baselines(results):
    for r in results:
        heading(r['dataset'])
        display(metric_table([m for m in r['test'] if m['strategy'] in ['random_forest','xgboost','autoencoder']]))
        display(Markdown('These use the same frozen Week 3/4 models and original natural test rows. '
                         'Every strategy uses 0 = normal/benign, 1 = malicious/anomalous. Ranking metrics use continuous model/rule scores.'))


def strategies(results):
    rules=[('random_forest','RF p > .5','RF p'),('xgboost','XGB p > .5','XGB p'),
           ('autoencoder','E > T','E'),('rf_or_ae','RF flags OR AE flags','max(RF p, a)'),
           ('rf_and_ae','RF flags AND AE flags','min(RF p, a)'),('xgb_or_ae','XGB flags OR AE flags','max(XGB p, a)'),
           ('xgb_and_ae','XGB flags AND AE flags','min(XGB p, a)'),
           ('vote_tie_benign','both supervised flags required; tie normal','min(RF p, XGB p)'),
           ('vote_tie_alert','either supervised flag; tie suspicious','max(RF p, XGB p)'),
           ('soft_vote','q > .5','q = alpha*RF p + (1-alpha)*XGB p'),
           ('soft_or_ae','soft-vote flag OR AE flag','max(q,a)'),('soft_and_ae','soft-vote flag AND AE flag','min(q,a)'),
           ('majority_three','at least two of RF/XGB/AE flag','median(RF p, XGB p, a)'),
           ('confidence_aware','s > selected boundary','s=(1-w)*q+w*a')]
    display(pd.DataFrame(rules,columns=['strategy','binary_rule','continuous_ranking_score']))
    display(Markdown('Here **a = E/(E+T)**, so a > 0.5 exactly when E > T; **E/T** is also returned as threshold distance. '
                     'T is the frozen Week 4 benign-validation P99. Two voters cannot resolve a disagreement by majority without a tie policy, '
                     'so both explicit two-model tie rules are reported. All boundaries use strictly greater than; an exact boundary tie is normal. '
                     'RF/XGBoost probabilities are uncalibrated and a is a bounded anomaly transform. Their weighted combination is an explicitly '
                     'defined ranking score, **not a calibrated probability**. Alpha, anomaly weight and confidence boundary come from the declared validation grid.'))
    for r in results:
        heading(r['dataset'])
        display(pd.DataFrame([{'configuration':w['configuration'],**w['validation']} for w in r['selection']['winners']]))


def validation_selection(results):
    for r in results:
        heading(r['dataset'])
        s=r['selection']
        display(pd.DataFrame([{'configuration':c['configuration'],**c['validation']} for c in s['candidates']]))
        display(Markdown(f"**Selected overall:** `{s['selected']['configuration']}`; validation macro-F1 **{s['selected']['validation']['macro_f1']:.6f}**. "
                         f"**Best fusion separately:** `{s['best_hybrid']['configuration']}`; macro-F1 **{s['best_hybrid']['validation']['macro_f1']:.6f}**. "
                         f"All **{len(s['candidates'])}** declared configurations reduce to **14** group winners. "
                         'The highest validation binary macro-F1 selects each group and the overall pipeline; exact ties retain declared order. '
                         'Standalone rules remain eligible, so a fusion benefit is never forced. The configuration and all winners are saved before Week 5 test inference.'))
        display(Markdown('The existing benchmark tests were already reported in Weeks 3/4. Week 5 uses a fixed, frozen search and no test-driven revision; '
                         'this is a reused held-out benchmark, not a newly blind external evaluation. Validation reuse for component and fusion selection can be optimistic.'))


def final_evaluation(results):
    for r in results:
        heading(r['dataset'])
        display(metric_table(r['test']))
        display(pd.DataFrame([{'strategy':m['strategy'],'records':m['n_records'],'normal_predictions':m['predicted_normal'],
                              'suspicious_predictions':m['predicted_anomalous']} for m in r['test']]))
        display(pd.DataFrame([{'split':s,**artifact} for s,artifact in r['prediction_artifacts'].items()]))
        name=r['selection']['selected']['configuration']['strategy']
        preview=pd.DataFrame(r['prediction_preview'])
        columns=['target_binary','target_multiclass_id','rf_probability','xgb_probability','reconstruction_error',
                 'rf_multiclass_class_id','xgb_multiclass_class_id','prediction_'+name,'score_'+name]
        display(Markdown('**Illustrative first 10 rows only:** all records and all 14 decisions/scores are saved locally and included in the metrics above.'))
        display(preview[columns])
        display(Markdown(' '.join(r['test'][0]['metric_notes'])+' False-negative rate is FN/(FN+TP). '
                         'Undefined denominators/classes are explicitly null with notes; AP is stepwise average precision. '
                         'The continuous ranking score and boundary for each strategy appear in its saved evaluation record.'))


def confusion_reports(results):
    for r in results:
        heading(r['dataset'])
        for normalized in [False,True]:
            fig,axes=plt.subplots(4,4,figsize=(15,13))
            for ax,m in zip(axes.flat,r['test']):
                cm=np.asarray(m['confusion_matrix'])
                values=cm.astype(float)
                if normalized:
                    values=np.divide(values,values.sum(axis=1,keepdims=True),out=np.zeros_like(values),where=values.sum(axis=1,keepdims=True)>0)
                ax.imshow(values,cmap='Blues',vmin=0)
                for (i,j),value in np.ndenumerate(values):
                    ax.text(j,i,f'{value:.3f}' if normalized else f'{int(value):,}',ha='center',va='center',fontsize=8,
                            color='white' if value>values.max()*.55 else 'black')
                ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['normal','suspicious'],yticklabels=['normal','attack'],
                       title=m['strategy'],xlabel='Predicted',ylabel='Actual')
                ax.tick_params(labelsize=8)
            for ax in list(axes.flat)[len(r['test']):]: ax.axis('off')
            fig.suptitle(NAMES[r['dataset']]+(': row-normalized confusion matrices' if normalized else ': raw confusion counts'),fontsize=14)
            show(fig)
        for m in r['test']:
            display(Markdown('**'+m['strategy']+'**'))
            display(pd.DataFrame(m['confusion_matrix'],index=['actual normal','actual attack'],columns=['predicted normal','predicted suspicious']))
            display(pd.DataFrame({k:v for k,v in m['classification_report'].items() if isinstance(v,dict)}).T)
        for key,m in r['multiclass'].items():
            display(Markdown('**Independent known-category classifier: '+key+'**'))
            display(pd.DataFrame([{k:v for k,v in m.items() if isinstance(v,(float,int))}]))
            display(pd.DataFrame({k:v for k,v in m['classification_report'].items() if isinstance(v,dict)}).T)
            cm=np.asarray(m['confusion_matrix'])
            fig,ax=plt.subplots(figsize=(11,9))
            image=ax.imshow(np.log1p(cm),cmap='Blues')
            for (i,j),count in np.ndenumerate(cm):
                if count:
                    ax.text(j,i,f'{count:,}',ha='center',va='center',fontsize=6,
                            color='white' if np.log1p(count)>np.log1p(cm.max())*.6 else 'black')
            ax.set(xticks=range(len(m['class_order'])),yticks=range(len(m['class_order'])),
                   xticklabels=m['class_order'],yticklabels=m['class_order'],xlabel='Predicted category',ylabel='Actual category',
                   title=NAMES[r['dataset']]+' '+key+': full-test category confusion\ncounts annotated; color = log(1+count)')
            ax.tick_params(axis='x',rotation=90,labelsize=7);ax.tick_params(axis='y',labelsize=7)
            fig.colorbar(image,ax=ax,label='log(1 + count)')
            show(fig)


def performance_plots(results):
    for r in results:
        heading(r['dataset'])
        table=metric_table(r['test']).set_index('strategy')
        fig,axes=plt.subplots(1,3,figsize=(18,7))
        for ax,columns,title in zip(axes,[['accuracy','macro_f1','f1'],['recall','fpr'],['roc_auc','average_precision']],
                                    ['Accuracy and F1','Detection and false alarms','Continuous-score ranking']):
            table[columns].plot.barh(ax=ax)
            ax.set(title=title,xlabel='Metric value',ylabel='Strategy',xlim=(0,1.04));ax.legend(fontsize=8)
        fig.suptitle(NAMES[r['dataset']]+': independent full-test strategy comparison')
        show(fig)
        fig,axes=plt.subplots(1,2,figsize=(14,5.5))
        selected=r['selection']['selected']['configuration']['strategy']
        for m in r['test']:
            width=2.8 if m['strategy']==selected else 1.1
            axes[0].plot(*m['curves']['roc'],label=m['strategy'],linewidth=width)
            axes[1].plot(*m['curves']['pr'],label=m['strategy'],linewidth=width)
        axes[0].plot([0,1],[0,1],'--',color='grey',label='chance')
        cm=np.asarray(r['test'][0]['confusion_matrix'])
        axes[1].axhline(cm[1].sum()/cm.sum(),linestyle='--',color='grey',label='attack prevalence')
        axes[0].set(title=NAMES[r['dataset']]+': ROC',xlabel='False-positive rate',ylabel='Attack recall',xlim=(0,1),ylim=(0,1))
        axes[1].set(title='Precision-recall (all records)',xlabel='Recall',ylabel='Attack precision',xlim=(0,1),ylim=(0,1))
        for ax in axes: ax.legend(fontsize=6,loc='best')
        show(fig)
        fig,ax=plt.subplots(figsize=(10,5))
        for m in r['test']:
            ax.scatter(m['fpr'],m['recall'],s=140 if m['strategy']==selected else 45,
                       marker='*' if m['strategy']==selected else 'o',label=m['strategy'])
        ax.set(title=NAMES[r['dataset']]+': false alarms versus detection',xlabel='Benign false-positive rate',ylabel='Attack recall',ylim=(0,1.03))
        ax.legend(fontsize=7,bbox_to_anchor=(1.02,1),loc='upper left')
        show(fig)
        timing=pd.DataFrame(r['timing']['per_strategy']).set_index('strategy')
        display(timing)
        display(pd.DataFrame([r['timing']['individual_stages']]))
        display(pd.DataFrame([{'actual_selected_binary_API_seconds':r['timing']['actual_selected_binary_api_seconds'],
                              'actual_selected_API_with_categories_seconds':r['timing']['actual_selected_with_categories_api_seconds'],
                              'records':r['timing']['n_records'],'excluded_model_loading_seconds':r['model_loading_seconds_excluded_from_inference']}]))
        fig,axes=plt.subplots(1,2,figsize=(15,6))
        stages=r['timing']['individual_stages']
        keys=['rf_seconds','xgb_seconds','ae_forward_seconds','ae_error_seconds']
        axes[0].bar(keys,[stages[k] for k in keys]);axes[0].tick_params(axis='x',rotation=25)
        axes[0].set(title='Isolated measured component stages',xlabel='Component stage',ylabel='Seconds over full test')
        timing[['binary_pipeline_seconds','with_categories_pipeline_seconds']].plot.barh(ax=axes[1])
        axes[1].set(title='Shared diagnostic interface plus each decision rule',xlabel='Seconds over full test',ylabel='Strategy')
        axes[1].legend(fontsize=7)
        fig.suptitle(NAMES[r['dataset']]+': inference cost, median of three full repetitions')
        show(fig)
        display(Markdown(r['timing']['method']))
        display(pd.DataFrame(r['complementarity']['binary_rescue_and_alarm_counts']))
        display(pd.DataFrame(r['complementarity']['category_analysis']))
        display(Markdown('ROC/PR plots show at most 600 coordinates per curve; metrics use every test score. '
                         'Category-correct counts evaluate the separate supervised category heads. AE flags on category errors do not repair the category prediction '
                         'and do not prove an unseen attack. Benign rows in the category table report false alarms.'))


def shap_explanations(results,settings):
    import shap
    for r in results:
        heading(r['dataset'])
        records=read_json(ROOT/f'results/hybrid_ids/{r["dataset"]}/shap_summary.json')
        display(pd.DataFrame([{k:s[k] for k in ['model_key','task','output_space','perturbation','background_rows_used',
                                               'global_sample_rows','values_shape','max_abs_additivity_error','fallback_reason','seconds']}
                              for s in records]))
        for record in records:
            model=record['model_key']
            display(Markdown('#### '+model+' — '+record['output_space']))
            display(pd.DataFrame(record['global_importance']))
            arrays=np.load(ROOT/record['array_path'],allow_pickle=False)
            n=record['global_sample_rows']
            names=record['feature_names']
            values=arrays['values'];base=arrays['base_values'];X=arrays['X']
            if record['task']=='binary':
                channel=record['output_class_indices'].index(1)
                explanation=shap.Explanation(values=values[:n,:,channel],base_values=base[:n,channel],
                                             data=X[:n],feature_names=names)
                shap.plots.beeswarm(explanation,max_display=settings['shap']['max_display'],show=False,plot_size=(11,6))
                fig=plt.gcf();fig.axes[0].set_title(NAMES[r['dataset']]+' '+model+': sampled validation SHAP summary/beeswarm\nmalicious class 1, '+record['output_space'])
                show(fig)
                shap.plots.bar(explanation,max_display=settings['shap']['max_display'],show_data=False,show=False)
                fig=plt.gcf();fig.set_size_inches(11,6)
                fig.axes[0].set_title(NAMES[r['dataset']]+' '+model+': mean absolute SHAP\n'+str(n)+' validation rows; '+record['output_space']+' units')
                show(fig)
            else:
                ranked=record['global_importance'][:settings['shap']['max_display']]
                fig,ax=plt.subplots(figsize=(11,6))
                ax.barh([v['feature'] for v in ranked][::-1],[v['mean_abs_shap'] for v in ranked][::-1])
                ax.set(title=NAMES[r['dataset']]+' '+model+': sampled multiclass importance',
                       xlabel='Mean |SHAP| across validation rows and class outputs ('+record['output_space']+')',ylabel='Feature')
                show(fig)
            for case in record['local_cases']:
                row=case['array_row'];channel=record['output_class_indices'].index(case['explained_class_id'])
                # Local displays show names and model contributions, without uploading raw feature vectors.
                explanation=shap.Explanation(values=values[row,:,channel],base_values=base[row,channel],feature_names=names)
                shap.plots.waterfall(explanation,max_display=settings['shap']['max_display'],show=False)
                fig=plt.gcf();fig.set_size_inches(12,8)
                fig.axes[0].set_title(NAMES[r['dataset']]+' '+model+' '+case['case']+'\nexplained class: '+case['explained_class_name']+'; '+record['output_space'],pad=30)
                show(fig)
                contributions=values[row,:,channel]
                positive=int(np.argmax(contributions));negative=int(np.argmin(contributions))
                display(pd.DataFrame([{k:v for k,v in case.items() if k!='top_contributions'}]))
                display(pd.DataFrame(case['top_contributions']))
                display(Markdown(f"For this **validation** case, `{names[positive]}` contributes **{contributions[positive]:+.5g}** "
                                 f"and `{names[negative]}` contributes **{contributions[negative]:+.5g}** to the explained output. "
                                 f"Baseline **{case['base_value']:.6g}** plus all contributions **{case['sum_contributions']:+.6g}** "
                                 f"reconstructs actual model output **{case['model_output']:.6g}**. "
                                 'A positive contribution raises that output relative to the background; a negative contribution lowers it. '
                                 'This is a model attribution, not a causal intervention or a rule that a larger raw measurement always raises risk.'))
            arrays.close()
            display(Markdown(' '.join(record['limitations'])))
        display(Markdown('Binary global explanations use 128 uniform validation records and 32 uniform training-background records, both selected without test labels. '
                         'Local TN/TP/FP/FN cases are the first matching validation rows under a predeclared rule. '
                         'Multiclass explanations use 16 uniform validation rows and training tree-path counts; the local explanation follows the predicted class. '
                         'RF probability contributions and XGBoost raw multiclass margins have different units. '
                         'Positive raw binary margins increase the corresponding sigmoid probability, but raw-margin SHAP values are not additive probability changes. '
                         'None of these plots explains the autoencoder reconstruction error or attributes the complete hybrid decision.'))


def consolidated(results):
    summary=summary_table(results)
    for r in results:
        heading(r['dataset'])
        display(summary[summary.dataset==r['dataset']])
    display(Markdown('Each table is an independent benchmark with its own schema and natural test distribution. '
                     'No records or confusion counts are pooled across datasets. '
                     'Complete classification/security/ranking metrics and full component/category-head timing remain separately labeled.'))


def interpretations(results):
    for r in results:
        heading(r['dataset'])
        selection=r['selection']
        selected=selection['selected']['configuration']['strategy']
        best_baseline=max([w for w in selection['winners'] if w['configuration']['strategy'] in ['random_forest','xgboost','autoencoder']],
                          key=lambda w:w['validation']['macro_f1'])['configuration']['strategy']
        metrics={m['strategy']:m for m in r['test']}
        chosen=metrics[selected];baseline=metrics[best_baseline]
        display(Markdown(f"The predefined validation criterion selects **{selected}**, with configuration `{selection['selected']['configuration']}`. "
                         f"The validation-best standalone comparator is **{best_baseline}**. On the final test, selected macro-F1 is **{chosen['macro_f1']:.6f}** "
                         f"versus **{baseline['macro_f1']:.6f}**, a change of **{chosen['macro_f1']-baseline['macro_f1']:+.6f}**. "
                         f"Selected attack recall is **{chosen['recall']:.2%}**, FPR **{chosen['fpr']:.2%}** and anomalous F1 **{chosen['f1']:.6f}**. "
                         f"{'The standalone baseline remains the selected deployment rule; this dataset does not justify forcing a fusion winner.' if selected==best_baseline else 'The selected fusion is assessed against that fixed comparator; this comparison does not retune parameters from test scores.'}"))
        compare=[]
        for name in ['random_forest','rf_or_ae','rf_and_ae','xgboost','xgb_or_ae','xgb_and_ae',
                     'soft_vote','soft_or_ae','soft_and_ae','confidence_aware']:
            m=metrics[name]
            compare.append({'strategy':name,'configuration':m['configuration'],**{k:m[k] for k in ['macro_f1','recall','fpr','precision','roc_auc','average_precision']}})
        display(pd.DataFrame(compare))
        for c in r['complementarity']['binary_rescue_and_alarm_counts']:
            display(Markdown(f"For **{c['baseline']}**, AE flags **{c['missed_attacks_flagged_by_ae']:,}** of **{c['baseline_missed_attacks']:,}** "
                             f"binary-missed attacks, while adding **{c['benign_new_ae_alarms']:,}** benign alarms under OR. "
                             f"An AND requirement would reject **{c['baseline_hits_rejected_by_ae_AND']:,}** of that baseline's detected attacks. "
                             'These are known-category benchmark rescue/miss counts, not evidence of unknown-attack discovery.'))
        records=read_json(ROOT/f'results/hybrid_ids/{r["dataset"]}/shap_summary.json')
        for s in [s for s in records if s['task']=='binary']:
            top=s['global_importance'][:3]
            display(Markdown(f"For **{s['model_key']}**, the largest mean absolute contributions on the declared validation sample are "
                             +', '.join(f"`{v['feature']}` ({v['mean_abs_shap']:.5g})" for v in top)
                             +f". Output units: **{s['output_space']}**. This ranks influence on these sampled model predictions; it is not full-dataset or causal importance."))
        display(Markdown(' '.join(r['limitations'])))


def readiness(results):
    display(pd.DataFrame([{'dataset':NAMES[r['dataset']],'configuration':r['pipeline_directory']+'/configuration.json',
                          'selected':r['selection']['selected']['configuration'],'best_fusion':r['selection']['best_hybrid']['configuration'],
                          'configuration_sha256':r['pipeline_configuration_sha256']} for r in results]))
    display(Markdown('Week 6 can call `HybridPipeline.load(root, directory)` once and then `pipeline.predict(cleaned_frame)`. '
                     'It returns final binary predictions, documented ranking scores, separate RF/XGBoost probabilities, AE errors/threshold ratios, '
                     'component flags and optional independent known-category outputs. Required feature names/units come from the frozen dataset-specific transforms; '
                     'this accepts cleaned flow features, not packets. An anomaly-only signal remains an anomaly suspicion. '
                     'No calibrated-risk, causal-explanation, unseen-attack or live-network claim is made. '
                     'Next: design FastAPI request/response schemas, input validation, model lifecycle/loading, error handling and bounded inference; '
                     'test the adapter before implementing database/dashboard stages. No backend, authentication, database, dashboard or capture service is implemented here.'))
