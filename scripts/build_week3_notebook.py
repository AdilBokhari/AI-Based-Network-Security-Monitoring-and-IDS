"""Create the Week 3 report notebook; execution is a separate explicit command."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
cells = []
def md(text):
    cells.append(nbf.v4.new_markdown_cell(text))
def code(text):
    cells.append(nbf.v4.new_code_cell(text))

md('''# Week 3: Supervised model training and evaluation

## 1. Introduction and experiment design

This project classifies benign network flows and known attack categories independently in **CICIDS2017**
(primary benchmark), **CSE-CIC-IDS2018** (separate large benchmark), and **UNSW-NB15** (separate protocol-rich benchmark).
There is no cross-dataset training or evaluation. Every dataset supports binary and multiclass targets verified
against Week 2 mappings. Random Forest averages independently randomized decision trees; XGBoost sequentially
fits gradient-boosted trees to classification loss. Both can model nonlinear flow patterns.

Training uses only the existing training split and saved training-fitted imputation/encoding. Validation macro-F1
selects two capacity levels per family crossed with unweighted/balanced training. The four winners per dataset/task
are locked before test scoring. Their highest validation macro-F1 defines the recommendation. Test metrics do not
change search spaces, model selection, thresholds or mappings. No resampling, bootstrap, row subsampling, early
stopping or train+validation refit is used. Seeds, resources, all attempted configurations and timings are recorded.

Accuracy is correct predictions / all records. Precision is TP/(TP+FP), recall/detection rate TP/(TP+FN), and
F1 their harmonic mean. Binary metrics use malicious=1. Macro averages weight classes equally; weighted averages
use evaluation support. FPR=FP/(FP+TN), specificity=TN/(TN+FP), each one-vs-rest for multiclass. Multiclass macro
FPR is the arithmetic mean of class OvR FPRs. Balanced accuracy averages recalls of observed classes. MCC and
Cohen's kappa summarize agreement beyond raw accuracy. ROC-AUC uses probabilities, not hard labels. Multiclass
ROC-AUC and AP use OvR macro and support-weighted averages in saved class order. AP is stepwise average precision,
not trapezoidal PR area. Undefined FPR/AUC/AP appear as null with reasons; zero-denominator precision/recall/F1 use 0.

Inference measurements report the median of three full-test batched probability-scoring runs after warmup.
Input loading, transformation, memory-map copies and training are excluded. Total time, time per record,
throughput, record count and repeat times are displayed. This is a host-specific batch benchmark.

Run from the project root or `notebooks/`, with the existing `.venv` kernel. On a fresh run the reusable runner
trains all experiments; on a verified completed run it reloads checksummed models and recorded evaluations.
This execution intentionally resumes the completed full-data run; cached evaluations retain the predictions-derived
metrics from that run. Set up the original Week 2 outputs first; see `docs/MODEL_TRAINING.md`.
''')
code('''from pathlib import Path
import sys
ROOT = Path.cwd().resolve()
if not (ROOT / 'configs/supervised.json').exists():
    ROOT = ROOT.parent
assert (ROOT / 'configs/supervised.json').exists(), "Run from project root or notebooks/"
sys.path.insert(0, str(ROOT / 'src'))
from IPython.display import display, Markdown
import pandas as pd
import matplotlib.pyplot as plt
from models.io import read_json
from models.experiment import run_all
from models import report
settings = read_json(ROOT / 'configs/supervised.json')
plt.rcParams.update({'figure.dpi': 110, 'font.size': 10})
display(Markdown('**Fixed experiment plan:** full prepared splits, 48 candidate fits, 24 selected family/weighting models; seed 42, two CPU threads.'))
display(pd.DataFrame([{'dataset': d, 'tasks': ', '.join(settings['tasks'])} for d in settings['datasets']]))
''')
md('''## 2. Dataset and split verification

Before fitting or reusing a model, the runner checks current split and preprocessor SHA-256 values against Week 2,
scans every label and split membership, checks finite transformed inputs and the saved feature order, and verifies
each class occurs in every active split. Matching file hashes tie these files to Week 2's independent exhaustive
group-isolation validation. Invalid or unresolved targets stop the affected experiment; no inferred mapping is used.
The call below is resumable and can perform training on a fresh environment. Its outputs record whether work was
trained or reused. Subsequent cells present the verified full-data results.
''')
code('''results = run_all(ROOT)
assert len(results) == 24
report.show_verification(ROOT, settings['datasets'])
display(read_json(ROOT / 'results/model_evaluation/environment.json'))
''')
md('''## 3. Model training

Reusable modules under `src/models` perform all fitting. The tables below contain actual selected fits, training-only
weights, row counts and full-training diagnostics. RF uses `class_weight="balanced"`; XGBoost uses per-record
weights N/(K*n_class) for both task types. No binary-only weighting parameter is used for multiclass.
Float32 memory maps and XGBoost CPU external-memory histogram matrices bound memory; datasets run sequentially.
The small 12/20-tree RF and 16/24-round XGBoost budgets deliberately limit compute, and are baseline capacity levels.
''')
code('''report.table(pd.DataFrame([{'dataset': e['dataset'], 'task': e['task'], 'model': e['family'],
    'weighting': e['weighting'], 'fit_seconds': e['selected']['training_seconds'],
    'matrix_seconds_included_in_fit': e['selected']['matrix_construction_seconds'],
    'training_records': e['training']['n_records'], 'training_macro_f1': e['training']['macro_f1'],
    'class_weights': e['selected']['class_weights'], 'mechanism': e['selected']['weighting_mechanism'],
    'hyperparameters': e['selected']['hyperparameters']} for e in results]))
''')
md('''## 4. Hyperparameter selection

All candidate configurations and validation metrics are shown. Selection maximizes validation macro-F1;
ties preserve declared order. The two capacity levels vary depth and ensemble size, holding other choices fixed
to limit search cost and make every attempted configuration reproducible. Recommendation is independent of test scores.
''')
code('report.show_search(results, settings)')
md('''## 5. Required evaluation metrics

The following actual full-test results show accuracy; binary malicious precision/recall/F1/FPR/AUC;
multiclass per-class, macro and weighted metrics (per-class details follow in Section 6); and inference latency.
Binary FPR counts malicious predictions on truly benign records. Multiclass FPR averages all class OvR FPRs.
Binary and multiclass macro metrics are kept distinct; NaN in binary-only columns on multiclass rows means not applicable.
''')
code('report.show_metrics(results)')
md('''## 6. Additional evaluation metrics and per-class details

Specificity, balanced accuracy, MCC, kappa, support and AP are displayed below, together with every per-class
precision, recall, F1, FPR, specificity, ROC-AUC, AP and confusion count. Metric availability notes and complete
repeat timing records are included. Macro/weighted AUC and AP are null if any required OvR component is undefined.
''')
code('report.show_metrics(results, additional=True)')
md('''## 7. Confusion matrices

Each final family/weighting model is shown with raw counts and row normalization in saved class-ID order.
Rows are actual labels and columns are predictions. Normalized diagonal values are class recalls.
''')
code('report.show_confusion(results)')
md('''## 8. Classification reports

Complete per-class precision, recall, F1, support, macro averages and weighted averages are displayed for every final model.
''')
code('report.show_classification_reports(results)')
md('''## 9. Evaluation visualizations

ROC/precision-recall curves use probabilities and OvR targets. Legends report full-score AUC/AP; only plotted
coordinates are thinned to at most 600 points per class for notebook size. All metrics use every test record.
Class distributions are in Section 2, validation search in Section 4, and confusion heatmaps in Section 7.
Below are ROC/PR curves, model comparisons, per-class recall/F1, latency comparisons and feature importance.
''')
code('report.show_curves(results)')
code('report.show_comparisons(results)')
md('''## 10. Consolidated results

The complete results table preserves metric definitions and displays selected hyperparameters, validation and
training diagnostics, training/search cost, final metrics and inference timing alongside the concise comparison.
''')
code('summary = report.show_consolidated(results)')
md('''## 11. Interpretation and findings

The following written findings are generated from the displayed executed results. Comparisons of separately tuned
weighting groups are descriptive; same-configuration candidate validation scores are available in Section 4.
''')
code('report.show_interpretation(results)')
md('''## 12. Conclusion and next steps

The table below lists the validation-supported recommendations and local model paths. These closed-set experiments
establish supervised baselines only. Week 4 prepares autoencoder training and a genuinely withheld-attack evaluation.
''')
code('report.show_conclusion(results)')
nb.cells = cells
nb.metadata = {'kernelspec': {'display_name':'Project Python 3.12', 'language':'python', 'name':'python3'},
               'language_info': {'name':'python','version':'3.12.15'}}
path = ROOT / 'notebooks/04_supervised_model_training_and_evaluation.ipynb'
nbf.write(nb,path)
print(path)
