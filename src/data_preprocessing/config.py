"""Dataset contracts. Paths are resolved relative to the project, never the shell."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATASETS = ('cicids2017', 'cse_cic_ids2018', 'unsw_nb15')
SEED = 42
BATCH_SIZE = 25000

def load_config(dataset, root=ROOT):
    config = json.loads((root / 'configs/preprocessing.json').read_text())
    return {**config['defaults'], **config['datasets'][dataset], 'dataset': dataset}

def source_paths(dataset, root=ROOT):
    locations = json.loads((root / 'data/datasets.json').read_text())
    folder = root / locations[dataset]
    files = sorted(p for p in folder.rglob('*') if p.suffix in ('.csv', '.parquet'))
    if not files:
        raise FileNotFoundError(f'No CSV/Parquet files in {folder}')
    return files
