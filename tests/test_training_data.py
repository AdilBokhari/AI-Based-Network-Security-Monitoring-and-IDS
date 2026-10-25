"""Tiny Week 2-contract fixtures exercise training input guards without real data."""
import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from data_preprocessing.transform import FlowTransformer
from models.io import load_arrays, prepare_arrays, read_json, sha256, verify_dataset, write_json


@pytest.fixture
def prepared(tmp_path):
    dataset = 'tiny'
    report = tmp_path/'reports/week2'/dataset
    data = tmp_path/'data/processed'/dataset
    data.mkdir(parents=True)
    report.mkdir(parents=True)
    frames = {}
    artifacts = {}
    mapping = {'Normal': {'binary':0,'multiclass':'Normal','multiclass_id':0},
               'Attack': {'binary':1,'multiclass':'Attack','multiclass_id':1}}
    for split in ['train','validation','test']:
        frames[split] = pd.DataFrame({'a':[1.,2.,3.,np.nan], 'b':[2.,4.,6.,8.],
                                     'original_label':['Normal','Attack','Normal','Attack'],
                                     'target_binary':[0,1,0,1], 'target_multiclass':['Normal','Attack','Normal','Attack'],
                                     'target_multiclass_id':[0,1,0,1], 'split':[split]*4})
        path = data/f'{split}.parquet'
        frames[split].to_parquet(path,index=False)
        artifacts[split] = {'path':path.relative_to(tmp_path).as_posix(),'rows':4,'sha256':sha256(path)}
    transformer = FlowTransformer(['a','b'],[]).fit(lambda:iter([frames['train']]))
    pre = tmp_path/'artifacts/preprocessing/tiny/supervised.joblib'
    transformer.save(pre)
    manifest = {'label_mapping':mapping,'split':{'split_rows':{'train':4,'validation':4,'test':4},
                                               'seed':42,'method':'synthetic'},
                'artifacts':artifacts,'transformations':{'supervised':{
                    'path':pre.relative_to(tmp_path).as_posix(),'sha256':sha256(pre),
                    'output_columns':transformer.output_columns_}}}
    write_json(report/'manifest.json',manifest)
    write_json(report/'label_mapping.json',mapping)
    write_json(report/'validation.json',{k:0 for k in ['cross_split_groups','exact_predictor_cross_split_groups',
        'target_mapping_mismatches','regenerated_split_mismatches','null_targets']})
    return tmp_path, frames


def change_split(root, split, frame, update_hash=True):
    path = root/f'data/processed/tiny/{split}.parquet'
    frame.to_parquet(path,index=False)
    if update_hash:
        manifest_path = root/'reports/week2/tiny/manifest.json'
        manifest = read_json(manifest_path)
        manifest['artifacts'][split]['sha256'] = sha256(path)
        write_json(manifest_path,manifest)


def test_verified_data_and_feature_order(prepared):
    root, frames = prepared
    verified = verify_dataset(root,'tiny')
    assert verified['feature_names'] == ['a','b']
    cache = prepare_arrays(root,verified,batch_size=2)
    X,y = load_arrays(cache,'train','binary')
    assert X.shape == (4,2)
    np.testing.assert_allclose(X[-1],[2,8])
    np.testing.assert_array_equal(y,[0,1,0,1])
    assert len(load_arrays(cache,'test','multiclass')[1]) == 4


def test_changed_split_hash_stops_training(prepared):
    root, frames = prepared
    frame = frames['train'].copy(); frame.loc[0,'a'] = 100
    change_split(root,'train',frame,False)
    with pytest.raises(ValueError,match='hash mismatch'):
        verify_dataset(root,'tiny')


@pytest.mark.parametrize('column,value,message', [
    ('original_label','Unresolved','Unresolved'), ('target_binary',1,'mapping mismatch'),
    ('split','validation','foreign population')])
def test_bad_targets_and_foreign_training_rows(prepared,column,value,message):
    root, frames = prepared
    frame = frames['train'].copy(); frame.loc[0,column] = value
    change_split(root,'train',frame)
    with pytest.raises(ValueError,match=message):
        verify_dataset(root,'tiny')
