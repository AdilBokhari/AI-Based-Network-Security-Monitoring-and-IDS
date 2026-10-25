"""Fixed-design, resumable full-dataset training and held-out evaluation."""
import gc
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import measure_inference, predict_batches, training_diagnostics
from .io import environment, load_arrays, prepare_arrays, read_json, sha256, verify_dataset, write_json
from .metrics import evaluate_predictions
from .save_models import load_model, save_model
from .tune import search


def experiment_identity(settings, verification):
    # An implementation version is part of the resume contract; bump for methodological changes.
    value = {'implementation': 1, 'settings': settings, 'dataset_manifest': verification['manifest_sha256'],
             'splits': verification['split_hashes'], 'preprocessor': verification['preprocessing']}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def run_dataset(root, dataset, settings, env):
    root = Path(root)
    results_dir = root / 'results/model_evaluation' / dataset
    results_dir.mkdir(parents=True, exist_ok=True)
    print(f'VERIFY {dataset}: full file hashes, all target values and split labels', flush=True)
    verified = verify_dataset(root, dataset, settings['batch_size'])
    write_json(results_dir / 'verification.json', verified)
    identity = experiment_identity(settings, verified)
    cache = None
    completed = []
    for task in settings['tasks']:
        classes = verified['classes'][task]
        selections = []
        for family in ['random_forest', 'xgboost']:
            for weighting in settings['weighting']:
                key = f'{task}/{family}/{weighting}'
                model_dir = root / 'models/supervised' / dataset / key
                group_dir = results_dir / key
                group_dir.mkdir(parents=True, exist_ok=True)
                selection_path = group_dir / 'selection.json'
                if selection_path.exists():
                    selection = read_json(selection_path)
                    if selection['experiment_identity'] != identity:
                        raise ValueError(f'{key}: stale results; archive before changing fixed design')
                    model, metadata = load_model(model_dir, verified['feature_names'], classes)
                    if metadata['experiment_identity'] != identity:
                        raise ValueError('Model experiment identity differs')
                    print(f'REUSE trained {dataset}/{key}; checksum verified', flush=True)
                    del model
                else:
                    if cache is None:
                        print(f'TRANSFORM {dataset}: all rows to disposable memory maps', flush=True)
                        cache = prepare_arrays(root, verified, settings['batch_size'])
                    train = load_arrays(cache, 'train', task)
                    validation = load_arrays(cache, 'validation', task)
                    print(f'TRAIN {dataset}/{key}, N={len(train[1]):,}', flush=True)
                    model, winner, records = search(family, settings[family], weighting, train, validation,
                                                     classes, settings, root / 'tmp/week3_xgb' / dataset / key,
                                                     group_dir / 'search_progress.json')
                    diagnostics = training_diagnostics(model, *train, settings['batch_size'])
                    selection = {'dataset': dataset, 'task': task, 'family': family, 'weighting': weighting,
                                 'experiment_identity': identity, 'selected': winner, 'candidates': records,
                                 'selection_metric': 'validation macro_f1', 'training': diagnostics,
                                 'selection_rule': 'Highest validation macro-F1; first declared candidate breaks ties',
                                 'test_used_for_selection': False}
                    metadata = {**selection, 'feature_names': verified['feature_names'], 'class_names': classes,
                                'target_column': 'target_binary' if task == 'binary' else 'target_multiclass_id',
                                'label_mapping': verified['label_mapping'], 'preprocessing': verified['preprocessing'],
                                'split_manifest': verified['manifest'], 'split_hashes': verified['split_hashes'],
                                'split_rows': verified['split_rows'], 'seed': settings['seed'],
                                'threads': settings['threads'], 'environment': env,
                                'created_utc': datetime.now(timezone.utc).isoformat()}
                    metadata = save_model(model, model_dir, family, metadata, train[0][:128])
                    write_json(group_dir / 'artifact_metadata.json', metadata)
                    write_json(selection_path, selection)
                    del model, train, validation
                    gc.collect()
                selections.append((selection, model_dir, group_dir))
        # Recommendation is frozen using validation for all four family/weighting groups.
        recommendation = max((s[0] for s in selections), key=lambda s: s['selected']['validation']['macro_f1'])
        write_json(results_dir / task / 'recommendation.json', {
            'family': recommendation['family'], 'weighting': recommendation['weighting'],
            'configuration_id': recommendation['selected']['configuration_id'],
            'validation_macro_f1': recommendation['selected']['validation']['macro_f1'],
            'criterion': 'Highest validation macro-F1 across family/weighting winners; ties use declared order',
            'test_used': False})
        for selection, model_dir, group_dir in selections:
            evaluation_path = group_dir / 'evaluation.json'
            if evaluation_path.exists():
                evaluated = read_json(evaluation_path)
                if evaluated['experiment_identity'] != identity:
                    raise ValueError('Stale held-out evaluation')
                if evaluated['model_sha256'] != sha256(model_dir / evaluated['model_file']):
                    raise ValueError('Evaluated model differs from current saved artifact')
                print(f'REUSE final evaluation {dataset}/{task}/{selection["family"]}/{selection["weighting"]}', flush=True)
            else:
                if cache is None:
                    cache = prepare_arrays(root, verified, settings['batch_size'])
                model, metadata = load_model(model_dir, verified['feature_names'], classes)
                X_test, y_test = load_arrays(cache, 'test', task)
                print(f'EVALUATE {dataset}/{task}/{selection["family"]}/{selection["weighting"]}, full test N={len(y_test):,}', flush=True)
                probability = predict_batches(model, X_test, settings['batch_size'])
                metrics = evaluate_predictions(y_test, probability, classes)
                latency = measure_inference(model, X_test, settings['batch_size'], settings['timing_repeats'])
                evaluated = {**selection, 'test': metrics, 'inference': latency,
                             'model_file': metadata['model_file'], 'model_sha256': metadata['model_sha256'],
                             'model_directory': model_dir.relative_to(root).as_posix(),
                             'feature_names': verified['feature_names'],
                             'feature_importance': model.feature_importances_.tolist(),
                             'importance_kind': 'mean decrease in impurity' if selection['family'] == 'random_forest' else 'normalized mean split gain',
                             'recommended_by_validation': (selection['family'], selection['weighting']) ==
                             (recommendation['family'], recommendation['weighting'])}
                write_json(evaluation_path, evaluated)
                # Keep evaluation in model metadata without storing a second model copy.
                metadata['final_evaluation'] = {k: v for k, v in metrics.items() if k != 'curves'}
                metadata['inference'] = latency
                write_json(model_dir / 'metadata.json', metadata)
                write_json(group_dir / 'artifact_metadata.json', metadata)
                del model, probability, X_test, y_test
                gc.collect()
            completed.append(evaluated)
    return completed


