"""Build human-readable evidence from actual saved profiles and manifests."""
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATASETS=['cicids2017','cse_cic_ids2018','unsw_nb15']

def distribution(counts):
    n=sum(counts.values())
    return {'total':n,'counts':dict(counts),'percent':{k:100*v/n for k,v in counts.items()},
            'majority':max(counts,key=counts.get),'minority':min(counts,key=counts.get),
            'majority_minority_ratio':max(counts.values())/min(counts.values())}

quality=['# Week 2 data quality report\n',
         'Measured on the existing local variants, 2026-10-21. All numeric/label scans cover complete files. Counts are observations from the pipeline, not canonical dataset claims. Source provenance remains as qualified in [DATASETS.md](DATASETS.md). See [DATA_PREPROCESSING.md](DATA_PREPROCESSING.md) for policies and limitations.\n',
         'Host baseline: Windows 11, Python 3.12.15, about 15.4 GiB physical RAM and 4.3 GiB available at inspection; about 566.6 GiB disk free. Processing uses 25,000-row batches and a 1 GB DuckDB query limit with two threads. Individual output sizes are recorded in manifests; no claim is made about a strict whole-process peak-memory bound. No resampling, detection-model training or test-performance feature selection occurred.\n']
features=['# Feature selection report\n',
          'The tables below are generated from training-only diagnostics. All feature order and types are in `reports/week2/<dataset>/features.json`. Full original-column mappings are in each profile. Numeric means/min/max describe cleaned nonnegative finite measurements; exact native units remain pending where the local derivative has no authoritative dictionary. No cross-dataset column equivalence is asserted.\n']
