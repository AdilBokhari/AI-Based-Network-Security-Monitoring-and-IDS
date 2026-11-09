"""Frozen per-dataset experiment, verified resume and full natural-distribution evaluation."""
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
import gc
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import torch
from models.io import read_json, write_json, sha256, environment
from .autoencoder import configure
from .data import verify_normal_dataset, prepare_normal_arrays
from .train import train_candidate
from .thresholds import calibrate, predict_anomaly
from .evaluate import evaluate_scores, summary_statistics, category_analysis
from .reconstruction import score_records
from .save_artifacts import save_bundle, load_bundle


def hardware(root):
    info = environment(root)
    info['versions']['torch'] = torch.__version__
    info['cuda_runtime'] = torch.version.cuda
    info['cuda_available'] = torch.cuda.is_available()
    info['gpu'] = ({'name': torch.cuda.get_device_name(0),
                    'total_memory_bytes': torch.cuda.get_device_properties(0).total_memory}
                   if torch.cuda.is_available() else None)
    return info


def attach_evaluation(model_dir, evaluation_path, result, root):
    """Keep the portable bundle tied to its completed, separately stored evaluation."""
    metadata = read_json(Path(model_dir) / 'metadata.json')
    metadata['evaluation_record'] = {'path': Path(evaluation_path).relative_to(root).as_posix(),
                                     'sha256': sha256(evaluation_path),
                                     'test_metrics': {k:v for k,v in result['test'].items()
                                                      if isinstance(v,(int,float)) or v is None},
                                     'inference': result['inference']}
    write_json(Path(model_dir) / 'metadata.json', metadata)


def distribution(errors, y, class_ids, names):
    bins = np.linspace(0, np.log1p(errors.max()) + 1e-12, 81)
    groups = {}
    for label, mask in [('benign', y == 0), ('attack', y == 1)]:
        if np.any(mask):
            groups[label] = {'statistics': summary_statistics(errors[mask]),
                             'histogram_counts': np.histogram(np.log1p(errors[mask]), bins)[0].tolist()}
    return {'histogram_log1p_mse_bin_edges': bins.tolist(), 'groups': groups,
            'categories': [{'category': name, **summary_statistics(errors[class_ids == i])}
                           for i, name in enumerate(names) if np.any(class_ids == i)]}


