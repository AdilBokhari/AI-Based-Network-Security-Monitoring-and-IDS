"""Trusted local artifacts, JSON metadata, and immutable Week 2 contracts."""
import hashlib
import json
import platform
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import psutil
import pyarrow.parquet as pq


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(4 * 1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON null explicitly represents unavailable metrics, never nonstandard NaN.
    def convert(obj):
        if isinstance(obj, dict):
            return {str(k): convert(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple, np.ndarray)):
            return [convert(v) for v in obj]
        if isinstance(obj, np.generic):
            return convert(obj.item())
        if isinstance(obj, float) and not np.isfinite(obj):
            return None
        return obj
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(convert(value), indent=2, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def environment(root):
    return {'python': platform.python_version(), 'platform': platform.platform(),
            'processor': platform.processor(), 'logical_cpus': psutil.cpu_count(),
            'ram_total_bytes': psutil.virtual_memory().total,
            'ram_available_bytes_at_start': psutil.virtual_memory().available,
            'disk_free_bytes_at_start': psutil.disk_usage(str(root)).free,
            'versions': {name: version(name) for name in
                         ['numpy', 'pandas', 'scikit-learn', 'xgboost', 'joblib', 'pyarrow', 'matplotlib']}}


def verify_dataset(root, dataset, batch_size=25000):
    """Check hashes against independently validated Week 2 outputs before trusting them.

    Byte identity ties current files to Week 2's exhaustive group-isolation check.
    We additionally scan all target/split values to validate mappings and support.
    """
    root = Path(root)
    report = root / 'reports/week2' / dataset
    manifest = read_json(report / 'manifest.json')
    prior = read_json(report / 'validation.json')
    for key in ['cross_split_groups', 'exact_predictor_cross_split_groups',
                'target_mapping_mismatches', 'regenerated_split_mismatches', 'null_targets']:
        if prior[key] != 0:
            raise ValueError(f'{dataset}: Week 2 validation failed: {key}')
    mapping = manifest['label_mapping']
    if mapping != read_json(report / 'label_mapping.json'):
        raise ValueError('Label mappings disagree')
    preprocess = manifest['transformations']['supervised']
    preprocess_path = root / preprocess['path']
    if sha256(preprocess_path) != preprocess['sha256']:
        raise ValueError('Preprocessing artifact hash mismatch')
    transformer = joblib.load(preprocess_path)  # only our hash-verified local artifact
    if transformer.output_columns_ != preprocess['output_columns']:
        raise ValueError('Transformed feature order mismatch')
    if transformer.fit_rows_ != manifest['split']['split_rows']['train']:
        raise ValueError('Transformer fitting population mismatch')
    multiclass = {v['multiclass_id']: v['multiclass'] for v in mapping.values()}
    if sorted(multiclass) != list(range(len(multiclass))):
        raise ValueError('Noncontiguous target mapping')
    classes = {'binary': ['benign', 'malicious'],
               'multiclass': [multiclass[i] for i in range(len(multiclass))]}
    counts = {}
    split_hashes = {}
    for split in ['train', 'validation', 'test']:
        artifact = manifest['artifacts'][split]
        path = root / artifact['path']
        if sha256(path) != artifact['sha256']:
            raise ValueError(f'{dataset}/{split}: split hash mismatch; stop experiment')
        split_hashes[split] = artifact['sha256']
        parquet = pq.ParquetFile(path)
        if parquet.metadata.num_rows != artifact['rows']:
            raise ValueError('Split row count mismatch')
        required = transformer.numeric + transformer.categorical
        if not set(required).issubset(parquet.schema_arrow.names):
            raise ValueError('Missing input features')
        counts[split] = {task: np.zeros(len(names), dtype=np.int64) for task, names in classes.items()}
        for batch in parquet.iter_batches(batch_size=batch_size, columns=[
                'original_label', 'target_binary', 'target_multiclass', 'target_multiclass_id', 'split']):
            frame = batch.to_pandas()
            if not frame['split'].eq(split).all():
                raise ValueError('Split file contains foreign population')
            if frame['original_label'].isna().any() or not frame['original_label'].isin(mapping).all():
                raise ValueError('Unresolved labels; affected experiment stopped')
            for column, key in [('target_binary', 'binary'), ('target_multiclass', 'multiclass'),
                                ('target_multiclass_id', 'multiclass_id')]:
                expected = frame.original_label.map(lambda label: mapping[label][key])
                if not np.array_equal(expected.to_numpy(), frame[column].to_numpy()):
                    raise ValueError('Target mapping mismatch')
            for task, column in [('binary', 'target_binary'), ('multiclass', 'target_multiclass_id')]:
                counts[split][task] += np.bincount(frame[column].to_numpy(), minlength=len(classes[task]))
        for task in classes:
            if (counts[split][task] == 0).any():
                raise ValueError(f'{dataset}/{task}: missing class in {split}; review experiment eligibility')
    return {'dataset': dataset, 'verified': True, 'manifest': f'reports/week2/{dataset}/manifest.json',
            'manifest_sha256': sha256(report / 'manifest.json'), 'split_hashes': split_hashes,
            'split_strategy': manifest['split']['method'], 'seed': manifest['split']['seed'],
            'split_rows': {s: manifest['split']['split_rows'][s] for s in counts},
            'classes': classes, 'counts': counts, 'label_mapping': mapping,
            'feature_names': transformer.output_columns_, 'input_features': required,
            'feature_schema': {name: str(parquet.schema_arrow.field(name).type) for name in required},
            'numeric_features': transformer.numeric, 'categorical_features': transformer.categorical,
            'preprocessing': {'path': preprocess['path'], 'sha256': preprocess['sha256'],
                              'fit_rows': transformer.fit_rows_, 'scaled': False},
            'isolation_evidence': 'Current split SHA-256 matches Week 2 exhaustive group/record validation',
            'supported_tasks': ['binary', 'multiclass'], 'blocked_tasks': [],
            'limitations': ['Within-benchmark grouped evaluation; no host/time generalization evidence',
                            'Source label conflicts retained within groups; rare-class estimates unstable',
                            'Download derivative provenance and some units remain unverified']}


def prepare_arrays(root, verification, batch_size=25000):
    """Build disposable float32 memory maps using the saved, unscaled transformer.

    No fitted state is changed. Original split row order and every row are retained.
    """
    root = Path(root)
    dataset = verification['dataset']
    cache = root / 'tmp/week3_arrays' / dataset
    cache.mkdir(parents=True, exist_ok=True)
    marker = cache / 'identity.json'
    identity = {'split_hashes': verification['split_hashes'], 'preprocessing': verification['preprocessing']}
    if marker.exists() and read_json(marker) == identity:
        needed = [cache / f'{s}_{k}.npy' for s in ['train', 'validation', 'test'] for k in ['X', 'y']]
        if all(p.exists() for p in needed):
            return cache
    transformer = joblib.load(root / verification['preprocessing']['path'])
    for split, rows in verification['split_rows'].items():
        X = np.lib.format.open_memmap(cache / f'{split}_X.npy', mode='w+', dtype='float32',
                                     shape=(rows, len(verification['feature_names'])))
        y = np.lib.format.open_memmap(cache / f'{split}_y.npy', mode='w+', dtype='int16', shape=(rows, 2))
        columns = verification['input_features'] + ['target_binary', 'target_multiclass_id', 'split']
        offset = 0
        for batch in pq.ParquetFile(root / f'data/processed/{dataset}/{split}.parquet').iter_batches(
                batch_size=batch_size, columns=columns):
            frame = batch.to_pandas()
            if not frame['split'].eq(split).all():
                raise ValueError('Split mismatch during transformation')
            end = offset + len(frame)
            transformed = transformer.transform(frame, scaled=False).astype('float32')
            if not np.isfinite(transformed).all():
                raise ValueError('Float32 overflow; review feature contract')
            X[offset:end] = transformed
            y[offset:end] = frame[['target_binary', 'target_multiclass_id']].to_numpy()
            offset = end
        if offset != rows:
            raise ValueError('Transformed row count mismatch')
        X.flush()
        y.flush()
        del X, y
    write_json(marker, identity)
    return cache


def load_arrays(cache, split, task):
    index = {'binary': 0, 'multiclass': 1}[task]
    return (np.load(Path(cache) / f'{split}_X.npy', mmap_mode='r'),
            np.load(Path(cache) / f'{split}_y.npy', mmap_mode='r')[:, index])
