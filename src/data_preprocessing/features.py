"""Training-only feature diagnostics; no label or test-performance selection."""
def feature_decisions(con, profile, config):
    numeric = [c for c in profile['candidate_features'] if c not in config['categorical']]
    categoricals = [c for c in profile['candidate_features'] if c in config['categorical']]
    decisions = {}
    # Aggregate all numeric columns together so the grouped join is scanned once.
    expressions=[]
    for col in numeric:
        expressions.extend([f'min("{col}")',f'max("{col}")',f'count(*)-count("{col}")'])
    numeric_stats=con.execute('SELECT '+','.join(expressions)+" FROM assigned WHERE split='train'").fetchone()
    for index,col in enumerate(numeric):
        lo,hi,missing = numeric_stats[index*3:index*3+3]
        decisions[col] = {'action':'retain','kind':'numeric','training_min':lo,'training_max':hi,
                          'training_missing':missing,'training_constant':lo==hi,
                          'reason':'Flow statistic; retain constants to keep grouping feature contract fixed; scaler uses unit scale for zero variance'}
    for col in categoricals:
        values = con.execute(f'''SELECT "{col}",count(*) FROM assigned WHERE split='train' GROUP BY "{col}" ORDER BY 2 DESC''').fetchall()
        decisions[col] = {'action':'one_hot','kind':'categorical','training_counts':dict(values),
                          'training_constant':len(values)<=1,'reason':'Nominal category; integer magnitudes would be misleading'}
    for col, reason in config['exclude'].items():
        decisions[col] = {'action':'exclude','reason':reason}
    decisions[config['label_column']] = {'action':'target_only','reason':'Never used as predictor'}
    return {'numeric':numeric,'categorical':categoricals,'ordered_features':numeric+categoricals,'decisions':decisions}
