import copy
import csv
from datetime import datetime, timedelta, timezone
import io
import json
import uuid
import jwt
import numpy as np
import pytest
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from backend.app.core.errors import AppError
from backend.app.core.security import decode_token, hash_password, verify_password
from backend.app.db.models import Alert, Detection, SubmissionBatch, TrafficRecord
from backend.app.ml.hybrid_service import HybridService
from conftest import payload


def test_password_hash_and_invalid_password():
    hashed = hash_password('unique local test password')
    assert hashed.startswith('$argon2id$') and 'unique local' not in hashed
    assert verify_password('unique local test password', hashed)
    assert not verify_password('wrong', hashed)
    with pytest.raises(ValueError):
        hash_password('short')


@pytest.mark.parametrize('path', ['/api/models', '/api/models/status', '/api/auth/me', '/api/traffic', '/api/detections', '/api/alerts', '/api/dashboard/summary', '/api/dashboard/trends', '/api/dashboard/attack-distribution'])
def test_protected_reads_reject_anonymous(client, path):
    response = client.get(path)
    assert response.status_code == 401
    assert response.headers['www-authenticate'] == 'Bearer'


def test_bad_login_throttle_and_safe_validation(client):
    username = 'unknown_'+uuid.uuid4().hex[:12]
    for _ in range(5):
        response = client.post('/api/auth/login', json={'username': username, 'password': 'not a real password'})
        assert response.status_code == 401
        assert 'password_hash' not in response.text
    assert client.post('/api/auth/login', json={'username': username, 'password': 'invalid'}).status_code == 429
    response = client.post('/api/auth/login', json={'username': 'invalid space', 'password': 'do-not-echo-this'})
    assert response.status_code == 422 and 'do-not-echo-this' not in response.text


def test_logout_revokes_bearer_and_identity(authorized):
    assert authorized.get('/api/auth/me').json()['username'] == 'week6_test_admin'
    assert authorized.post('/api/auth/logout').status_code == 200
    assert authorized.get('/api/models/status').status_code == 401


def test_expired_tampered_and_wrong_audience_tokens(authorized):
    settings = authorized.app.state.settings
    for audience in ['ids-dashboard', 'wrong-audience']:
        token = jwt.encode({'sub': str(uuid.uuid4()), 'jti': str(uuid.uuid4()), 'iat': datetime.now(timezone.utc)-timedelta(hours=2),
                            'exp': datetime.now(timezone.utc)-timedelta(hours=1), 'iss': 'ids-api', 'aud': audience}, settings.jwt_secret.get_secret_value(), algorithm='HS256')
        with pytest.raises(AppError):
            decode_token(token, settings)
        assert authorized.get('/api/models', headers={'Authorization': 'Bearer '+token}).status_code == 401
    assert authorized.get('/api/models', headers={'Authorization': 'Bearer malformed'}).status_code == 401


def test_health_schema_status_and_no_sensitive_locations(authorized):
    result = authorized.get('/api/health')
    assert result.status_code == 200 and result.json()['database'] == {'connected': True, 'migrated': True}
    result = authorized.get('/api/models')
    assert len(result.json()['items']) == 3
    assert sum(m['status'] == 'loaded' for m in result.json()['items']) == 1
    assert all(m['available'] for m in result.json()['items'])
    assert not any(term in result.text for term in ['.joblib', 'models/supervised', 'DATABASE_URL', 'password', 'D:\\'])
    schema = authorized.get('/api/models/unsw_nb15/schema').json()
    assert schema['feature_count'] == 34 and schema['categorical'] == ['proto', 'service', 'state']
    assert authorized.get('/docs').status_code == 200
    assert '/api/predictions/upload' in authorized.get('/openapi.json').json()['paths']


