"""Save once, checksum, reload and enforce feature/mapping contracts."""
from pathlib import Path
import joblib
import numpy as np
import xgboost as xgb

from .io import read_json, sha256, write_json
from .train import NativeXGBoost


def save_model(model, directory, family, metadata, probe):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    filename = 'model.ubj' if family == 'xgboost' else 'model.joblib'
    path = directory / filename
    if family == 'xgboost':
        model.booster.save_model(path)
    else:
        joblib.dump(model, path, compress=3)
    metadata = {**metadata, 'model_file': filename, 'model_sha256': sha256(path),
                'n_features': model.n_features_in_, 'class_ids': model.classes_.tolist()}
    write_json(directory / 'metadata.json', metadata)
    loaded, _ = load_model(directory, feature_names=metadata['feature_names'],
                           class_names=metadata['class_names'])
    np.testing.assert_allclose(loaded.predict_proba(probe), model.predict_proba(probe), atol=1e-7)
    return metadata


def load_model(directory, feature_names=None, class_names=None):
    directory = Path(directory)
    metadata = read_json(directory / 'metadata.json')
    if feature_names is not None and list(feature_names) != metadata['feature_names']:
        raise ValueError('Feature order differs from training')
    if class_names is not None and list(class_names) != metadata['class_names']:
        raise ValueError('Target mapping differs from training')
    path = directory / metadata['model_file']
    if sha256(path) != metadata['model_sha256']:
        raise ValueError('Model checksum mismatch')
    if metadata['family'] == 'xgboost':
        booster = xgb.Booster()
        booster.load_model(path)
        booster.set_param({'nthread': metadata.get('threads', 2)})
        model = NativeXGBoost(booster, len(metadata['class_names']), metadata['n_features'])
    else:
        model = joblib.load(path)  # trusted locally generated files only
    if model.classes_.tolist() != metadata['class_ids']:
        raise ValueError('Estimator class order differs from metadata')
    return model, metadata


def predict_raw(root, directory, frame):
    """Inference entry point for already-cleaned Week 2-schema frames, not raw packets."""
    model, metadata = load_model(directory)
    preprocessing = metadata['preprocessing']
    path = Path(root) / preprocessing['path']
    if sha256(path) != preprocessing['sha256']:
        raise ValueError('Preprocessor checksum mismatch')
    transformer = joblib.load(path)
    if transformer.output_columns_ != metadata['feature_names']:
        raise ValueError('Preprocessor feature order mismatch')
    return model.predict_proba(transformer.transform(frame).astype('float32'))
