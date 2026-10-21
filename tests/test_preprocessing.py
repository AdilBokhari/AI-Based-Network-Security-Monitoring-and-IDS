import json
from pathlib import Path
import duckdb
import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest
from data_preprocessing.clean import clean_chunk, fingerprints, normalize_columns
from data_preprocessing.config import ROOT, load_config
from data_preprocessing.inspect import digest, profile
from data_preprocessing.labels import encode_labels, mapping
from data_preprocessing.pipeline import prepare
from data_preprocessing.split import allocation, assign_groups
from data_preprocessing.transform import FlowTransformer

def test_cleaning_preserves_rows_and_source():
    raw=pd.DataFrame({' Flow Duration ':[1,None,np.inf,-np.inf,-2,'bad'], ' Label':['BENIGN']*6})
    original=raw.copy(deep=True)
    frame,stats=clean_chunk(raw,load_config('cicids2017'))
    pd.testing.assert_frame_equal(raw,original)
    assert len(frame)==len(raw)
    assert frame.flow_duration.isna().sum()==5
    assert stats['flow_duration']=={'missing':1,'conversion_failures':1,'positive_infinity':1,'negative_infinity':1,'negative':1}

def test_normalization_collision_fails():
    with pytest.raises(ValueError,match='collision'):
        normalize_columns(['a b','a-b'])

@pytest.mark.parametrize('dataset',['cicids2017','cse_cic_ids2018','unsw_nb15'])
def test_label_mapping_is_exhaustive_and_stable(dataset):
    cfg=load_config(dataset)
    raw=pd.Series(cfg['labels'])
    binary,multi,ids=encode_labels(raw,cfg)
    assert binary[raw==cfg['benign']].eq(0).all()
    assert binary[raw!=cfg['benign']].eq(1).all()
    assert len(set(multi))==len(raw)
    assert mapping(cfg)==mapping(cfg)
    assert ids.nunique()==len(raw)

@pytest.mark.parametrize('value',['unrecognized',None,''])
def test_unknown_labels_stop(value):
    with pytest.raises(ValueError,match='Unresolved labels'):
        encode_labels(pd.Series(['BENIGN',value]),load_config('cicids2017'))

def test_binary_disagreement_stops():
    with pytest.raises(ValueError,match='disagree'):
        encode_labels(pd.Series(['Normal']),load_config('unsw_nb15'),pd.Series([1]))

def test_verified_aliases_preserve_attack_meaning():
    cfg=load_config('cicids2017')
    binary,multi,_=encode_labels(pd.Series(['Web Attack \ufffd Sql Injection']),cfg)
    assert binary.iloc[0]==1
    assert multi.iloc[0]=='Web Attack - SQL Injection'
    _,multi,_=encode_labels(pd.Series(['Infilteration']),load_config('cse_cic_ids2018'))
    assert multi.iloc[0]=='Infiltration'

def test_duplicate_fingerprint_ignores_row_index():
    frame=pd.DataFrame({'a':[1.0,1.0,1.0001],'b':[2,2,2]},index=[5,6,7])
    keys=fingerprints(frame)
    assert keys.iloc[0]==keys.iloc[1] and keys.iloc[1]!=keys.iloc[2]
    assert fingerprints(frame.round(3)).nunique()==1

