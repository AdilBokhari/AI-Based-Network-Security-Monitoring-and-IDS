import numpy as np
import pytest
from models.metrics import evaluate_predictions


def test_binary_known_counts_and_probability_auc():
    y = np.array([0, 0, 1, 1])
    p = np.array([[.9, .1], [.3, .7], [.2, .8], [.6, .4]])
    metrics = evaluate_predictions(y, p, ['benign', 'malicious'])
    assert metrics['confusion_matrix'] == [[1, 1], [1, 1]]
    for key in ['accuracy', 'binary_precision', 'binary_recall', 'binary_f1',
                'binary_fpr', 'binary_specificity']:
        assert metrics[key] == .5
    assert metrics['binary_roc_auc'] == .75
    assert metrics['binary_average_precision'] == pytest.approx(5/6)
    assert metrics['mcc'] == 0


def test_multiclass_fixed_order_and_ovr_fpr():
    y = np.array([2, 0, 1, 2])
    p = np.eye(3)[[2, 1, 1, 0]] * .8 + .2/3
    m = evaluate_predictions(y, p, ['zebra', 'alpha', 'normal'])
    assert m['confusion_matrix'] == [[0, 1, 0], [0, 1, 0], [1, 0, 1]]
    assert m['class_order'] == ['zebra', 'alpha', 'normal']
    assert m['per_class'][0]['fpr'] == pytest.approx(1/3)
    assert m['macro_fpr'] == pytest.approx(2/9)
    assert m['macro_roc_auc'] is not None


def test_missing_classes_and_zero_denominator_are_explicit():
    m = evaluate_predictions(np.array([0, 0]), np.array([[.8, .2], [.7, .3]]), ['a', 'b'])
    assert m['binary_roc_auc'] is None
    assert m['macro_roc_auc'] is None
    assert m['per_class'][0]['fpr'] is None
    assert m['binary_fpr'] == 0
    assert m['metric_notes']


@pytest.mark.parametrize('p', [np.ones((2, 3)), np.array([[1.2, -.2], [.5, .5]])])
def test_invalid_probabilities_fail(p):
    with pytest.raises(ValueError):
        evaluate_predictions(np.array([0, 1]), p, ['a', 'b'])
