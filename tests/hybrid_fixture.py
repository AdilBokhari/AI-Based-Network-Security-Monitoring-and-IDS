"""Small real serialized RF, native XGBoost and dense AE bundles for integration tests."""
import numpy as np
import pandas as pd
import joblib
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
from data_preprocessing.transform import FlowTransformer
from models.train import NativeXGBoost
from models.save_models import save_model
from models.io import sha256
from anomaly_detection.autoencoder import DenseAutoencoder,configure
from anomaly_detection.save_artifacts import save_bundle


def synthetic_components(root):
    configure(42,2,'cpu')
    rng=np.random.default_rng(42)
    names=[f'f{i}' for i in range(20)]
    frame=pd.DataFrame(rng.normal(size=(160,20)),columns=names)
    binary=(frame.f0>0).astype(int).to_numpy()
    multiclass=np.where(binary==0,0,np.where(frame.f1>0,1,2))
    fitting=frame.assign(split='train')
    sup=FlowTransformer(names,[]).fit(lambda:iter([fitting]))
    normal=FlowTransformer(names,[]).fit(lambda:iter([fitting.loc[binary==0]]))
    sup_path=root/'preprocessing.joblib'
    ae_path=root/'normal.joblib'
    joblib.dump(sup,sup_path)
    joblib.dump(normal,ae_path)
    X=sup.transform(frame).astype('float32')
    spec={'path':'preprocessing.joblib','sha256':sha256(sup_path),'fit_rows':160,'scaled':False}
    refs={}
    for task,y,classes in [('binary',binary,['benign','malicious']),('multiclass',multiclass,['normal','attack_a','attack_b'])]:
        for family,key in [('random_forest','rf'),('xgboost','xgb')]:
            if family=='random_forest':
                model=RandomForestClassifier(n_estimators=5,max_depth=3,random_state=42,n_jobs=2).fit(X,y)
            else:
                params={'objective':'binary:logistic' if task=='binary' else 'multi:softprob','nthread':2,'max_depth':3,'seed':42}
                if task=='multiclass':
                    params['num_class']=3
                booster=xgb.train(params,xgb.DMatrix(X,label=y),num_boost_round=5)
                model=NativeXGBoost(booster,len(classes),20)
            directory=root/f'{task}_{family}'
            metadata=save_model(model,directory,family,{'family':family,'feature_names':names,'class_names':classes,
                                                       'preprocessing':spec,'threads':2},X[:4])
            model_key=key if task=='binary' else key+'_multiclass'
            refs[model_key]={'directory':directory.name,'model_sha256':metadata['model_sha256'],
                             'metadata_sha256':sha256(directory/'metadata.json'),
                             'feature_names':names,'class_names':classes,'preprocessing':spec}
    model=DenseAutoencoder(20,[12,6],2)
    directory=root/'autoencoder'
    metadata=save_bundle(directory,model,{'architecture':model.configuration,'feature_names':names,
                                         'threshold':{'method':'percentile_99','value':1.0},
                                         'settings':{'inference_batch_size':32}},ae_path)
    refs['autoencoder']={'directory':'autoencoder','model_sha256':metadata['model_sha256'],
                         'metadata_sha256':sha256(directory/'metadata.json'),'feature_names':names,
                         'preprocessing_sha256':metadata['preprocessing_sha256'],'threshold':metadata['threshold']}
    configuration={'dataset':'synthetic','cpu_threads':2,'components':refs,
                   'selected_configuration':{'strategy':'rf_or_ae'}}
    return configuration,frame,binary
