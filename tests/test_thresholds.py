from pathlib import Path
import numpy as np
import pytest
from anomaly_detection.thresholds import calibrate, predict_anomaly
from models.io import read_json


def settings():
    return read_json(Path(__file__).parents[1]/'configs/autoencoder.json')


def test_thresholds_and_attack_independent_primary():
    normal = np.arange(100, dtype=float)
    errors = np.r_[normal, [300., 500.]]
    labels = np.r_[np.zeros(100), np.ones(2)]
    rows = calibrate(errors, labels, settings())
    assert len(rows) == 5
    by_name = {r['method']: r for r in rows}
    assert by_name['percentile_99']['value'] == np.percentile(normal, 99)
    assert by_name['mean_plus_3std']['value'] == normal.mean() + 3 * normal.std(ddof=0)
    assert by_name['percentile_99']['primary']
    changed = calibrate(np.r_[normal, [0., 1.]], labels, settings())
    assert rows[:4] == changed[:4]
    secondary = by_name['labeled_validation_max_anomaly_f1']
    assert secondary['uses_attack_validation_labels'] and secondary['validation_anomaly_f1'] == 1
    np.testing.assert_array_equal(predict_anomaly(errors, secondary['value']), labels)


def test_strict_boundary_and_ties():
    np.testing.assert_array_equal(predict_anomaly([1, 2, 3], 2), [0, 0, 1])
    rows = calibrate(np.ones(10), np.zeros(10), settings())
    assert rows[2]['observed_benign_validation_fpr'] == 0
    assert len(rows) == 4  # labeled optimization unavailable without attacks


@pytest.mark.parametrize('errors,labels,split', [([], [], 'validation'), ([1], [1], 'validation'), ([1], [0], 'test'), ([np.nan], [0], 'validation'), ([1], [4], 'validation')])
def test_calibration_guards(errors, labels, split):
    with pytest.raises(ValueError):
        calibrate(errors, labels, settings(), split)
