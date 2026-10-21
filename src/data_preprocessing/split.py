"""Deterministic grouped splits and original-partition quarantine."""
import math

def allocation(n, train_fraction=0.70):
    """Group quotas, reserving validation/test when at least three groups exist."""
    if n < 3:
        return n, 0, 0
    train = max(1, min(n-2, math.floor(n*train_fraction)))
    validation = max(1, (n-train)//2)
    return train, validation, n-train-validation

def assign_groups(con, config):
    con.execute('''CREATE TABLE groups AS SELECT group_id, min(target_multiclass) AS stratum,
        count(*) AS rows, count(DISTINCT target_multiclass) AS labels,
        max(target_binary) AS has_attack,
        bool_or(original_partition='test') AS original_test
        FROM records GROUP BY group_id''')
    unsw = config['dataset']=='unsw_nb15'
    train_fraction = 0.80 if unsw else config['split_proportions'][0]
    # Integer quotas are group based, not promises of exact row percentages.
    subset = 'WHERE NOT original_test' if unsw else ''
    con.execute(f'''CREATE TABLE ranked AS SELECT *,
        row_number() OVER(PARTITION BY stratum ORDER BY md5(group_id || ':{config['seed']}'), group_id) AS r,
        count(*) OVER(PARTITION BY stratum) AS n FROM groups {subset}''')
    if unsw:
        con.execute(f'''CREATE TABLE assignments AS
            SELECT group_id, has_attack,
              CASE WHEN n<2 OR r<=greatest(1,least(n-1,floor(n*{train_fraction}))) THEN 'train' ELSE 'validation' END AS split
            FROM ranked UNION ALL SELECT group_id,has_attack,'test' FROM groups WHERE original_test''')
    else:
        con.execute(f'''CREATE TABLE assignments AS WITH quotas AS (
            SELECT *, greatest(1,least(n-2,floor(n*{train_fraction}))) AS nt FROM ranked)
            SELECT group_id,has_attack,CASE WHEN n<3 OR r<=nt THEN 'train'
              WHEN r<=nt+greatest(1,floor((n-nt)/2)) THEN 'validation' ELSE 'test' END AS split FROM quotas''')
    con.execute('''CREATE VIEW assigned AS SELECT r.*, a.has_attack AS group_has_attack,
        CASE WHEN a.split='test' AND r.original_partition='train' AND ''' + ('true' if unsw else 'false') + '''
        THEN 'quarantine_overlap' ELSE a.split END AS split
        FROM records r JOIN assignments a USING(group_id)''')
    return {'method':config['split_method'], 'seed':config['seed'],
            'requested_group_proportions': [0.8,0.2] if unsw else config['split_proportions'],
            'small_strata': [dict(zip(['class','groups'],row)) for row in con.execute(
                'SELECT stratum,count(*) FROM ranked GROUP BY stratum HAVING count(*)<'+('2' if unsw else '3')).fetchall()],
            'mixed_label_groups':con.execute('SELECT count(*) FROM groups WHERE labels>1').fetchone()[0],
            'overlap_quarantine_rows':con.execute("SELECT count(*) FROM assigned WHERE split='quarantine_overlap'").fetchone()[0]}
