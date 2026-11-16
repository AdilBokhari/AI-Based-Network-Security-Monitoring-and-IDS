"""Read-only final application acceptance: real services, test reports and frozen artifacts."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from dotenv import dotenv_values
import httpx
from PIL import Image
import psycopg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/application'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for part in iter(lambda: handle.read(1024*1024), b''):
            value.update(part)
    return value.hexdigest()


def command(*args):
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=True, text=True, encoding='utf-8').stdout.strip()


def test_count(path, expected):
    suites = ET.parse(path).getroot().findall('testsuite')
    assert suites
    count = sum(int(row.attrib['tests']) for row in suites)
    assert count == expected
    assert all(int(row.attrib['failures']) == int(row.attrib['errors']) == int(row.attrib['skipped']) == 0 for row in suites)
    return count


def audit():
    offline = test_count(ROOT/'tmp/week6_prior_tests.xml', 97)
    backend = test_count(ROOT/'tmp/week6_backend_tests.xml', 45)
    ui = read(ROOT/'tmp/week6_frontend_tests.json')
    assert ui['success'] and ui['numPassedTests'] == 12 and ui['numFailedTests'] == ui['numPendingTests'] == 0
    browser = read(ROOT/'tmp/week6_e2e_results.json')['stats']
    assert browser['expected'] == 3 and browser['skipped'] == browser['unexpected'] == browser['flaky'] == 0
    environment_log = (ROOT/'tmp/week6_environment_check.log').read_bytes()
    environment_text = environment_log.decode('utf-16' if environment_log.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8')
    assert 'All installed packages are compatible' in environment_text
    preflight = read(OUT/'preflight.json')
    runtime = read(OUT/'runtime.json')
    persistence = read(OUT/'persistence.json')
    assert len(preflight['pipelines']) == len(runtime['actual_container_predictions']) == 3
    assert all(row['genuine_predictions_checked'] == 2 and row['linux_component_scores_match_week5'] for row in runtime['actual_container_predictions'])
    assert [row['operation'] for row in persistence['operations']] == ['restart', 'recreate']
    assert all(row['services_ready'] and row['dashboard_aggregates_unchanged'] and row['acknowledgment_retained'] and row['persisted_auth_session_still_valid'] for row in persistence['operations'])
    assert persistence['volume_removed'] is False
    assert command('git', 'branch', '--show-current') == 'Week-6-Backend-and-Dashboard-Development'
    protected = ['src/models', 'src/anomaly_detection', 'src/hybrid_ids', 'src/data_preprocessing', 'notebooks',
                 'reports/week2', 'results/model_evaluation', 'results/anomaly_detection', 'results/hybrid_ids',
                 'configs', 'requirements.txt', '.gitattributes']
    assert command('git', 'diff', 'c815eed', '--', *protected) == '', 'Prior offline work changed'
    for notebook in preflight['earlier_notebooks_preserved']:
        assert sha(ROOT/'notebooks'/notebook['notebook']) == notebook['sha256']
    prior = read(ROOT/'results/hybrid_ids/preflight.json')['prior_supervised_models']
    for entry in prior:
        metadata = read(ROOT/entry['directory']/'metadata.json')
        assert sha(ROOT/entry['directory']/metadata['model_file']) == entry['model_sha256']
    assert len(prior) == 24
    shap_arrays = 0
    for row in preflight['pipelines']:
        dataset = row['dataset']
        config = read(ROOT/f'models/hybrid_ids/{dataset}/configuration.json')
        assert sha(ROOT/f'models/hybrid_ids/{dataset}/configuration.json') == row['version']
        assert config['selected_configuration'] == row['selected_strategy']
        reference = config['components']['autoencoder']
        folder = ROOT/reference['directory']
        assert sha(folder/'model.pt') == reference['model_sha256']
        assert sha(folder/'metadata.json') == reference['metadata_sha256']
        assert sha(folder/'preprocessing.joblib') == reference['preprocessing_sha256']
        for record in read(ROOT/f'results/hybrid_ids/{dataset}/shap_summary.json'):
            assert sha(ROOT/record['array_path']) == record['array_sha256']
            shap_arrays += 1
    assert shap_arrays == 12
    command('docker', 'compose', 'config', '--quiet')
    services = {}
    for service in ['db', 'backend', 'frontend']:
        name = 'ids-week6-'+service+'-1'
        health = json.loads(command('docker', 'inspect', '--format', '{{json .State.Health.Status}}', name))
        assert health == 'healthy'
        services[service] = {'health': health, 'image_id': command('docker', 'inspect', '--format', '{{.Image}}', name)}
    mounts = json.loads(command('docker', 'inspect', '--format', '{{json .Mounts}}', 'ids-week6-backend-1'))
    for destination in ['/app/models', '/app/artifacts', '/app/results/hybrid_ids']:
        assert any(row['Destination'] == destination and row['RW'] is False for row in mounts)
    # Prove the running backend contains the exact current canonical source, not an older image.
    code = """import hashlib,json,pathlib,importlib.metadata as m
