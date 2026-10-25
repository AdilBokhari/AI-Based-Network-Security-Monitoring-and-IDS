"""Audit executed artifacts, fixed validation choices, test metrics and notebook outputs."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import sys

import nbformat
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from models.evaluate import predict_batches
from models.io import read_json, sha256, write_json, load_arrays
from models.metrics import evaluate_predictions
from models.save_models import load_model, predict_raw
from models.tune import select_best


def audit(recompute=True):
    result_root = ROOT/'results/model_evaluation'
    settings = read_json(ROOT/'configs/supervised.json')
    raw_inventory = read_json(ROOT/'docs/dataset_inventory.json')
    raw_files = []
    for dataset, entries in raw_inventory.items():
        for entry in entries:
            assert sha256(ROOT/entry['path']) == entry['sha256'], entry['path']
            raw_files.append({'dataset':dataset,'path':entry['path'],'sha256_unchanged':True})
    print('VERIFIED original raw hashes:',len(raw_files),'files',flush=True)
    files = sorted(result_root.glob('*/*/*/*/evaluation.json'))
    assert len(files) == 24, f'Expected 24 completed winners; found {len(files)}'
    checked = []
    for path in files:
        e = read_json(path)
        assert len(e['candidates']) == 2
        assert select_best(e['candidates']) == e['selected']
        assert e['test_used_for_selection'] is False
        verification = read_json(result_root/e['dataset']/'verification.json')
        classes = verification['classes'][e['task']]
        model, metadata = load_model(ROOT/e['model_directory'],verification['feature_names'],classes)
        assert metadata['model_sha256'] == e['model_sha256']
        assert metadata['experiment_identity'] == e['experiment_identity']
        assert e['test']['n_records'] == verification['split_rows']['test']
        assert np.asarray(e['test']['confusion_matrix']).sum() == e['test']['n_records']
        assert sum(row['support'] for row in e['test']['per_class']) == e['test']['n_records']
        assert len(e['inference']['repeat_total_seconds']) == settings['timing_repeats']
        assert e['inference']['n_records'] == e['test']['n_records']
        cache = ROOT/'tmp/week3_arrays'/e['dataset']
        if recompute:
            X,y = load_arrays(cache,'test',e['task'])
            actual = evaluate_predictions(y,predict_batches(model,X,settings['batch_size']),classes,False)
            assert actual['confusion_matrix'] == e['test']['confusion_matrix']
            assert actual['class_order'] == e['test']['class_order']
            assert actual['classification_report'] == e['test']['classification_report']
            assert len(actual['per_class']) == len(e['test']['per_class'])
            for actual_class, saved_class in zip(actual['per_class'],e['test']['per_class']):
                for key,expected in saved_class.items():
                    if isinstance(expected,(int,float)):
                        np.testing.assert_allclose(actual_class[key],expected,rtol=1e-7,atol=1e-9,err_msg=key)
                    else:
                        assert actual_class[key] == expected
            for key,expected in e['test'].items():
                if isinstance(expected,(int,float)):
                    np.testing.assert_allclose(actual[key],expected,rtol=1e-7,atol=1e-9,err_msg=key)
            del X,y
        # Exercise the later pipeline entry point with the saved transformer and explicit schema.
        test_path = ROOT/f'data/processed/{e["dataset"]}/test.parquet'
        raw = next(pq.ParquetFile(test_path).iter_batches(batch_size=32)).to_pandas()
        scores = predict_raw(ROOT,ROOT/e['model_directory'],raw)
        X,_ = load_arrays(cache,'test',e['task'])
        np.testing.assert_allclose(scores,model.predict_proba(X[:len(raw)]),atol=1e-7)
        del X,model
        checked.append({'experiment':path.parent.relative_to(result_root).as_posix(),
                        'model_checksum_verified':True,'schema_mapping_verified':True,
                        'reload_raw_prediction_verified':True,'full_test_metrics_recomputed':recompute})
        print('VERIFIED',checked[-1]['experiment'],flush=True)
    for dataset in settings['datasets']:
        for task in settings['tasks']:
            relevant = [read_json(p) for p in files if p.parts[-5]==dataset and p.parts[-4]==task]
            assert len(relevant)==4
            assert sum(e['recommended_by_validation'] for e in relevant)==1
            # On exact ties the runner's declared ordering is canonical.
            canonical = sorted(relevant,key=lambda e:(['random_forest','xgboost'].index(e['family']),
                                                       settings['weighting'].index(e['weighting'])))
            recommended = max(canonical,key=lambda e:e['selected']['validation']['macro_f1'])
            assert recommended['recommended_by_validation']
            frozen = read_json(result_root/dataset/task/'recommendation.json')
            assert (frozen['family'],frozen['weighting'],frozen['configuration_id']) == (
                recommended['family'],recommended['weighting'],recommended['selected']['configuration_id'])
            assert frozen['test_used'] is False
    notebook_path = ROOT/'notebooks/04_supervised_model_training_and_evaluation.ipynb'
    notebook = nbformat.read(notebook_path,as_version=4)
    nbformat.validate(notebook)
    code_cells = [cell for cell in notebook.cells if cell.cell_type=='code']
    assert all(cell.execution_count is not None and cell.outputs for cell in code_cells)
    errors = [out for cell in code_cells for out in cell.outputs if out.output_type=='error']
    assert not errors, errors
    images = [out for cell in code_cells for out in cell.outputs if 'image/png' in out.get('data',{})]
    assert len(images)>=90, f'Expected full report plots, found {len(images)}'
    markdown = '\n'.join(cell.source for cell in notebook.cells if cell.cell_type=='markdown')
    for i in range(1,13):
        assert f'## {i}.' in markdown
    output_text = '\n'.join(str(out.get('data',{}).get('text/plain',''))+
                             str(out.get('data',{}).get('text/markdown','')) for cell in code_cells for out in cell.outputs)
    for token in ['macro_f1','binary_fpr','roc_auc','throughput_records_per_second']:
        assert token in output_text, token
    summary = pd.read_csv(result_root/'summary.csv')
    assert len(summary)==24
    audit_result = {'audited_utc':datetime.now(timezone.utc).isoformat(),'experiments':checked,
                    'raw_files':raw_files,
                    'candidate_fits':48,'selected_models':24,'notebook_code_cells_executed':len(code_cells),
                    'notebook_png_outputs':len(images),'notebook_error_outputs':0,
                    'notebook_sha256':sha256(notebook_path),'summary_rows':len(summary)}
    write_json(result_root/'validation.json',audit_result)
    print('PASS',len(checked),'artifacts,',len(code_cells),'executed code cells,',len(images),'saved plots')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--skip-recompute',action='store_true')
    args=parser.parse_args()
    audit(not args.skip_recompute)
