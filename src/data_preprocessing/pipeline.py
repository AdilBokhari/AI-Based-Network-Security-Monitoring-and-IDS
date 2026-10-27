"""Split and fit preprocessing artifacts, never train detection models."""
from collections import Counter
import json
import logging
import platform
import importlib.metadata
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from .config import ROOT, load_config
from .inspect import connect, digest, parquet_sql, save_json
from .features import feature_decisions
from .split import assign_groups
from .transform import FlowTransformer, read_batches

def prepare(dataset, root=ROOT):
    cfg=load_config(dataset,root)
    reports=root/'reports/week2'/dataset
    profile=json.loads((reports/'profile.json').read_text())
    if cfg != profile['config']:
        raise ValueError('Configuration changed since profiling; use a new profile')
    out=root/'data/processed'/dataset
    if out.exists():
        raise FileExistsError(f'{out} exists; archive generated output before rerunning')
    out.mkdir(parents=True)
    interim=root/'data/interim'/dataset
    con=connect(cfg,interim)
    con.execute(f'CREATE VIEW records AS SELECT * FROM {parquet_sql(interim/"part-*.parquet")}')
    split_report=assign_groups(con,cfg)
    features=feature_decisions(con,profile,cfg)
    counts=con.execute('SELECT split,target_multiclass,target_binary,count(*) FROM assigned GROUP BY ALL ORDER BY ALL').fetchall()
    split_report['class_counts']=[dict(zip(['split','class','binary','rows'],row)) for row in counts]
    split_report['split_rows']={s:sum(n for split,_,_,n in counts if split==s) for s in sorted({r[0] for r in counts})}
    split_report['cross_split_groups']=con.execute("SELECT count(*) FROM (SELECT group_id FROM assigned WHERE split!='quarantine_overlap' GROUP BY group_id HAVING count(DISTINCT split)>1)").fetchone()[0]
    if split_report['cross_split_groups']:
        raise AssertionError('Prohibited group overlap')
    split_report['record_ids_unique']=con.execute('SELECT count(*)=count(DISTINCT record_id) FROM records').fetchone()[0]
    if not split_report['record_ids_unique']:
        raise AssertionError('Duplicate record identifiers')
    split_report['source_distribution']=[dict(zip(['split','source','rows'],r)) for r in con.execute('SELECT split,source_file,count(*) FROM assigned GROUP BY ALL ORDER BY ALL').fetchall()]
    artifacts={}
    # Shared target columns avoid duplicating each split for binary and multiclass tasks.
    for split,n in split_report['split_rows'].items():
        path=out/f'{split}.parquet'
        con.execute(f"COPY (SELECT * EXCLUDE(raw_key,exact_key) FROM assigned WHERE split='{split}') TO '{path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        if pq.ParquetFile(path).metadata.num_rows != n:
            raise AssertionError(f'Output row count mismatch: {split}')
        artifacts[split]={'path':path.relative_to(root).as_posix(),'rows':n,'bytes':path.stat().st_size,'sha256':digest(path)}
        logging.info('%s %s: %s rows written',dataset,split,n)
    con.close()
    if sum(split_report['split_rows'].values()) != profile['rows']:
        raise AssertionError('Unaccounted input records')
    transformations={}
    for name,benign in [('supervised',False),('autoencoder',True)]:
        factory=lambda: read_batches(out/'train.parquet',cfg['batch_size'],benign_only=benign)
        transformer=FlowTransformer(features['numeric'],features['categorical']).fit(factory)
        dest=root/'artifacts/preprocessing'/dataset/f'{name}.joblib'
        transformer.save(dest)
        checked=Counter(); unseen={}; ae_counts={}
        for split in ('train','validation','test'):
            if split not in artifacts:
                raise ValueError(f'No {split} split; inspect small-class feasibility')
            ae_counts[split]=0
            for frame in read_batches(out/f'{split}.parquet',cfg['batch_size']):
                checked[split]+=len(frame)
                ae_counts[split]+=int(((frame.target_binary==0)&(frame.group_has_attack==0)).sum())
                # Both model-family representations checked over every output record.
                transformer.transform(frame,scaled=False)
                transformer.transform(frame,scaled=True)
                for col,values in transformer.categories_.items():
                    key=split+':'+col
                    unseen[key]=unseen.get(key,0)+int((~frame[col].astype(str).isin(values)).sum())
        transformations[name]={'path':dest.relative_to(root).as_posix(),'sha256':digest(dest),
            'fit_split':'train','fit_rows':transformer.fit_rows_, 'benign_only':benign,
            'numeric_means':dict(zip(transformer.numeric,transformer.means_.tolist())),
            'numeric_scaler_mean':transformer.scaler_.mean_.tolist(),'numeric_scaler_scale':transformer.scaler_.scale_.tolist(),
            'all_missing_training_features':transformer.empty_numeric_, 'categories':transformer.categories_,
            'output_columns':transformer.output_columns_, 'full_transform_checked_rows':dict(checked),'unknown_categories_by_split':unseen}
        logging.info('%s %s transformer fitted on %s rows',dataset,name,transformer.fit_rows_)
    manifest={'dataset':dataset,'config':cfg,'sources':profile['files'],'row_accounting':{
        'raw':profile['rows'],'cleaned':profile['rows'],'deleted':0,**split_report['split_rows']},
        'features':features,'split':split_report,'label_mapping':profile['label_mapping'],
        'artifacts':artifacts,'transformations':transformations,
        'anomaly':{'selection':'target_binary == 0 AND group_has_attack == 0',
                   'normal_rows':ae_counts,'mixed_test':artifacts['test']['path'],
                   'holdout_status':'proposed protocol only; current supervised splits are known-class evaluation',
                   'proposed_holdout':cfg['proposed_unseen_attack']},
        'versions':{'python':platform.python_version(),**{p:importlib.metadata.version(p) for p in ['numpy','pandas','pyarrow','duckdb','scikit-learn','joblib']}}}
    save_json(out/'manifest.json',manifest)
    save_json(reports/'manifest.json',manifest)
    save_json(reports/'label_mapping.json',profile['label_mapping'])
    save_json(reports/'features.json',features)
    logging.info('%s preparation complete',dataset)
    return manifest
