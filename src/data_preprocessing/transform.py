"""Streaming training-only imputation, nominal encoding and optional scaling."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.preprocessing import OneHotEncoder, StandardScaler

def read_batches(path, batch_size=25000, benign_only=False):
    for batch in pq.ParquetFile(path).iter_batches(batch_size=batch_size):
        frame=batch.to_pandas()
        if benign_only:
            frame=frame[(frame.target_binary==0) & (frame.group_has_attack==0)]
        if len(frame):
            yield frame

class FlowTransformer:
    """Artifact must be loaded only from trusted local sources (joblib/pickle)."""
    def __init__(self, numeric, categorical):
        self.numeric=list(numeric)
        self.categorical=list(categorical)
        forbidden={'label','attack_cat','target_binary','target_multiclass','target_multiclass_id','original_label'}
        if forbidden.intersection(numeric+categorical):
            raise ValueError('Target column cannot be a predictor')

    def fit(self, batch_factory):
        sums=np.zeros(len(self.numeric)); counts=np.zeros(len(self.numeric),dtype=np.int64)
        cats={c:set() for c in self.categorical}
        self.fit_rows_=0
        for frame in batch_factory():
            if 'split' in frame and not frame['split'].eq('train').all():
                raise ValueError('Fitting is restricted to training records; validation/test/quarantine are transform-only')
            x=frame[self.numeric].to_numpy(dtype=float)
            if np.isinf(x).any():
                raise ValueError('Clean infinite values before fitting')
            sums += np.nansum(x,axis=0); counts += np.isfinite(x).sum(axis=0)
            self.fit_rows_ += len(frame)
            for c in cats:
                cats[c].update(frame[c].fillna('__MISSING__').astype(str))
                if len(cats[c])>1000:
                    raise ValueError(f'Unexpected high cardinality in {c}; review encoding before proceeding')
        if not self.fit_rows_:
            raise ValueError('No training records available')
        self.means_=np.divide(sums,counts,out=np.zeros_like(sums),where=counts>0)
        self.empty_numeric_=[c for c,n in zip(self.numeric,counts) if n==0]
        self.categories_={c:sorted(v) for c,v in cats.items()}
        self.encoder_=None
        if self.categorical:
            self.encoder_=OneHotEncoder(categories=[self.categories_[c] for c in self.categorical],
                                       handle_unknown='ignore', sparse_output=False, dtype=np.float64)
            self.encoder_.fit(pd.DataFrame({c:[self.categories_[c][0]] for c in self.categorical}))
        self.scaler_=StandardScaler()
        for frame in batch_factory():
            self.scaler_.partial_fit(self._numeric(frame))
        self.output_columns_=self.numeric+(list(self.encoder_.get_feature_names_out(self.categorical)) if self.encoder_ else [])
        return self

    def _numeric(self, frame):
        x=frame[self.numeric].to_numpy(dtype=float,copy=True)
        if np.isinf(x).any():
            raise ValueError('Input contains infinity; run the cleaning contract first')
        return np.where(np.isnan(x),self.means_,x)

    def transform(self, frame, scaled=False):
        missing=set(self.numeric+self.categorical)-set(frame.columns)
        if missing:
            raise ValueError(f'Missing feature columns: {sorted(missing)}')
        x=self._numeric(frame)
        if scaled:
            x=self.scaler_.transform(x)
        if self.encoder_:
            encoded=self.encoder_.transform(frame[self.categorical].fillna('__MISSING__').astype(str))
            x=np.concatenate([x,encoded],axis=1)
        if not np.isfinite(x).all():
            raise ValueError('Transformation produced nonfinite values')
        return x

    def save(self, path):
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        joblib.dump(self,path)
