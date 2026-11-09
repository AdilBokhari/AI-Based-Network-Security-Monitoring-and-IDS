import numpy as np
import pandas as pd
import pytest
from anomaly_detection.reconstruction import reconstruction_error, score_records
from anomaly_detection.autoencoder import DenseAutoencoder
from anomaly_detection.data import normal_training, fit_normal_transformer
from data_preprocessing.transform import FlowTransformer


def test_mse_is_per_record_float64():
    a = np.array([[1, 3], [4, 6]], dtype='float32')
    np.testing.assert_array_equal(reconstruction_error(a, np.zeros_like(a)), [5, 26])
    assert reconstruction_error(a, a).dtype == np.float64
    with pytest.raises(ValueError):
        reconstruction_error(a, a[:, :1])
    with pytest.raises(ValueError):
        reconstruction_error([[np.inf]], [[0]])


def test_normal_scaler_and_order():
    frame = pd.DataFrame({'a': [1., 3., 1e9, 5e8], 'b': [np.nan, 4., 1e9, 1e9],
                          'proto': ['tcp', 'udp', 'attack', 'conflict'], 'target_binary': [0, 0, 1, 0],
                          'group_has_attack': [0, 0, 1, 1], 'split': ['train'] * 4})
    assert len(normal_training(frame)) == 2
    transformer = fit_normal_transformer(FlowTransformer(['a', 'b'], ['proto']), lambda: iter([frame]))
    assert transformer.fit_rows_ == 2
    np.testing.assert_allclose(transformer.scaler_.mean_, [2, 4])
    assert transformer.categories_ == {'proto': ['tcp', 'udp']}
    assert transformer.output_columns_ == ['a', 'b', 'proto_tcp', 'proto_udp']
    np.testing.assert_array_equal(transformer.transform(frame, True), transformer.transform(frame[frame.columns[::-1]], True))
    with pytest.raises(ValueError, match='Missing feature'):
        transformer.transform(frame.drop(columns=['a']), True)
    with pytest.raises(ValueError, match='restricted to train'):
        fit_normal_transformer(FlowTransformer(['a'], []), lambda: iter([frame.assign(split='validation')]))


def test_batched_scores_and_timing():
    model = DenseAutoencoder(20, [12, 6], 2)
    X = np.ones((27, 20), dtype='float32')
    scores, timing = score_records(model, X, batch_size=10, repeats=3)
    assert len(scores) == 27 and np.isfinite(scores).all()
    assert timing['n_records'] == 27 and len(timing['repeat_total_seconds']) == 3
    assert timing['records_per_second'] > 0
