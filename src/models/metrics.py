"""Explicit one-vs-rest metrics with fixed class order and undefined handling."""
import numpy as np
from sklearn import metrics as skm


def ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def evaluate_predictions(y, probabilities, class_names, include_curves=True):
    y = np.asarray(y)
    p = np.asarray(probabilities)
    k = len(class_names)
    labels = np.arange(k)
    if p.shape != (len(y), k) or len(y) == 0:
        raise ValueError('Probability shape or empty evaluation population')
    if not np.isfinite(p).all() or (p < 0).any() or not np.allclose(p.sum(axis=1), 1, atol=2e-5):
        raise ValueError('Invalid prediction probabilities')
    if not np.isin(y, labels).all():
        raise ValueError('Target outside saved class mapping')
    predicted = p.argmax(axis=1)
    cm = skm.confusion_matrix(y, predicted, labels=labels)
    report = skm.classification_report(y, predicted, labels=labels, target_names=class_names,
                                       output_dict=True, zero_division=0)
    result = {'n_records': len(y), 'accuracy': float(skm.accuracy_score(y, predicted)),
              'balanced_accuracy': float(skm.balanced_accuracy_score(y, predicted)),
              'mcc': float(skm.matthews_corrcoef(y, predicted)),
              'cohen_kappa': float(skm.cohen_kappa_score(y, predicted)),
              'confusion_matrix': cm.tolist(), 'classification_report': report,
              'class_order': list(class_names), 'per_class': [], 'metric_notes': [], 'curves': {}}
    for average in ['macro', 'weighted']:
        for name in ['precision', 'recall', 'f1']:
            result[f'{average}_{name}'] = float(getattr(skm, f'{name}_score')(
                y, predicted, labels=labels, average=average, zero_division=0))
    aucs, aps, supports, fprs, specificities = [], [], [], [], []
    for i, name in enumerate(class_names):
        truth = y == i
        tp = int(cm[i, i]); fn = int(cm[i].sum() - tp)
        fp = int(cm[:, i].sum() - tp); tn = int(cm.sum() - tp - fp - fn)
        fpr = ratio(fp, fp + tn); specificity = ratio(tn, fp + tn)
        support = int(truth.sum()); supports.append(support)
        auc = ap = None
        if 0 < support < len(y):
            auc = float(skm.roc_auc_score(truth, p[:, i]))
            ap = float(skm.average_precision_score(truth, p[:, i]))
            if include_curves:
                rx, ry, _ = skm.roc_curve(truth, p[:, i], drop_intermediate=True)
                pr, re, _ = skm.precision_recall_curve(truth, p[:, i], drop_intermediate=True)
                # Metrics above use every score; only display coordinates are thinned.
                ri = np.unique(np.linspace(0, len(rx)-1, min(len(rx), 600)).astype(int))
                pi = np.unique(np.linspace(0, len(pr)-1, min(len(pr), 600)).astype(int))
                result['curves'][name] = {'fpr': rx[ri].tolist(), 'tpr': ry[ri].tolist(),
                                         'precision': pr[pi].tolist(), 'recall': re[pi].tolist()}
        else:
            result['metric_notes'].append(f'{name}: ROC-AUC/AP unavailable: no positives or no negatives')
        if fpr is None:
            result['metric_notes'].append(f'{name}: FPR/specificity unavailable: no negative records')
        aucs.append(auc); aps.append(ap); fprs.append(fpr); specificities.append(specificity)
        result['per_class'].append({'class': name, 'id': i, 'support': support,
                                    **{key: report[name][key] for key in ['precision', 'recall', 'f1-score']},
                                    'tp': tp, 'fp': fp, 'tn': tn, 'fn': fn,
                                    'fpr': fpr, 'specificity': specificity, 'roc_auc': auc, 'average_precision': ap})
    for name, values in [('roc_auc', aucs), ('average_precision', aps), ('fpr', fprs),
                         ('specificity', specificities)]:
        valid = all(v is not None for v in values)
        result[f'macro_{name}'] = float(np.mean(values)) if valid else None
        if name in ['roc_auc', 'average_precision']:
            result[f'weighted_{name}'] = float(np.average(values, weights=supports)) if valid else None
        if not valid:
            result['metric_notes'].append(f'{name}: full-class aggregate unavailable because a component is undefined')
    if k == 2:
        positive = result['per_class'][1]
        result.update({'binary_precision': positive['precision'], 'binary_recall': positive['recall'],
                       'binary_f1': positive['f1-score'], 'binary_fpr': positive['fpr'],
                       'binary_specificity': positive['specificity'], 'binary_roc_auc': positive['roc_auc'],
                       'binary_average_precision': positive['average_precision']})
    result['metric_notes'].append('Precision/recall/F1 with zero denominator use 0; undefined FPR/AUC/AP use null. Macro FPR is the arithmetic mean of all class OvR FPRs; ROC-AUC/AP use probability scores. AP is stepwise average precision, not trapezoidal PR area. Curves show at most 600 points/class; metrics use all rows.')
    return result


def selection_metrics(y, probabilities, class_names):
    """Cheap complete hard-prediction summary; no score sorting during search."""
    predicted = np.argmax(probabilities, axis=1)
    labels = np.arange(len(class_names))
    cm = skm.confusion_matrix(y, predicted, labels=labels)
    fprs = []
    for i in labels:
        tp = cm[i, i]; fp = cm[:, i].sum()-tp
        tn = cm.sum()-cm[i].sum()-fp
        fprs.append(ratio(fp, fp+tn))
    return {'accuracy': float(skm.accuracy_score(y, predicted)),
            'macro_f1': float(skm.f1_score(y, predicted, labels=labels, average='macro', zero_division=0)),
            'weighted_f1': float(skm.f1_score(y, predicted, labels=labels, average='weighted', zero_division=0)),
            'macro_recall': float(skm.recall_score(y, predicted, labels=labels, average='macro', zero_division=0)),
            'fpr': fprs[1] if len(labels) == 2 else (float(np.mean(fprs)) if all(v is not None for v in fprs) else None),
            'per_class_recall': skm.recall_score(y, predicted, labels=labels, average=None, zero_division=0).tolist()}
