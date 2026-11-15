"""Direct tree SHAP, output-shape checks and independently verified additivity."""
from pathlib import Path
from time import perf_counter
import gc
import numpy as np
import shap
from models.io import write_json, sha256, prepare_arrays


def normalize_shap(values,base_values,n_samples,n_features):
    """Canonical (rows,features,outputs), (rows,outputs); reject silent axis guesses."""
    if isinstance(values,list):
        if not values or any(np.asarray(v).shape!=(n_samples,n_features) for v in values):
            raise ValueError('Invalid legacy SHAP output list')
        values=np.stack(values,axis=-1)
    values=np.asarray(values,dtype=float)
    if values.ndim==2:
        values=values[:,:,None]
    if values.ndim!=3 or values.shape[:2]!=(n_samples,n_features):
        raise ValueError('SHAP row/feature axes do not match the saved feature names')
    k=values.shape[2]
    base=np.asarray(base_values,dtype=float)
    if base.ndim==0:
        base=np.full((n_samples,k),base.item())
    elif base.shape==(k,):
        base=np.broadcast_to(base,(n_samples,k)).copy()
    elif k==1 and base.shape==(n_samples,):
        base=base[:,None]
    if base.shape!=(n_samples,k) or not np.isfinite(values).all() or not np.isfinite(base).all():
        raise ValueError('Invalid SHAP baseline shape or nonfinite attribution')
    return values,base


def explain_model(model,X,background,feature_names,family,task='binary'):
    X=np.asarray(X,dtype='float32')
    if X.ndim!=2 or X.shape[1]!=len(feature_names) or not len(X):
        raise ValueError('SHAP input/feature-name mismatch')
    tree=model.booster if family=='xgboost' else model
    fallback=None
    tick=perf_counter()
    if task=='binary':
        try:
            explainer=shap.TreeExplainer(tree,data=np.asarray(background,dtype='float32'),
                                       feature_names=feature_names,model_output='probability',
                                       feature_perturbation='interventional')
            raw=explainer(X,check_additivity=False)
            mode='probability'
            perturbation='interventional'
            used_background=len(background)
        except Exception as error:
            if isinstance(error,MemoryError):
                raise
            fallback=f'{type(error).__name__}: {str(error)[:300]}'
            explainer=shap.TreeExplainer(tree,feature_names=feature_names,model_output='raw',
                                       feature_perturbation='tree_path_dependent')
            raw=explainer(X,check_additivity=False)
            mode='raw_margin' if family=='xgboost' else 'probability'
            perturbation='tree_path_dependent'
            used_background=0
    else:
        explainer=shap.TreeExplainer(tree,feature_names=feature_names,model_output='raw',
                                   feature_perturbation='tree_path_dependent')
        raw=explainer(X,check_additivity=False)
        mode='raw_margin' if family=='xgboost' else 'probability'
        perturbation='tree_path_dependent'
        used_background=0
    values,base=normalize_shap(raw.values,raw.base_values,len(X),len(feature_names))
    if mode=='raw_margin':
        target=np.asarray(model.booster.inplace_predict(X,predict_type='margin'))
        if target.ndim==1:
            target=target[:,None]
    else:
        target=np.asarray(model.predict_proba(X))
        if values.shape[2]==1 and target.shape[1]==2:
            target=target[:,1:2]
    reconstructed=base+values.sum(axis=1)
    if target.shape!=reconstructed.shape:
        raise ValueError('SHAP output/class axes do not match the actual model output')
    # Explicitly check the correct probability/margin space; no hidden additivity bypass.
    np.testing.assert_allclose(reconstructed,target,rtol=2e-5,atol=2e-5,
                               err_msg='SHAP contributions do not reconstruct the actual frozen model output')
    class_indices=[1] if values.shape[2]==1 and task=='binary' else list(range(values.shape[2]))
    info={'family':family,'task':task,'output_space':mode,'perturbation':perturbation,'feature_names':list(feature_names),
          'background_rows_used':used_background,'output_class_indices':class_indices,
          'values_shape':list(values.shape),'base_values_shape':list(base.shape),
          'max_abs_additivity_error':float(np.max(np.abs(reconstructed-target))),
          'additivity_rtol':2e-5,'additivity_atol':2e-5,'fallback_reason':fallback,
          'seconds':perf_counter()-tick}
    del explainer,raw
    return values,base,target,info


def validation_cases(y,probabilities):
    y=np.asarray(y)
    predicted=np.asarray(probabilities)>0.5
    masks={'true_negative':(y==0)&~predicted,'true_positive':(y==1)&predicted,
           'false_positive':(y==0)&predicted,'false_negative':(y==1)&~predicted}
    return {name:(int(np.flatnonzero(mask)[0]) if np.any(mask) else None) for name,mask in masks.items()}


