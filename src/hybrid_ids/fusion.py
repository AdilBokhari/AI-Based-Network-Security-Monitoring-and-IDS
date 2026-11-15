"""Transparent binary rules and explicit continuous ranking scores, never calibrated risk."""
import numpy as np

BASELINES = {'random_forest', 'xgboost', 'autoencoder'}


def validate_signals(signals, threshold):
    required = ['rf_probability', 'xgb_probability', 'reconstruction_error']
    arrays = [np.asarray(signals[k], dtype=float) for k in required]
    if not arrays or any(a.ndim != 1 or not len(a) for a in arrays) or any(a.shape != arrays[0].shape for a in arrays):
        raise ValueError('Matching nonempty one-dimensional component signals required')
    if any(not np.isfinite(a).all() for a in arrays) or not np.isfinite(threshold) or threshold <= 0:
        raise ValueError('Finite signals and positive frozen anomaly threshold required')
    if any(np.any((a < 0) | (a > 1)) for a in arrays[:2]) or np.any(arrays[2] < 0):
        raise ValueError('Invalid probability or reconstruction error')
    return arrays


def decision(signals, threshold, configuration):
    rf, xgb, error = validate_signals(signals, threshold)
    # Fixed validation-derived anchor, not probability calibration or a Gaussian assumption.
    anomaly = np.divide(error, error + threshold)
    name = configuration['strategy']
    boundary = 0.5
    if name == 'random_forest':
        score = rf
    elif name == 'xgboost':
        score = xgb
    elif name == 'autoencoder':
        score, boundary = error, threshold
    elif name in ['rf_or_ae', 'rf_and_ae', 'xgb_or_ae', 'xgb_and_ae']:
        supervised = rf if name.startswith('rf_') else xgb
        score = np.maximum(supervised, anomaly) if '_or_' in name else np.minimum(supervised, anomaly)
    elif name == 'vote_tie_benign':
        score = np.minimum(rf, xgb)
    elif name == 'vote_tie_alert':
        score = np.maximum(rf, xgb)
    elif name == 'majority_three':
        score = np.median(np.stack([rf, xgb, anomaly]), axis=0)
    elif name in ['soft_vote', 'soft_or_ae', 'soft_and_ae', 'confidence_aware']:
        alpha = float(configuration['rf_weight'])
        if not 0 <= alpha <= 1:
            raise ValueError('RF weight outside [0,1]')
        supervised = alpha * rf + (1-alpha) * xgb
        if name == 'soft_vote':
            score = supervised
        elif name == 'soft_or_ae':
            score = np.maximum(supervised, anomaly)
        elif name == 'soft_and_ae':
            score = np.minimum(supervised, anomaly)
        else:
            weight = float(configuration['anomaly_weight'])
            boundary = float(configuration['boundary'])
            if not 0 <= weight <= 1 or not 0 < boundary < 1:
                raise ValueError('Invalid confidence-aware parameters')
            score = (1-weight) * supervised + weight * anomaly
    else:
        raise ValueError(f'Unsupported strategy: {name}')
    return {'prediction': (score > boundary).astype(np.int8), 'score': score, 'boundary': boundary,
            'score_semantics': ('continuous reconstruction MSE' if name == 'autoencoder' else
                                'uncalibrated rule-specific ranking score; not a probability of maliciousness')}


def candidates(settings):
    for name in settings['strategy_order']:
        if name == 'confidence_aware':
            for alpha in settings['rf_soft_weights']:
                for weight in settings['anomaly_weights']:
                    for boundary in settings['confidence_boundaries']:
                        yield {'strategy': name, 'rf_weight': alpha, 'anomaly_weight': weight, 'boundary': boundary}
        elif name in ['soft_vote', 'soft_or_ae', 'soft_and_ae']:
            for alpha in settings['rf_soft_weights']:
                yield {'strategy': name, 'rf_weight': alpha}
        else:
            yield {'strategy': name}


def quick_metrics(y, predicted):
    y, predicted = np.asarray(y), np.asarray(predicted)
    if y.shape != predicted.shape or not len(y) or not np.isin(y,[0,1]).all() or not np.isin(predicted,[0,1]).all():
        raise ValueError('Matching binary targets/predictions required')
    tn, fp, fn, tp = np.bincount(y.astype(int)*2 + predicted.astype(int), minlength=4).astype(float)
    def ratio(a,b):
        return float(a/b) if b else 0.0
    return {'n_records':len(y), 'accuracy':ratio(tn+tp,len(y)),
            'precision':ratio(tp,tp+fp), 'recall':ratio(tp,tp+fn), 'f1':ratio(2*tp,2*tp+fp+fn),
            'macro_f1':(ratio(2*tp,2*tp+fp+fn)+ratio(2*tn,2*tn+fp+fn))/2,
            'fpr':ratio(fp,fp+tn) if fp+tn else None,
            'confusion_matrix':[[int(tn),int(fp)],[int(fn),int(tp)]]}


def select_configurations(signals, threshold, y, settings, split='validation'):
    if split != 'validation':
        raise ValueError('Fusion selection is restricted to validation')
    rows = []
    for configuration in candidates(settings):
        result = decision(signals, threshold, configuration)
        rows.append({'configuration':configuration, 'validation':quick_metrics(y,result['prediction'])})
    winners = []
    for name in settings['strategy_order']:
        group = [r for r in rows if r['configuration']['strategy']==name]
        winners.append(max(group,key=lambda r:r['validation']['macro_f1']))
    best = max(winners,key=lambda r:r['validation']['macro_f1'])
    hybrid = max([r for r in winners if r['configuration']['strategy'] not in BASELINES],
                 key=lambda r:r['validation']['macro_f1'])
    return {'candidates':rows,'winners':winners,'selected':best,'best_hybrid':hybrid,
            'criterion':settings['selection_metric'],'test_used_for_selection':False,
            'tie_break':settings['tie_break']}
