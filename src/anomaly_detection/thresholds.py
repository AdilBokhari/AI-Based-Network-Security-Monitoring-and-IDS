"""Freeze normal-only primary calibration separately from labeled secondary analysis."""
import numpy as np
from sklearn.metrics import precision_recall_curve


def validate_errors(errors):
    errors = np.asarray(errors, dtype=np.float64)
    if errors.ndim != 1 or not len(errors) or not np.isfinite(errors).all() or np.any(errors < 0):
        raise ValueError('Nonempty finite nonnegative error vector required')
    return errors


def predict_anomaly(errors, threshold):
    errors = validate_errors(errors)
    if not np.isfinite(threshold):
        raise ValueError('Finite threshold required')
    return (errors > threshold).astype(np.int8)


def calibrate(errors, labels, settings, split='validation'):
    if split != 'validation':
        raise ValueError('Threshold calibration is restricted to validation')
    errors = validate_errors(errors)
    labels = np.asarray(labels)
    if labels.shape != errors.shape or not np.isin(labels, [0, 1]).all():
        raise ValueError('Verified binary labels required')
    normal = errors[labels == 0]
    if not len(normal):
        raise ValueError('No benign validation errors')
    thresholds = []
    for percentile in settings['percentiles']:
        thresholds.append({'method': f'percentile_{percentile:g}',
                           'value': float(np.percentile(normal, percentile, method='linear')),
                           'percentile': percentile, 'uses_attack_validation_labels': False})
    mean = float(normal.mean())
    std = float(normal.std(ddof=0))
    thresholds.append({'method': 'mean_plus_3std', 'value': mean + settings['statistical_k'] * std,
                       'k': settings['statistical_k'], 'mean': mean, 'population_std': std,
                       'uses_attack_validation_labels': False})
    if settings.get('secondary_labeled_threshold') and len(np.unique(labels)) == 2:
        precision, recall, candidates = precision_recall_curve(labels, errors)
        f1 = np.divide(2 * precision[:-1] * recall[:-1], precision[:-1] + recall[:-1],
                       out=np.zeros_like(candidates), where=(precision[:-1] + recall[:-1]) > 0)
        index = int(np.argmax(f1))  # ascending score order breaks exact ties
        # sklearn's PR boundary is >=; our deployed convention is strictly >.
        thresholds.append({'method': 'labeled_validation_max_anomaly_f1',
                           'value': float(np.nextafter(candidates[index], -np.inf)),
                           'validation_anomaly_f1': float(f1[index]),
                           'uses_attack_validation_labels': True})
    for row in thresholds:
        row['benign_calibration_rows'] = len(normal)
        row['observed_benign_validation_fpr'] = float(np.mean(normal > row['value']))
        row['primary'] = row['method'] == settings['primary_threshold']
    if sum(r['primary'] for r in thresholds) != 1:
        raise ValueError('Exactly one declared normal-only primary strategy required')
    if next(r for r in thresholds if r['primary'])['uses_attack_validation_labels']:
        raise ValueError('Primary strategy must remain normal-only')
    return thresholds
