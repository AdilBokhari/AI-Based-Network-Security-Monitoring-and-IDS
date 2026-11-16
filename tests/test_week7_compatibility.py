import json
from pathlib import Path
import pytest
from traffic_capture.adapters import compatibility,adapt

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('dataset,count',[('cicids2017',76),('cse_cic_ids2018',77),('unsw_nb15',34)])
def test_actual_frozen_schema_and_fail_closed_adapter(dataset,count):
    verification=json.loads((ROOT/f'results/hybrid_ids/{dataset}/verification.json').read_text())
    schema={'numeric':verification['numeric_features'],'categorical':verification['categorical_features']}
    report=compatibility(dataset,schema)
    assert report['required_count']==count
    assert report['ordered_required_features']==verification['numeric_features']+verification['categorical_features']
    assert not report['compatible'] and report['unsupported_features']
    # Matching names and forged numerical values do not establish extractor semantics.
    result=adapt(dataset,dict.fromkeys(report['ordered_required_features'],0),schema)
    assert not result['eligible'] and result['features'] is None


def test_unsw_application_fields_are_explicitly_unsupported():
    schema={'numeric':['response_body_len','ct_ftp_cmd','spkts'],'categorical':['proto','service','state']}
    report=compatibility('unsw_nb15',schema)
    assert set(report['unsupported_features'])=={'response_body_len','ct_ftp_cmd','service','state'}
