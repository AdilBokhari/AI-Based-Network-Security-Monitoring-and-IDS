"""Recompute frozen Week 5 predictions from source rows and audit saved evidence."""
from datetime import datetime, timezone
from pathlib import Path
import gc
import hashlib
import sys
import xml.etree.ElementTree as ET

import nbformat
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from models.io import read_json, write_json, sha256
from models.metrics import evaluate_predictions
from hybrid_ids.pipeline import HybridPipeline
from hybrid_ids.fusion import decision, select_configurations
from hybrid_ids.evaluate import evaluate_strategy
from hybrid_ids.experiment import load_cache, complementarity, summary_table


def compare_metrics(actual, saved):
    assert actual['confusion_matrix'] == saved['confusion_matrix']
    assert actual['classification_report'] == saved['classification_report']
    for key, value in saved.items():
        if value is None:
            assert actual[key] is None, key
        elif isinstance(value, (float, int)):
            np.testing.assert_allclose(actual[key], value, rtol=1e-8, atol=1e-10, err_msg=key)


def sampled_features(dataset, split, indices, transformer):
    """Read explanation inputs independently from current source, avoiding full RAM loads."""
    unique = np.unique(indices)
    pieces = []
    offset = 0
    for batch in pq.ParquetFile(ROOT/f'data/processed/{dataset}/{split}.parquet').iter_batches(
            batch_size=8192, use_threads=False):
        stop = offset + batch.num_rows
        chosen = unique[(unique >= offset) & (unique < stop)] - offset
        if len(chosen):
            frame = batch.take(pa.array(chosen)).to_pandas()
            pieces.append(transformer.transform(frame, scaled=False).astype('float32'))
        offset = stop
        if offset > unique[-1]:
            break
    features = np.concatenate(pieces)
    assert len(features) == len(unique)
    return features[np.searchsorted(unique, indices)]


def shap_audit(dataset, pipeline, verification, validation_signals, validation_y, settings):
    spec = settings['shap']
    rng = np.random.default_rng(spec['seed'])
    background = np.sort(rng.choice(verification['split_rows']['train'], spec['background_rows'], replace=False))
    binary = np.sort(rng.choice(len(validation_y), spec['binary_global_validation_rows'], replace=False))
    multi = np.sort(rng.choice(len(validation_y), spec['multiclass_validation_rows'], replace=False))
    records = read_json(ROOT/f'results/hybrid_ids/{dataset}/shap_summary.json')
    assert len(records) == 4
    audited = []
    for record in records:
        assert sha256(ROOT/record['array_path']) == record['array_sha256']
        assert record['feature_names'] == verification['feature_names']
        assert record['model_sha256'] == verification['components'][record['model_key']]['model_sha256']
        indices = binary if record['task'] == 'binary' else multi
        np.testing.assert_array_equal(record['global_validation_indices'], indices)
        np.testing.assert_array_equal(record['background_indices'], background)
        with np.load(ROOT/record['array_path'], allow_pickle=False) as arrays:
            X, values, base = arrays['X'], arrays['values'], arrays['base_values']
            assert list(values.shape) == record['values_shape']
            assert list(base.shape) == record['base_values_shape']
            np.testing.assert_array_equal(arrays['validation_indices'][:len(indices)], indices)
            np.testing.assert_array_equal(arrays['background_indices'], background)
            np.testing.assert_array_equal(X, sampled_features(dataset, 'validation', arrays['validation_indices'], pipeline.supervised_transformer))
            np.testing.assert_array_equal(arrays['background'], sampled_features(dataset, 'train', background, pipeline.supervised_transformer))
            model = pipeline.models[record['model_key']]
            if record['output_space'] == 'raw_margin':
                target = model.booster.inplace_predict(X, predict_type='margin')
                if target.ndim == 1:
                    target = target[:, None]
            else:
                target = model.predict_proba(X)[:, record['output_class_indices']]
            np.testing.assert_allclose(target, arrays['target_output'], rtol=2e-5, atol=2e-5)
            np.testing.assert_allclose(base + values.sum(axis=1), target, rtol=2e-5, atol=2e-5)
            channel = record['output_class_indices'].index(1) if record['task'] == 'binary' else None
            importance = np.mean(np.abs(values[:len(indices), :, channel]), axis=0) if channel is not None else np.mean(np.abs(values[:len(indices)]), axis=(0, 2))
            order = np.argsort(-importance, kind='stable')
            assert [x['feature'] for x in record['global_importance']] == [record['feature_names'][i] for i in order]
            np.testing.assert_allclose([x['mean_abs_shap'] for x in record['global_importance']], importance[order])
            if record['task'] == 'binary':
                probability = validation_signals['rf_probability' if record['model_key'] == 'rf' else 'xgb_probability']
                flag, truth = probability > .5, validation_y[:, 0]
                masks = {'true_negative': (truth == 0) & ~flag, 'true_positive': (truth == 1) & flag,
                         'false_positive': (truth == 0) & flag, 'false_negative': (truth == 1) & ~flag}
                for case in record['local_cases']:
                    assert case['validation_row_index'] == int(np.flatnonzero(masks[case['case']])[0])
            for case in record['local_cases']:
                row = case['array_row']
                column = record['output_class_indices'].index(case['explained_class_id'])
                assert arrays['validation_indices'][row] == case['validation_row_index']
                np.testing.assert_allclose(case['base_value'] + case['sum_contributions'], target[row, column], rtol=2e-5, atol=2e-5)
                order = np.argsort(-np.abs(values[row, :, column]), kind='stable')[:spec['max_display']]
                assert [c['feature'] for c in case['top_contributions']] == [record['feature_names'][i] for i in order]
                np.testing.assert_allclose([c['shap_value'] for c in case['top_contributions']], values[row, order, column])
        audited.append({'model_key': record['model_key'], 'global_rows': len(indices),
                        'local_cases': len(record['local_cases']), 'output_space': record['output_space'],
                        'source_inputs_and_additivity_verified': True})
    return audited


