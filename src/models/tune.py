"""Validation-only selection with deterministic declared-order tie breaking."""
import gc
from pathlib import Path

from .evaluate import predict_batches
from .io import write_json
from .metrics import selection_metrics
from .train import fit_model


def select_best(records):
    if not records:
        raise ValueError('No configurations to select')
    # Python max keeps the first item on ties; elapsed time does not influence selection.
    return max(records, key=lambda item: item['validation']['macro_f1'])


def search(family, configs, weighting, train, validation, classes, settings, cache_dir,
           progress_path=None):
    X_train, y_train = train
    X_valid, y_valid = validation
    records = []
    best_model = None
    best_score = -1.0
    for index, config in enumerate(configs):
        print(f'  FIT {family} {weighting} configuration {index+1}/{len(configs)} {config}', flush=True)
        model, timing = fit_model(family, config, weighting, X_train, y_train, len(classes),
                                  settings['seed'], settings['threads'], Path(cache_dir) / str(index),
                                  xgb_batch_size=settings['xgb_batch_size'])
        probabilities = predict_batches(model, X_valid, settings['batch_size'])
        validation_metrics = selection_metrics(y_valid, probabilities, classes)
        record = {'configuration_id': index, 'hyperparameters': config, 'weighting': weighting,
                  'validation': validation_metrics, **timing}
        records.append(record)
        print(f"  DONE {timing['training_seconds']:.1f}s validation macro-F1={validation_metrics['macro_f1']:.6f}", flush=True)
        if validation_metrics['macro_f1'] > best_score:
            best_model = model
            best_score = validation_metrics['macro_f1']
        else:
            del model
        del probabilities
        if progress_path:
            write_json(progress_path, records)
        gc.collect()
    winner = select_best(records)
    return best_model, winner, records
