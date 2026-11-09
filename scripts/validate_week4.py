"""Independent full-row artifact, calibration, evaluation and executed-notebook audit."""
from datetime import datetime, timezone
from pathlib import Path
import sys
import nbformat
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pyarrow as pa

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from models.io import read_json, write_json, sha256
from anomaly_detection.autoencoder import configure
from anomaly_detection.save_artifacts import load_bundle, predict_cleaned
from anomaly_detection.reconstruction import score_records
from anomaly_detection.thresholds import calibrate, predict_anomaly
from anomaly_detection.evaluate import evaluate_scores, category_analysis
from anomaly_detection.experiment import summary_table


def assert_metrics(actual, saved):
    assert actual['confusion_matrix'] == saved['confusion_matrix']
    assert actual['classification_report'] == saved['classification_report']
    for key, value in saved.items():
        if isinstance(value, (float, int)):
            np.testing.assert_allclose(actual[key], value, rtol=1e-8, atol=1e-10, err_msg=key)


def audit():
    pa.set_cpu_count(2)
    pa.set_io_thread_count(1)
    settings = read_json(ROOT/'configs/autoencoder.json')
    assert settings == read_json(ROOT/'results/anomaly_detection/experiment_plan.json')
    assert settings['resampling'] is False
    assert settings['primary_threshold'] == 'percentile_99'
    # Recheck every original source: no earlier dataset was changed.
    inventory = read_json(ROOT/'docs/dataset_inventory.json')
    sources = []
    for dataset, entries in inventory.items():
        for entry in entries:
            assert sha256(ROOT/entry['path']) == entry['sha256'], entry['path']
            sources.append({'dataset': dataset, 'path': entry['path'], 'sha256_unchanged': True})
    print('VERIFIED raw sources', len(sources), flush=True)
    old_audit = read_json(ROOT/'results/model_evaluation/validation.json')
    assert sha256(ROOT/'notebooks/04_supervised_model_training_and_evaluation.ipynb') == old_audit['notebook_sha256']
    old_models = []
    for path in sorted((ROOT/'models/supervised').glob('*/*/*/*/metadata.json')):
        m = read_json(path)
        files = list(path.parent.glob('model.*'))
        assert len(files) == 1 and sha256(files[0]) == m['model_sha256']
        old_models.append(files[0].relative_to(ROOT).as_posix())
    assert len(old_models) == old_audit['selected_models'] == 24
    checked = []
    results = []
    device = configure(settings['seed'], settings['cpu_threads'], settings['device'])
    for dataset in settings['datasets']:
        result_dir = ROOT/'results/anomaly_detection'/dataset
        r = read_json(result_dir/'evaluation.json')
        v = read_json(result_dir/'verification.json')
        assert r['identity']['settings'] == settings
        assert r['test_used_for_selection'] is False
        assert v['normal_preprocessing_independently_recomputed'] is True
        assert r['selected'] == min(r['candidates'], key=lambda c:c['best_validation_mse'])
        assert r['selected']['normal_training_rows'] == v['preprocessing']['fit_rows']
        model, transformer, metadata = load_bundle(ROOT/r['model_directory'], v['feature_names'], device)
        assert metadata['identity'] == r['identity']
        assert metadata['threshold'] == r['primary_threshold']
        assert metadata['preprocessing_sha256'] == v['preprocessing']['sha256']
        assert metadata['preprocessing_sha256'] == r['preprocessing_sha256']
        assert metadata['evaluation_record']['sha256'] == sha256(result_dir/'evaluation.json')
        assert metadata['evaluation_record']['test_metrics']['n_records'] == r['test']['n_records']
        frozen = read_json(result_dir/'thresholds.json')
        assert frozen['frozen_before_test_scoring'] and frozen['primary_policy_predeclared']
        assert frozen['primary'] == r['primary_threshold']
        for split in ['train','validation','test']:
            assert sha256(ROOT/f'data/processed/{dataset}/{split}.parquet') == v['split_hashes'][split]
        cache = ROOT/'tmp/week4_arrays'/dataset
        # Check every cached input against an independent current transformation of source rows.
        for split in ['train','validation','test']:
            X = np.load(cache/f'{split}_X.npy',mmap_mode='r')
            y = np.load(cache/f'{split}_y.npy',mmap_mode='r')
            offset = 0
            for batch in pq.ParquetFile(ROOT/f'data/processed/{dataset}/{split}.parquet').iter_batches(batch_size=4096,use_threads=False):
                frame = batch.to_pandas()
                if split == 'train':
                    frame = frame[(frame.target_binary==0)&(frame.group_has_attack==0)]
                if not len(frame):
                    continue
                end = offset+len(frame)
                np.testing.assert_array_equal(transformer.transform(frame,scaled=True).astype('float32'),X[offset:end])
                np.testing.assert_array_equal(frame[['target_binary','target_multiclass_id']].to_numpy(),y[offset:end])
                offset = end
            assert offset == len(X)
            del X,y
        for split in ['validation','test']:
            artifact = r['prediction_artifacts'][split]
            assert sha256(ROOT/artifact['path']) == artifact['sha256']
            frame = pq.read_table(ROOT/artifact['path']).to_pandas()
            assert len(frame) == v['split_rows'][split] == artifact['rows']
            offset = 0
            # Independently match IDs and every label against preserved source order.
            columns = ['record_id','original_label','target_binary','target_multiclass']
            for batch in pq.ParquetFile(ROOT/f'data/processed/{dataset}/{split}.parquet').iter_batches(batch_size=4096,columns=columns,use_threads=False):
                original = batch.to_pandas()
                end = offset+len(original)
                pd.testing.assert_frame_equal(original.reset_index(drop=True),frame.iloc[offset:end][columns].reset_index(drop=True),check_dtype=False)
                offset = end
            X = np.load(cache/f'{split}_X.npy',mmap_mode='r')
            errors,_ = score_records(model,X,settings['inference_batch_size'],device)
            np.testing.assert_allclose(errors,frame.reconstruction_error.to_numpy(),rtol=1e-6,atol=1e-9)
            np.testing.assert_array_equal(predict_anomaly(errors,r['primary_threshold']['value']),frame.prediction.to_numpy())
            np.testing.assert_array_equal(frame.threshold.to_numpy(),np.full(len(frame),r['primary_threshold']['value']))
            actual = evaluate_scores(frame.target_binary.to_numpy(),errors,r['primary_threshold']['value'],False)
            assert_metrics(actual,r[split])
            if split == 'validation':
                threshold_rows = calibrate(errors,frame.target_binary.to_numpy(),settings)
                assert threshold_rows == frozen['thresholds']
                normal_X = np.load(cache/'normal_validation_X.npy',mmap_mode='r')
                np.testing.assert_array_equal(normal_X,X[frame.target_binary.to_numpy()==0])
                assert len(normal_X)==r['selected']['normal_validation_rows']
                del normal_X
            else:
                for alternative in r['threshold_comparison']:
                    assert_metrics(evaluate_scores(frame.target_binary.to_numpy(),errors,alternative['threshold']['value'],False),alternative['test'])
                labels = np.load(cache/'test_y.npy',mmap_mode='r')[:,1]
                benign_ids = sorted(set(m['multiclass_id'] for m in v['label_mapping'].values() if m['binary']==0))
                categories = category_analysis(labels,v['classes']['multiclass'],errors,r['primary_threshold']['value'],benign_ids)
                assert categories == r['category_analysis']
            probe = next(pq.ParquetFile(ROOT/f'data/processed/{dataset}/{split}.parquet').iter_batches(batch_size=32)).to_pandas()
            inference = predict_cleaned(ROOT/r['model_directory'],probe[probe.columns[::-1]],device)
            np.testing.assert_allclose(inference['reconstruction_error'],errors[:len(probe)],rtol=1e-4,atol=1e-7)
            np.testing.assert_array_equal(inference['prediction'],frame.prediction.to_numpy()[:len(probe)])
            del X,errors,frame
        checked.append({'dataset':dataset,'benign_scaler_and_schema_verified':True,
                        'all_cached_rows_checked_against_source':True,'full_validation_and_test_predictions_recomputed':True,
                        'thresholds_recalculated':True,'test_metrics_and_categories_recomputed':True,
                        'reload_inference_verified':True,'test_records':r['test']['n_records']})
        print('VERIFIED',dataset,flush=True)
        results.append(r)
        del model,transformer
    path=ROOT/'notebooks/05_autoencoder_anomaly_detection.ipynb'
    notebook=nbformat.read(path,4)
    cells=[c for c in notebook.cells if c.cell_type=='code']
    assert len(cells)==14 and all(c.execution_count is not None and c.outputs for c in cells)
    errors=[o for c in cells for o in c.outputs if o.output_type=='error']
    pngs=sum('image/png' in o.get('data',{}) for c in cells for o in c.outputs)
    assert not errors and pngs>=30
    assert [c.execution_count for c in cells]==list(range(1,15))
    summary=pd.read_csv(ROOT/'results/anomaly_detection/summary.csv')
    pd.testing.assert_frame_equal(summary,summary_table(results),check_dtype=False,rtol=1e-9)
    output={'audited_utc':datetime.now(timezone.utc).isoformat(),'datasets':checked,'raw_files':sources,
            'week3_preserved_models':len(old_models),'week3_notebook_checksum_verified':True,
            'trained_candidates':sum(len(r['candidates']) for r in results),'selected_models':len(results),
            'notebook_executed_code_cells':len(cells),'notebook_png_outputs':pngs,'notebook_error_outputs':len(errors),
            'notebook_sha256':sha256(path),'summary_rows':len(summary)}
    write_json(ROOT/'results/anomaly_detection/validation.json',output)
    print('AUDIT PASSED',len(checked),'datasets;',pngs,'saved plots;',len(cells),'executed cells',flush=True)
    return output


if __name__=='__main__':
    audit()
