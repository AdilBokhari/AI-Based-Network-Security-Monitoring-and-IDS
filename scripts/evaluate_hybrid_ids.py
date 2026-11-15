"""Run/resume frozen-component Week 5 experiments; no earlier model is retrained."""
import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from hybrid_ids.experiment import run_all,summary_table

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--dataset',choices=['unsw_nb15','cicids2017','cse_cic_ids2018'])
    args=parser.parse_args()
    results=run_all(ROOT,[args.dataset] if args.dataset else None)
    print(summary_table(results).to_string(index=False))
