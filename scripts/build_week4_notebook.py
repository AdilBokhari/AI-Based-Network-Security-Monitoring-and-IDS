"""Author report source. Re-execute after building: this resets notebook outputs."""
from pathlib import Path
import nbformat as n

ROOT = Path(__file__).resolve().parents[1]
cells = []
def markdown(text):
    cells.append(n.v4.new_markdown_cell(text))
def code(text):
    cells.append(n.v4.new_code_cell(text))

markdown('''# Week 4: Autoencoder-Based Anomaly Detection
## 1. Introduction
Anomaly detection asks whether a network flow differs from learned normal behavior. This normal-only unsupervised baseline trains a separate dense autoencoder for each dataset. The encoder compresses features through a bottleneck and the decoder reconstructs them. Per-record mean squared reconstruction error is the anomaly score:

`E(x) = mean((x - reconstruction(x))**2)` across all transformed input columns.

Training uses verified benign training rows, excluding groups containing any attack label. Original source labels remain separate for evaluation. This differs from Week 3 supervised classification, which learns known label boundaries. An autoencoder can flag unusual flows but does not identify their attack type, guarantee detection of new attacks, or establish that an anomaly is malicious.

The primary threshold is the predeclared 99th percentile of benign validation errors. A separately labeled threshold analysis may use attack validation labels. Test data never select the architecture, epoch, preprocessing, or threshold. Each dataset retains its original natural validation/test distribution; there is no resampling or cross-dataset mixing.

This report imports reusable modules. Running from a clean kernel either trains the complete experiments or verifies and resumes the matching local saved artifacts. All tables and plots below are saved in the notebook output.''')
code('''from pathlib import Path
import sys
import pandas as pd
import matplotlib.pyplot as plt
from IPython.display import display, Markdown
ROOT = Path.cwd()
if not (ROOT / 'configs/autoencoder.json').exists():
    ROOT = ROOT.parent
assert (ROOT / 'configs/autoencoder.json').exists()
sys.path.insert(0, str(ROOT / 'src'))
from models.io import read_json
from anomaly_detection.experiment import run_all, hardware
from anomaly_detection import report
pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)
pd.set_option('display.max_colwidth', 150)
plt.rcParams.update({'figure.dpi': 110, 'font.size': 10})
settings = read_json(ROOT / 'configs/autoencoder.json')
host = hardware(ROOT)
display(pd.DataFrame([{k:v for k,v in host.items() if k != 'versions'}]))
display(pd.DataFrame([{'package':k,'version':v} for k,v in host['versions'].items()]))
display(Markdown('Fixed protocol: `' + settings['protocol'] + '`. Seed 42, two CPU threads, sequential dataset training.'))''')
sections = [
('2. Dataset inspection', 'report.inspect_datasets(ROOT, settings)'),
('3. Feature preparation', 'report.features(ROOT, settings)'),
('4. Autoencoder architecture', 'report.architecture(ROOT, settings)'),
('5. Model training', "results = run_all(ROOT)\nassert len(results) == 3\nreport.training(results)"),
('6. Reconstruction-error analysis', 'report.error_analysis(results)'),
('7. Threshold selection', 'report.threshold_selection(results)'),
('8. Test-set predictions', 'report.predictions(results)'),
('9. Evaluation metrics and performance', 'report.metrics(results)'),
('10. Confusion matrices and complete reports', 'report.confusion_and_reports(results)'),
('11. ROC, precision-recall and attack-category visualizations', 'report.curves_and_categories(results)'),
('12. Consolidated results and timing comparisons', 'report.consolidated(results)'),
('13. Evidence-based interpretation', 'report.interpretations(results)'),
('14. Conclusion and Week 5 readiness', 'report.readiness(results)')]
for title, source in sections:
    markdown('## ' + title)
    code(source)
notebook = n.v4.new_notebook(cells=cells, metadata={'kernelspec':{'display_name':'Week 4 project environment',
                            'language':'python','name':'week4-project'},'language_info':{'name':'python'}})
with (ROOT / 'notebooks/05_autoencoder_anomaly_detection.ipynb').open('w',encoding='utf-8',newline='\n') as handle:
    n.write(notebook,handle)
print('Built Week 4 notebook source; execute it and retain all outputs.')
