import copy
from datetime import timedelta
import json
from pathlib import Path
import uuid
import pytest
from sqlalchemy import select,func,text
from backend.app.db.models import now,Detection
from backend.app.db.monitoring import CaptureWorker,CaptureSession,CaptureFlow
from src.traffic_capture.demo import frame,write_pcap,demo_records
from src.traffic_capture.flows import FlowManager
from src.traffic_capture.packets import parse_packet


def worker(auth,available=True):
    identifier=str(uuid.uuid4())
    response=auth.post('/api/monitoring/workers/register',json={'id':identifier,'name':'isolated-test-worker','interfaces':[{'name':'lo','index':1,'platform':'Linux','allowed':available,'capture_available':available,'scope':'isolated test namespace'}]})
    assert response.status_code==200
    return identifier


def start(auth,identifier=None):
    return auth.post('/api/monitoring/start',json={'worker_id':identifier or worker(auth),'interface':'lo','dataset':'cicids2017','authorized':True,'configuration':{'duration':5}})


def native():
    manager=FlowManager();manager.add(parse_packet(frame(),1));return manager.finish()[0]


@pytest.mark.parametrize('path',['/interfaces','/status','/sessions','/compatibility'])
def test_monitoring_requires_authentication(client,path):
    assert client.get('/api/monitoring'+path).status_code==401


def test_worker_interfaces_are_explicit_and_duplicate_start_blocked(auth):
    identifier=worker(auth)
    assert auth.get('/api/monitoring/interfaces').json()['items'][0]['capture_available']
    row=start(auth,identifier);assert row.status_code==201
    assert start(auth,identifier).status_code==409
    first=auth.get(f'/api/monitoring/workers/{identifier}/poll').json()
    second=auth.get(f'/api/monitoring/workers/{identifier}/poll').json()
    assert first['claimed'] is True and second['claimed'] is False


def test_unavailable_and_unknown_interface_rejected(auth):
    identifier=worker(auth,False)
    assert start(auth,identifier).status_code==409
    response=auth.post('/api/monitoring/start',json={'worker_id':identifier,'interface':'unknown','authorized':True})
    assert response.status_code==409


def test_explicit_authorization_is_required(auth):
    assert auth.post('/api/monitoring/start',json={'worker_id':worker(auth),'interface':'lo'}).status_code==422


def test_progress_stop_and_permission_error(auth):
    row=start(auth).json();identifier=row['id']
    result=auth.post(f'/api/monitoring/sessions/{identifier}/progress',json={'statistics':{'packets':8}})
    assert result.status_code==200
    assert auth.post('/api/monitoring/stop').json()['status']=='stopping'
    assert auth.post(f'/api/monitoring/sessions/{identifier}/progress',json={'statistics':{'packets':8},'status':'failed','error_code':'capture_permission_denied'}).status_code==200
    saved=auth.get('/api/monitoring/sessions/'+identifier).json()
    assert saved['statistics']['packets']==8 and saved['error_code']=='capture_permission_denied'


def test_actual_model_contracts_and_no_prediction_for_capture_flow(auth,monkeypatch):
    reports=auth.get('/api/monitoring/compatibility').json()['items']
    assert sorted(row['required_count'] for row in reports)==[34,76,77]
    assert all(not row['compatible'] for row in reports)
    def forbidden(*args):raise AssertionError('A blocked flow reached model inference')
    monkeypatch.setattr(auth.app.state.models,'predict',forbidden)
    identifier=start(auth).json()['id']
    response=auth.post(f'/api/monitoring/sessions/{identifier}/flows',json={'records':[native()]})
    assert response.status_code==200 and response.json()['predicted']==0
    detail=auth.get('/api/monitoring/flows/'+response.json()['items'][0]['id']).json()
    assert detail['features']['forward']['packets']==1 and detail['detection_id'] is None
    with auth.app.state.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Detection))==0


def test_retry_is_idempotent_conflict_rolls_back(auth):
    identifier=start(auth).json()['id'];row=native();url=f'/api/monitoring/sessions/{identifier}/flows'
    a=auth.post(url,json={'records':[row]}).json();b=auth.post(url,json={'records':[row]}).json()
    assert a['items'][0]['id']==b['items'][0]['id']
    changed=copy.deepcopy(row);changed['finish_reason']='idle_timeout'
    assert auth.post(url,json={'records':[changed]}).status_code==409
    assert auth.get(f'/api/monitoring/sessions/{identifier}/flows').json()['total']==1


def test_partial_native_batch_rejects_payload_and_preserves_valid(auth):
    identifier=start(auth).json()['id'];invalid=native();invalid['payload']='must never be stored'
    result=auth.post(f'/api/monitoring/sessions/{identifier}/flows',json={'records':[invalid,native()]}).json()
    assert result['stored']==1 and result['rejected']==1 and result['errors'][0]['row']==1
    assert 'must never' not in json.dumps(result)


