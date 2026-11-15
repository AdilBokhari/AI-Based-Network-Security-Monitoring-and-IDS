"""Author report source; execute afterwards and retain all notebook outputs."""
from pathlib import Path
import nbformat as n

ROOT=Path(__file__).resolve().parents[1]
cells=[]
def markdown(text): cells.append(n.v4.new_markdown_cell(text))
def code(text): cells.append(n.v4.new_code_cell(text))

markdown('''# Week 5: Hybrid IDS and SHAP Explainability
## 1. Introduction
This offline hybrid IDS combines frozen Random Forest, XGBoost and normal-only autoencoder signals, independently for CICIDS2017, CSE-CIC-IDS2018 and UNSW-NB15. Supervised classifiers learn known benign/attack labels; the autoencoder measures how poorly a flow reconstructs under a model of benign training traffic. A reconstruction anomaly is not an attack-category prediction or proof of an unknown attack.

The experiment compares 14 strategy groups: standalone baselines, OR/AND rules, two-model voting with explicit tie policies, soft voting, supervised-ensemble/AE fusion, three-way majority and confidence-aware fusion. Forty-six predeclared configurations are selected using validation binary macro-F1, with declared order breaking ties. Standalone models remain eligible. There is no retraining or resampling, and no test-based parameter revision.

SHAP explains the actual RF/XGBoost outputs, using named features and explicit probability/margin units. It does not automatically explain reconstruction error or the complete hybrid decision. Global explanation samples and local error cases come from validation; background samples come from training. Performance metrics use every intended held-out test row.

All three datasets keep their own schemas, fitted transforms and split memberships. The benchmark tests were reported in earlier weeks; this fixed Week 5 comparison is not a new blind external evaluation. Cross-dataset evaluation and application deployment remain deferred.

This notebook imports reusable modules, runs from a clean kernel, and verifies/resumes matching completed local experiments. Every output remains embedded in this saved report.''')
code('''from pathlib import Path
import sys
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown
ROOT = Path.cwd()
if not (ROOT / 'configs/hybrid_ids.json').exists():
    ROOT = ROOT.parent
assert (ROOT / 'configs/hybrid_ids.json').exists()
sys.path.insert(0, str(ROOT / 'src'))
from models.io import read_json
from hybrid_ids.experiment import run_all
from hybrid_ids import report
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.max_colwidth', None)
plt.rcParams.update({'figure.dpi': 110, 'font.size': 9})
settings = read_json(ROOT / 'configs/hybrid_ids.json')
display(pd.DataFrame([{'setting': k, 'value': str(v)} for k, v in settings.items()]))
display(Markdown('Frozen protocol: `' + settings['protocol'] + '`. Models and original data remain unchanged.'))''')
for title,source in [
    ('2. Artifact and dataset verification','report.artifact_verification(ROOT, settings)'),
    ('3. Hybrid architecture','report.architecture()'),
    ('4. Standalone baseline evaluation','results = run_all(ROOT)\nassert len(results) == 3\nreport.baselines(results)'),
    ('5. Hybrid decision strategies','report.strategies(results)'),
    ('6. Validation-based configuration selection','report.validation_selection(results)'),
    ('7. Final full-test evaluation and prediction accounting','report.final_evaluation(results)'),
    ('8. Confusion matrices and complete classification reports','report.confusion_reports(results)'),
    ('9. Strategy performance, ranking curves, complementarity and timing','report.performance_plots(results)'),
    ('10. SHAP explainability: global, local and error cases','report.shap_explanations(results, settings)'),
    ('11. Consolidated independent benchmark tables','report.consolidated(results)'),
    ('12. Evidence-supported interpretation','report.interpretations(results)'),
    ('13. Conclusion and Week 6 readiness','report.readiness(results)')]:
    markdown('## '+title)
    code(source)
notebook=n.v4.new_notebook(cells=cells,metadata={'kernelspec':{'name':'week5-project','display_name':'Week 5 project environment','language':'python'},
                                               'language_info':{'name':'python'}})
with (ROOT/'notebooks/06_hybrid_ids_and_shap_explainability.ipynb').open('w',encoding='utf-8',newline='\n') as handle:
    n.write(notebook,handle)
print('Built Week 5 report source. Execute from a clean kernel and retain all outputs.')
