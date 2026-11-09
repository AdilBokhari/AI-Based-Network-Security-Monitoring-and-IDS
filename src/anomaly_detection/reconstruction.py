"""Consistent per-record MSE and batched, model-only inference measurement."""
from time import perf_counter
import numpy as np
import torch


def reconstruction_error(original, reconstructed):
    a = np.asarray(original, dtype=np.float64)
    b = np.asarray(reconstructed, dtype=np.float64)
    if a.ndim != 2 or a.shape != b.shape or a.shape[1] == 0:
        raise ValueError('Matching 2D feature arrays required')
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Nonfinite reconstruction inputs')
    return np.mean(np.square(a - b), axis=1, dtype=np.float64)


def synchronize(device):
    if torch.device(device).type == 'cuda':
        torch.cuda.synchronize(device)


def score_records(model, X, batch_size=16384, device='cpu', repeats=0):
    if len(X) == 0 or X.ndim != 2:
        raise ValueError('Nonempty feature matrix required')
    model.to(device).eval()
    scores = np.empty(len(X), dtype=np.float64)
    durations = [0.0] * repeats
    # Warmup is excluded; copies, transfer, loading and error aggregation are excluded.
    with torch.inference_mode():
        warm = torch.as_tensor(np.array(X[:min(batch_size, len(X))], copy=True), device=device)
        model(warm)
        synchronize(device)
        for start in range(0, len(X), batch_size):
            end = min(start + batch_size, len(X))
            host = np.array(X[start:end], dtype=np.float32, copy=True)
            tensor = torch.as_tensor(host, device=device)
            for repeat in range(repeats):
                synchronize(device)
                tick = perf_counter()
                reconstructed = model(tensor)
                synchronize(device)
                durations[repeat] += perf_counter() - tick
            if not repeats:
                reconstructed = model(tensor)
            scores[start:end] = reconstruction_error(host, reconstructed.cpu().numpy())
    timing = None
    if repeats:
        total = float(np.median(durations))
        timing = {'repeat_total_seconds': durations, 'total_seconds': total,
                  'mean_seconds_per_record': total / len(X), 'records_per_second': len(X) / total,
                  'n_records': len(X), 'batch_size': batch_size, 'device': str(device),
                  'method': 'Median of three summed full-split forward passes after warmup; GPU synchronized. Excludes loading, preprocessing, host/device transfer, score aggregation, thresholding and serialization.'}
    return scores, timing
