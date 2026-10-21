"""Regenerate compact, output-free exploration notebooks backed by saved reports."""
from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
setup='''from pathlib import Path
import json, sys
import pandas as pd
import matplotlib.pyplot as plt
ROOT = Path.cwd() if (Path.cwd() / 'configs').exists() else Path.cwd().parent
sys.path.insert(0, str(ROOT / 'src'))
DATASETS = ['cicids2017', 'cse_cic_ids2018', 'unsw_nb15']
profiles = {d: json.loads((ROOT / 'reports/week2' / d / 'profile.json').read_text()) for d in DATASETS}
manifests = {d: json.loads((ROOT / 'reports/week2' / d / 'manifest.json').read_text()) for d in DATASETS}
'''

def write(name,title,cells):
    notebook=nbf.v4.new_notebook(cells=[nbf.v4.new_markdown_cell(title),nbf.v4.new_code_cell(setup)]+[
        nbf.v4.new_markdown_cell(text) if kind=='md' else nbf.v4.new_code_cell(text) for kind,text in cells])
    notebook.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}
    nbf.write(notebook,ROOT/'notebooks'/name)

write('01_dataset_profiling.ipynb','# Full-dataset overview\nReports summarize full scans. No raw record content is printed.',[
('code',"pd.DataFrame([{'dataset':d,'rows':p['rows'],'files':len(p['files']),'predictors':len(p['candidate_features']),'GiB':sum(f['bytes'] for f in p['files'])/2**30} for d,p in profiles.items()])"),
('code',"dataset = 'cicids2017'\npd.DataFrame(profiles[dataset]['schema_by_file']).dropna(how='all')"),
('code',"fig, axes = plt.subplots(1,3,figsize=(18,6))\nfor ax,(d,p) in zip(axes,profiles.items()):\n    pd.Series(p['labels']).sort_values().plot.barh(ax=ax,logx=True,title=d)\n    ax.set_xlabel('Records (log scale)')\nfig.tight_layout()\nplt.show()"),
('code',"pd.DataFrame({d:p['duplicate_audit'] for d,p in profiles.items()})"),
('md','Counts refer to these local variants. Duplicate fingerprints preserve observations; they do not establish repeated packets. CIC2018 lacks capture-day metadata, and the UNSW derivative has only 36 columns. Review provenance before cross-dataset comparisons.')])

write('02_data_cleaning.ipynb','# Cleaning evidence and reusable functions',[
('code',"dataset = 'cicids2017'\nquality = pd.DataFrame(profiles[dataset]['quality']).T.fillna(0)\nquality.loc[quality.sum(axis=1)>0]"),
('code',"quality.sum().plot.bar(title='CICIDS2017 feature-cell quality findings',logy=True,figsize=(9,4))\nplt.tight_layout()\nplt.show()"),
('code',"from data_preprocessing.clean import clean_chunk\nfrom data_preprocessing.config import load_config\nexample = pd.DataFrame({'Flow Duration':[2,None,float('inf'),-1,'bad'],'Label':['BENIGN']*5})\ncleaned, counts = clean_chunk(example, load_config('cicids2017'))\nprint(counts)\ncleaned  # synthetic rows only"),
('code',"pd.DataFrame({d:m['row_accounting'] for d,m in manifests.items()})"),
('md','Invalid numeric measurements become missing, then use a training-fitted mean. No rows are deleted, no classes are balanced, and targets remain untouched. Negative window values may be unavailable-value sentinels; retaining them as magnitudes would be misleading. Mean imputation is a documented baseline, not an optimized choice. UNSW overlap quarantine preserves records outside fitting.')])

write('03_feature_and_label_analysis.ipynb','# Features, labels, splits and Week 3 loading',[
('code',"dataset = 'cicids2017'\nm = manifests[dataset]\npd.DataFrame(m['features']['decisions']).T"),
('code',"pd.DataFrame(m['label_mapping']).T"),
('code',"counts = pd.DataFrame(m['split']['class_counts'])\ntable = counts.pivot(index='class',columns='split',values='rows').fillna(0)\ndisplay(table)\ntable.plot.barh(stacked=True,figsize=(11,7))\nplt.xlabel('Records')\nplt.tight_layout()\nplt.show()"),
('code',"pd.DataFrame({d:m['anomaly']['normal_rows'] for d,m in manifests.items()})"),
('code',"import joblib\nfrom data_preprocessing.transform import read_batches\ntransformer = joblib.load(ROOT / m['transformations']['supervised']['path'])\nbatch = next(read_batches(ROOT / m['artifacts']['train']['path'], batch_size=128))\nX = transformer.transform(batch, scaled=False)\ny = batch['target_binary'].to_numpy()\nprint('Predictor/target shapes:', X.shape, y.shape)\nassert 'target_binary' not in transformer.output_columns_"),
('md','Only trusted local joblib files should be loaded. For autoencoders use the separate benign-only transformer and the selector `target_binary == 0 and group_has_attack == 0`. Current splits are within-benchmark known-class evaluation. The documented category-holdout experiment requires excluding the full held-out category from supervised training/validation and refitting its preprocessing; it is not implemented or claimed here.')])
print('Three functional exploration notebooks generated.')
