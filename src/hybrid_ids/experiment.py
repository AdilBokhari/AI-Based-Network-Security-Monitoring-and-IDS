"""Frozen validation-only fusion search, full natural-split evaluation and timing."""
from datetime import datetime,timezone
from pathlib import Path
from time import perf_counter
import gc
import hashlib
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from models.io import read_json,write_json,sha256
from models.metrics import evaluate_predictions
from .pipeline import HybridPipeline
from .fusion import select_configurations,decision
from .evaluate import evaluate_strategy


def load_cache(directory,split):
    directory=Path(directory)
    signals={key:np.load(directory/f'{split}_{key}.npy',mmap_mode='r') for key in
             ['rf_probability','xgb_probability','reconstruction_error','rf_multiclass_probabilities','xgb_multiclass_probabilities']}
    y=np.load(directory/f'{split}_targets.npy',mmap_mode='r')
    return signals,y


def infer_split(root,pipeline,verification,split,cache,identity,batch_size):
    cache.mkdir(parents=True,exist_ok=True)
    marker=cache/f'{split}_identity.json'
    if marker.exists():
        if read_json(marker)!=identity:
            raise ValueError('Cached component signals belong to a different experiment')
        return load_cache(cache,split)
    n=verification['split_rows'][split]
    k=len(verification['classes']['multiclass'])
    arrays={key:np.lib.format.open_memmap(cache/f'{split}_{key}.npy',mode='w+',dtype=dtype,shape=shape)
            for key,dtype,shape in [('rf_probability','float32',(n,)),('xgb_probability','float32',(n,)),
                                    ('reconstruction_error','float64',(n,)),
                                    ('rf_multiclass_probabilities','float32',(n,k)),
                                    ('xgb_multiclass_probabilities','float32',(n,k)),('targets','int16',(n,2))]}
    offset=0
    path=root/f'data/processed/{verification["dataset"]}/{split}.parquet'
    for batch in pq.ParquetFile(path).iter_batches(batch_size=batch_size,use_threads=False):
        frame=batch.to_pandas()
        if not frame['split'].eq(split).all():
            raise ValueError('Foreign population in source split')
        end=offset+len(frame)
        signals,_=pipeline.components(frame,True)
        for key,value in signals.items():
            arrays[key][offset:end]=value
        arrays['targets'][offset:end]=frame[['target_binary','target_multiclass_id']].to_numpy()
        offset=end
    if offset!=n:
        raise ValueError('Incomplete component prediction population')
    for array in arrays.values():
        array.flush()
    del arrays
    write_json(marker,identity)
    gc.collect()
    pa.default_memory_pool().release_unused()
    return load_cache(cache,split)


def save_predictions(root,pipeline,verification,split,signals,y,winners,batch_size):
    dataset=verification['dataset']
    path=root/f'models/hybrid_ids/{dataset}/{split}_predictions.parquet'
    writer=None
    offset=0
    try:
        for batch in pq.ParquetFile(root/f'data/processed/{dataset}/{split}.parquet').iter_batches(
                batch_size=batch_size,columns=['record_id','original_label','target_binary','target_multiclass_id'],use_threads=False):
            frame=batch.to_pandas()
            end=offset+len(frame)
            local={key:np.asarray(value[offset:end]) for key,value in signals.items()}
            np.testing.assert_array_equal(frame[['target_binary','target_multiclass_id']].to_numpy(),y[offset:end])
            for key in ['rf_probability','xgb_probability','reconstruction_error']:
                frame[key]=local[key]
            for key in ['rf_multiclass','xgb_multiclass']:
                frame[key+'_class_id']=local[key+'_probabilities'].argmax(axis=1)
            for winner in winners:
                cfg=winner['configuration']
                result=decision(local,pipeline.threshold,cfg)
                frame['prediction_'+cfg['strategy']]=result['prediction']
                frame['score_'+cfg['strategy']]=result['score']
            table=pa.Table.from_pandas(frame,preserve_index=False)
            if writer is None:
                writer=pq.ParquetWriter(path,table.schema,compression='zstd')
            writer.write_table(table)
            offset=end
    finally:
        if writer is not None:
            writer.close()
    if offset!=len(y):
        raise ValueError('Incomplete saved prediction artifact')
    return {'path':path.relative_to(root).as_posix(),'sha256':sha256(path),'rows':offset}