@pytest.mark.parametrize('dataset', ['cicids2017', 'cse_cic_ids2018', 'unsw_nb15'])
@pytest.mark.parametrize('decision', [0, 1])
def test_actual_dataset_components_predict_persist_reload(authorized, fixtures, dataset, decision):
    raw = payload(fixtures, dataset, decision)
    raw['features'] = dict(reversed(list(raw['features'].items())))
    result = authorized.post('/api/predictions', json=raw)
    assert result.status_code == 201, result.text
    row = result.json()
    assert row['final_decision'] == decision
    assert row['strategy'] == ('random_forest' if dataset == 'unsw_nb15' else 'confidence_aware')
    expected = fixtures[dataset][decision]['expected']
    np.testing.assert_allclose([row['rf_probability'], row['xgb_probability'], row['ae_error']],
                               [expected['rf_probability'], expected['xgb_probability'], expected['reconstruction_error']], rtol=1e-4, atol=1e-7)
    assert row['ae_prediction'] == int(row['ae_error'] > row['ae_threshold'])
    assert row['inference_seconds'] > 0
    assert authorized.get('/api/detections/'+row['id']).json()['features'] == raw['features']
    assert authorized.get('/api/traffic/'+row['traffic_id']).json()['detection_id'] == row['id']
    assert authorized.get('/api/batches/'+row['batch_id']).json()['accepted'] == 1
    assert set(row['category_outputs']) == {'rf_multiclass', 'xgb_multiclass'}


@pytest.mark.parametrize('variant', ['missing', 'extra', 'boolean', 'null', 'string', 'nan', 'infinity', 'huge', 'category'])
def test_strict_feature_validation_without_echo(authorized, fixtures, variant):
    row = payload(fixtures, 'unsw_nb15')
    name = next(iter(row['features']))
    if variant == 'missing': row['features'].pop(name)
    elif variant == 'extra': row['features']['target_binary'] = 1
    elif variant == 'category': row['features']['proto'] = 'invented-protocol'
    else: row['features'][name] = {'boolean': True, 'null': None, 'string': '1.5', 'nan': float('nan'), 'infinity': float('inf'), 'huge': 1e100}[variant]
    response = authorized.post('/api/predictions', content=json.dumps(row), headers={'Content-Type': 'application/json'})
    assert response.status_code == 422, response.text
    assert response.json()['error']['code'] in ['feature_schema_mismatch', 'invalid_features']
    assert authorized.get('/api/detections').json()['total'] == 0


def test_unsupported_dataset_metadata_and_request_limits(authorized, fixtures):
    row = payload(fixtures)
    row['dataset'] = 'other'
    assert authorized.post('/api/predictions', json=row).status_code == 422
    row = payload(fixtures)
    row['metadata'] = {'source_ip': 'not-an-IP'}
    assert authorized.post('/api/predictions', json=row).status_code == 422
    assert authorized.post('/api/predictions', content=b' '*2_097_153, headers={'Content-Type': 'application/json'}).status_code == 413
    rows = [{'features': fixtures['cicids2017'][0]['features']}] * 65
    assert authorized.post('/api/predictions/batch', json={'dataset': 'cicids2017', 'records': rows}).status_code == 413


def test_json_batch_retains_valid_rows_and_errors(authorized, fixtures):
    rows = [{k: v for k, v in payload(fixtures, decision=i).items() if k != 'dataset'} for i in [0, 1]]
    rows.insert(1, {'features': {}})
    rows.append({'features': fixtures['cicids2017'][0]['features'], 'metadata': {'source_ip': 'invalid'}})
    response = authorized.post('/api/predictions/batch', json={'dataset': 'cicids2017', 'records': rows})
    assert response.status_code == 200, response.text
    batch = response.json()
    assert (batch['received'], batch['accepted'], batch['rejected']) == (4, 2, 2)
    assert [error['row'] for error in batch['errors']] == [2, 4]
    assert [row['final_decision'] for row in batch['detections']] == [0, 1]
    assert authorized.get('/api/detections').json()['total'] == 2
    assert authorized.get('/api/batches/'+batch['batch_id']).json()['errors'] == batch['errors']