def test_flow_pagination_and_session_history(auth):
    identifier=start(auth).json()['id'];rows=[]
    for sequence in range(1,4):
        row=native();row['sequence']=sequence;rows.append(row)
    auth.post(f'/api/monitoring/sessions/{identifier}/flows',json={'records':rows})
    result=auth.get(f'/api/monitoring/sessions/{identifier}/flows?page=2&page_size=2').json()
    assert result['total']==3 and result['items'][0]['sequence']==3
    assert auth.get('/api/monitoring/sessions').json()['items'][0]['flows_blocked']==3


@pytest.mark.parametrize('filename,content',[('bad.txt',b'bad'),('bad.pcap',b'not pcap'),('empty.pcap',b''),('../outside.pcap',b'bad')])
def test_invalid_uploads(auth,filename,content):
    assert auth.post('/api/monitoring/pcap/upload',files={'file':(filename,content)}).status_code==422


def test_valid_upload_is_private_discardable_and_size_limited(auth,tmp_path):
    path=tmp_path/'demo.pcap';write_pcap(path,demo_records())
    response=auth.post('/api/monitoring/pcap/upload',files={'file':('../../demo.pcap',path.read_bytes())})
    assert response.status_code==201
    data=response.json();assert data['source']=='demo.pcap' and data['statistics']['file_packets']==5
    identifier=data['id'];assert identifier in auth.app.state.monitoring.paths
    assert auth.post(f'/api/monitoring/pcap/{identifier}/stop').json()['status']=='stopped'
    assert identifier not in auth.app.state.monitoring.paths
    assert auth.post('/api/monitoring/pcap/upload',files={'file':('big.pcap',b'x'*1500001)}).status_code==413


def test_worker_lease_interruption_retains_history(auth):
    identifier=worker(auth);session=start(auth,identifier).json()
    with auth.app.state.session_factory() as db:
        db.get(CaptureWorker,uuid.UUID(identifier)).last_seen=now()-timedelta(seconds=60);db.commit()
    assert auth.get('/api/monitoring/status').json()['active'] is None
    saved=auth.get('/api/monitoring/sessions/'+session['id']).json()
    assert saved['status']=='interrupted' and saved['error_code']=='worker_lease_expired'


def test_invalid_stats_and_oversized_batches(auth):
    identifier=start(auth).json()['id']
    assert auth.post(f'/api/monitoring/sessions/{identifier}/progress',json={'statistics':{'payload':'no'}}).status_code==422
    assert auth.post(f'/api/monitoring/sessions/{identifier}/flows',json={'records':[native()]*65}).status_code==422


def test_database_revision_and_foreign_keys(auth):
    with auth.app.state.session_factory() as db:
        assert db.scalar(text('SELECT version_num FROM alembic_version'))=='w7_0001'
        names=set(db.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public'")))
        assert {'capture_sessions','capture_workers','capture_flows'}.issubset(names)
        assert db.scalar(text("SELECT count(*) FROM pg_indexes WHERE indexname='ix_one_active_capture'"))==1


def test_actual_week5_prediction_remains_available_separately(auth):
    root=Path(__file__).resolve().parents[2]
    payload=json.loads((root/'tmp/week6_fixtures.json').read_text())['cicids2017'][1]
    expected=payload.pop('expected')
    result=auth.post('/api/predictions',json=payload)
    assert result.status_code==201
    assert result.json()['final_decision']==1
    assert result.json()['rf_probability']==pytest.approx(expected['rf_probability'],rel=1e-4)


def test_other_authenticated_operator_cannot_control_a_worker(auth):
    import os
    from backend.app.cli import bootstrap
    identifier=worker(auth)
    bootstrap('week7_other_analyst',os.environ['WEEK7_TEST_PASSWORD'],auth.app.state.session_factory,if_absent=True)
    result=auth.post('/api/auth/login',json={'username':'week7_other_analyst','password':os.environ['WEEK7_TEST_PASSWORD']})
    auth.headers['Authorization']='Bearer '+result.json()['access_token']
    assert start(auth,identifier).status_code==403
    assert auth.get(f'/api/monitoring/workers/{identifier}/poll').status_code==403


def test_database_unavailable_is_sanitized_on_monitoring_route(auth,monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError
    def unavailable(*args,**kwargs):raise SQLAlchemyError('private connection details must not leak')
    monkeypatch.setattr(auth.app.state.engine,'connect',unavailable)
    response=auth.get('/api/monitoring/status')
    assert response.status_code==503 and 'private connection' not in response.text


def test_late_stop_cannot_resurrect_a_concurrently_completed_session(auth):
    from threading import Thread,Event
    import time
    identifier=start(auth).json()['id'];attempted=Event();responses=[]
    def stop_request():
        attempted.set()
        responses.append(auth.post(f'/api/monitoring/sessions/{identifier}/stop'))
    with auth.app.state.session_factory() as db:
        row=db.scalar(select(CaptureSession).where(CaptureSession.id==uuid.UUID(identifier)).with_for_update())
        thread=Thread(target=stop_request);thread.start();assert attempted.wait(2)
        time.sleep(.2)
        row.status,row.ended_at='completed',now();db.commit()
    thread.join(timeout=5)
    assert not thread.is_alive() and responses[0].status_code==200
    assert responses[0].json()['status']=='completed'
    assert auth.get('/api/monitoring/status').json()['active'] is None