def benchmark(root,pipeline,verification,winners,settings):
    """Every test row, three repeats; model loading/I/O excluded from timed prediction."""
    path=root/f'data/processed/{verification["dataset"]}/test.parquet'
    probe=next(pq.ParquetFile(path).iter_batches(batch_size=64,use_threads=False)).to_pandas()
    pipeline.predict(probe,include_multiclass=True)
    totals=[]
    for repeat in range(settings['timing_repeats']):
        stages={}
        rule_seconds={w['configuration']['strategy']:0.0 for w in winners}
        binary_seconds={key:0.0 for key in rule_seconds}
        diagnostic_seconds={key:0.0 for key in rule_seconds}
        count=0
        api_binary=api_diagnostic=loading=0.0
        iterator=iter(pq.ParquetFile(path).iter_batches(batch_size=settings['batch_size'],use_threads=False))
        while True:
            tick=perf_counter()
            try:
                frame=next(iterator).to_pandas()
            except StopIteration:
                break
            loading+=perf_counter()-tick
            # Both interfaces process all rows; alternating order reduces systematic warm-cache bias.
            outputs={}
            for include in ([False,True] if repeat%2==0 else [True,False]):
                outputs[include]=pipeline.predict(frame,include_multiclass=include)
            core=outputs[False]
            diagnostic=outputs[True]
            for key,value in core['timing'].items():
                stages[key]=stages.get(key,0.0)+value
            api_binary+=core['timing']['complete_pipeline_seconds']
            api_diagnostic+=diagnostic['timing']['complete_pipeline_seconds']
            common_binary=core['timing']['complete_pipeline_seconds']-core['timing']['fusion_and_output_seconds']
            common_diagnostic=diagnostic['timing']['complete_pipeline_seconds']-diagnostic['timing']['fusion_and_output_seconds']
            for winner in winners:
                cfg=winner['configuration']
                tick=perf_counter()
                result=decision(core,pipeline.threshold,cfg)
                elapsed=perf_counter()-tick
                if len(result['prediction'])!=len(frame):
                    raise ValueError('Benchmark output length mismatch')
                rule_seconds[cfg['strategy']]+=elapsed
                binary_seconds[cfg['strategy']]+=common_binary+elapsed
                diagnostic_seconds[cfg['strategy']]+=common_diagnostic+elapsed
            count+=len(frame)
        if count!=verification['split_rows']['test']:
            raise ValueError('Benchmark omitted test records')
        totals.append({'stages':stages,'rule_seconds':rule_seconds,'binary_pipeline_seconds':binary_seconds,
                       'with_categories_pipeline_seconds':diagnostic_seconds,'actual_selected_binary_api_seconds':api_binary,
                       'actual_selected_with_categories_api_seconds':api_diagnostic,
                       'input_loading_and_to_pandas_seconds_excluded':loading,'n_records':count})
    def median(field,key=None):
        return float(np.median([r[field][key] if key is not None else r[field] for r in totals]))
    n=verification['split_rows']['test']
    per_strategy=[]
    for winner in winners:
        name=winner['configuration']['strategy']
        seconds=median('binary_pipeline_seconds',name)
        per_strategy.append({'strategy':name,'n_records':n,'binary_pipeline_seconds':seconds,
                             'mean_seconds_per_record':seconds/n,'records_per_second':n/seconds,
                             'with_categories_pipeline_seconds':median('with_categories_pipeline_seconds',name),
                             'fusion_seconds':median('rule_seconds',name)})
    return {'repeats':totals,'per_strategy':per_strategy,
            'individual_stages':{key:median('stages',key) for key in totals[0]['stages']},
            'actual_selected_binary_api_seconds':median('actual_selected_binary_api_seconds'),
            'actual_selected_with_categories_api_seconds':median('actual_selected_with_categories_api_seconds'),
            'n_records':n,'batch_size':settings['batch_size'],'timing_repeats':settings['timing_repeats'],
            'method':'Three full-test repetitions after warmup. Individual stages exclude preprocessing/loading. Each rule pipeline time sums measured shared preprocessing/three-model stages and its timed decision; optional-category time includes both multiclass heads. The selected predict API is also directly timed end-to-end over every record. Model loading, Parquet I/O/to_pandas, training and SHAP excluded. All signals are computed even for standalone decision rules; these diagnostic interface costs differ from isolated component timing.'}