def test_csv_rows_headers_and_encoding(authorized, fixtures):
    samples = fixtures['cicids2017']
    output = io.StringIO()
    names = list(samples[0]['features'])
    writer = csv.DictWriter(output, fieldnames=names)
    writer.writeheader()
    writer.writerow(samples[0]['features'])
    writer.writerow(samples[1]['features'])
    invalid = copy.deepcopy(samples[0]['features']); invalid[names[0]] = 'invalid'
    writer.writerow(invalid)
    response = authorized.post('/api/predictions/upload?dataset=cicids2017', files={'file': ('flows.csv', output.getvalue(), 'text/csv')})
    assert response.status_code == 200, response.text
    assert response.json()['accepted'] == 2 and response.json()['errors'][0]['row'] == 3
    for content in ['a,a\n1,2', ','.join(names)+'\n', b'\xff\xff']:
        assert authorized.post('/api/predictions/upload?dataset=cicids2017', files={'file': ('bad.csv', content, 'text/csv')}).status_code == 422


def test_pagination_filters_dates_and_safe_search(authorized, fixtures):
    ids = [authorized.post('/api/predictions', json=payload(fixtures, decision=i)).json()['id'] for i in [0, 1]]
    first = authorized.get('/api/detections?page_size=1').json()
    second = authorized.get('/api/detections?page_size=1&page=2').json()
    assert first['total'] == 2 and first['total_pages'] == 2 and first['items'][0]['id'] != second['items'][0]['id']
    assert authorized.get('/api/detections?decision=1').json()['items'][0]['id'] == ids[1]
    assert authorized.get('/api/traffic?dataset=unsw_nb15').json()['total'] == 0
    assert authorized.get('/api/detections?q='+ids[0]).json()['total'] == 1
    assert authorized.get('/api/detections', params={'q': "' OR 1=1 --"}).json()['total'] == 0
    assert authorized.get('/api/detections?sort=oldest').json()['items'][0]['id'] == ids[0]
    assert authorized.get('/api/detections?start=2026-01-01').status_code == 422
    assert authorized.get('/api/detections?start=2027-01-01T00:00:00Z&end=2026-01-01T00:00:00Z').status_code == 422
    assert authorized.get('/api/detections?page_size=101').status_code == 422


def test_alert_rule_acknowledgment_and_reopen(authorized, fixtures):
    for i in [0, 1]: authorized.post('/api/predictions', json=payload(fixtures, decision=i))
    rows = authorized.get('/api/alerts?acknowledged=false').json()
    assert rows['total'] == 1
    alert = rows['items'][0]
    detection = authorized.get('/api/detections/'+alert['detection_id']).json()
    flags = sum(detection[k] for k in ['rf_prediction', 'xgb_prediction', 'ae_prediction'])
    assert alert['severity'] == ('high' if flags >= 2 else 'medium')
    result = authorized.patch('/api/alerts/'+alert['id'], json={'acknowledged': True})
    assert result.status_code == 200 and result.json()['acknowledged_at']
    assert authorized.get('/api/alerts?acknowledged=false').json()['total'] == 0
    assert authorized.get('/api/dashboard/summary').json()['active_alerts'] == 0
    reopened = authorized.patch('/api/alerts/'+alert['id'], json={'acknowledged': False}).json()
    assert reopened['acknowledged_at'] is None


def test_unlabeled_statistics_are_not_ground_truth(authorized, fixtures):
    authorized.post('/api/predictions', json=payload(fixtures, labeled=False))
    summary = authorized.get('/api/dashboard/summary').json()
    assert summary['suspicious_share'] == 1 and summary['labeled_records'] == 0
    assert summary['false_positive_rate'] is summary['reference_recall'] is summary['false_positive_count'] is None


def test_reference_metrics_and_real_aggregates(authorized, fixtures):
    for decision, truth in [(0, 0), (0, 1), (1, 0), (1, 1), (1, None)]:
        row = payload(fixtures, decision=decision)
        row['ground_truth'] = truth
        assert authorized.post('/api/predictions', json=row).status_code == 201
    summary = authorized.get('/api/dashboard/summary').json()
    assert (summary['total'], summary['benign'], summary['suspicious']) == (5, 2, 3)
    assert summary['false_positive_rate'] == summary['reference_recall'] == .5
    assert summary['false_positive_count'] == 1 and summary['labeled_records'] == 4
    trends = authorized.get('/api/dashboard/trends').json()['items']
    assert sum(row['total'] for row in trends) == 5 and sum(row['alerts'] for row in trends) == 3
    distribution = authorized.get('/api/dashboard/attack-distribution').json()
    assert sum(row['count'] for row in distribution['items']) == 3


