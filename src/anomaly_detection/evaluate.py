"""Binary decisions plus continuous reconstruction-score ranking; no probabilities."""
import numpy as np
from scipy.stats import skew, kurtosis
from sklearn import metrics as m
from .thresholds import predict_anomaly, validate_errors


def summary_statistics(values):
    a = validate_errors(values)
    return {'n': len(a), 'mean': float(a.mean()), 'population_std': float(a.std()),
            'min': float(a.min()), 'p25': float(np.percentile(a, 25)),
            'median': float(np.median(a)), 'p75': float(np.percentile(a, 75)),
            'p95': float(np.percentile(a, 95)), 'p97.5': float(np.percentile(a, 97.5)),
            'p99': float(np.percentile(a, 99)), 'max': float(a.max()),
            'skewness': float(skew(a)) if a.std() else None,
            'excess_kurtosis': float(kurtosis(a)) if a.std() else None}


def evaluate_scores(y, errors, threshold, curves=True):
    y = np.asarray(y)
    errors = validate_errors(errors)
    if y.shape != errors.shape or not np.isin(y, [0, 1]).all():
        raise ValueError('Binary ground truth must match score vector')
    pred = predict_anomaly(errors, threshold)
    cm = m.confusion_matrix(y, pred, labels=[0, 1])
    tn, fp, fn, tp = map(int, cm.ravel())
    both = len(np.unique(y)) == 2
    report = m.classification_report(y, pred, labels=[0, 1], target_names=['normal', 'anomalous'],
                                     zero_division=0, output_dict=True)
    expected_agreement = ((tn + fp) * (tn + fn) + (fn + tp) * (fp + tp)) / len(y)**2
    kappa = (float(m.cohen_kappa_score(y, pred, labels=[0, 1])) if expected_agreement < 1 else None)
    result = {'n_records': len(y), 'threshold': threshold, 'accuracy': float(m.accuracy_score(y, pred)),
              'precision': report['anomalous']['precision'], 'recall': report['anomalous']['recall'],
              'f1': report['anomalous']['f1-score'],
              'macro_f1': report['macro avg']['f1-score'], 'weighted_f1': report['weighted avg']['f1-score'],
              'macro_precision': report['macro avg']['precision'], 'macro_recall': report['macro avg']['recall'],
              'weighted_precision': report['weighted avg']['precision'], 'weighted_recall': report['weighted avg']['recall'],
              'fpr': fp / (fp + tn) if fp + tn else None,
              'specificity': tn / (tn + fp) if tn + fp else None,
              'balanced_accuracy': float(m.balanced_accuracy_score(y, pred)) if both else None,
              'mcc': float(m.matthews_corrcoef(y, pred)), 'cohen_kappa': kappa,
              'roc_auc': float(m.roc_auc_score(y, errors)) if both else None,
              'average_precision': float(m.average_precision_score(y, errors)) if both else None,
              'class_order': ['normal', 'anomalous'], 'confusion_matrix': cm.tolist(),
              'classification_report': report,
              'predicted_normal': int((pred == 0).sum()), 'predicted_anomalous': int(pred.sum()),
              'curves': {}, 'metric_notes': ['Precision/recall/F1 use zero_division=0. MCC uses sklearn convention 0 for degenerate margins. AP is stepwise average precision; AUC/AP use continuous MSE, never binary predictions.']}
    if not both:
        result['metric_notes'].append('ROC-AUC, AP and two-class balanced accuracy unavailable: one truth class missing.')
    if not tn + fp:
        result['metric_notes'].append('FPR and specificity unavailable: no benign records.')
    if kappa is None:
        result['metric_notes'].append('Kappa unavailable: expected agreement is one.')
    if both and curves:
        fpr, tpr, _ = m.roc_curve(y, errors, drop_intermediate=True)
        precision, recall, _ = m.precision_recall_curve(y, errors, drop_intermediate=True)
        def thin(x, z):
            i = np.unique(np.linspace(0, len(x)-1, min(600, len(x))).astype(int))
            return [x[i].tolist(), z[i].tolist()]
        result['curves'] = {'roc': thin(fpr, tpr), 'pr': thin(recall, precision)}
    return result


def category_analysis(class_ids, class_names, errors, threshold, benign_ids):
    rows = []
    predictions = predict_anomaly(errors, threshold)
    for i, name in enumerate(class_names):
        mask = np.asarray(class_ids) == i
        n = int(mask.sum())
        if not n:
            rows.append({'category': name, 'support': 0, 'anomalous': 0, 'normal': 0,
                         'detection_rate': None, 'benign': i in benign_ids})
            continue
        detected = int(predictions[mask].sum())
        rows.append({'category': name, 'support': n, 'anomalous': detected, 'normal': n - detected,
                     'detection_rate': detected / n, 'benign': i in benign_ids,
                     'error_statistics': summary_statistics(np.asarray(errors)[mask])})
    return rows
