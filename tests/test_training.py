import numpy as np
import pytest
from sklearn.datasets import make_classification
from models.evaluate import measure_inference, predict_batches
from models.train import fit_model, training_weights
from models.tune import select_best


@pytest.fixture
def fixture_data():
    def make(k):
        X, y = make_classification(n_samples=100, n_features=6, n_informative=4,
                                   n_redundant=0, n_classes=k, random_state=42)
        return X.astype('float32'), y
    return make


@pytest.mark.parametrize('family', ['random_forest', 'xgboost'])
@pytest.mark.parametrize('k', [2, 3])
@pytest.mark.parametrize('weighting', ['unweighted', 'balanced'])
def test_train_shapes_weights_reproducibility(fixture_data, tmp_path, family, k, weighting):
    X, y = fixture_data(k)
    cfg = {'n_estimators': 3, 'max_depth': 2}
    if family == 'xgboost':
        cfg['max_bin'] = 16
    first, metadata = fit_model(family, cfg, weighting, X, y, k, 42, 1, tmp_path / 'a', xgb_batch_size=40)
    second, _ = fit_model(family, cfg, weighting, X, y, k, 42, 1, tmp_path / 'b', xgb_batch_size=40)
    p = predict_batches(first, X, batch_size=17)
    assert p.shape == (100, k)
    np.testing.assert_allclose(p.sum(axis=1), 1, atol=1e-6)
    np.testing.assert_allclose(p, predict_batches(second, X))
    if weighting == 'balanced':
        np.testing.assert_allclose(metadata['class_weights'], training_weights(y, k))
    else:
        assert metadata['class_weights'] is None


def test_weights_derived_from_training_only():
    np.testing.assert_allclose(training_weights(np.array([0, 0, 0, 1]), 2), [2/3, 2])
    with pytest.raises(ValueError):
        training_weights(np.array([0, 0]), 2)


@pytest.mark.parametrize('split', ['validation', 'test', 'quarantine_overlap'])
def test_forbid_nontraining_fit(fixture_data, tmp_path, split):
    X, y = fixture_data(2)
    with pytest.raises(ValueError, match='only the train'):
        fit_model('random_forest', {'n_estimators': 2}, 'unweighted', X, y, 2, 42, 1, tmp_path, split=split)


def test_selection_uses_validation_and_declared_order():
    records = [{'id': 1, 'validation': {'macro_f1': .7}, 'test': {'macro_f1': 1}},
               {'id': 2, 'validation': {'macro_f1': .8}, 'test': {'macro_f1': 0}},
               {'id': 3, 'validation': {'macro_f1': .8}}]
    assert select_best(records)['id'] == 2


def test_inference_measurement(fixture_data, tmp_path):
    X, y = fixture_data(2)
    model, _ = fit_model('random_forest', {'n_estimators': 2}, 'unweighted', X, y, 2, 42, 1, tmp_path)
    measured = measure_inference(model, X, batch_size=23, repeats=3)
    assert measured['n_records'] == 100
    assert len(measured['repeat_total_seconds']) == 3
    assert measured['prediction_seconds_per_record'] == measured['prediction_total_seconds']/100
    assert measured['throughput_records_per_second'] > 0
    with pytest.raises(ValueError):
        measure_inference(model, X[:0])
