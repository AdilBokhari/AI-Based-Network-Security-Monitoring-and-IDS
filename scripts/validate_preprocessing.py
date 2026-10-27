"""Independently validate saved files, group boundaries and split reproducibility."""
import argparse
import json
import logging
import sys
from pathlib import Path
import pandas as pd
import joblib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_preprocessing.config import ROOT, DATASETS, load_config
from data_preprocessing.inspect import connect, digest, parquet_sql, save_json
from data_preprocessing.split import assign_groups
from data_preprocessing.transform import read_batches

def validate(dataset):
    reports=ROOT/'reports/week2'/dataset
    manifest=json.loads((reports/'manifest.json').read_text())
    cfg=load_config(dataset)
    interim=ROOT/'data/interim'/dataset
    con=connect(cfg,interim)
    result={'dataset':dataset,'raw_hashes_unchanged':True,'artifact_hashes_match':True}
    for source in manifest['sources']:
        if digest(ROOT/source['path'])!=source['sha256']:
            raise AssertionError(f'Source changed: {source["path"]}')
    for artifact in list(manifest['artifacts'].values())+list(manifest['transformations'].values()):
        if digest(ROOT/artifact['path'])!=artifact['sha256']:
            raise AssertionError(f'Artifact changed: {artifact["path"]}')
    first_batch=next(read_batches(ROOT/manifest['artifacts']['test']['path'],batch_size=128))
    result['reloaded_transformers']={}
    for name,artifact in manifest['transformations'].items():
        transformer=joblib.load(ROOT/artifact['path'])
        result['reloaded_transformers'][name]={}
        for scaled in [False,True]:
            transformed=transformer.transform(first_batch,scaled=scaled)
            assert transformed.shape==(len(first_batch),len(artifact['output_columns']))
            assert np.isfinite(transformed).all()
            result['reloaded_transformers'][name]['scaled' if scaled else 'unscaled']='passed'
    con.execute(f'CREATE VIEW output AS SELECT * FROM {parquet_sql(ROOT/"data/processed"/dataset/"*.parquet")}')
    result['rows']=con.execute('SELECT count(*) FROM output').fetchone()[0]
    result['unique_record_ids']=con.execute('SELECT count(DISTINCT record_id) FROM output').fetchone()[0]
    assert result['rows']==result['unique_record_ids']==manifest['row_accounting']['raw']
    result['cross_split_groups']=con.execute("SELECT count(*) FROM (SELECT group_id FROM output WHERE split!='quarantine_overlap' GROUP BY group_id HAVING count(DISTINCT split)>1)").fetchone()[0]
    assert result['cross_split_groups']==0
    result['null_targets']=con.execute('SELECT count(*) FROM output WHERE target_binary IS NULL OR target_multiclass IS NULL OR original_label IS NULL').fetchone()[0]
    assert result['null_targets']==0
    expected_mapping=pd.DataFrame([{'original_label':key,'expected_binary':value['binary'],
        'expected_multiclass':value['multiclass'],'expected_id':value['multiclass_id']}
        for key,value in manifest['label_mapping'].items()])
    con.register('expected_mapping',expected_mapping)
    result['target_mapping_mismatches']=con.execute('''SELECT count(*) FROM output o
        LEFT JOIN expected_mapping e USING(original_label)
        WHERE e.expected_binary IS NULL OR o.target_binary!=e.expected_binary
        OR o.target_multiclass!=e.expected_multiclass OR o.target_multiclass_id!=e.expected_id''').fetchone()[0]
    assert result['target_mapping_mismatches']==0
    expected_classes={x['multiclass'] for x in manifest['label_mapping'].values()}
    result['missing_classes_by_split']={split:sorted(expected_classes-{r[0] for r in con.execute(
        f"SELECT DISTINCT target_multiclass FROM output WHERE split='{split}'").fetchall()})
        for split in ['train','validation','test']}
    con.execute(f'CREATE VIEW records AS SELECT * FROM {parquet_sql(interim/"part-*.parquet")}')
    assign_groups(con,cfg)
    result['regenerated_split_mismatches']=con.execute('SELECT count(*) FROM assigned a JOIN output o USING(record_id) WHERE a.split!=o.split').fetchone()[0]
    assert result['regenerated_split_mismatches']==0
    # Additional exact-predictor conflict counts distinguish this from rounded grouping.
    result['exact_predictor_conflicting_label_groups']=con.execute('SELECT count(*) FROM (SELECT exact_key FROM records GROUP BY exact_key HAVING count(DISTINCT target_multiclass)>1)').fetchone()[0]
    result['exact_predictor_cross_split_groups']=con.execute("SELECT count(*) FROM (SELECT r.exact_key FROM records r JOIN output o USING(record_id) WHERE o.split!='quarantine_overlap' GROUP BY r.exact_key HAVING count(DISTINCT o.split)>1)").fetchone()[0]
    assert result['exact_predictor_cross_split_groups']==0
    queries=[]
    for col in manifest['features']['numeric']:
        queries.extend([f'sum(CASE WHEN "{col}"=0 THEN 1 ELSE 0 END)',f'count(*)-count("{col}")'])
    summary=con.execute('SELECT '+','.join(queries)+" FROM output WHERE split='train'").fetchone()
    result['training_numeric_counts']={col:{'zero':summary[2*i],'missing':summary[2*i+1]} for i,col in enumerate(manifest['features']['numeric'])}
    if dataset=='cicids2017':
        result['duplicate_header_mismatches']=con.execute('SELECT count(*) FROM records WHERE fwd_header_length IS DISTINCT FROM fwd_header_length_1').fetchone()[0]
    result['source_to_split_coverage_complete']=True
    con.close()
    save_json(reports/'validation.json',result)
    logging.info('%s validation passed: %s rows, hashes unchanged, zero group leakage, reproducible membership',dataset,result['rows'])
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',required=True,choices=DATASETS)
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
    validate(args.dataset)
