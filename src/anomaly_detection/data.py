"""Verify immutable Week 2 inputs and prepare bounded normal-only memory maps."""
from pathlib import Path
import gc
import joblib
import numpy as np
import pyarrow.parquet as pq
import pyarrow as pa
from sklearn.preprocessing import StandardScaler
from models.io import verify_dataset, sha256, write_json, read_json
from .train import assert_normal_training


def normal_training(frame):
    if not frame['split'].eq('train').all():
        raise ValueError('Normal fitting selection is restricted to train')
    selected = frame[(frame.target_binary == 0) & (frame.group_has_attack == 0)]
    if len(selected):
        assert_normal_training(selected.target_binary, selected.group_has_attack)
    return selected


def fit_normal_transformer(transformer, batch_factory):
    """For new protocols only; existing Week 2 artifacts are never refitted in place."""
    def eligible():
        for frame in batch_factory():
            selected = normal_training(frame)
            if len(selected):
                yield selected
    return transformer.fit(eligible)


def verify_normal_dataset(root, dataset):
    root = Path(root)
    pa.set_cpu_count(2)
    pa.set_io_thread_count(1)
    verified = verify_dataset(root, dataset, batch_size=4096)
    gc.collect()
    pa.default_memory_pool().release_unused()
    manifest = read_json(root / verified['manifest'])
    normal = manifest['transformations']['autoencoder']
    path = root / normal['path']
    if sha256(path) != normal['sha256'] or not normal['benign_only'] or normal['fit_split'] != 'train':
        raise ValueError('Invalid benign-only preprocessing identity')
    transformer = joblib.load(path)  # trusted local, matching immutable manifest
    if transformer.output_columns_ != normal['output_columns'] or transformer.fit_rows_ != normal['fit_rows']:
        raise ValueError('Benign transformer schema/population mismatch')
    # Independently reconstruct imputation and scaling from eligible training rows.
    columns = transformer.numeric + transformer.categorical + ['target_binary', 'group_has_attack', 'split']
    sums = np.zeros(len(transformer.numeric))
    counts = np.zeros_like(sums, dtype=np.int64)
    scaler = StandardScaler()
    categories = {c: set() for c in transformer.categorical}
    eligible_rows = 0
    for batch in pq.ParquetFile(root / manifest['artifacts']['train']['path']).iter_batches(
            batch_size=4096, columns=columns, use_threads=False):
        frame = normal_training(batch.to_pandas())
        if not len(frame):
            continue
        eligible_rows += len(frame)
        values = frame[transformer.numeric].to_numpy(dtype=float)
        sums += np.nansum(values, axis=0)
        counts += np.isfinite(values).sum(axis=0)
        scaler.partial_fit(transformer._numeric(frame))
        for column in categories:
            categories[column].update(frame[column].fillna('__MISSING__').astype(str))
    means = np.divide(sums, counts, out=np.zeros_like(sums), where=counts > 0)
    np.testing.assert_allclose(transformer.means_, means, rtol=1e-10, atol=1e-10)
    np.testing.assert_allclose(transformer.scaler_.mean_, scaler.mean_, rtol=1e-10, atol=1e-10)
    np.testing.assert_allclose(transformer.scaler_.scale_, scaler.scale_, rtol=1e-10, atol=1e-10)
    if eligible_rows != normal['fit_rows'] or categories != {c: set(v) for c, v in transformer.categories_.items()}:
        raise ValueError('Scaler/encoder did not fit the declared benign population')
    forbidden = {'target_binary', 'target_multiclass', 'target_multiclass_id', 'group_has_attack',
                 'group_id', 'split', 'original_label', 'label', 'attack_cat', 'record_id'}
    if forbidden.intersection(transformer.numeric + transformer.categorical):
        raise ValueError('Target/traceability leakage in feature schema')
    verified.update({'feature_names': transformer.output_columns_,
                     'numeric_features': transformer.numeric, 'categorical_features': transformer.categorical,
                     'input_features': transformer.numeric + transformer.categorical,
                     'preprocessing': {'path': normal['path'], 'sha256': normal['sha256'],
                                       'fit_rows': eligible_rows, 'scaled': True},
                     'normal_training_rows': eligible_rows,
                     'normal_validation_rows': int(verified['counts']['validation']['binary'][0]),
                     'normal_preprocessing_independently_recomputed': True,
                     'excluded_features': {k: v for k, v in manifest['features']['decisions'].items()
                                           if v['action'] != 'retain'},
                     'source_files': manifest['sources'], 'categories': transformer.categories_,
                     'empty_numeric_features': transformer.empty_numeric_,
                     'proposed_holdout': manifest['anomaly']['proposed_holdout']})
    return verified


def prepare_normal_arrays(root, verification):
    root = Path(root)
    dataset = verification['dataset']
    cache = root / 'tmp/week4_arrays' / dataset
    cache.mkdir(parents=True, exist_ok=True)
    identity = {'split_hashes': verification['split_hashes'], 'preprocessing': verification['preprocessing'],
                'selection': 'train: benign and group_has_attack=0; validation/test: all rows'}
    marker = cache / 'identity.json'
    required = ['train_X', 'train_y', 'validation_X', 'validation_y', 'test_X', 'test_y', 'normal_validation_X']
    if marker.exists() and read_json(marker) == identity and all((cache / (p + '.npy')).exists() for p in required):
        return cache
    transformer = joblib.load(root / verification['preprocessing']['path'])
    for split in ['train', 'validation', 'test']:
        rows = verification['normal_training_rows'] if split == 'train' else verification['split_rows'][split]
        X = np.lib.format.open_memmap(cache / f'{split}_X.npy', mode='w+', dtype='float32',
                                     shape=(rows, len(verification['feature_names'])))
        y = np.lib.format.open_memmap(cache / f'{split}_y.npy', mode='w+', dtype='int16', shape=(rows, 2))
        if split == 'validation':
            Xnormal = np.lib.format.open_memmap(cache / 'normal_validation_X.npy', mode='w+', dtype='float32',
                                                shape=(verification['normal_validation_rows'], X.shape[1]))
            normal_offset = 0
        offset = 0
        columns = verification['input_features'] + ['target_binary', 'target_multiclass_id', 'group_has_attack', 'split']
        for batch in pq.ParquetFile(root / f'data/processed/{dataset}/{split}.parquet').iter_batches(
            batch_size=4096, columns=columns, use_threads=False):
            frame = batch.to_pandas()
            if not frame['split'].eq(split).all():
                raise ValueError('Foreign split population')
            if split == 'train':
                frame = normal_training(frame)
            if not len(frame):
                continue
            transformed = transformer.transform(frame, scaled=True).astype('float32')
            if not np.isfinite(transformed).all():
                raise ValueError('Float32 overflow in standardized input')
            end = offset + len(frame)
            X[offset:end] = transformed
            y[offset:end] = frame[['target_binary', 'target_multiclass_id']].to_numpy()
            if split == 'validation':
                benign = transformed[frame.target_binary.to_numpy() == 0]
                Xnormal[normal_offset:normal_offset + len(benign)] = benign
                normal_offset += len(benign)
            offset = end
        if offset != rows:
            raise ValueError('Transformed population mismatch')
        X.flush(); y.flush()
        del X, y
        if split == 'validation':
            if normal_offset != verification['normal_validation_rows']:
                raise ValueError('Benign validation population mismatch')
            Xnormal.flush()
            del Xnormal
    write_json(marker, identity)
    return cache