def complementarity(y,signals,threshold,selected,classes,class_ids,benign_ids):
    y=np.asarray(y)
    ae=signals['reconstruction_error']>threshold
    selected_pred=decision(signals,threshold,selected)['prediction']
    summary=[]
    for name,p in [('random_forest',signals['rf_probability']),('xgboost',signals['xgb_probability']),
                   ('equal_soft_vote',(signals['rf_probability']+signals['xgb_probability'])/2)]:
        flag=p>0.5
        summary.append({'baseline':name,'baseline_missed_attacks':int(np.sum((y==1)&~flag)),
                        'missed_attacks_flagged_by_ae':int(np.sum((y==1)&~flag&ae)),
                        'benign_new_ae_alarms':int(np.sum((y==0)&~flag&ae)),
                        'baseline_hits_rejected_by_ae_AND':int(np.sum((y==1)&flag&~ae))})
    rows=[]
    category_predictions={key:signals[key+'_multiclass_probabilities'].argmax(axis=1) for key in ['rf','xgb']}
    binary_flags={key:signals[key+'_probability']>0.5 for key in ['rf','xgb']}
    for i,name in enumerate(classes):
        mask=class_ids==i
        n=int(mask.sum())
        row={'category':name,'support':n,'benign':i in benign_ids,
             'ae_flagged':int(np.sum(ae[mask])),'selected_flagged':int(np.sum(selected_pred[mask]))}
        for key in ['rf','xgb']:
            flag=binary_flags[key]
            multiclass=category_predictions[key]
            row[key+'_binary_flagged']=int(np.sum(flag[mask]))
            row[key+'_category_correct']=int(np.sum(multiclass[mask]==i))
            row[key+'_category_errors_flagged_by_ae']=int(np.sum((multiclass[mask]!=i)&ae[mask]))
        row['selected_detection_rate']=row['selected_flagged']/n if n else None
        rows.append(row)
    return {'binary_rescue_and_alarm_counts':summary,'category_analysis':rows}


