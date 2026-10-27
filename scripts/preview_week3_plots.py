"""Local visual QA of report charts without opening the training datasets."""
from pathlib import Path
import argparse
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from models import report
from models.io import read_json

parser = argparse.ArgumentParser()
parser.add_argument('--dataset', default='unsw_nb15', choices=['unsw_nb15','cicids2017','cse_cic_ids2018'])
args = parser.parse_args()
paths = list((ROOT/'results/model_evaluation'/args.dataset).glob('*/*/*/evaluation.json'))
results = [read_json(path) for path in paths]
out = ROOT/'tmp/week3_preview'
out.mkdir(parents=True,exist_ok=True)
count = 0
def save():
    global count
    count += 1
    plt.gcf().savefig(out/f'figure_{count}.png',bbox_inches='tight')
plt.show = save
multi = next(e for e in results if e['task']=='multiclass')
report.show_confusion([multi])
report.show_curves([multi])
report.show_comparisons(results)
print(f'Saved {count} previews to {out}')
