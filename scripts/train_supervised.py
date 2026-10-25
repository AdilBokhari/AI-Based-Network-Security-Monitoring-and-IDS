"""Run/resume Week 3 fixed-design experiments; never sample the final splits."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from models.experiment import run_all

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', choices=['unsw_nb15', 'cicids2017', 'cse_cic_ids2018'])
    args = parser.parse_args()
    run_all(ROOT, [args.dataset] if args.dataset else None)
