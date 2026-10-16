"""Read-only bounded-memory inventory. Run from any working directory."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]

def inspect():
    results = {}
    for name, location in json.loads((ROOT / 'data/datasets.json').read_text()).items():
        folder = ROOT / location
        if not folder.is_dir():
            raise FileNotFoundError(f'Dataset unavailable: {folder}')
        entries = []
        for path in sorted(folder.rglob('*')):
            if not path.is_file():
                continue
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                    digest.update(chunk)
            entry = dict(path=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size,
                         sha256=digest.hexdigest(), version_control='excluded: local external data; see docs/DATASETS.md')
            counts = Counter()
            if path.suffix == '.csv':
                sample = pd.read_csv(path, nrows=1000, encoding='utf-8', encoding_errors='replace')
                columns = list(sample.columns)
                label = next((c for c in columns if c.strip().lower() == 'label'), None)
                rows = 0
                if label:
                    for chunk in pd.read_csv(path, usecols=[label], chunksize=100000, encoding='utf-8', encoding_errors='replace'):
                        counts.update(chunk[label].fillna('<MISSING>').astype(str))
                        rows += len(chunk)
                entry.update(rows=rows if label else None, label_column=label,
                    schema={c:str(t) for c,t in sample.dtypes.items()},
                    sample_rows=len(sample), sample_missing_cells=int(sample.isna().sum().sum()),
                    sample_duplicate_rows=int(sample.duplicated().sum()),
                    sample_infinite_cells=int(sample.select_dtypes('number').isin([float('inf'),float('-inf')]).sum().sum()))
            elif path.suffix == '.parquet':
                pf = pq.ParquetFile(path)
                sample = next(pf.iter_batches(batch_size=1000)).to_pandas()
                label = 'attack_cat'
                binary = Counter()
                cross = Counter()
                for batch in pf.iter_batches(batch_size=100000, columns=['attack_cat','label']):
                    frame = batch.to_pandas()
                    counts.update(frame.attack_cat.astype(str))
                    binary.update(frame.label.astype(str))
                    cross.update(f'{a}|{b}' for a,b in zip(frame.attack_cat, frame.label))
                entry.update(rows=pf.metadata.num_rows, label_column=label,
                    schema={f.name:str(f.type) for f in pf.schema_arrow}, binary_labels=dict(binary), label_crosscheck=dict(cross),
                    sample_rows=len(sample), sample_missing_cells=int(sample.isna().sum().sum()),
                    sample_duplicate_rows=int(sample.duplicated().sum()))
            entry['label_counts'] = dict(sorted(counts.items()))
            entries.append(entry)
            print(f'{entry["path"]}: {entry.get("rows")} rows', flush=True)
        results[name] = entries
    return results

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/dataset_inventory.json')
    args = parser.parse_args()
    args.output.write_text(json.dumps(inspect(), indent=2, ensure_ascii=True) + '\n', encoding='utf-8')