@pytest.mark.parametrize('dataset', ['cicids2017', 'cse_cic_ids2018', 'unsw_nb15'])
@pytest.mark.parametrize('family', ['random_forest', 'xgboost'])
def test_actual_shap_for_submitted_record_and_cached_retrieval(authorized, fixtures, dataset, family):
    detection = authorized.post('/api/predictions', json=payload(fixtures, dataset)).json()
    path = '/api/detections/'+detection['id']+'/explanation?family='+family
    result = authorized.get(path)
    assert result.status_code == 200, result.text
    explanation = result.json()
    assert explanation['cached'] is False and explanation['class_id'] == 1
    assert explanation['model_version'] == detection['model_version_id']
    assert len(explanation['contributions']) == (185 if dataset == 'unsw_nb15' else 76 if dataset == 'cicids2017' else 79)
    actual_sum = sum(row['value'] for row in explanation['contributions'])
    np.testing.assert_allclose(explanation['base_value']+actual_sum, explanation['model_output'], rtol=2e-5, atol=2e-5)
    if explanation['output_space'] == 'probability':
        np.testing.assert_allclose(explanation['model_output'], detection['rf_probability' if family == 'random_forest' else 'xgb_probability'], rtol=2e-5, atol=2e-5)
    assert authorized.get(path).json()['cached'] is True


def test_concurrency_limit_does_not_fabricate_results(authorized, fixtures):
    lock = authorized.app.state.models.lock
    lock.acquire()
    try:
        result = authorized.post('/api/predictions', json=payload(fixtures))
        assert result.status_code == 429 and result.json()['error']['code'] == 'inference_busy'
    finally:
        lock.release()
    assert authorized.get('/api/detections').json()['total'] == 0


def test_missing_artifacts_degraded_readiness_and_safe_database_error(authorized, tmp_path, monkeypatch):
    settings = authorized.app.state.settings.model_copy(update={'project_root': tmp_path})
    missing = HybridService(settings)
    assert not missing.ready
    with pytest.raises(AppError, match='unavailable'):
        with missing.hold('cicids2017'): pass
    with monkeypatch.context() as patch:
        patch.setattr(authorized.app.state, 'models', missing)
        result = authorized.get('/api/health')
        assert result.status_code == 503 and result.json()['database']['connected']
    with monkeypatch.context() as patch:
        def failed(): raise SQLAlchemyError('private database password and internal path')
        patch.setattr(authorized.app.state, 'session_factory', failed)
        result = authorized.get('/api/detections')
        assert result.status_code == 503 and 'private database password' not in result.text


def test_postgresql_constraints_migration_indexes_and_rollback(authorized):
    engine = authorized.app.state.engine
    inspector = inspect(engine)
    expected = {'users', 'auth_sessions', 'model_versions', 'submission_batches', 'traffic_records', 'detections', 'alerts', 'explanations', 'alembic_version'}
    assert expected.issubset(inspector.get_table_names())
    assert 'ix_detection_dataset_decision_created' in {row['name'] for row in inspector.get_indexes('detections')}
    assert len(inspector.get_foreign_keys('detections')) == 2
    with engine.connect() as connection:
        assert connection.scalar(text('SELECT version_num FROM alembic_version')) == 'w7_0001'
    user = authorized.get('/api/auth/me').json()['id']
    with authorized.app.state.session_factory() as session:
        batch = SubmissionBatch(user_id=uuid.UUID(user), dataset='cicids2017', source='test', received=1, accepted=1, rejected=0, errors=[])
        session.add(batch);session.flush();identifier = batch.id
        session.add(TrafficRecord(batch_id=identifier, user_id=uuid.UUID(user), dataset='cicids2017', row_number=1, features={}, source_metadata={}, ground_truth=7))
        with pytest.raises(IntegrityError): session.flush()
        session.rollback()
        assert session.get(SubmissionBatch, identifier) is None
        assert session.scalar(select(func.count(TrafficRecord.id))) == 0
