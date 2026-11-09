import numpy as np
import pytest
from sklearn.metrics import roc_auc_score, average_precision_score
from anomaly_detection.evaluate import evaluate_scores, category_analysis


def test_continuous_auc_and_fpr():
    y = np.array([0, 0, 0, 1, 1, 1])
    errors = np.array([0., 1, 3, 2, 4, 5])
    r = evaluate_scores(y, errors, 2.5)
    assert r['confusion_matrix'] == [[2, 1], [1, 2]]
    assert r['fpr'] == 1/3 and r['specificity'] == 2/3
    assert r['roc_auc'] == roc_auc_score(y, errors)
    assert r['average_precision'] == average_precision_score(y, errors)
    assert r['classification_report']['normal']['support'] == 3
    assert r['predicted_anomalous'] + r['predicted_normal'] == 6


@pytest.mark.parametrize('y', [[0, 0], [1, 1]])
def test_missing_class_is_explicit(y):
    r = evaluate_scores(y, [0., 2.], 1)
    assert r['roc_auc'] is None and r['average_precision'] is None
    assert r['balanced_accuracy'] is None
    if y[0] == 1:
        assert r['fpr'] is None
    assert any('missing' in note for note in r['metric_notes'])


def test_category_analysis_is_binary_not_classification():
    r = category_analysis(np.array([0, 1, 1]), ['benign', 'attack', 'absent'], np.array([0., 1, 3]), 2, [0])
    assert r[1]['anomalous'] == 1 and r[1]['normal'] == 1 and r[1]['detection_rate'] == .5
    assert r[0]['benign'] and r[2]['detection_rate'] is None
