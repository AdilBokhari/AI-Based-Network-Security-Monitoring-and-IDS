"""One bounded model cache; calls the actual frozen Week 5 APIs without new rules."""
from contextlib import contextmanager
import gc
import hashlib
import json
import logging
import math
from pathlib import Path
from threading import Lock
import sys
from time import perf_counter

from ..core.config import DATASETS
from ..core.errors import AppError

log = logging.getLogger('ids.models')


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024*1024), b''):
            value.update(chunk)
    return value.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


class HybridService:
    def __init__(self, settings):
        self.root = settings.project_root.resolve()
        sys.path.insert(0, str(self.root/'src'))
        self.entries, self.lock = {}, Lock()
        self.pipeline, self.loaded_dataset = None, None
        for dataset in DATASETS:
            try:
                self.entries[dataset] = self._verify(dataset)
            except Exception as error:
                log.warning('model_unavailable dataset=%s reason=%s', dataset, type(error).__name__)
                self.entries[dataset] = {'dataset': dataset, 'available': False, 'explanation_support': False}
        if self.entries[settings.default_dataset]['available']:
            try:
                with self.hold(settings.default_dataset):
                    pass
            except AppError:
                pass

    def _verify(self, dataset):
        config_path = self.root/f'models/hybrid_ids/{dataset}/configuration.json'
        config = read(config_path)
        saved = read(self.root/f'results/hybrid_ids/{dataset}/evaluation.json')
        verification = read(self.root/f'results/hybrid_ids/{dataset}/verification.json')
        assert config == read(self.root/f'results/hybrid_ids/{dataset}/pipeline_configuration.json')
        assert config['selected_configuration'] == saved['selection']['selected']['configuration']
        assert digest(config_path) == saved['pipeline_configuration_sha256']
        for name, expected in config['identity']['implementation'].items():
            assert hashlib.sha256((self.root/'src/hybrid_ids'/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == expected
        for component_key, reference in config['components'].items():
            directory = self.root/reference['directory']
            assert directory.resolve().is_relative_to(self.root)
            assert digest(directory/'metadata.json') == reference['metadata_sha256']
            meta = read(directory/'metadata.json')
            model_file = 'model.pt' if component_key == 'autoencoder' else meta['model_file']
            assert digest(directory/model_file) == reference['model_sha256']
            if 'preprocessing' in reference:
                assert digest(self.root/reference['preprocessing']['path']) == reference['preprocessing']['sha256']
            else:
                assert digest(directory/'preprocessing.joblib') == reference['preprocessing_sha256']
        import joblib
        transformer = joblib.load(self.root/config['components']['rf']['preprocessing']['path'])
        schema = {'numeric': verification['numeric_features'], 'categorical': verification['categorical_features'],
                  'categories': transformer.categories_, 'feature_count': len(verification['input_features']),
                  'numeric_policy': 'Every feature is required. Finite numeric values with absolute value <= 1e15; no nulls, booleans or numeric strings in JSON.',
                  'categorical_policy': 'Strings from the saved supervised vocabulary; CSV numeric columns are parsed explicitly.'}
        shap = [s for s in read(self.root/f'results/hybrid_ids/{dataset}/shap_summary.json') if s['task'] == 'binary']
        explanation_support = len(shap) == 2 and all(digest(self.root/s['array_path']) == s['array_sha256'] for s in shap)
        return {'dataset': dataset, 'available': True, 'version': digest(config_path), 'protocol': config['protocol'],
                'selected_strategy': config['selected_configuration'], 'ae_threshold': config['components']['autoencoder']['threshold']['value'],
                'components': {k: {'model_sha256': c['model_sha256'], 'type': c.get('family', 'autoencoder'),
                                    'task': c.get('task', 'reconstruction'), 'input_features': len(c['feature_names'])}
                               for k, c in config['components'].items()},
                'feature_schema': schema, 'explanation_support': explanation_support, '_shap': shap}

    def info(self):
        return [{**{k: v for k, v in entry.items() if not k.startswith('_')},
                 'status': ('loaded' if self.loaded_dataset == dataset else 'verified_not_loaded') if entry['available'] else 'unavailable'}
                for dataset, entry in self.entries.items()]

    @property
    def ready(self):
        return self.loaded_dataset is not None and all(e['available'] for e in self.entries.values())

    @contextmanager
    def hold(self, dataset):
        if dataset not in self.entries or not self.entries[dataset]['available']:
            raise AppError(503, 'model_unavailable', 'The requested dataset pipeline is unavailable. Check model status or contact the operator.')
        if not self.lock.acquire(timeout=1):
            raise AppError(429, 'inference_busy', 'An inference or explanation is running. Please retry shortly.')
        try:
            if self.loaded_dataset != dataset:
                self.pipeline = None
                self.loaded_dataset = None
                gc.collect()
                try:
                    from hybrid_ids.pipeline import HybridPipeline
                    self.pipeline = HybridPipeline.load(self.root, self.root/f'models/hybrid_ids/{dataset}')
                    self.loaded_dataset = dataset
                except Exception as error:
                    self.entries[dataset]['available'] = False
                    log.warning('model_load_failed dataset=%s reason=%s', dataset, type(error).__name__)
                    raise AppError(503, 'model_unavailable', 'The requested pipeline could not be loaded.') from None
            yield self.pipeline
        finally:
            self.lock.release()

    def validate_features(self, dataset, features):
        schema = self.entries[dataset]['feature_schema']
        required = set(schema['numeric'] + schema['categorical'])
        if set(features) != required:
            raise AppError(422, 'feature_schema_mismatch', 'Feature names must exactly match the selected dataset.',
                           {'missing': sorted(required-set(features)), 'unexpected': sorted(set(features)-required)})
        invalid = []
        for name in schema['numeric']:
            value = features[name]
            if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e15:
                invalid.append(name)
        for name in schema['categorical']:
            if not isinstance(features[name], str) or features[name] not in schema['categories'][name]:
                invalid.append(name)
        if invalid:
            raise AppError(422, 'invalid_features', 'Values must follow the saved numeric/categorical feature schema.', {'fields': sorted(invalid)})

    def predict(self, dataset, rows):
        import pandas as pd
        with self.hold(dataset) as pipeline:
            try:
                frame = pd.DataFrame([r.features for r in rows])
                output = pipeline.predict(frame, include_multiclass=True)
                duration = float(output['timing']['complete_pipeline_seconds'])
                results = []
                for i in range(len(rows)):
                    categories = {key: {'class_id': int(output[key+'_class_id'][i]), 'category': str(output[key+'_category'][i]),
                                         'confidence': float(output[key+'_confidence'][i]),
                                         'class_names': pipeline.multiclass_names[key],
                                         'probabilities': output[key+'_probabilities'][i].tolist()}
                                  for key in ['rf_multiclass', 'xgb_multiclass']}
                    result = {'final_decision': int(output['prediction'][i]), 'event_type': str(output['event_type'][i]),
                              'strategy': output['strategy']['strategy'], 'score': float(output['score'][i]),
                              'boundary': float(output['boundary']), 'score_semantics': output['score_semantics'],
                              'rf_probability': float(output['rf_probability'][i]), 'xgb_probability': float(output['xgb_probability'][i]),
                              'rf_prediction': int(output['rf_binary_prediction'][i]), 'xgb_prediction': int(output['xgb_binary_prediction'][i]),
                              'ae_error': float(output['reconstruction_error'][i]), 'ae_threshold': float(output['anomaly_threshold']),
                              'ae_prediction': int(output['ae_prediction'][i]), 'anomaly_ratio': float(output['normalized_anomaly_ratio'][i]),
                              'rf_category': categories['rf_multiclass']['category'], 'xgb_category': categories['xgb_multiclass']['category'],
                              'category_outputs': categories, 'inference_seconds': duration/len(rows), 'batch_inference_seconds': duration}
                    if not all(math.isfinite(v) for v in result.values() if isinstance(v, float)):
                        raise ValueError('Nonfinite model output')
                    results.append(result)
                return results
            except AppError:
                raise
            except Exception as error:
                log.warning('inference_failed dataset=%s reason=%s', dataset, type(error).__name__)
                raise AppError(503, 'inference_failed', 'Model inference failed; no predictions were stored. Check model readiness.') from None

    def explain(self, dataset, features, family):
        import numpy as np
        import pandas as pd
        from hybrid_ids.explainability import explain_model
        entry = self.entries[dataset]
        if not entry['explanation_support']:
            raise AppError(409, 'explanation_unavailable', 'Verified SHAP background artifacts are unavailable for this pipeline.')
        record = next(s for s in entry['_shap'] if s['family'] == family)
        with self.hold(dataset) as pipeline:
            try:
                tick = perf_counter()
                path = self.root/record['array_path']
                if digest(path) != record['array_sha256']:
                    raise ValueError('Changed explanation background')
                with np.load(path, allow_pickle=False) as arrays:
                    background = arrays['background'].copy()
                X = pipeline.supervised_transformer.transform(pd.DataFrame([features]), scaled=False).astype('float32')
                key = 'rf' if family == 'random_forest' else 'xgb'
                names = pipeline.configuration['feature_names']
                values, base, target, info = explain_model(pipeline.models[key], X, background, names, family, 'binary')
                channel = info['output_class_indices'].index(1)
                contributions = values[0, :, channel]
                order = np.argsort(-np.abs(contributions), kind='stable')
                return {'family': family, 'explained_class': 'malicious', 'class_id': 1, 'dataset': dataset,
                        'model_version': entry['version'], 'model_sha256': entry['components'][key]['model_sha256'],
                        'output_space': info['output_space'], 'perturbation': info['perturbation'],
                        'base_value': float(base[0, channel]), 'model_output': float(target[0, channel]),
                        'sum_contributions': float(contributions.sum()),
                        'contributions': [{'feature': names[j], 'value': float(contributions[j])} for j in order],
                        'background_rows': info['background_rows_used'], 'max_additivity_error': info['max_abs_additivity_error'],
                        'seconds': perf_counter()-tick, 'fallback_reason': 'Probability-mode compatibility fallback used' if info['fallback_reason'] else None,
                        'interpretation': 'Positive raises the named supervised output; negative lowers it. This does not explain AE reconstruction, causality or the complete hybrid decision.'}
            except AppError:
                raise
            except Exception as error:
                log.warning('explanation_failed dataset=%s reason=%s', dataset, type(error).__name__)
                raise AppError(503, 'explanation_unavailable', 'A valid explanation could not be generated for this record.') from None
