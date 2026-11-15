from pathlib import Path
import numpy as np
import pytest
from models.io import read_json
from hybrid_ids.fusion import decision,select_configurations


def signals():
    return {'rf_probability':np.array([.1,.9,.7,.3]),'xgb_probability':np.array([.2,.8,.4,.6]),
            'reconstruction_error':np.array([.1,2.,.5,2.])}


@pytest.mark.parametrize('name,expected',[
    ('random_forest',[0,1,1,0]),('xgboost',[0,1,0,1]),('autoencoder',[0,1,0,1]),
    ('rf_or_ae',[0,1,1,1]),('rf_and_ae',[0,1,0,0]),('xgb_or_ae',[0,1,0,1]),
    ('xgb_and_ae',[0,1,0,1]),('vote_tie_benign',[0,1,0,0]),('vote_tie_alert',[0,1,1,1]),
    ('majority_three',[0,1,0,1])])
def test_truth_tables(name,expected):
    np.testing.assert_array_equal(decision(signals(),1.,{'strategy':name})['prediction'],expected)


def test_soft_and_confidence_continuous_scores():
    s={'rf_probability':np.array([.8]),'xgb_probability':np.array([.4]),'reconstruction_error':np.array([3.])}
    r=decision(s,1.,{'strategy':'confidence_aware','rf_weight':.5,'anomaly_weight':.2,'boundary':.65})
    np.testing.assert_allclose(r['score'],[.63])
    assert r['prediction'][0]==0 and 'not a probability' in r['score_semantics']
    assert decision(s,1.,{'strategy':'soft_vote','rf_weight':.5})['prediction'][0]==1
    assert decision(s,1.,{'strategy':'soft_and_ae','rf_weight':.5})['prediction'][0]==1
    assert decision(s,1.,{'strategy':'soft_or_ae','rf_weight':.5})['prediction'][0]==1


def test_strict_saved_threshold_ties():
    s={'rf_probability':np.array([.5]),'xgb_probability':np.array([.5]),'reconstruction_error':np.array([1.])}
    for name in ['random_forest','xgboost','autoencoder','rf_or_ae','majority_three','vote_tie_alert']:
        assert decision(s,1.,{'strategy':name})['prediction'][0]==0


@pytest.mark.parametrize('change', ['nan','bad_probability','bad_error','zero_threshold','unknown'])
def test_invalid_signals_fail(change):
    s=signals()
    threshold=1.
    name='rf_or_ae'
    if change=='nan': s['rf_probability'][0]=np.nan
    if change=='bad_probability': s['xgb_probability'][0]=2.
    if change=='bad_error': s['reconstruction_error'][0]=-1.
    if change=='zero_threshold': threshold=0.
    if change=='unknown': name='unregistered_rule'
    with pytest.raises(ValueError):
        decision(s,threshold,{'strategy':name})


def test_validation_selection_reproducible_and_tie_break():
    cfg=read_json(Path(__file__).parents[1]/'configs/hybrid_ids.json')
    s={'rf_probability':np.array([.1,.9]),'xgb_probability':np.array([.1,.9]),'reconstruction_error':np.array([.1,10.])}
    a=select_configurations(s,1.,np.array([0,1]),cfg)
    b=select_configurations(s,1.,np.array([0,1]),cfg)
    assert a==b and a['selected']['configuration']=={'strategy':'random_forest'}
    assert len(a['winners'])==14 and len(a['candidates'])==46
    assert a['test_used_for_selection'] is False
    with pytest.raises(ValueError,match='validation'):
        select_configurations(s,1.,np.array([0,1]),cfg,split='test')
