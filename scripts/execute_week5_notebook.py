"""Clean-kernel execution; save all outputs with Git-stable LF notebook bytes."""
import asyncio
import json
import os
from pathlib import Path
import sys
import nbformat
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]
if sys.platform=='win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
kernel_root=ROOT/'tmp/week5_jupyter'
kernel_dir=kernel_root/'kernels/week5-project'
kernel_dir.mkdir(parents=True,exist_ok=True)
(kernel_dir/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-X','utf8','-m','ipykernel_launcher','-f','{connection_file}'],
                                                'display_name':'Week 5 project environment','language':'python'}),encoding='utf-8')
os.environ['JUPYTER_PATH']=str(kernel_root)
os.environ['JUPYTER_RUNTIME_DIR']=str(kernel_root/'runtime')
os.environ['IPYTHONDIR']=str(kernel_root/'ipython')
path=ROOT/'notebooks/06_hybrid_ids_and_shap_explainability.ipynb'
notebook=nbformat.read(path,4)
client=NotebookClient(notebook,timeout=86400,kernel_name='week5-project',resources={'metadata':{'path':str(ROOT)}})
try:
    client.execute()
finally:
    with path.open('w',encoding='utf-8',newline='\n') as handle:
        nbformat.write(notebook,handle)
print('Executed and saved all Week 5 notebook outputs:',path)
