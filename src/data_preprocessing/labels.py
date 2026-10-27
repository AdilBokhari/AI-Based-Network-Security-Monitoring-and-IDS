"""Explicit allowlists: unknown labels stop preparation, never become benign."""
from collections import Counter
import numpy as np

def mapping(config):
    canonical = sorted({config['aliases'].get(x, x) for x in config['labels']})
    ids = {label: i for i, label in enumerate(canonical)}
    return {raw: {'binary': int(raw != config['benign']),
                  'binary_name': 'benign' if raw == config['benign'] else 'malicious',
                  'multiclass': config['aliases'].get(raw, raw),
                  'multiclass_id': ids[config['aliases'].get(raw, raw)]}
            for raw in config['labels']}

def encode_labels(values, config, original_binary=None):
    maps = mapping(config)
    unknown = Counter(str(x) for x in values if x not in maps)
    if unknown:
        raise ValueError(f'Unresolved labels: {dict(unknown)}. Mapping stopped; review source documentation.')
    binary = values.map(lambda x: maps[x]['binary']).astype('int8')
    if original_binary is not None:
        import pandas as pd
        numeric = pd.to_numeric(original_binary, errors='coerce')
        if numeric.isna().any() or not np.array_equal(numeric.to_numpy(), binary.to_numpy()):
            raise ValueError('Original UNSW binary labels disagree with category labels')
    return binary, values.map(lambda x: maps[x]['multiclass']), values.map(lambda x: maps[x]['multiclass_id']).astype('int16')
