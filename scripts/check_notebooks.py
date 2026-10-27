"""Execute all Week 2 notebooks in this interpreter, keeping outputs local."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import nbformat
from nbclient import NotebookClient

ROOT=Path(__file__).resolve().parents[1]
prefix=ROOT/'tmp/jupyter'
subprocess.run([sys.executable,'-m','ipykernel','install','--prefix',str(prefix),
                '--name','ids-week2','--display-name','IDS Week 2'],check=True)
os.environ['JUPYTER_PATH']=str(prefix/'share/jupyter')+os.pathsep+os.environ.get('JUPYTER_PATH','')
out=ROOT/'tmp/executed_notebooks'
out.mkdir(parents=True,exist_ok=True)
results=[]
for path in sorted((ROOT/'notebooks').glob('0[123]_*.ipynb')):
    book=nbformat.read(path,as_version=4)
    NotebookClient(book,timeout=180,kernel_name='ids-week2',resources={'metadata':{'path':str(ROOT)}}).execute()
    nbformat.write(book,out/path.name)
    count=0
    for cell in book.cells:
        for output in cell.get('outputs',[]):
            if 'image/png' in output.get('data',{}):
                (out/f'{path.stem}-{count}.png').write_bytes(base64.b64decode(output['data']['image/png']))
                count+=1
    results.append({'notebook':path.relative_to(ROOT).as_posix(),'executed_code_cells':sum(c.cell_type=='code' for c in book.cells),'rendered_plots':count,'passed':True})
    print(f'{path.name}: executed successfully',flush=True)
(ROOT/'reports/week2/notebook_validation.json').write_text(json.dumps(results,indent=2)+'\n')
