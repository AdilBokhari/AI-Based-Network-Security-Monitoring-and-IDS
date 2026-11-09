"""Bundle trusted preprocessing, weights-only model state, schema and frozen threshold."""
from pathlib import Path
import shutil
import joblib
import numpy as np
import torch
from models.io import sha256, write_json, read_json
from .autoencoder import DenseAutoencoder
from .reconstruction import score_records
from .thresholds import predict_anomaly


def save_bundle(directory, model, metadata, preprocessor):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), directory / 'model.pt')
    destination = directory / 'preprocessing.joblib'
    if Path(preprocessor).resolve() != destination.resolve():
        shutil.copyfile(preprocessor, destination)
    metadata = {**metadata, 'model_sha256': sha256(directory / 'model.pt'),
                'preprocessing_sha256': sha256(destination)}
    write_json(directory / 'metadata.json', metadata)
    return metadata


def load_bundle(directory, feature_names=None, device='cpu'):
    directory = Path(directory)
    metadata = read_json(directory / 'metadata.json')
    for filename, key in [('model.pt', 'model_sha256'), ('preprocessing.joblib', 'preprocessing_sha256')]:
        if sha256(directory / filename) != metadata[key]:
            raise ValueError(f'Artifact checksum mismatch: {filename}')
    if feature_names is not None and list(feature_names) != metadata['feature_names']:
        raise ValueError('Feature order mismatch')
    transformer = joblib.load(directory / 'preprocessing.joblib')
    if transformer.output_columns_ != metadata['feature_names']:
        raise ValueError('Preprocessing schema mismatch')
    model = DenseAutoencoder(**metadata['architecture']).to(device)
    model.load_state_dict(torch.load(directory / 'model.pt', map_location=device, weights_only=True))
    model.eval()
    return model, transformer, metadata


def predict_cleaned(directory, frame, device='cpu'):
    """Input must obey Week 2 cleaned feature schema and units; labels are unnecessary."""
    model, transformer, metadata = load_bundle(directory, device=device)
    X = transformer.transform(frame, scaled=True).astype('float32')
    if not np.isfinite(X).all():
        raise ValueError('Input overflows float32')
    scores, _ = score_records(model, X, metadata['settings']['inference_batch_size'], device)
    return {'reconstruction_error': scores,
            'prediction': predict_anomaly(scores, metadata['threshold']['value']),
            'threshold': metadata['threshold']['value']}
