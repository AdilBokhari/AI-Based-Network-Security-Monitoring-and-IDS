"""Execute in a fresh workspace-local kernel and SAVE all outputs in the report."""
import json
import argparse
import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
kernel_root = ROOT / 'tmp/week3_jupyter'
kernel_dir = kernel_root / 'kernels/week3-project'
kernel_dir.mkdir(parents=True, exist_ok=True)
(kernel_dir / 'kernel.json').write_text(json.dumps({
    'argv': [sys.executable, '-X', 'utf8', '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
    'display_name': 'Week 3 project environment', 'language': 'python'}), encoding='utf-8')
os.environ['JUPYTER_PATH'] = str(kernel_root)
os.environ['JUPYTER_RUNTIME_DIR'] = str(kernel_root / 'runtime')
os.environ['IPYTHONDIR'] = str(kernel_root / 'ipython')
path = ROOT / 'notebooks/04_supervised_model_training_and_evaluation.ipynb'
notebook = nbformat.read(path, as_version=4)
parser = argparse.ArgumentParser()
parser.add_argument('--diagnostic-unsw', action='store_true',
                    help='Development-only rendering of the completed full UNSW results to tmp; never replaces the final report')
args = parser.parse_args()
if args.diagnostic_unsw:
    for cell in notebook.cells:
        if cell.cell_type == 'code' and 'results = run_all(ROOT)' in cell.source:
            cell.source = cell.source.replace('results = run_all(ROOT)\nassert len(results) == 24',
                "settings['datasets'] = ['unsw_nb15']\n"
                "results = [read_json(p) for p in sorted((ROOT / 'results/model_evaluation/unsw_nb15').glob('*/*/*/evaluation.json'))]\n"
                "assert len(results) == 8\ndisplay(Markdown('DEVELOPMENT REPORT: full UNSW only, not the final three-dataset report'))")
    path = ROOT/'tmp/week3_preview/diagnostic_unsw.ipynb'
    path.parent.mkdir(parents=True,exist_ok=True)
client = NotebookClient(notebook, timeout=86400, kernel_name='week3-project', resources={'metadata':{'path':str(ROOT)}})
try:
    client.execute()
finally:
    # Keep partial outputs if a cell fails; do not claim completion in that case.
    nbformat.write(notebook, path)
print(f'Executed and saved all outputs: {path}')
