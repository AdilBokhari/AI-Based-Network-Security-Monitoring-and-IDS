import json
import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from backend.app.core.config import Settings
from backend.app.cli import bootstrap
from backend.app.db.models import SubmissionBatch
from backend.app.db.monitoring import CaptureSession, CaptureWorker
from backend.app.main import create_app


@pytest.fixture(scope='session')
def client():
    settings=Settings()
    if not settings.database_url.get_secret_value().endswith('/ids_week7_test'):
        pytest.fail('Use scripts/run_week7_backend_tests.py; demonstration databases are forbidden')
    app=create_app(settings)
    bootstrap('week7_test_admin',os.environ['WEEK7_TEST_PASSWORD'],app.state.session_factory,if_absent=True)
    with TestClient(app,raise_server_exceptions=False) as test_client:
        assert test_client.get('/api/health').status_code==200
        yield test_client


@pytest.fixture(autouse=True)
def clean(client):
    with client.app.state.session_factory() as db:
        db.execute(delete(CaptureSession));db.execute(delete(CaptureWorker));db.execute(delete(SubmissionBatch));db.commit()
    client.headers.pop('Authorization',None)


@pytest.fixture
def auth(client):
    result=client.post('/api/auth/login',json={'username':'week7_test_admin','password':os.environ['WEEK7_TEST_PASSWORD']})
    assert result.status_code==200
    client.headers['Authorization']='Bearer '+result.json()['access_token']
    return client
