from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pytest
from anomaly_detection.autoencoder import DenseAutoencoder, configure
from anomaly_detection.save_artifacts import save_bundle, load_bundle, predict_cleaned
from anomaly_detection.reconstruction import score_records
from anomaly_detection.data import fit_normal_transformer
from data_preprocessing.transform import FlowTransformer


def test_bundle_preprocessing_schema_threshold_reload(tmp_path):
    configure()
    names = [f'f{i}' for i in range(20)]
    frame = pd.DataFrame(np.random.default_rng(42).normal(size=(20, 20)), columns=names)
    fit = frame.assign(split='train', target_binary=0, group_has_attack=0)
    transformer = fit_normal_transformer(FlowTransformer(names, []), lambda: iter([fit]))
    preproc = tmp_path/'original.joblib'
    joblib.dump(transformer, preproc)
    model = DenseAutoencoder(20, [12, 6], 2)
    meta = {'architecture': model.configuration, 'feature_names': names,
            'threshold': {'method': 'percentile_99', 'value': .7},
            'settings': {'inference_batch_size': 32}}
    directory = tmp_path/'bundle'
    save_bundle(directory, model, meta, preproc)
    reloaded, saved_transformer, _ = load_bundle(directory, names)
    X = transformer.transform(frame, True).astype('float32')
    expected, _ = score_records(model, X)
    actual = predict_cleaned(directory, frame[frame.columns[::-1]])
    np.testing.assert_allclose(actual['reconstruction_error'], expected)
    np.testing.assert_array_equal(actual['prediction'], expected > .7)
    with pytest.raises(ValueError, match='order'):
        load_bundle(directory, names[::-1])
    with pytest.raises(ValueError, match='Missing feature'):
        predict_cleaned(directory, frame.drop(columns=['f0']))
    with open(directory/'model.pt', 'ab') as handle:
        handle.write(b'changed')
    with pytest.raises(ValueError, match='checksum'):
        load_bundle(directory)
