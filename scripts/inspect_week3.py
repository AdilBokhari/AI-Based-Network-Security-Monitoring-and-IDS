"""Read-only, concise inspection of Week 2 contracts and training resources."""
import json
import csv
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import psutil
import pyarrow.parquet as pq
import xgboost as xgb

print('ENVIRONMENT', platform.platform(), platform.processor(), psutil.cpu_count())
print('RAM', psutil.virtual_memory(), 'DISK', psutil.disk_usage(str(ROOT)))
print('XGBOOST', xgb.__version__)
print('RAW DATASET SCHEMAS (read only; no preprocessing rerun)')
for dataset, directory in json.loads((ROOT/'data/datasets.json').read_text()).items():
    paths = sorted(p for p in (ROOT/directory).rglob('*') if p.suffix in ['.csv','.parquet'])
    print(dataset, len(paths), 'files', sum(p.stat().st_size for p in paths), 'bytes')
    for path in paths:
        if path.suffix == '.parquet':
            columns = pq.ParquetFile(path).schema_arrow.names
        else:
            with path.open(encoding='utf-8-sig', errors='replace', newline='') as handle:
                columns = next(csv.reader(handle))
        labels = [c for c in columns if c.strip().lower() in ['label','attack_cat']]
        print(path.name, 'columns', len(columns), 'original target fields', labels)
for dataset in ['unsw_nb15', 'cicids2017', 'cse_cic_ids2018']:
    manifest = json.loads((ROOT / 'reports/week2' / dataset / 'manifest.json').read_text())
    print('\nDATASET', dataset)
    print('SPLIT', {key:manifest['split'][key] for key in ['method','seed','split_rows']})
    print('TRANSFORMED FEATURES', len(manifest['transformations']['supervised']['output_columns']))
    print('ORIGINAL TO TARGET MAPPING', manifest['label_mapping'])
