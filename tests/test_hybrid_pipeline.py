import copy
import numpy as np
import pytest
from hybrid_fixture import synthetic_components
from hybrid_ids.pipeline import HybridPipeline


def test_real_components_order_preprocessing_reload_and_timing(tmp_path):
    cfg,frame,y=synthetic_components(tmp_path)
    pipeline=HybridPipeline(tmp_path,cfg)
    output=pipeline.predict(frame.iloc[:20])
    assert output['rf_probability'].shape==(20,)
    assert output['xgb_probability'].shape==(20,)
    assert output['reconstruction_error'].shape==(20,)
    assert output['rf_multiclass_probabilities'].shape==(20,3)
    assert output['xgb_multiclass_probabilities'].shape==(20,3)
    assert np.isfinite(output['reconstruction_error']).all()
    assert output['timing']['complete_pipeline_seconds']>0
    reordered=pipeline.predict(frame.iloc[:20,::-1].assign(target_binary=99,original_label='ignored'))
    np.testing.assert_array_equal(output['prediction'],reordered['prediction'])
    np.testing.assert_allclose(output['reconstruction_error'],reordered['reconstruction_error'])
    pipeline.save(tmp_path/'hybrid')
    assert sorted(p.name for p in (tmp_path/'hybrid').iterdir())==['configuration.json']
    loaded=HybridPipeline.load(tmp_path,tmp_path/'hybrid')
    restored=loaded.predict(frame.iloc[:20])
    np.testing.assert_array_equal(restored['prediction'],output['prediction'])
    np.testing.assert_allclose(restored['score'],output['score'])
    np.testing.assert_array_equal(restored['rf_multiclass_category'],output['rf_multiclass_category'])
    assert loaded.normal_transformer.fit_rows_<loaded.supervised_transformer.fit_rows_
    with pytest.raises(ValueError,match='Missing feature'):
        loaded.predict(frame.drop(columns=['f0']))


def test_missing_incompatible_or_changed_components(tmp_path):
    cfg,frame,y=synthetic_components(tmp_path)
    incompatible=copy.deepcopy(cfg)
    incompatible['components']['rf']['feature_names'].reverse()
    with pytest.raises(ValueError,match='Feature order'):
        HybridPipeline(tmp_path,incompatible)
    missing=copy.deepcopy(cfg)
    missing['components']['xgb']['directory']='missing'
    with pytest.raises(FileNotFoundError):
        HybridPipeline(tmp_path,missing)
    metadata=tmp_path/cfg['components']['rf']['directory']/'metadata.json'
    metadata.write_text(metadata.read_text()+' ')
    with pytest.raises(ValueError,match='metadata changed'):
        HybridPipeline(tmp_path,cfg)