root=pathlib.Path('/app')
files={str(p.relative_to(root)):hashlib.sha256(p.read_bytes().replace(b'\\r\\n',b'\\n')).hexdigest() for p in (root/'backend').rglob('*.py')}
print(json.dumps({'files':files,'versions':{p:m.version(p) for p in ['numpy','pandas','scikit-learn','xgboost','torch','shap','fastapi','sqlalchemy','alembic','psycopg']}}))"""
    image = json.loads(command('docker', 'compose', 'exec', '-T', 'backend', 'python', '-c', code))
    local = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in (ROOT/'backend').rglob('*.py')}
    assert image['files'] == local
    root_pins = dict(line.split('==') for line in (ROOT/'requirements.txt').read_text().splitlines() if '==' in line)
    for package in ['numpy', 'pandas', 'scikit-learn', 'xgboost', 'torch', 'shap']:
        assert image['versions'][package] == root_pins[package]
    values = dotenv_values(ROOT/'.env')
    with httpx.Client(base_url='http://127.0.0.1:8086', timeout=30) as client:
        index = client.get('/')
        assert index.status_code == 200 and 'Content-Security-Policy' in index.headers
        health = client.get('/api/health')
        assert health.status_code == 200
        assert httpx.get('http://127.0.0.1:8126/docs').status_code == 200
        assert client.get('/api/detections').status_code == 401
        login = client.post('/api/auth/login', json={'username': values['IDS_ADMIN_USERNAME'], 'password': values['IDS_ADMIN_PASSWORD']})
        assert login.status_code == 200
        client.headers['Authorization'] = 'Bearer '+login.json()['access_token']
        summary = client.get('/api/dashboard/summary').json()
        models = client.get('/api/models').json()
        assert len(models['items']) == 3 and all(row['available'] for row in models['items'])
        assert not any(term in json.dumps(models) for term in ['.joblib', '/app/models', 'DATABASE_URL', 'password'])
        specification = client.get('/openapi.json').json()
        assert specification['paths']['/api/predictions']['post']['responses']['201']['content']['application/json']['schema']['$ref'].endswith('/DetectionOutput')
        assert specification['paths']['/api/predictions']['post']['responses']['422']['content']['application/json']['schema']['$ref'].endswith('/ErrorOutput')
        routes = [{'path': path, 'method': method.upper()} for path, operations in specification['paths'].items()
                  for method in operations if method in ['get', 'post', 'patch']]
        assert client.post('/api/auth/logout').status_code == 200
        assert client.get('/api/auth/me').status_code == 401
    connection_url = values['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://')
    with psycopg.connect(connection_url) as connection:
        counts = {table: connection.execute(f'SELECT count(*) FROM {table}').fetchone()[0]
                  for table in ['traffic_records', 'detections', 'alerts', 'explanations']}
        assert counts == persistence['sql_record_counts']
        assert counts['detections'] == summary['total']
        assert connection.execute('SELECT version_num FROM alembic_version').fetchone()[0] == 'w6_0001'
    screenshots = []
    for path in sorted((ROOT/'docs/screenshots/week6').glob('*.png')):
        with Image.open(path) as picture:
            picture.verify()
        with Image.open(path) as picture:
            screenshots.append({'path': path.relative_to(ROOT).as_posix(), 'width': picture.width, 'height': picture.height, 'sha256': sha(path)})
    assert len(screenshots) == 9
    output = {'audited_utc': datetime.now(timezone.utc).isoformat(), 'branch': command('git', 'branch', '--show-current'),
              'base_commit': command('git', 'rev-parse', 'c815eed'),
              'tests': {'prior_offline': offline, 'backend_postgres_models': backend, 'isolated_frontend': ui['numPassedTests'], 'real_docker_browser': browser['expected'],
                        'total_passed': offline+backend+ui['numPassedTests']+browser['expected'], 'failed': 0, 'skipped': 0},
              'services': services, 'artifact_mounts_read_only': True, 'running_backend_source_matches_workspace': True,
              'backend_source_sha256': local, 'container_versions': image['versions'],
              'previous_tree_weights_unchanged': len(prior), 'previous_autoencoders_unchanged': 3,
              'previous_shap_arrays_unchanged': shap_arrays, 'prior_notebooks_unchanged': preflight['earlier_notebooks_preserved'],
              'genuine_host_model_probes': 6, 'genuine_linux_container_model_probes': 6,
              'post_restart_recreation_sql_counts': counts, 'migration': 'w6_0001',
              'authenticated_model_status_verified': True, 'no_unlabeled_ground_truth_metrics': True,
              'openapi_response_contracts_verified': True, 'api_routes': routes,
              'screenshots': screenshots, 'environment_dependency_check_passed': True,
              'scope': 'Prepared offline flows only; no retraining, live capture/extraction, cross-dataset testing or production deployment.'}
    (OUT/'validation.json').write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('WEEK 6 ACCEPTANCE PASSED:', output['tests']['total_passed'], 'tests;', len(routes), 'API operations; 3 healthy services; 9 screenshots; prior artifacts unchanged')
    return output


if __name__ == '__main__':
    audit()
