"""Full-population tree fitting, bounded CPU parallelism, training-only weights."""
from pathlib import Path
from time import perf_counter

import numpy as np
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier


def training_weights(y, k):
    counts = np.bincount(np.asarray(y, dtype=int), minlength=k)
    if (counts == 0).any():
        raise ValueError('Every mapped class must occur in training')
    return len(y) / (k * counts.astype(float))


def assert_training_split(split):
    if split != 'train':
        raise ValueError('Fitting may use only the train split')


class ArrayIterator(xgb.DataIter):
    def __init__(self, X, y, weights, cache_prefix, batch_size):
        self.X, self.y, self.weights = X, y, weights
        self.batch_size = batch_size
        self.offset = 0
        super().__init__(cache_prefix=str(cache_prefix), release_data=True)

    def reset(self):
        self.offset = 0

    def next(self, input_data):
        if self.offset >= len(self.y):
            return False
        end = min(self.offset + self.batch_size, len(self.y))
        target = np.asarray(self.y[self.offset:end], dtype=np.int32)
        weight = None if self.weights is None else self.weights[target]
        input_data(data=np.array(self.X[self.offset:end], dtype='float32', copy=True),
                   label=target, weight=weight)
        self.offset = end
        return True


class NativeXGBoost:
    """Small probability-prediction adapter around native external-memory Booster."""
    def __init__(self, booster, k, n_features):
        self.booster = booster
        self.classes_ = np.arange(k)
        self.n_features_in_ = n_features

    def predict_proba(self, X):
        if X.shape[1] != self.n_features_in_:
            raise ValueError('Feature count mismatch')
        p = self.booster.inplace_predict(np.asarray(X, dtype='float32'))
        if len(self.classes_) == 2:
            return np.column_stack([1-p, p])
        return p

    @property
    def feature_importances_(self):
        gain = self.booster.get_score(importance_type='gain')
        values = np.array([gain.get(f'f{i}', 0) for i in range(self.n_features_in_)])
        return values / values.sum() if values.sum() else values


def fit_model(family, config, weighting, X, y, k, seed, threads, cache_dir,
              split='train', xgb_batch_size=250000):
    assert_training_split(split)
    if weighting not in ['unweighted', 'balanced']:
        raise ValueError('Unsupported weighting strategy')
    weights = training_weights(y, k) if weighting == 'balanced' else None
    if not np.array_equal(np.unique(y), np.arange(k)):
        raise ValueError('Training targets must match the complete saved mapping')
    started = perf_counter()
    matrix_seconds = 0.0
    if family == 'random_forest':
        model = RandomForestClassifier(**config, random_state=seed, n_jobs=threads,
                                       class_weight='balanced' if weights is not None else None)
        model.fit(X, y)
    elif family == 'xgboost':
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        iterator = ArrayIterator(X, y, weights, Path(cache_dir) / 'quantile', xgb_batch_size)
        matrix = xgb.ExtMemQuantileDMatrix(iterator, max_bin=config['max_bin'], nthread=threads)
        matrix_seconds = perf_counter()-started
        params = {key: value for key, value in config.items() if key != 'n_estimators'}
        params.update({'objective': 'binary:logistic' if k == 2 else 'multi:softprob',
                       'tree_method': 'hist', 'device': 'cpu', 'seed': seed, 'nthread': threads,
                       'verbosity': 0})
        if k > 2:
            params['num_class'] = k
        booster = xgb.train(params, matrix, num_boost_round=config['n_estimators'])
        model = NativeXGBoost(booster, k, X.shape[1])
        del matrix, iterator
    else:
        raise ValueError(f'Unknown model family: {family}')
    return model, {'training_seconds': perf_counter()-started, 'matrix_construction_seconds': matrix_seconds,
                   'class_weights': None if weights is None else weights.tolist(),
                   'weighting_mechanism': ('none' if weights is None else
                                           'RF class_weight=balanced' if family == 'random_forest' else
                                           'per-record training weights N/(K*n_class), valid for binary and multiclass')}