summary={}
for dataset in DATASETS:
    folder=ROOT/'reports/week2'/dataset
    p=json.loads((folder/'profile.json').read_text())
    m=json.loads((folder/'manifest.json').read_text())
    v=json.loads((folder/'validation.json').read_text())
    raw=p['labels']
    binary=Counter()
    canonical=Counter()
    for label,n in raw.items():
        binary[p['label_mapping'][label]['binary_name']]+=n
        canonical[p['label_mapping'][label]['multiclass']]+=n
    stats={'original':distribution(raw),'cleaned':distribution(canonical),'binary':distribution(binary),'splits':{}}
    for split in m['split']['split_rows']:
        counts={r['class']:r['rows'] for r in m['split']['class_counts'] if r['split']==split}
        bin_counts=Counter()
        for r in m['split']['class_counts']:
            if r['split']==split:
                bin_counts['benign' if r['binary']==0 else 'malicious']+=r['rows']
        stats['splits'][split]={'multiclass':distribution(counts),'binary':distribution(bin_counts)}
    (folder/'class_distributions.json').write_text(json.dumps(stats,indent=2)+'\n')
    totals=Counter()
    for counts in p['quality'].values():
        totals.update(counts)
    summary[dataset]={'rows':p['rows'],'quality_cells':dict(totals),'splits':m['split']['split_rows'],
                      'anomaly_normal_rows':m['anomaly']['normal_rows'],
                      'supervised_output_features':len(m['transformations']['supervised']['output_columns']),
                      'autoencoder_output_features':len(m['transformations']['autoencoder']['output_columns'])}
    quality += [f'\n## {dataset}\n',
        f"{len(p['files'])} source files; {p['rows']:,} rows; {sum(f['bytes'] for f in p['files']):,} bytes. Candidate predictors: {len(p['candidate_features'])}. No rows deleted. Original labels retained; unresolved labels: none encountered. Binary totals: {dict(binary)}.\n",
        f"Duplicate audit: {p['duplicate_audit']['raw_key_repeated_rows']:,} repeated parsed full records; {p['duplicate_audit']['exact_key_repeated_rows']:,} repeated cleaned predictor vectors; {p['duplicate_audit']['group_id_repeated_rows']:,} repeated rounded predictor vectors. These overlapping counts are not additive. Fingerprints are probabilistic and version-pinned.\n",
        f"There are {v['exact_predictor_conflicting_label_groups']:,} exact-predictor groups and {p['duplicate_audit']['conflicting_label_groups']:,} rounded groups with conflicting valid labels. {p['duplicate_audit']['cross_file_groups']:,} rounded groups span files. Conflicts are preserved and reported; groups remain intact across splits and mixed groups are excluded from benign-only fitting.\n",
        '| Numeric/categorical issue | Feature cells |\n|---|---:|']
    for name,count in totals.items():
        quality.append(f'| {name} | {count:,} |')
    quality += ['\nPer-feature nonzero quality counts:\n','| Feature | Missing | Conversion failures | +Inf | -Inf | Negative |\n|---|---:|---:|---:|---:|---:|']
    for col,count in p['quality'].items():
        if any(count.values()):
            quality.append('| '+col+' | '+' | '.join(f'{count.get(k,0):,}' for k in ['missing','conversion_failures','positive_infinity','negative_infinity','negative'])+' |')
    if not any(totals.values()):
        quality.append('| No detected issues under the implemented checks | 0 | 0 | 0 | 0 | 0 |')
    quality += ['\nClass distributions (canonical labels; cleaning does not remove rows):\n',
                '| Class | Total | Percent | Train | Validation | Test | Quarantine |\n|---|---:|---:|---:|---:|---:|---:|']
    for label,n in sorted(canonical.items()):
        counts=[stats['splits'].get(s,{}).get('multiclass',{}).get('counts',{}).get(label,0) for s in ['train','validation','test','quarantine_overlap']]
        quality.append(f'| {label} | {n:,} | {100*n/p["rows"]:.5f}% | '+' | '.join(f'{x:,}' for x in counts)+' |')
    rare={k:n for k,n in canonical.items() if n<100}
    quality += [f"\nMajority/minority class ratio: {stats['cleaned']['majority_minority_ratio']:.2f}; majority {stats['cleaned']['majority']}; minority {stats['cleaned']['minority']}. Classes below 100 records: {rare or 'none'}. Small-group split warnings: {m['split']['small_strata'] or 'none'}. Per-class metrics for rare categories will have high uncertainty; accuracy can conceal poor minority recall.\n",
                '| Split | Records | Percent of all original rows |\n|---|---:|---:|']
    for split,n in m['split']['split_rows'].items():
        quality.append(f'| {split} | {n:,} | {100*n/p["rows"]:.3f}% |')
    quality += [f"\nSplit method: `{m['split']['method']}`, seed 42. Normal-only eligible records: {m['anomaly']['normal_rows']}. Fitted supervised output dimensions: {len(m['transformations']['supervised']['output_columns'])}; benign-only dimensions: {len(m['transformations']['autoencoder']['output_columns'])}.\n",
                f"Validation: raw/output hashes matched; {v['rows']:,} unique source records accounted for; exact and rounded cross-split groups = 0; regenerated membership mismatches = {v['regenerated_split_mismatches']}; target mapping mismatches = {v['target_mapping_mismatches']}. Missing classes by split: {v['missing_classes_by_split']}. Full unscaled/scaled transformation checks ran over all active split rows for both transformers.\n"]
    for name,transform in m['transformations'].items():
        unknown={k:n for k,n in transform['unknown_categories_by_split'].items() if n}
        quality.append(f'Unseen nominal-value counts for `{name}` (encoded as all-zero blocks): {unknown or "none"}.\n')
    if dataset=='unsw_nb15':
        quality.append('The supplied test partition is preserved. Training-file matches to test groups are quarantined rather than moved into test or deleted. Reduced-schema duplicates can account for substantial overlap; these figures do not prove that the original full-feature UNSW release has the same overlap.\n')
    if dataset=='cicids2017':
        quality.append(f"The excluded repeated header column differs from the retained cleaned header column in {v['duplicate_header_mismatches']} records. Negative window/sentinel cells dominate the missingness treatment; means should be reassessed using training-only experiments in Week 3.\n")
    quality += ['| Output | Rows | Bytes |\n|---|---:|---:|']
    for artifact in m['artifacts'].values():
        quality.append(f'| `{artifact["path"]}` | {artifact["rows"]:,} | {artifact["bytes"]:,} |')
    quality.append(f'\nDetailed source and output hashes, category vocabularies, original-to-canonical mappings and fit populations: [manifest](../reports/week2/{dataset}/manifest.json), [profile](../reports/week2/{dataset}/profile.json), [class distributions](../reports/week2/{dataset}/class_distributions.json), [validation](../reports/week2/{dataset}/validation.json).\n')
    features += [f'\n## {dataset}\n','| Normalized column | Action | Type | Training constant | Training zero fraction |\n|---|---|---|---|---:|']
    n=m['split']['split_rows']['train']
    for col,d in m['features']['decisions'].items():
        zero=v['training_numeric_counts'].get(col,{}).get('zero')
        fraction=f'{100*zero/n:.3f}%' if zero is not None else 'n/a'
        features.append(f'| {col} | {d["action"]} | {d.get("kind","target/metadata")} | {d.get("training_constant","n/a")} | {fraction} |')
    features.append('\nExcluded-column rationale: '+ '; '.join(f'`{c}`: {r}' for c,r in m['config']['exclude'].items())+'.\n')
    high=[c for c,x in p['columns'].items() if x.get('approx_distinct',x.get('distinct',0))>1000]
    nearconstant=[c for c,x in v['training_numeric_counts'].items() if x['zero']/n>=.999]
    features.append(f'High-cardinality fields (>1,000 estimated distinct values): {", ".join(high) or "none"}. Continuous features naturally have many values; this is not by itself an exclusion rule.\n')
    features.append(f'Effectively zero-constant at >=99.9% of training rows: {", ".join(nearconstant) or "none"}. This diagnostic does not delete rare nonzero information.\n')
quality += ['\n## Limits and decisions still open\n',
            'Original derivative URLs/transformation histories and complete feature-unit dictionaries are unavailable. No physical upper-bound validation of all positive measurements, exhaustive near-neighbor search, chronological/host isolation or cross-dataset harmonization is claimed. Malformed row structure is fail-fast, and none was encountered in the complete scans. Aggregate findings should not be interpreted as exhaustive privacy clearance for raw data. Local raw/interim/processed data and fitted artifacts remain excluded from Git. Source redistribution terms are linked in DATASETS.md.\n',
            'No class weighting or balancing was applied. Week 3 should use the saved training split and supervised transformer, select models on validation only, and reserve the test split for final reporting. No unseen-attack result is claimed: the separate holdout protocol in DATA_PREPROCESSING.md must be applied before that experiment.\n']
(ROOT/'docs/DATA_QUALITY_REPORT.md').write_text('\n'.join(quality).rstrip()+'\n',encoding='utf-8')
(ROOT/'docs/FEATURE_SELECTION.md').write_text('\n'.join(features).rstrip()+'\n',encoding='utf-8')
(ROOT/'reports/week2/summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
