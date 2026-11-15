import numpy as np
import pytest
from hybrid_fixture import synthetic_components
from hybrid_ids.pipeline import HybridPipeline
from hybrid_ids.explainability import normalize_shap,explain_model,validation_cases


def test_output_shape_normalization_and_feature_alignment():
    values,base=normalize_shap([np.ones((3,4)),np.zeros((3,4))],[.2,.8],3,4)
    assert values.shape==(3,4,2) and base.shape==(3,2)
    values,base=normalize_shap(np.ones((3,4)),.5,3,4)
    assert values.shape==(3,4,1) and base.shape==(3,1)
    with pytest.raises(ValueError,match='feature axes'):
        normalize_shap(np.ones((3,5)),.5,3,4)


@pytest.mark.parametrize('family,key,task',[('random_forest','rf','binary'),('xgboost','xgb','binary'),
                                        ('random_forest','rf_multiclass','multiclass'),('xgboost','xgb_multiclass','multiclass')])
def test_actual_model_shap_additivity_binary_and_multiclass(tmp_path,family,key,task):
    cfg,frame,y=synthetic_components(tmp_path)
    pipeline=HybridPipeline(tmp_path,cfg)
    X=pipeline.supervised_transformer.transform(frame).astype('float32')
    values,base,target,info=explain_model(pipeline.models[key],X[20:28],X[:10],list(frame.columns),family,task)
    assert values.shape[:2]==(8,20)
    np.testing.assert_allclose(values.sum(axis=1)+base,target,rtol=2e-5,atol=2e-5)
    assert info['feature_names']==list(frame.columns)
    if task=='multiclass': assert values.shape[2]==3
    with pytest.raises(ValueError,match='feature-name'):
        explain_model(pipeline.models[key],X[:4],X[:10],['wrong'],family,task)


def test_validation_local_cases_are_deterministic_and_missing_explicit():
    cases=validation_cases([0,1,0,1],[.1,.9,.9,.1])
    assert cases=={'true_negative':0,'true_positive':1,'false_positive':2,'false_negative':3}
    assert validation_cases([0],[.1])['false_positive'] is None
