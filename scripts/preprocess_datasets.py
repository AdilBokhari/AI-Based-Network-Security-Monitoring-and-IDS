"""Prepare one previously profiled dataset's splits and fitted transformers."""
import argparse
import logging
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from data_preprocessing.config import DATASETS
from data_preprocessing.pipeline import prepare

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',required=True,choices=DATASETS)
    args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
    prepare(args.dataset)
