"""Read-only full artifact/source preflight, recorded separately from hybrid evaluation."""
from pathlib import Path
import sys
import nbformat
import psutil
import torch
import shap

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from models.io import read_json,write_json,sha256,environment
from hybrid_ids.loader import component_references


def inspect():
    result=ROOT/'results/hybrid_ids'
    result.mkdir(parents=True,exist_ok=True)
    info=environment(ROOT)
    info['versions'].update(torch=torch.__version__,shap=shap.__version__)
    info['cuda_available_in_final_runtime']=torch.cuda.is_available()
    print('ENVIRONMENT',info,flush=True)
    raw=[]
    for dataset,entries in read_json(ROOT/'docs/dataset_inventory.json').items():
        for entry in entries:
            assert sha256(ROOT/entry['path'])==entry['sha256'],entry['path']
            raw.append({'dataset':dataset,'path':entry['path'],'sha256':entry['sha256']})
    prior=[]
    for path in sorted((ROOT/'models/supervised').glob('*/*/*/*/metadata.json')):
        metadata=read_json(path)
        assert sha256(path.parent/metadata['model_file'])==metadata['model_sha256']
        prior.append({'directory':path.parent.relative_to(ROOT).as_posix(),'model_sha256':metadata['model_sha256']})
    assert len(prior)==24
    notebooks=[]
    for filename,auditfile,cellkey,pngkey in [
        ('04_supervised_model_training_and_evaluation.ipynb','model_evaluation/validation.json','notebook_code_cells_executed','notebook_png_outputs'),
        ('05_autoencoder_anomaly_detection.ipynb','anomaly_detection/validation.json','notebook_executed_code_cells','notebook_png_outputs')]:
        path=ROOT/'notebooks'/filename
        audit=read_json(ROOT/'results'/auditfile)
        assert sha256(path)==audit['notebook_sha256']
        notebook=nbformat.read(path,4)
        cells=[c for c in notebook.cells if c.cell_type=='code']
        assert len(cells)==audit[cellkey] and all(c.execution_count is not None for c in cells)
        assert not [o for c in cells for o in c.outputs if o.output_type=='error']
        pngs=sum('image/png' in o.get('data',{}) for c in cells for o in c.outputs)
        assert pngs==audit[pngkey]
        notebooks.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path),
                          'executed_code_cells':len(cells),'png_outputs':pngs})
    datasets=[]
    for dataset in read_json(ROOT/'configs/hybrid_ids.json')['datasets']:
        verification=component_references(ROOT,dataset)
        write_json(result/dataset/'verification.json',verification)
        datasets.append({'dataset':dataset,'split_rows':verification['split_rows'],
                         'binary_classes':verification['classes']['binary'],
                         'supervised_features':len(verification['feature_names']),
                         'ae_features':len(verification['ae_feature_names']),
                         'components':{k:{c:r[c] for c in (['directory','weighting','validation_macro_f1'] if k!='autoencoder' else ['directory','threshold'])}
                                       for k,r in verification['components'].items()}})
        print('VERIFIED',datasets[-1],flush=True)
    output={'environment':info,'raw_files':raw,'prior_supervised_models':prior,'notebooks':notebooks,'datasets':datasets,
            'frozen_component_models':15,'retrained_models':0}
    write_json(result/'preflight.json',output)
    print('PREFLIGHT PASSED',len(raw),'raw sources, 24 prior supervised models, 3 AE bundles, 2 executed notebooks',flush=True)
    return output


if __name__=='__main__':
    inspect()
