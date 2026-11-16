"""Actual Compose HTTP/SQL probes and restart/recreation persistence checks."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
from dotenv import dotenv_values
import httpx
import numpy as np
import psycopg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/application'
BASE = 'http://127.0.0.1:8086'


def save(name, value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8', newline='\n')


def connect():
    values = dotenv_values(ROOT/'.env')
    client = httpx.Client(base_url=BASE, timeout=90)
    result = client.post('/api/auth/login', json={'username': values['IDS_ADMIN_USERNAME'], 'password': values['IDS_ADMIN_PASSWORD']})
    assert result.status_code == 200
    client.headers['Authorization'] = 'Bearer '+result.json()['access_token']
    return client, values


def models():
    client, _ = connect()
    checks, ids = [], []
    fixtures = json.loads((ROOT/'tmp/week6_fixtures.json').read_text())
    with closing(client):
        assert client.get('/').status_code == 200
        assert client.get('/api/health').json()['models']['ready']
        before = client.get('/api/dashboard/summary').json()['total']
        for dataset, rows in fixtures.items():
            info = next(item for item in client.get('/api/models').json()['items'] if item['dataset'] == dataset)
            for decision, raw in enumerate(rows):
                record = {key: value for key, value in raw.items() if key != 'expected'}
                result = client.post('/api/predictions', json=record)
                assert result.status_code == 201, (dataset, result.status_code, result.text)
                detection = result.json()
                assert detection['final_decision'] == decision and detection['model_version_id'] == info['version']
                expected = raw['expected']
                np.testing.assert_allclose([detection['rf_probability'], detection['xgb_probability'], detection['ae_error']],
                                           [expected['rf_probability'], expected['xgb_probability'], expected['reconstruction_error']], rtol=1e-4, atol=1e-7)
                reloaded = client.get('/api/detections/'+detection['id']).json()
                assert reloaded['features'] == record['features']
                ids.append(detection['id'])
            checks.append({'dataset': dataset, 'version': info['version'], 'selected_configuration': info['selected_strategy'],
                           'genuine_predictions_checked': 2, 'linux_component_scores_match_week5': True,
                           'persisted_features_and_decisions_retrieved': True})
            print('DOCKER MODEL VERIFIED', dataset, flush=True)
        after = client.get('/api/dashboard/summary').json()['total']
        assert after == before+6
        (ROOT/'tmp/week6_runtime_ids.json').write_text(json.dumps(ids), encoding='utf-8')
        save('runtime.json', {'checked_utc': datetime.now(timezone.utc).isoformat(), 'frontend_http': 200,
                             'same_origin_api_proxy': True, 'before_records': before, 'after_records': after,
                             'actual_container_predictions': checks, 'raw_fixture_records_committed': False})


def wait_ready(client):
    for attempt in range(60):
        try:
            if client.get('/api/health', timeout=4).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise RuntimeError('Compose services did not recover readiness')


def persistence():
    client, values = connect()
    ids = json.loads((ROOT/'tmp/week6_runtime_ids.json').read_text())
    browser = json.loads((ROOT/'tmp/week6_browser_ids.json').read_text())
    ids.append(browser['detection_id'])
    with closing(client):
        before = client.get('/api/dashboard/summary').json()
        stages = []
        for stage, arguments in [('restart', ['restart']), ('recreate', ['up', '-d', '--force-recreate'])]:
            subprocess.run(['docker', 'compose', *arguments], cwd=ROOT, check=True)
            wait_ready(client)
            after = client.get('/api/dashboard/summary').json()
            assert after == before
            for identifier in ids:
                assert client.get('/api/detections/'+identifier).status_code == 200
            assert client.get('/api/alerts/'+browser['alert_id']).json()['acknowledged'] is True
            stages.append({'operation': stage, 'dashboard_aggregates_unchanged': True,
                           'previous_prediction_records_retained': len(ids), 'acknowledgment_retained': True,
                           'persisted_auth_session_still_valid': True, 'services_ready': True})
            print('PERSISTENCE VERIFIED', stage, flush=True)
    connection_url = values['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://')
    with psycopg.connect(connection_url) as connection:
        version = connection.execute('SHOW server_version').fetchone()[0]
        migration = connection.execute('SELECT version_num FROM alembic_version').fetchone()[0]
        counts = {table: connection.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
                  for table in ['traffic_records', 'detections', 'alerts', 'explanations']}
        assert counts['traffic_records'] == counts['detections'] == before['total']
    save('persistence.json', {'checked_utc': datetime.now(timezone.utc).isoformat(), 'operations': stages,
                             'postgres_version': version, 'migration': migration, 'sql_record_counts': counts,
                             'named_volume': 'ids-week6_postgres_data', 'volume_removed': False})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['models', 'persistence'])
    args = parser.parse_args()
    models() if args.phase == 'models' else persistence()
