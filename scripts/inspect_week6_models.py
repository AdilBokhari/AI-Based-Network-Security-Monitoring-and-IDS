"""Limited real-model acceptance probes; raw demonstration features stay ignored."""
import gc
import json
from pathlib import Path
import sys
import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.core.config import get_settings
from backend.app.ml.hybrid_service import HybridService, digest


def inspect():
    settings = get_settings()
    service = HybridService(settings)
    fixtures, checks = {}, []
    assert service.ready, service.info()
    for dataset in settings.default_dataset, *[d for d in service.entries if d != settings.default_dataset]:
        entry = service.entries[dataset]
        assert entry['available']
        schema = entry['feature_schema']
        columns = schema['numeric']+schema['categorical']
        strategy = entry['selected_strategy']['strategy']
        sources = pq.ParquetFile(ROOT/f'data/processed/{dataset}/test.parquet')
        saved = pq.ParquetFile(ROOT/f'models/hybrid_ids/{dataset}/test_predictions.parquet')
        selected = {}
        for a, b in zip(sources.iter_batches(batch_size=8192, use_threads=False), saved.iter_batches(batch_size=8192, use_threads=False), strict=True):
            source, old = a.to_pandas(), b.to_pandas()
            for i, decision in enumerate(old['prediction_'+strategy]):
                if int(decision) in selected:
                    continue
                features = {name: (str(source.iloc[i][name]) if name in schema['categorical'] else float(source.iloc[i][name])) for name in columns}
                try:
                    service.validate_features(dataset, features)
                except Exception:
                    continue
                selected[int(decision)] = {'dataset': dataset, 'features': features,
                                            'metadata': {'sensor': 'Week 6 local benchmark demonstration'},
                                            'ground_truth': int(source.iloc[i].target_binary),
                                            'expected': {key: float(old.iloc[i][key]) for key in ['rf_probability', 'xgb_probability', 'reconstruction_error']}}
            if len(selected) == 2:
                break
        assert len(selected) == 2
        from backend.app.schemas import FlowRecord
        raw = [selected[0], selected[1]]
        rows = [FlowRecord.model_validate({k: v for k, v in row.items() if k not in ['dataset', 'expected']}) for row in raw]
        predictions = service.predict(dataset, rows)
        for i, prediction in enumerate(predictions):
            assert prediction['final_decision'] == i
            for key, actual in [('rf_probability', prediction['rf_probability']), ('xgb_probability', prediction['xgb_probability']), ('reconstruction_error', prediction['ae_error'])]:
                np.testing.assert_allclose(actual, raw[i]['expected'][key], rtol=1e-4, atol=1e-7)
        fixtures[dataset] = raw
        checks.append({'dataset': dataset, 'version': entry['version'], 'selected_strategy': entry['selected_strategy'],
                       'input_features': schema['feature_count'], 'actual_predictions_checked': 2,
                       'rf_xgb_ae_signals_match_week5': True, 'no_retraining': True})
        print('VERIFIED actual frozen pipeline', dataset, 'both final decisions and all component signals', flush=True)
        gc.collect()
    (ROOT/'tmp/week6_fixtures.json').write_text(json.dumps(fixtures, allow_nan=False), encoding='utf-8')
    preserved = []
    for name, audit in [('04_supervised_model_training_and_evaluation.ipynb', 'model_evaluation'),
                        ('05_autoencoder_anomaly_detection.ipynb', 'anomaly_detection'),
                        ('06_hybrid_ids_and_shap_explainability.ipynb', 'hybrid_ids')]:
        saved = json.loads((ROOT/f'results/{audit}/validation.json').read_text())
        assert digest(ROOT/'notebooks'/name) == saved['notebook_sha256']
        preserved.append({'notebook': name, 'sha256': saved['notebook_sha256']})
    output = {'pipelines': checks, 'earlier_notebooks_preserved': preserved,
              'fixture_storage': 'Local ignored tmp/week6_fixtures.json; contains derived benchmark feature rows and is not published.'}
    folder = ROOT/'results/application'
    folder.mkdir(exist_ok=True)
    (folder/'preflight.json').write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('Week 6 real-model preflight passed; six genuine predictions verified.', flush=True)


if __name__ == '__main__':
    inspect()
