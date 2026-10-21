"""Column normalization, numeric validation, and conservative duplicate fingerprints."""
import re
import numpy as np
import pandas as pd

def normalize_columns(columns):
    result = [re.sub(r'[^a-z0-9]+', '_', c.strip().lower()).strip('_') for c in columns]
    if len(result) != len(set(result)):
        raise ValueError('Column normalization collision; explicit schema resolution required')
    return result

def fingerprints(frame):
    """Two order-sensitive 64-bit pandas hashes; version pinned, non-cryptographic."""
    a = pd.util.hash_pandas_object(frame, index=False).to_numpy()
    b = pd.util.hash_pandas_object(frame.iloc[:, ::-1], index=False).to_numpy()
    return pd.Series([f'{x:016x}{y:016x}' for x, y in zip(a, b)], index=frame.index)

def clean_chunk(raw, config):
    frame = raw.copy()
    frame.columns = normalize_columns(frame.columns)
    if config['label_column'] not in frame:
        raise ValueError(f'Missing target {config["label_column"]}')
    stats = {}
    targets = {config['label_column']}
    if config['dataset'] == 'unsw_nb15':
        targets.add('label')
    for col in frame:
        if col in targets:
            continue
        original = frame[col]
        if col in config['categorical']:
            frame[col] = original.astype('string').fillna('__MISSING__')
            stats[col] = {'missing': int(original.isna().sum()), 'categorical': True}
            continue
        numeric = pd.to_numeric(original, errors='coerce').astype('float64')
        finite = np.isfinite(numeric)
        stats[col] = {'missing': int(original.isna().sum()),
                      'conversion_failures': int((numeric.isna() & original.notna()).sum()),
                      'positive_infinity': int(np.isposinf(numeric).sum()),
                      'negative_infinity': int(np.isneginf(numeric).sum()),
                      'negative': int((finite & (numeric < 0)).sum())}
        frame[col] = numeric.where(finite & (numeric >= 0), np.nan)
    return frame, stats