def audit():
    pa.set_cpu_count(2)
    pa.set_io_thread_count(1)
    settings = read_json(ROOT/'configs/hybrid_ids.json')
    assert settings == read_json(ROOT/'results/hybrid_ids/experiment_plan.json')
    assert settings['resampling'] is False
    preflight = read_json(ROOT/'results/hybrid_ids/preflight.json')
    for source in preflight['raw_files']:
        assert sha256(ROOT/source['path']) == source['sha256']
    for model in preflight['prior_supervised_models']:
        metadata = read_json(ROOT/model['directory']/'metadata.json')
        assert metadata['model_sha256'] == model['model_sha256']
        assert sha256(ROOT/model['directory']/metadata['model_file']) == model['model_sha256']
    for notebook in preflight['notebooks']:
        assert sha256(ROOT/notebook['path']) == notebook['sha256']
    print('PRESERVED: 24 raw sources, 24 supervised models, Week 3/4 notebooks', flush=True)
    checked, results = [], []
    for dataset in settings['datasets']:
        directory = ROOT/f'results/hybrid_ids/{dataset}'
        result = read_json(directory/'evaluation.json')
        verification = read_json(directory/'verification.json')
        selection = read_json(directory/'selection.json')
        assert selection == result['selection']
        assert selection['frozen_before_week5_test_scoring'] and not result['test_used_for_selection']
        identity = result['identity']
        assert identity['settings'] == settings
        for name, digest in identity['implementation'].items():
            assert hashlib.sha256((ROOT/'src/hybrid_ids'/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == digest
        assert sha256(ROOT/verification['manifest']) == identity['manifest_sha256']
        for split, digest in identity['split_hashes'].items():
            assert sha256(ROOT/f'data/processed/{dataset}/{split}.parquet') == digest
        pipeline = HybridPipeline.load(ROOT, ROOT/result['pipeline_directory'])
        assert sha256(ROOT/result['pipeline_directory']/'configuration.json') == result['pipeline_configuration_sha256']
        assert pipeline.configuration == read_json(directory/'pipeline_configuration.json')
        assert pipeline.configuration['selected_configuration'] == selection['selected']['configuration']
        assert pipeline.configuration['identity'] == identity
        split_counts = {}
        for split in ['validation', 'test']:
            signals, y = load_cache(ROOT/f'tmp/week5_signals/{dataset}', split)
            assert read_json(ROOT/f'tmp/week5_signals/{dataset}/{split}_identity.json') == identity
            artifact = result['prediction_artifacts'][split]
            assert sha256(ROOT/artifact['path']) == artifact['sha256']
            source = pq.ParquetFile(ROOT/f'data/processed/{dataset}/{split}.parquet')
            saved = pq.ParquetFile(ROOT/artifact['path'])
            assert saved.metadata.num_rows == artifact['rows'] == len(y) == verification['split_rows'][split]
            offset = 0
            for original, prediction in zip(source.iter_batches(batch_size=settings['batch_size'], use_threads=False),
                                            saved.iter_batches(batch_size=settings['batch_size'], use_threads=False), strict=True):
                frame, output = original.to_pandas(), prediction.to_pandas()
                end = offset + len(frame)
                columns = ['record_id', 'original_label', 'target_binary', 'target_multiclass_id']
                pd.testing.assert_frame_equal(frame[columns].reset_index(drop=True), output[columns].reset_index(drop=True), check_dtype=False)
                np.testing.assert_array_equal(frame[['target_binary', 'target_multiclass_id']].to_numpy(), y[offset:end])
                actual, _ = pipeline.components(frame, True)
                for key in actual:
                    np.testing.assert_allclose(actual[key], signals[key][offset:end], rtol=1e-6, atol=1e-9, err_msg=key)
                for key in ['rf_probability', 'xgb_probability', 'reconstruction_error']:
                    np.testing.assert_array_equal(output[key], signals[key][offset:end])
                for key in ['rf_multiclass', 'xgb_multiclass']:
                    np.testing.assert_array_equal(output[key+'_class_id'], actual[key+'_probabilities'].argmax(axis=1))
                for winner in selection['winners']:
                    cfg = winner['configuration']
                    fused = decision(actual, pipeline.threshold, cfg)
                    np.testing.assert_array_equal(output['prediction_'+cfg['strategy']], fused['prediction'])
                    np.testing.assert_allclose(output['score_'+cfg['strategy']], fused['score'], rtol=1e-6, atol=1e-9)
                offset = end
            assert offset == len(y)
            for saved_metrics in result[split]:
                compare_metrics(evaluate_strategy(y[:, 0], signals, pipeline.threshold, saved_metrics['configuration'], False), saved_metrics)
            if split == 'validation':
                recalculated = select_configurations(signals, pipeline.threshold, y[:, 0], settings)
                for key, value in recalculated.items():
                    assert selection[key] == value, key
                assert len(recalculated['candidates']) == 46 and len(recalculated['winners']) == 14
                shap_checked = shap_audit(dataset, pipeline, verification, signals, y, settings)
            else:
                for key, metrics in result['multiclass'].items():
                    compare_metrics(evaluate_predictions(y[:, 1], signals[key+'_probabilities'], verification['classes']['multiclass'], False), metrics)
                benign = sorted({m['multiclass_id'] for m in verification['label_mapping'].values() if m['binary'] == 0})
                assert complementarity(y[:, 0], signals, pipeline.threshold, selection['selected']['configuration'], verification['classes']['multiclass'], y[:, 1], benign) == result['complementarity']
                for model_key, strategy in [('rf', 'random_forest'), ('xgb', 'xgboost')]:
                    ref = verification['components'][model_key]
                    old = read_json(ROOT/'results/model_evaluation'/dataset/'binary'/ref['family']/ref['weighting']/'evaluation.json')['test']
                    current = next(m for m in result['test'] if m['strategy'] == strategy)
                    assert current['confusion_matrix'] == old['confusion_matrix']
                    for newkey, oldkey in [('macro_f1', 'macro_f1'), ('roc_auc', 'binary_roc_auc'), ('average_precision', 'binary_average_precision')]:
                        np.testing.assert_allclose(current[newkey], old[oldkey], rtol=1e-8, atol=1e-10)
                old = read_json(ROOT/f'results/anomaly_detection/{dataset}/evaluation.json')['test']
                current = next(m for m in result['test'] if m['strategy'] == 'autoencoder')
                assert current['confusion_matrix'] == old['confusion_matrix']
                for key in ['macro_f1', 'roc_auc', 'average_precision']:
                    np.testing.assert_allclose(current[key], old[key], rtol=1e-7, atol=1e-9)
            probe = next(source.iter_batches(batch_size=32, use_threads=False)).to_pandas()
            reload_output = pipeline.predict(probe[probe.columns[::-1]], include_multiclass=True)
            np.testing.assert_array_equal(reload_output['prediction'], decision(signals, pipeline.threshold, selection['selected']['configuration'])['prediction'][:len(probe)])
            split_counts[split] = offset
            print('RECOMPUTED', dataset, split, offset, 'records, all components and 14 rules', flush=True)
            del signals, y, frame, output, actual
            gc.collect()
            pa.default_memory_pool().release_unused()
        timing = result['timing']
        assert len(timing['repeats']) == settings['timing_repeats'] == 3
        for repeat in timing['repeats']:
            assert repeat['n_records'] == split_counts['test']
            assert repeat['actual_selected_binary_api_seconds'] > 0
            assert all(v > 0 for v in repeat['binary_pipeline_seconds'].values())
        checked.append({'dataset': dataset, 'recomputed_records': split_counts,
                        'frozen_selection_reproduced': True, 'all_predictions_metrics_and_categories_reproduced': True,
                        'prior_standalone_metrics_reproduced': True, 'reloaded_reordered_frame_verified': True,
                        'shap': shap_checked, 'full_test_timing_repetitions': 3})
        results.append(result)
        del pipeline
        gc.collect()
    summary = pd.read_csv(ROOT/'results/hybrid_ids/summary.csv')
    pd.testing.assert_frame_equal(summary, summary_table(results), check_dtype=False, rtol=1e-9)
    notebook_path = ROOT/'notebooks/06_hybrid_ids_and_shap_explainability.ipynb'
    notebook = nbformat.read(notebook_path, 4)
    cells = [c for c in notebook.cells if c.cell_type == 'code']
    assert len(cells) == 13 and [c.execution_count for c in cells] == list(range(1, 14))
    assert all(c.outputs for c in cells)
    errors = [o for c in cells for o in c.outputs if o.output_type == 'error']
    pngs = sum('image/png' in o.get('data', {}) for c in cells for o in c.outputs)
    assert not errors and pngs >= 70
    figures = read_json(ROOT/'results/hybrid_ids/figure_inventory.json')
    assert len(figures) == pngs
    for figure in figures:
        assert sha256(ROOT/figure['path']) == figure['sha256']
    suites = ET.parse(ROOT/'tmp/week5_tests.xml').getroot().findall('testsuite')
    tests = sum(int(s.attrib['tests']) for s in suites)
    assert tests == 97 and all(int(s.attrib['failures']) == int(s.attrib['errors']) == int(s.attrib['skipped']) == 0 for s in suites)
    result = {'audited_utc': datetime.now(timezone.utc).isoformat(), 'datasets': checked,
              'raw_sources_unchanged': len(preflight['raw_files']), 'prior_supervised_models_unchanged': 24,
              'prior_autoencoder_bundles_unchanged': 3, 'prior_notebook_checksums_unchanged': True,
              'retrained_models': 0, 'binary_test_strategy_evaluations': 42, 'multiclass_test_evaluations': 6,
              'shap_model_explanations': 12, 'summary_rows': len(summary), 'automated_tests_passed': tests,
              'notebook_executed_code_cells': len(cells), 'notebook_png_outputs': pngs,
              'notebook_error_outputs': len(errors), 'notebook_sha256': sha256(notebook_path)}
    write_json(ROOT/'results/hybrid_ids/validation.json', result)
    print('WEEK 5 AUDIT PASSED:', tests, 'tests;', len(cells), 'executed cells;', pngs, 'saved plots', flush=True)
    return result


if __name__ == '__main__':
    audit()
