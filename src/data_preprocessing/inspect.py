"""Full streaming profile and immutable raw-source verification."""
from collections import Counter, defaultdict
import hashlib
import json
import logging
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import duckdb
from .clean import clean_chunk, fingerprints
from .config import ROOT, load_config, source_paths
from .labels import encode_labels, mapping

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False, ensure_ascii=True)+'\n', encoding='utf-8')

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def batches(path, size):
    if path.suffix == '.parquet':
        for batch in pq.ParquetFile(path).iter_batches(batch_size=size):
            yield batch.to_pandas()
    else:
        # Strict UTF-8 and strict row parsing. Malformed CSV structure stops the run.
        yield from pd.read_csv(path, chunksize=size, dtype='string', encoding='utf-8', on_bad_lines='error')

def connect(config, work):
    con = duckdb.connect()
    con.execute(f"SET memory_limit='{config['memory_limit']}'")
    con.execute(f"SET threads={int(config['threads'])}")
    con.execute('SET preserve_insertion_order=false')
    con.execute(f"SET temp_directory='{(work/'spill').as_posix()}'")
    return con

def parquet_sql(path):
    return "read_parquet('" + path.as_posix().replace("'", "''") + "')"

def profile(dataset, root=ROOT):
    cfg = load_config(dataset, root)
    out = root/'data/interim'/dataset
    if out.exists():
        raise FileExistsError(f'{out} exists. Use the existing profile or archive generated output before a new run.')
    out.mkdir(parents=True)
    report = {'dataset': dataset, 'config': cfg, 'files': [], 'rows': 0,
              'quality': {}, 'columns': {}, 'labels': {}, 'schema_by_file': {}}
    quality = defaultdict(Counter)
    labels = Counter()
    moments = {}
    categorical = defaultdict(Counter)
    previous = None
    chunk_number = 0
    reference = json.loads((root/'docs/dataset_inventory.json').read_text())
    expected = {e['path']: e for e in reference[dataset]}
    for path in source_paths(dataset, root):
        rel = path.relative_to(root).as_posix()
        sha = digest(path)
        if rel not in expected or sha != expected[rel]['sha256']:
            raise ValueError(f'Raw file differs from Week 1 inventory: {rel}')
        rows = 0
        for raw in batches(path, cfg['batch_size']):
            original_columns = list(raw.columns)
            frame, metrics = clean_chunk(raw, cfg)
            if previous is not None and list(frame.columns) != previous:
                raise ValueError(f'Schema mismatch in {rel}')
            previous = list(frame.columns)
            report['schema_by_file'][rel] = dict(zip(original_columns, previous))
            target = frame[cfg['label_column']].astype('string')
            binary, multiclass, ids = encode_labels(target, cfg, frame['label'] if dataset=='unsw_nb15' else None)
            labels.update(target)
            for col, stats in metrics.items():
                quality[col].update({k:v for k,v in stats.items() if k!='categorical'})
                if col in cfg['categorical']:
                    categorical[col].update(frame[col])
                else:
                    vals = frame[col].dropna().to_numpy()
                    if col not in moments:
                        moments[col] = {'count':0,'sum':0.0,'sum_squares':0.0,'min':None,'max':None}
                    m = moments[col]
                    if len(vals):
                        m['count'] += len(vals); m['sum'] += float(vals.sum()); m['sum_squares'] += float(np.square(vals).sum())
                        m['min'] = float(vals.min()) if m['min'] is None else min(m['min'], float(vals.min()))
                        m['max'] = float(vals.max()) if m['max'] is None else max(m['max'], float(vals.max()))
            predictors = [c for c in frame if c != cfg['label_column'] and c not in cfg['exclude']]
            if not predictors:
                raise ValueError('No predictive columns')
            report['candidate_features'] = predictors
            # Original full record (including label), before cleaning, detects exact parsed duplicates.
            raw_key = fingerprints(raw.astype('string'))
            exact_key = fingerprints(frame[predictors])
            near = frame[predictors].copy()
            numeric = [c for c in predictors if c not in cfg['categorical']]
            near[numeric] = near[numeric].round(cfg['near_duplicate_decimal_places'])
            group_key = fingerprints(near)
            frame['original_label'] = target
            if dataset == 'unsw_nb15':
                frame['original_binary_label'] = frame['label'].astype('int8')
            frame = frame.drop(columns=[cfg['label_column']] + (['label'] if dataset=='unsw_nb15' else []))
            frame['target_binary'] = binary
            frame['target_multiclass'] = multiclass
            frame['target_multiclass_id'] = ids
            frame['source_file'] = rel
            frame['source_row'] = np.arange(rows, rows+len(frame), dtype=np.int64)
            frame['record_id'] = [f'{sha[:16]}:{i}' for i in range(rows, rows+len(frame))]
            frame['raw_key'] = raw_key
            frame['exact_key'] = exact_key
            frame['group_id'] = group_key
            frame['original_partition'] = 'test' if dataset=='unsw_nb15' and 'testing' in path.name else 'train'
            pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), out/f'part-{chunk_number:05d}.parquet', compression='zstd')
            chunk_number += 1
            rows += len(frame)
        report['files'].append({'path':rel,'bytes':path.stat().st_size,'sha256':sha,'rows':rows})
        if rows != expected[rel]['rows']:
            raise ValueError(f'Row count differs from baseline: {rel}')
        report['rows'] += rows
        logging.info('%s: %s rows inspected', path.name, rows)
    if set(expected) != {e['path'] for e in report['files']}:
        raise ValueError('Source file set changed')
    for col,m in moments.items():
        count=m['count']; mean=m.pop('sum')/count if count else None
        squares=m.pop('sum_squares')
        m['mean']=mean
        m['std_population']=(max(0, squares/count-mean**2)**0.5) if count else None
    report['columns'] = {**moments, **{k:{'values':dict(v),'distinct':len(v)} for k,v in categorical.items()}}
    report['quality'] = {k:dict(v) for k,v in quality.items()}
    report['labels'] = dict(sorted(labels.items()))
    report['label_mapping'] = mapping(cfg)
    con=connect(cfg,out)
    con.execute(f'CREATE VIEW records AS SELECT * FROM {parquet_sql(out/"part-*.parquet")}')
    report['duplicate_audit'] = {}
    for key in ['raw_key','exact_key','group_id']:
        count = con.execute(f'SELECT count(DISTINCT {key}) FROM records').fetchone()[0]
        report['duplicate_audit'][key+'_unique'] = count
        report['duplicate_audit'][key+'_repeated_rows'] = report['rows']-count
    report['duplicate_audit']['conflicting_label_groups'] = con.execute('SELECT count(*) FROM (SELECT group_id FROM records GROUP BY group_id HAVING count(DISTINCT target_multiclass)>1)').fetchone()[0]
    report['duplicate_audit']['cross_file_groups'] = con.execute('SELECT count(*) FROM (SELECT group_id FROM records GROUP BY group_id HAVING count(DISTINCT source_file)>1)').fetchone()[0]
    for col in report['candidate_features']:
        n = con.execute(f'SELECT approx_count_distinct("{col}") FROM records').fetchone()[0]
        report['columns'][col]['approx_distinct'] = n
    con.close()
    save_json(root/'reports/week2'/dataset/'profile.json',report)
    logging.info('%s full profile complete', dataset)
    return report
