"""Separate candidate mappings. Name resemblance is never semantic parity evidence."""

DATASETS = ('cicids2017', 'cse_cic_ids2018', 'unsw_nb15')
CIC_CANDIDATES = {
    'flow_duration': 'duration_us', 'total_fwd_packets': 'forward.packets',
    'total_backward_packets': 'backward.packets', 'total_length_of_fwd_packets': 'forward.payload_bytes',
    'total_length_of_bwd_packets': 'backward.payload_bytes', 'flow_iat_mean': 'iat_us.mean',
    'flow_iat_std': 'iat_us.std_sample', 'flow_iat_max': 'iat_us.max', 'flow_iat_min': 'iat_us.min',
    'init_win_bytes_forward': 'forward.initial_tcp_window', 'init_win_bytes_backward': 'backward.initial_tcp_window',
}
for _direction, _prefix in [('forward', 'fwd'), ('backward', 'bwd')]:
    for _suffix in ['total', 'mean', 'std', 'max', 'min']:
        CIC_CANDIDATES[f'{_prefix}_iat_{_suffix}'] = f'{_direction}.iat_us.'+{'total': 'sum', 'std': 'std_sample'}.get(_suffix, _suffix)
for _flag in ['fin', 'syn', 'rst', 'psh', 'ack', 'urg', 'ece']:
    CIC_CANDIDATES[f'{_flag}_flag_count'] = f'tcp_flags.{_flag}'

CSE_ALIASES = {'tot_fwd_pkts': 'total_fwd_packets', 'tot_bwd_pkts': 'total_backward_packets',
               'totlen_fwd_pkts': 'total_length_of_fwd_packets', 'totlen_bwd_pkts': 'total_length_of_bwd_packets',
               'fwd_iat_tot': 'fwd_iat_total', 'bwd_iat_tot': 'bwd_iat_total',
               'init_fwd_win_byts': 'init_win_bytes_forward', 'init_bwd_win_byts': 'init_win_bytes_backward'}
UNSW_CANDIDATES = {'dur': 'duration_us / 1e6', 'spkts': 'forward.packets', 'dpkts': 'backward.packets',
                   'sbytes': 'forward.ip_bytes', 'dbytes': 'backward.ip_bytes', 'rate': 'packets_per_second',
                   'swin': 'forward.initial_tcp_window', 'dwin': 'backward.initial_tcp_window', 'proto': 'protocol'}


def candidate(dataset, name):
    if dataset == 'cicids2017':
        return CIC_CANDIDATES.get(name)
    if dataset == 'cse_cic_ids2018':
        if name == 'protocol':
            return 'protocol (saved string vocabulary, not automatic numeric substitution)'
        return CIC_CANDIDATES.get(CSE_ALIASES.get(name, name.replace('_flag_cnt', '_flag_count')))
    if dataset == 'unsw_nb15':
        return UNSW_CANDIDATES.get(name)
    raise ValueError('Unsupported dataset')


def compatibility(dataset, schema):
    if dataset not in DATASETS:
        raise ValueError('Unsupported dataset')
    fields = schema['numeric']+schema['categorical']
    rows = [{'name': name, 'type': 'category' if name in schema['categorical'] else 'finite_number',
             'candidate': candidate(dataset, name), 'verified': False,
             'reason': 'Extractor/training semantic parity not established' if candidate(dataset, name) else
                       'No validated header-only reconstruction; no default or imputation supplied'} for name in fields]
    return {'dataset': dataset, 'compatible': False, 'status': 'blocked_feature_parity',
            'required_count': len(fields), 'ordered_required_features': fields, 'features': rows,
            'unsupported_features': [row['name'] for row in rows if row['candidate'] is None],
            'unverified_features': fields,
            'reason': 'Capture-derived input cannot currently satisfy the frozen training contract. No prediction is produced. '
                      'CIC extractor version/unit/bulk/subflow/active semantics are unverified; UNSW also requires application/history features.'}


def adapt(dataset, native_features, schema):
    """Fail closed even when a caller injects familiar model field names into native JSON."""
    report = compatibility(dataset, schema)
    return {'eligible': False, 'features': None, 'reason': report['reason'], 'code': report['status']}