def run_explanations(root,verification,pipeline,validation_signals,settings):
    root=Path(root)
    dataset=verification['dataset']
    cache=prepare_arrays(root,verification)
    train=np.load(cache/'train_X.npy',mmap_mode='r')
    validation=np.load(cache/'validation_X.npy',mmap_mode='r')
    targets=np.load(cache/'validation_y.npy',mmap_mode='r')
    spec=settings['shap']
    rng=np.random.default_rng(spec['seed'])
    background_indices=np.sort(rng.choice(len(train),min(spec['background_rows'],len(train)),replace=False))
    global_indices=np.sort(rng.choice(len(validation),min(spec['binary_global_validation_rows'],len(validation)),replace=False))
    multiclass_indices=np.sort(rng.choice(len(validation),min(spec['multiclass_validation_rows'],len(validation)),replace=False))
    background=np.array(train[background_indices],copy=True)
    features=verification['feature_names']
    outputs=[]
    directory=root/f'models/hybrid_ids/{dataset}/explanations'
    directory.mkdir(parents=True,exist_ok=True)
    for task in ['binary','multiclass']:
        indices=global_indices if task=='binary' else multiclass_indices
        for family,key in [('random_forest','rf'),('xgboost','xgb')]:
            model_key=key if task=='binary' else key+'_multiclass'
            model=pipeline.models[model_key]
            cases=validation_cases(targets[:,0],validation_signals[key+'_probability']) if task=='binary' else {}
            local_indices=[i for i in cases.values() if i is not None]
            local_indices=list(dict.fromkeys(local_indices)) if local_indices else [int(indices[0])]
            combined=np.r_[indices,np.asarray(local_indices)]
            X=np.array(validation[combined],copy=True)
            print('SHAP',dataset,task,family,'global',len(indices),'local',len(local_indices),flush=True)
            values,base,target,info=explain_model(model,X,background,features,family,task)
            global_values=values[:len(indices)]
            if task=='binary':
                channel=info['output_class_indices'].index(1)
                importance=np.mean(np.abs(global_values[:,:,channel]),axis=0)
            else:
                importance=np.mean(np.abs(global_values),axis=(0,2))
            ranks=np.argsort(-importance,kind='stable')
            local_rows=[]
            for j,index in enumerate(local_indices):
                row=len(indices)+j
                class_id=1 if task=='binary' else int(model.predict_proba(X[row:row+1]).argmax(axis=1)[0])
                channel=info['output_class_indices'].index(class_id)
                label=next((name for name,i in cases.items() if i==index),'representative_predicted_class')
                order=np.argsort(-np.abs(values[row,:,channel]),kind='stable')
                local_rows.append({'case':label,'validation_row_index':index,'array_row':row,'explained_class_id':class_id,
                                   'explained_class_name':('malicious' if task=='binary' else verification['classes']['multiclass'][class_id]),
                                   'actual_class_id':int(targets[index,0 if task=='binary' else 1]),
                                   'base_value':float(base[row,channel]),'model_output':float(target[row,channel]),
                                   'sum_contributions':float(values[row,:,channel].sum()),
                                   'top_contributions':[{'feature':features[f],'shap_value':float(values[row,f,channel])}
                                                        for f in order[:spec['max_display']]]})
            path=directory/f'{task}_{family}.npz'
            np.savez_compressed(path,X=X,values=values,base_values=base,target_output=target,
                                validation_indices=combined,background_indices=background_indices,
                                background=background,global_count=np.array([len(indices)]))
            record={**info,'dataset':dataset,'model_key':model_key,
                    'model_sha256':verification['components'][model_key]['model_sha256'],
                    'feature_names':features,'class_names':verification['classes'][task],
                    'background_source':'uniform without-replacement training sample; no test rows',
                    'background_indices':background_indices.tolist(),
                    'global_source':'uniform without-replacement validation sample, selected without labels',
                    'global_validation_indices':indices.tolist(),'global_sample_rows':len(indices),
                    'local_selection':spec['local_selection'],'unavailable_cases':[k for k,v in cases.items() if v is None],
                    'local_cases':local_rows,'array_path':path.relative_to(root).as_posix(),'array_sha256':sha256(path),
                    'global_importance':[{'rank':i+1,'feature':features[f],'mean_abs_shap':float(importance[f])}
                                         for i,f in enumerate(ranks)],
                    'limitations':['Sampled validation explanation, not full-population global importance.',
                                   'Attributions explain the actual tree output, not causality or the autoencoder/fusion decision.',
                                   'Correlated flow features and interventional background choice affect attribution.']}
            outputs.append(record)
            del X,values,base,target
            gc.collect()
    write_json(root/f'results/hybrid_ids/{dataset}/shap_summary.json',outputs)
    del train,validation,targets
    return outputs