def summary_row(e):
    m = e['test']; timing = e['inference']; selected = e['selected']
    return {'dataset': e['dataset'], 'task': e['task'], 'model': e['family'], 'weighting': e['weighting'],
            'recommended_by_validation': e['recommended_by_validation'],
            'hyperparameters': json.dumps(selected['hyperparameters'], sort_keys=True),
            'validation_macro_f1': selected['validation']['macro_f1'],
            'training_macro_f1': e['training']['macro_f1'],
            **{k: v for k, v in m.items() if isinstance(v, (int, float)) or v is None},
            'training_seconds': selected['training_seconds'],
            'search_training_seconds': sum(r['training_seconds'] for r in e['candidates']),
            **{k: timing[k] for k in ['prediction_total_seconds', 'prediction_seconds_per_record',
                                      'throughput_records_per_second']},
            'test_records': m['n_records'], 'model_directory': e['model_directory']}


def run_all(root, datasets=None):
    root = Path(root)
    settings = read_json(root / 'configs/supervised.json')
    output = root / 'results/model_evaluation'
    output.mkdir(parents=True, exist_ok=True)
    env_path = output / 'environment.json'
    if env_path.exists():
        env = read_json(env_path)
        current = environment(root)
        if env['versions'] != current['versions'] or env['python'] != current['python']:
            raise ValueError('Runtime versions differ from the recorded experiment; use the pinned environment')
    else:
        env = environment(root)
        write_json(env_path, env)
    # This plan is saved before the first fit, including both capacity levels and selection rules.
    plan_path = output / 'experiment_plan.json'
    if plan_path.exists() and read_json(plan_path) != settings:
        raise ValueError('Existing experiment design differs; archive results before changing it')
    write_json(plan_path, settings)
    all_results = []
    for dataset in datasets or settings['datasets']:
        all_results.extend(run_dataset(root, dataset, settings, env))
        summary = pd.DataFrame([summary_row(e) for e in all_results])
        summary.to_csv(output / ('summary.csv' if datasets is None else 'partial_summary.csv'), index=False)
    return all_results
