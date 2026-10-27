import numpy as np
import pytest
from sklearn.datasets import make_classification
from models.save_models import load_model, save_model
from models.train import fit_model


@pytest.mark.parametrize('family', ['random_forest', 'xgboost'])
def test_roundtrip_schema_mapping_and_corruption(tmp_path, family):
    X, y = make_classification(n_samples=60, n_features=4, n_redundant=0, random_state=4)
    X = X.astype('float32')
    config = {'n_estimators': 3, 'max_depth': 2}
    if family == 'xgboost':
        config['max_bin'] = 16
    model, _ = fit_model(family, config, 'balanced', X, y, 2, 42, 1, tmp_path/'cache')
    metadata = {'family': family, 'feature_names': ['a', 'b', 'c', 'd'], 'class_names': ['normal', 'attack']}
    stored = save_model(model, tmp_path/'model', family, metadata, X)
    reloaded, _ = load_model(tmp_path/'model', metadata['feature_names'], metadata['class_names'])
    np.testing.assert_allclose(model.predict_proba(X), reloaded.predict_proba(X))
    with pytest.raises(ValueError, match='Feature order'):
        load_model(tmp_path/'model', ['b', 'a', 'c', 'd'])
    with pytest.raises(ValueError, match='Target mapping'):
        load_model(tmp_path/'model', class_names=['attack', 'normal'])
    with open(tmp_path/'model'/stored['model_file'], 'ab') as handle:
        handle.write(b'corrupt')
    with pytest.raises(ValueError, match='checksum'):
        load_model(tmp_path/'model')
