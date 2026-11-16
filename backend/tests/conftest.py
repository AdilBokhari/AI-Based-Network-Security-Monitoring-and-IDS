import copy
import json
import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from backend.app.core.config import Settings
from backend.app.cli import bootstrap
from backend.app.db.models import SubmissionBatch
from backend.app.main import create_app

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='session')
def client():
    settings = Settings()
    if not settings.database_url.get_secret_value().endswith('/ids_week6_test'):
        pytest.fail('Run scripts/run_week6_backend_tests.py; tests require the isolated ids_week6_test database')
    application = create_app(settings)
    bootstrap('week6_test_admin', os.environ['WEEK6_TEST_PASSWORD'], application.state.session_factory, if_absent=True)
    with TestClient(application, raise_server_exceptions=False) as test_client:
        assert test_client.get('/api/health').status_code == 200
        yield test_client


@pytest.fixture(autouse=True)
def clean_test_records(client):
    with client.app.state.session_factory() as session:
        session.execute(delete(SubmissionBatch))
        session.commit()


@pytest.fixture
def authorized(client):
    result = client.post('/api/auth/login', json={'username': 'week6_test_admin', 'password': os.environ['WEEK6_TEST_PASSWORD']})
    assert result.status_code == 200, result.text
    client.headers['Authorization'] = 'Bearer '+result.json()['access_token']
    yield client
    client.headers.pop('Authorization', None)


@pytest.fixture
def fixtures():
    return copy.deepcopy(json.loads((ROOT/'tmp/week6_fixtures.json').read_text()))


def payload(fixtures, dataset='cicids2017', decision=1, labeled=True):
    row = copy.deepcopy(fixtures[dataset][decision])
    row.pop('expected')
    if not labeled:
        row.pop('ground_truth')
    return row
