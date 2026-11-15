"""Full binary metrics using each rule's documented continuous ranking score."""
import numpy as np
from anomaly_detection.evaluate import evaluate_scores
from .fusion import decision


def evaluate_strategy(y,signals,threshold,configuration,curves=True):
    result = decision(signals,threshold,configuration)
    metrics = evaluate_scores(y,result['score'],result['boundary'],curves)
    tn,fp,fn,tp = np.asarray(metrics['confusion_matrix']).ravel()
    metrics['fnr'] = float(fn/(fn+tp)) if fn+tp else None
    metrics['strategy'] = configuration['strategy']
    metrics['configuration'] = configuration
    metrics['ranking_score_semantics'] = result['score_semantics']
    metrics['metric_notes'] = [s.replace('AUC/AP use continuous MSE','AUC/AP use the documented continuous strategy score')
                               for s in metrics['metric_notes']]
    if not fn+tp:
        metrics['metric_notes'].append('False-negative rate unavailable: no attack records.')
    return metrics