def run_dataset(root,dataset,settings):
    root=Path(root)
    result_dir=root/f'results/hybrid_ids/{dataset}'
    model_dir=root/f'models/hybrid_ids/{dataset}'
    model_dir.mkdir(parents=True,exist_ok=True)
    verification=read_json(result_dir/'verification.json')
    if sha256(root/verification['manifest'])!=verification['manifest_sha256']:
        raise ValueError('Week 2 manifest changed after verification')
    for split,digest in verification['split_hashes'].items():
        if sha256(root/f'data/processed/{dataset}/{split}.parquet')!=digest:
            raise ValueError('Processed data changed after preflight')
    identity={'settings':settings,'split_hashes':verification['split_hashes'],
              'manifest_sha256':verification['manifest_sha256'],'components':verification['components'],
              'versions':read_json(root/'results/hybrid_ids/preflight.json')['environment']['versions'],
              'implementation':{name:hashlib.sha256((root/'src/hybrid_ids'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                                for name in ['fusion.py','loader.py','pipeline.py','evaluate.py','explainability.py','experiment.py']}}
    configuration={'dataset':dataset,'protocol':settings['protocol'],'cpu_threads':settings['cpu_threads'],
                   'components':verification['components'],'feature_names':verification['feature_names'],
                   'ae_feature_names':verification['ae_feature_names'],'label_mapping':verification['label_mapping'],
                   'class_names':verification['classes'],'settings':settings,
                   'selected_configuration':{'strategy':'random_forest'},'identity':identity}
    final=result_dir/'evaluation.json'
    if final.exists():
        saved=read_json(final)
        if saved['identity']!=identity:
            raise ValueError('Completed run uses a different frozen protocol; archive before starting a new experiment')
        pipeline=HybridPipeline.load(root,model_dir)
        for artifact in saved['prediction_artifacts'].values():
            if sha256(root/artifact['path'])!=artifact['sha256']:
                raise ValueError('Completed full prediction file changed')
        for record in read_json(result_dir/'shap_summary.json'):
            if sha256(root/record['array_path'])!=record['array_sha256']:
                raise ValueError('SHAP arrays changed')
        print('RESUME verified completed',dataset,flush=True)
        del pipeline
        gc.collect()
        return saved
    print('VALIDATION',dataset,flush=True)
    tick=perf_counter()
    pipeline=HybridPipeline(root,configuration)
    model_loading_seconds=perf_counter()-tick
    cache=root/f'tmp/week5_signals/{dataset}'
    val_signals,val_y=infer_split(root,pipeline,verification,'validation',cache,identity,settings['batch_size'])
    selection=select_configurations(val_signals,pipeline.threshold,val_y[:,0],settings)
    selection['identity']=identity
    selection['frozen_before_week5_test_scoring']=True
    selection['frozen_utc']=datetime.now(timezone.utc).isoformat()
    # All parameter groups and the overall decision are fixed before any Week 5 test inference.
    write_json(result_dir/'selection.json',selection)
    pipeline.configuration['selected_configuration']=selection['selected']['configuration']
    pipeline.configuration['best_hybrid_configuration']=selection['best_hybrid']['configuration']
    pipeline.configuration['supported_configurations']=[w['configuration'] for w in selection['winners']]
    pipeline.configuration['selection']=selection
    pipeline.save(model_dir)
    write_json(result_dir/'pipeline_configuration.json',pipeline.configuration)
    validation=[evaluate_strategy(val_y[:,0],val_signals,pipeline.threshold,w['configuration'],False)
                for w in selection['winners']]
    val_artifact=save_predictions(root,pipeline,verification,'validation',val_signals,val_y,selection['winners'],settings['batch_size'])
    # Explanation samples/configurations use validation/train only, before looking at Week 5 test outputs.
    from .explainability import run_explanations
    explanations=run_explanations(root,verification,pipeline,val_signals,settings)
    del val_signals,val_y
    gc.collect()
    pa.default_memory_pool().release_unused()
    print('TEST full natural split',dataset,verification['split_rows']['test'],flush=True)
    signals,y=infer_split(root,pipeline,verification,'test',cache,identity,settings['batch_size'])
    evaluated=[evaluate_strategy(y[:,0],signals,pipeline.threshold,w['configuration']) for w in selection['winners']]
    multiclass={key:evaluate_predictions(y[:,1],signals[key+'_probabilities'],verification['classes']['multiclass'],False)
                for key in ['rf_multiclass','xgb_multiclass']}
    benign_ids=sorted({m['multiclass_id'] for m in verification['label_mapping'].values() if m['binary']==0})
    relations=complementarity(y[:,0],signals,pipeline.threshold,selection['selected']['configuration'],
                              verification['classes']['multiclass'],y[:,1],benign_ids)
    test_artifact=save_predictions(root,pipeline,verification,'test',signals,y,selection['winners'],settings['batch_size'])
    timing=benchmark(root,pipeline,verification,selection['winners'],settings)
    preview=next(pq.ParquetFile(root/test_artifact['path']).iter_batches(batch_size=10)).to_pandas()
    preview=preview.drop(columns=['record_id','original_label']).to_dict('records')
    output={'dataset':dataset,'identity':identity,'selection':selection,'validation':validation,'test':evaluated,
            'multiclass':multiclass,'complementarity':relations,'timing':timing,
            'model_loading_seconds_excluded_from_inference':model_loading_seconds,
            'prediction_artifacts':{'validation':val_artifact,'test':test_artifact},'prediction_preview':preview,
            'pipeline_directory':model_dir.relative_to(root).as_posix(),
            'pipeline_configuration_sha256':sha256(model_dir/'configuration.json'),
            'shap_records':len(explanations),'test_used_for_selection':False,
            'limitations':verification['limitations']+[
                'Existing benchmark test sets were reported in Weeks 3/4; Week 5 uses a preregistered fixed search and no test-driven revision, not a newly blind external evaluation.',
                'Validation was already used for frozen component selection/AE calibration and is reused for fusion; selection optimism is possible.',
                'All supervised models saw the known attack categories; no unseen-attack comparative claim.',
                'RF/XGBoost scores and bounded anomaly transforms are uncalibrated; fusion scores are ranking scores, not probabilities.',
                'SHAP explains individual tree outputs on declared samples; no causal, autoencoder or full-fusion SHAP interpretation.',
                'Cross-dataset evaluation, backend/database/dashboard and live capture remain deferred.']}
    write_json(final,output)
    pd.DataFrame(relations['category_analysis']).to_csv(result_dir/'category_analysis.csv',index=False)
    print('COMPLETE',dataset,'selected',selection['selected']['configuration'],flush=True)
    del pipeline,signals,y
    gc.collect()
    pa.default_memory_pool().release_unused()
    return output


def summary_table(results):
    rows=[]
    for result in results:
        timing={r['strategy']:r for r in result['timing']['per_strategy']}
        for metrics in result['test']:
            rows.append({'dataset':result['dataset'],'strategy':metrics['strategy'],
                         'selected_by_validation':metrics['configuration']==result['selection']['selected']['configuration'],
                         'configuration':str(metrics['configuration']),
                         **{k:v for k,v in metrics.items() if isinstance(v,(float,int)) or v is None},
                         **{k:v for k,v in timing[metrics['strategy']].items() if k!='strategy'}})
    return pd.DataFrame(rows)


def run_all(root,datasets=None):
    root=Path(root)
    pa.set_cpu_count(2)
    pa.set_io_thread_count(1)
    settings=read_json(root/'configs/hybrid_ids.json')
    directory=root/'results/hybrid_ids'
    directory.mkdir(parents=True,exist_ok=True)
    plan=directory/'experiment_plan.json'
    if plan.exists() and read_json(plan)!=settings:
        raise ValueError('Week 5 plan is frozen; do not change configurations after test evaluation')
    write_json(plan,settings)
    if not (directory/'preflight.json').exists():
        raise FileNotFoundError('Run scripts/inspect_week5.py before evaluating components')
    results=[run_dataset(root,d,settings) for d in (datasets or settings['datasets'])]
    if datasets is None:
        summary_table(results).to_csv(directory/'summary.csv',index=False)
    return results