def save_predictions(root, dataset, split, errors, threshold, directory):
    """All records, original order/labels and source IDs retained locally, never in Git."""
    destination = Path(directory) / f'{split}_predictions.parquet'
    writer = None
    offset = 0
    try:
        for batch in pq.ParquetFile(root / f'data/processed/{dataset}/{split}.parquet').iter_batches(
                batch_size=25000, columns=['record_id', 'original_label', 'target_binary', 'target_multiclass']):
            frame = batch.to_pandas()
            end = offset + len(frame)
            frame['reconstruction_error'] = errors[offset:end]
            frame['threshold'] = threshold
            frame['prediction'] = predict_anomaly(errors[offset:end], threshold)
            table = pa.Table.from_pandas(frame, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(destination, table.schema, compression='zstd')
            writer.write_table(table)
            offset = end
    finally:
        if writer is not None:
            writer.close()
    if offset != len(errors):
        raise ValueError('Prediction serialization population mismatch')
    return {'path': destination.relative_to(root).as_posix(), 'rows': offset, 'sha256': sha256(destination)}


def run_dataset(root, dataset, settings):
    root = Path(root)
    result_dir = root / 'results/anomaly_detection' / dataset
    model_dir = root / 'models/anomaly_detection' / dataset
    result_dir.mkdir(parents=True, exist_ok=True)
    print('VERIFY', dataset, flush=True)
    verification = verify_normal_dataset(root, dataset)
    gc.collect()
    pa.default_memory_pool().release_unused()
    write_json(result_dir / 'verification.json', verification)
    identity = {'settings': settings, 'manifest_sha256': verification['manifest_sha256'],
                'split_hashes': verification['split_hashes'], 'preprocessing': verification['preprocessing'],
                'versions': hardware(root)['versions']}
    final = result_dir / 'evaluation.json'
    if final.exists():
        saved = read_json(final)
        if saved['identity'] != identity:
            raise ValueError('Existing results use a different protocol/input/version; archive before a new run')
        _, _, metadata = load_bundle(model_dir, verification['feature_names'])
        if metadata['model_sha256'] != saved['model_sha256'] or metadata['threshold'] != saved['primary_threshold']:
            raise ValueError('Saved model/evaluation mismatch')
        for artifact in saved['prediction_artifacts'].values():
            if sha256(root / artifact['path']) != artifact['sha256']:
                raise ValueError('Saved full prediction artifact mismatch')
        attach_evaluation(model_dir, final, saved, root)
        print('RESUME verified completed', dataset, flush=True)
        return saved
    cache = prepare_normal_arrays(root, verification)
    gc.collect()
    pa.default_memory_pool().release_unused()
    X = np.load(cache / 'train_X.npy', mmap_mode='r')
    y = np.load(cache / 'train_y.npy', mmap_mode='r')[:, 0]
    Xvalnormal = np.load(cache / 'normal_validation_X.npy', mmap_mode='r')
    candidates = []
    for architecture in settings['architectures']:
        candidate_dir = model_dir / 'candidates' / architecture['id']
        candidate_dir.mkdir(parents=True, exist_ok=True)
        record = candidate_dir / 'training.json'
        checkpoint = candidate_dir / 'best.pt'
        if record.exists():
            info = read_json(record)
            if info['identity'] != identity or info['checkpoint_sha256'] != sha256(checkpoint):
                raise ValueError('Candidate resume identity mismatch')
            print('RESUME candidate', dataset, architecture['id'], flush=True)
        else:
            print('TRAIN', dataset, architecture['id'], len(X), 'benign rows', flush=True)
            model, info = train_candidate(X, y, Xvalnormal, architecture, settings, checkpoint)
            del model
            info['identity'] = identity
            info['checkpoint_sha256'] = sha256(checkpoint)
            write_json(record, info)
        candidates.append(info)
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    del X, y, Xvalnormal
    selected = min(candidates, key=lambda c: c['best_validation_mse'])
    device = configure(settings['seed'], settings['cpu_threads'], settings['device'])
    from .autoencoder import DenseAutoencoder
    model = DenseAutoencoder(**selected['architecture']).to(device)
    model.load_state_dict(torch.load(model_dir / 'candidates' / selected['architecture_id'] / 'best.pt',
                                    map_location=device, weights_only=True))
    Xnormal_train = np.load(cache / 'train_X.npy', mmap_mode='r')
    final_normal_errors, _ = score_records(model, Xnormal_train, settings['inference_batch_size'], device)
    final_normal_training_statistics = summary_statistics(final_normal_errors)
    del Xnormal_train, final_normal_errors
    # Architecture and epoch are fixed before mixed validation threshold analysis.
    write_json(result_dir / 'selection.json', {'selected_architecture': selected['architecture_id'],
               'best_epoch': selected['best_epoch'], 'criterion': settings['selection'],
               'test_used_for_selection': False, 'identity': identity})
    Xval = np.load(cache / 'validation_X.npy', mmap_mode='r')
    yval = np.load(cache / 'validation_y.npy', mmap_mode='r')
    val_errors, _ = score_records(model, Xval, settings['inference_batch_size'], device)
    thresholds = calibrate(val_errors, yval[:, 0], settings)
    primary = next(r for r in thresholds if r['primary'])
    # This file is written before ANY test reconstruction or label-based evaluation.
    write_json(result_dir / 'thresholds.json', {'thresholds': thresholds, 'primary': primary,
               'frozen_before_test_scoring': True, 'calibration_split': 'validation',
               'primary_policy_predeclared': True, 'identity': identity})
    stamp = datetime.now(timezone.utc).isoformat()
    metadata = {'dataset': dataset, 'architecture': selected['architecture'],
                'feature_names': verification['feature_names'], 'label_mapping': verification['label_mapping'],
                'settings': settings, 'identity': identity, 'threshold': primary,
                'training': selected, 'environment': hardware(root), 'created_utc': stamp,
                'preprocessing_source': verification['preprocessing'],
                'error_definition': 'mean((float64(x_float32)-float64(reconstruction_float32))**2, axis=1)',
                'input_contract': 'Week 2 cleaned dataset-specific feature schema and units; labels not required'}
    metadata = save_bundle(model_dir, model, metadata, root / verification['preprocessing']['path'])
    reloaded, _, _ = load_bundle(model_dir, verification['feature_names'], device)
    check, _ = score_records(reloaded, Xval[:128], settings['inference_batch_size'], device)
    np.testing.assert_allclose(check, val_errors[:128], rtol=1e-5, atol=1e-8)
    comparisons = []
    for threshold in thresholds:
        comparisons.append({'threshold': threshold,
                            'validation': evaluate_scores(yval[:, 0], val_errors, threshold['value'], False)})
    names = verification['classes']['multiclass']
    benign_ids = sorted(set(m['multiclass_id'] for m in verification['label_mapping'].values() if m['binary'] == 0))
    val_distribution = distribution(val_errors, yval[:, 0], yval[:, 1], names)
    val_predictions = save_predictions(root, dataset, 'validation', val_errors, primary['value'], model_dir)
    validation = evaluate_scores(yval[:, 0], val_errors, primary['value'])
    del Xval, yval
    Xtest = np.load(cache / 'test_X.npy', mmap_mode='r')
    ytest = np.load(cache / 'test_y.npy', mmap_mode='r')
    print('TEST full natural split', dataset, len(Xtest), flush=True)
    wall_tick = perf_counter()
    test_errors, timing = score_records(model, Xtest, settings['inference_batch_size'], device,
                                        repeats=settings['timing_repeats'])
    scoring_wall_seconds = perf_counter() - wall_tick
    test = evaluate_scores(ytest[:, 0], test_errors, primary['value'])
    categories = category_analysis(ytest[:, 1], names, test_errors, primary['value'], benign_ids)
    test_distribution = distribution(test_errors, ytest[:, 0], ytest[:, 1], names)
    for row in comparisons:
        row['test'] = evaluate_scores(ytest[:, 0], test_errors, row['threshold']['value'], False)
    test_predictions = save_predictions(root, dataset, 'test', test_errors, primary['value'], model_dir)
    # Stored scores/predictions cover every row. This small display is explicitly illustrative.
    preview = [{'test_row_index': i, 'actual_binary': int(ytest[i, 0]),
                'actual_category': names[int(ytest[i, 1])], 'reconstruction_error': float(test_errors[i]),
                'threshold': primary['value'], 'prediction': int(test_errors[i] > primary['value'])}
               for i in range(min(20, len(test_errors)))]
    result = {'dataset': dataset, 'identity': identity, 'created_utc': stamp,
              'environment': metadata['environment'], 'candidates': candidates, 'selected': selected,
              'architecture_selection_uses_attacks': False, 'primary_threshold': primary,
              'threshold_comparison': comparisons, 'test_used_for_selection': False,
              'validation': validation, 'test': test, 'category_analysis': categories,
              'selected_checkpoint_normal_training_statistics': final_normal_training_statistics,
              'validation_distribution': val_distribution, 'test_distribution': test_distribution,
              'inference': timing, 'scoring_wall_seconds_including_copies_and_three_repeats': scoring_wall_seconds,
              'total_search_training_seconds': sum(c['training_seconds'] for c in candidates),
              'model_directory': model_dir.relative_to(root).as_posix(),
              'model_sha256': metadata['model_sha256'], 'preprocessing_sha256': metadata['preprocessing_sha256'],
              'prediction_artifacts': {'validation': val_predictions, 'test': test_predictions},
              'prediction_preview': preview, 'reload_validation_verified': True,
              'limitations': verification['limitations'] + [
                  'Validation benign rows reused for early stopping, architecture choice and calibration; nominal 1% FPR is not a population guarantee.',
                  'MSE in standardized space weights one-hot columns and numeric columns equally; heavy tails/outliers can dominate loss.',
                  'Unknown categories encode all-zero blocks; this is not a guaranteed novelty signal.',
                  'All attack categories absent from AE/scaler fitting. Existing Week 3 models include them; no unseen-attack supervised comparison or hybrid claim.',
                  'No cross-dataset, live-traffic or calibrated attack-probability claim.']}
    write_json(final, result)
    attach_evaluation(model_dir, final, result, root)
    pd.DataFrame([{k: v for k, v in r.items() if k != 'error_statistics'} for r in categories]).to_csv(
        result_dir / 'attack_category_detection.csv', index=False)
    write_json(result_dir / 'training_history.json', [{k: v for k, v in c.items() if k != 'identity'} for c in candidates])
    del Xtest, ytest, model, reloaded
    gc.collect()
    print('COMPLETE', dataset, 'test_macro_f1', test['macro_f1'], 'FPR', test['fpr'], flush=True)
    return result


def summary_table(results):
    rows = []
    for r in results:
        rows.append({'dataset': r['dataset'], 'architecture': '-'.join(map(str, r['selected']['dimensions'])),
                     'benign_training_records': r['selected']['normal_training_rows'],
                     'normal_validation_records': r['selected']['normal_validation_rows'],
                     'threshold_method': r['primary_threshold']['method'], 'threshold': r['primary_threshold']['value'],
                     **{k: v for k, v in r['test'].items() if isinstance(v, (float, int))},
                     'training_seconds': r['selected']['training_seconds'],
                     'search_training_seconds': r['total_search_training_seconds'],
                     'inference_seconds': r['inference']['total_seconds'],
                     'mean_seconds_per_record': r['inference']['mean_seconds_per_record'],
                     'records_per_second': r['inference']['records_per_second'],
                     'epochs': r['selected']['epochs_completed'], 'best_epoch': r['selected']['best_epoch'],
                     'best_normal_validation_mse': r['selected']['best_validation_mse']})
    return pd.DataFrame(rows)


def run_all(root, datasets=None):
    root = Path(root)
    settings = read_json(root / 'configs/autoencoder.json')
    target = root / 'results/anomaly_detection'
    target.mkdir(parents=True, exist_ok=True)
    plan = target / 'experiment_plan.json'
    if plan.exists() and read_json(plan) != settings:
        raise ValueError('Experiment plan already frozen; archive before changing it')
    write_json(plan, settings)
    results = [run_dataset(root, d, settings) for d in (datasets or settings['datasets'])]
    if datasets is None:
        summary_table(results).to_csv(target / 'summary.csv', index=False)
    return results
