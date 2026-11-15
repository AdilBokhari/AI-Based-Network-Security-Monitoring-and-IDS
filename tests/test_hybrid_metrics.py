import numpy as np
from sklearn.metrics import roc_auc_score,average_precision_score,f1_score
from hybrid_ids.evaluate import evaluate_strategy
from hybrid_ids.fusion import quick_metrics


def test_ranking_uses_continuous_rule_scores_and_correct_security_rates():
    s={'rf_probability':np.array([.1,.8,.9,.4]),'xgb_probability':np.array([.2,.6,.8,.3]),
       'reconstruction_error':np.array([0.,2.,3.,0.])}
    y=np.array([0,0,1,1])
    r=evaluate_strategy(y,s,1.,{'strategy':'random_forest'})
    assert r['confusion_matrix']==[[1,1],[1,1]]
    assert r['fpr']==.5 and r['fnr']==.5 and r['specificity']==.5
    assert r['roc_auc']==roc_auc_score(y,s['rf_probability'])
    assert r['average_precision']==average_precision_score(y,s['rf_probability'])
    assert r['classification_report']['normal']['support']==2
    q=quick_metrics(y,np.array([0,1,1,0]))
    assert q['macro_f1']==f1_score(y,[0,1,1,0],average='macro')


def test_missing_class_metrics_are_explained():
    s={'rf_probability':np.array([.1,.9]),'xgb_probability':np.array([.1,.9]),'reconstruction_error':np.array([.1,2.])}
    r=evaluate_strategy(np.array([0,0]),s,1.,{'strategy':'rf_or_ae'})
    assert r['roc_auc'] is None and r['average_precision'] is None and r['fnr'] is None
    assert any('unavailable' in note for note in r['metric_notes'])
