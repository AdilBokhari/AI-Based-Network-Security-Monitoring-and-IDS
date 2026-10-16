"""Import checks and small numerical compatibility checks, not IDS training."""
import importlib
import sys
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
import shap

assert sys.version_info[:2] == (3, 12), 'Validated runtime is Python 3.12'
for name in ['numpy','pandas','scipy','sklearn','xgboost','shap','pyarrow','pytest','pypdf','pymupdf']:
    module = importlib.import_module(name)
    print(name, getattr(module, '__version__', 'import OK'))
x = np.array([[0,0],[0,1],[1,0],[1,1]], dtype=float)
y = np.array([0,0,1,1])
for model in [RandomForestClassifier(n_estimators=2, random_state=42), XGBClassifier(n_estimators=2, max_depth=1, n_jobs=1)]:
    model.fit(x,y)
    assert model.predict(x).shape == (4,)
    assert np.isfinite(np.asarray(shap.TreeExplainer(model)(x).values)).all()
print('Imports, estimator execution, and SHAP compatibility passed.')
