"""Verified existing model references; independent tree and normal-only preprocessing."""
from pathlib import Path
import gc
import joblib
import numpy as np
import pyarrow as pa
import torch
from models.io import read_json, write_json, sha256, verify_dataset
from models.save_models import load_model
from anomaly_detection.save_artifacts import load_bundle
from anomaly_detection.autoencoder import configure


def component_references(root, dataset):
    root = Path(root)
    pa.set_cpu_count(2)
    pa.set_io_thread_count(1)
    verification = verify_dataset(root,dataset,batch_size=4096)
    manifest = read_json(root/verification['manifest'])
    refs = {}
    for task in ['binary','multiclass']:
        for family,key in [('random_forest','rf'),('xgboost','xgb')]:
            candidates = [read_json(root/f'results/model_evaluation/{dataset}/{task}/{family}/{weight}/evaluation.json')
                          for weight in ['unweighted','balanced']]
            selected = max(candidates,key=lambda r:r['selected']['validation']['macro_f1'])
            directory = root/selected['model_directory']
            model, metadata = load_model(directory,verification['feature_names'],verification['classes'][task])
            if metadata['split_hashes'] != verification['split_hashes'] or metadata['preprocessing'] != verification['preprocessing']:
                raise ValueError('Component input identity differs from current Week 2 contract')
            if metadata['model_sha256'] != selected['model_sha256'] or metadata['test_used_for_selection']:
                raise ValueError('Invalid frozen supervised component selection')
            model_key = key if task=='binary' else key+'_multiclass'
            refs[model_key] = {'directory':selected['model_directory'],'model_sha256':metadata['model_sha256'],
                              'metadata_sha256':sha256(directory/'metadata.json'), 'task':task,'family':family,
                              'weighting':metadata['weighting'], 'validation_macro_f1':selected['selected']['validation']['macro_f1'],
                              'feature_names':metadata['feature_names'],'class_names':metadata['class_names'],
                              'configuration':metadata['selected']['hyperparameters'],
                              'preprocessing':metadata['preprocessing']}
            del model
    directory = root/f'models/anomaly_detection/{dataset}'
    model, transformer, metadata = load_bundle(directory)
    normal = manifest['transformations']['autoencoder']
    prior = read_json(root/f'results/anomaly_detection/{dataset}/evaluation.json')
    if metadata['identity']['split_hashes'] != verification['split_hashes']:
        raise ValueError('AE split identity differs from supervised evaluation')
    if metadata['preprocessing_sha256'] != normal['sha256'] or sha256(root/normal['path']) != normal['sha256']:
        raise ValueError('AE must use the verified benign-only Week 2 transformer')
    if transformer.fit_rows_ != normal['fit_rows'] or metadata['threshold'] != prior['primary_threshold']:
        raise ValueError('AE normal fitting population or frozen P99 threshold mismatch')
    refs['autoencoder'] = {'directory':directory.relative_to(root).as_posix(),
                           'model_sha256':metadata['model_sha256'],'metadata_sha256':sha256(directory/'metadata.json'),
                           'preprocessing_sha256':metadata['preprocessing_sha256'],
                           'feature_names':metadata['feature_names'],'threshold':metadata['threshold'],
                           'architecture':metadata['architecture'],'normal_training_rows':transformer.fit_rows_}
    verification['components'] = refs
    verification['ae_feature_names'] = metadata['feature_names']
    verification['normal_preprocessing'] = {'path':normal['path'],'sha256':normal['sha256'],'scaled':True}
    del model, transformer
    gc.collect()
    pa.default_memory_pool().release_unused()
    return verification


def load_components(root, refs, threads=2):
    root = Path(root)
    configure(42,threads,'cpu')
    models, metadata = {}, {}
    preprocessor = None
    for key in ['rf','xgb','rf_multiclass','xgb_multiclass']:
        reference = refs[key]
        directory = root/reference['directory']
        if sha256(directory/'metadata.json') != reference['metadata_sha256']:
            raise ValueError(f'Component metadata changed: {key}')
        models[key],metadata[key] = load_model(directory,reference['feature_names'],reference['class_names'])
        if metadata[key]['model_sha256'] != reference['model_sha256']:
            raise ValueError('Referenced supervised weights changed')
        spec = reference['preprocessing']
        if spec.get('scaled') is not False or sha256(root/spec['path']) != spec['sha256']:
            raise ValueError('Tree preprocessing identity/scaling mismatch')
        transformer = joblib.load(root/spec['path'])
        if transformer.output_columns_ != reference['feature_names']:
            raise ValueError('Tree preprocessing feature order mismatch')
        if preprocessor is None:
            preprocessor = transformer
        elif preprocessor.output_columns_ != transformer.output_columns_ or refs['rf']['preprocessing'] != spec:
            raise ValueError('Supervised components require different transforms; explicit independent branch required')
    reference = refs['autoencoder']
    directory = root/reference['directory']
    if sha256(directory/'metadata.json') != reference['metadata_sha256']:
        raise ValueError('Autoencoder metadata changed')
    models['autoencoder'],normal_preprocessor,metadata['autoencoder'] = load_bundle(directory,reference['feature_names'])
    if metadata['autoencoder']['model_sha256'] != reference['model_sha256'] or metadata['autoencoder']['threshold'] != reference['threshold']:
        raise ValueError('Autoencoder weights/threshold changed')
    if metadata['autoencoder']['preprocessing_sha256'] != reference['preprocessing_sha256']:
        raise ValueError('Autoencoder preprocessing changed')
    return models,preprocessor,normal_preprocessor,metadata