def synthetic_records(n=100):
    return pd.DataFrame({'group_id':[f'g{i}' for i in range(n)],'target_multiclass':['benign']*(n//2)+['attack']*(n-n//2),
                         'target_binary':[0]*(n//2)+[1]*(n-n//2),'original_partition':['train']*n})

def assignments(frame,cfg):
    con=duckdb.connect()
    con.register('records',frame)
    report=assign_groups(con,cfg)
    result=con.execute('SELECT * FROM assigned ORDER BY group_id').df()
    con.close()
    return result,report

def test_group_splits_reproducible_and_proportioned():
    frame=synthetic_records()
    frame=pd.concat([frame,frame.iloc[[0]]],ignore_index=True)
    a,report=assignments(frame,load_config('cicids2017'))
    b,_=assignments(frame.sample(frac=1,random_state=8),load_config('cicids2017'))
    assert a.groupby('group_id').split.nunique().max()==1
    assert a.groupby('group_id').split.first().to_dict()==b.groupby('group_id').split.first().to_dict()
    counts=a.drop_duplicates('group_id').split.value_counts().to_dict()
    assert counts=={'train':70,'test':16,'validation':14}
    assert a.groupby('split').target_multiclass.nunique().eq(2).all()
    assert not report['small_strata']

def test_impossible_class_reported():
    frame=synthetic_records(2)
    a,report=assignments(frame,load_config('cicids2017'))
    assert len(report['small_strata'])==2
    assert set(a.split)=={'train'}
    assert allocation(2)==(2,0,0)

def test_official_test_is_preserved_and_overlap_quarantined():
    frame=synthetic_records(20)
    extra=frame.iloc[[0]].copy(); extra['original_partition']='test'
    a,report=assignments(pd.concat([frame,extra]),load_config('unsw_nb15'))
    assert report['overlap_quarantine_rows']==1
    overlap=a[a.group_id=='g0']
    assert set(overlap.split)=={'test','quarantine_overlap'}
    assert a[a.original_partition=='test'].split.eq('test').all()

def test_train_only_transform_and_reload(tmp_path):
    train=pd.DataFrame({'x':[1.,3.,np.nan],'cat':['a','b','a']})
    transform=FlowTransformer(['x'],['cat']).fit(lambda:iter([train]))
    assert transform.means_[0]==2
    validation=pd.DataFrame({'x':[1000.,np.nan],'cat':['unseen','a'],'target_binary':[1,0]})
    means=transform.means_.copy()
    result=transform.transform(validation)
    assert result[1,0]==2 and result[0,0]==1000
    assert np.all(result[0,1:]==0)
    np.testing.assert_array_equal(transform.means_,means)
    assert transform.output_columns_==['x','cat_a','cat_b']
    np.testing.assert_array_equal(result,transform.transform(validation[list(reversed(validation.columns))]))
    transform.save(tmp_path/'transform.joblib')
    np.testing.assert_array_equal(result,joblib.load(tmp_path/'transform.joblib').transform(validation))
    assert np.isfinite(transform.transform(validation,scaled=True)).all()

def test_all_missing_training_feature_and_target_guard():
    t=FlowTransformer(['x'],[]).fit(lambda:iter([pd.DataFrame({'x':[np.nan,np.nan]})]))
    assert t.empty_numeric_==['x']
    assert t.transform(pd.DataFrame({'x':[np.nan]}))[0,0]==0
    with pytest.raises(ValueError,match='Target'):
        FlowTransformer(['target_binary'],[])
    with pytest.raises(ValueError,match='Missing feature'):
        t.transform(pd.DataFrame({'other':[1]}))

def test_transformer_rejects_nontraining_fit():
    validation=pd.DataFrame({'x':[999.0],'split':['validation']})
    with pytest.raises(ValueError,match='restricted to training'):
        FlowTransformer(['x'],[]).fit(lambda:iter([validation]))

def test_end_to_end_synthetic_pipeline(tmp_path):
    for folder in ['configs','data','docs','raw']:
        (tmp_path/folder).mkdir()
    (tmp_path/'configs/preprocessing.json').write_text((ROOT/'configs/preprocessing.json').read_text())
    (tmp_path/'data/datasets.json').write_text(json.dumps({'cicids2017':'raw'}))
    raw=pd.DataFrame({'Flow Duration':np.arange(120,dtype=float),'Total Fwd Packets':np.arange(120)+1,
                      'Label':['BENIGN']*60+['Bot']*60})
    raw.loc[0,'Flow Duration']=np.inf
    raw=pd.concat([raw,raw.iloc[[5]]],ignore_index=True)
    source=tmp_path/'raw/source.csv'; raw.to_csv(source,index=False)
    before=digest(source)
    (tmp_path/'docs/dataset_inventory.json').write_text(json.dumps({'cicids2017':[{'path':'raw/source.csv','sha256':before,'rows':len(raw)}]}))
    report=profile('cicids2017',tmp_path)
    manifest=prepare('cicids2017',tmp_path)
    assert digest(source)==before
    assert report['rows']==manifest['row_accounting']['raw']==121
    assert manifest['row_accounting']['deleted']==0
    assert report['duplicate_audit']['raw_key_repeated_rows']==1
    assert manifest['split']['cross_split_groups']==0
    splits=[]
    for split in ['train','validation','test']:
        path=tmp_path/manifest['artifacts'][split]['path']
        data=pq.read_table(path).to_pandas(); splits.append(data)
        assert set(data.target_multiclass)=={'BENIGN','Bot'}
        assert 'original_label' in data and 'record_id' in data
    assert sum(map(len,splits))==121
    assert manifest['transformations']['supervised']['fit_rows']==len(splits[0])
    assert manifest['transformations']['autoencoder']['fit_rows']==sum((splits[0].target_binary==0)&(splits[0].group_has_attack==0))
    with pytest.raises(FileExistsError):
        prepare('cicids2017',tmp_path)

def test_missing_target_is_understandable():
    with pytest.raises(ValueError,match='Missing target'):
        clean_chunk(pd.DataFrame({'duration':[1]}),load_config('cicids2017'))
