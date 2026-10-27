"""Batch probability prediction and repeated model-only full-test timing."""
from time import perf_counter
import numpy as np
from sklearn.metrics import confusion_matrix


def predict_batches(model, X, batch_size=25000):
    probabilities = np.empty((len(X), len(model.classes_)), dtype=np.float32)
    for offset in range(0, len(X), batch_size):
        probabilities[offset:offset+batch_size] = model.predict_proba(X[offset:offset+batch_size])
    return probabilities


def training_diagnostics(model, X, y, batch_size=25000):
    """Full-training hard-prediction diagnostics without retaining score matrices."""
    k = len(model.classes_)
    cm = np.zeros((k, k), dtype=np.int64)
    for offset in range(0, len(X), batch_size):
        pred = model.predict_proba(X[offset:offset+batch_size]).argmax(axis=1)
        cm += confusion_matrix(y[offset:offset+batch_size], pred, labels=np.arange(k))
    tp = np.diag(cm).astype(float)
    support = cm.sum(axis=1)
    denominator = cm.sum(axis=0) + support
    f1 = np.divide(2*tp, denominator, out=np.zeros(k), where=denominator > 0)
    return {'accuracy': float(tp.sum()/cm.sum()), 'macro_f1': float(f1.mean()),
            'n_records': len(y), 'confusion_matrix': cm.tolist()}


def measure_inference(model, X, batch_size=25000, repeats=3):
    if len(X) == 0 or repeats < 1:
        raise ValueError('Timing requires nonempty data and at least one repeat')
    # Warm page cache and prediction machinery. Inputs were transformed before timing.
    model.predict_proba(X[:min(batch_size, len(X))])
    durations = []
    for _ in range(repeats):
        total = 0.0
        for offset in range(0, len(X), batch_size):
            batch = X[offset:offset+batch_size]
            # Touch/copy memory-mapped inputs before starting prediction timer.
            ready = np.array(batch, dtype='float32', copy=True)
            started = perf_counter()
            output = model.predict_proba(ready)
            total += perf_counter()-started
            if len(output) != len(ready):
                raise ValueError('Prediction shape changed during timing')
        durations.append(total)
    median = float(np.median(durations))
    return {'split': 'test', 'n_records': len(X), 'repeats': repeats, 'batch_size': batch_size,
            'prediction_total_seconds': median, 'prediction_seconds_per_record': median / len(X),
            'throughput_records_per_second': len(X) / median if median > 0 else None,
            'repeat_total_seconds': durations,
            'method': 'Median of repeated full-test batched predict_proba calls after warmup; copies, data loading, transformation and training excluded. Probability scoring latency, not an end-to-end real-time guarantee.'}
