"""Execute the entire primary report in a clean local kernel; retain all outputs."""
import json
import os
from pathlib import Path
import sys
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
kernel_root = ROOT / 'tmp/week4_jupyter'
kernel_dir = kernel_root / 'kernels/week4-project'
kernel_dir.mkdir(parents=True, exist_ok=True)
(kernel_dir / 'kernel.json').write_text(json.dumps({
    'argv': [sys.executable, '-X', 'utf8', '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
    'display_name': 'Week 4 project environment', 'language': 'python'}), encoding='utf-8')
os.environ['JUPYTER_PATH'] = str(kernel_root)
os.environ['JUPYTER_RUNTIME_DIR'] = str(kernel_root / 'runtime')
os.environ['IPYTHONDIR'] = str(kernel_root / 'ipython')
os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
path = ROOT / 'notebooks/05_autoencoder_anomaly_detection.ipynb'
notebook = nbformat.read(path, as_version=4)
client = NotebookClient(notebook, timeout=86400, kernel_name='week4-project',
                        resources={'metadata': {'path': str(ROOT)}})
try:
    client.execute()
finally:
    with path.open('w',encoding='utf-8',newline='\n') as handle:
        nbformat.write(notebook,handle)
print('Executed and saved all Week 4 notebook outputs:', path)
