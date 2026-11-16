"""Real model controls and monitoring/legacy persistence, without fabricated live predictions."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import time
from dotenv import dotenv_values
import httpx
import numpy as np
import psycopg

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/monitoring'


def save(name,value):
    OUT.mkdir(exist_ok=True)
    (OUT/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def connect():
    values=dotenv_values(ROOT/'.env')
    client=httpx.Client(base_url='http://127.0.0.1:8086',timeout=90,trust_env=False)
    login=client.post('/api/auth/login',json={'username':values['IDS_ADMIN_USERNAME'],'password':values['IDS_ADMIN_PASSWORD']})
    login.raise_for_status();client.headers['Authorization']='Bearer '+login.json()['access_token']
    return client,values


def controls():
    client,_=connect()
    fixtures=json.loads((ROOT/'tmp/week6_fixtures.json').read_text())
    probes,ids=[],[]
    try:
        before=client.get('/api/dashboard/summary').json()['total']
        for dataset,records in fixtures.items():
            for expected_decision,raw in enumerate(records):
                expected=raw['expected'];body={k:v for k,v in raw.items() if k!='expected'}
                body['metadata']={'sensor':'Week 7 independent prepared-model control; not packet-derived'}
                tick=time.perf_counter();result=client.post('/api/predictions',json=body);duration=time.perf_counter()-tick
                assert result.status_code==201,(dataset,result.status_code)
                data=result.json()
                np.testing.assert_allclose([data['rf_probability'],data['xgb_probability'],data['ae_error']],
                    [expected['rf_probability'],expected['xgb_probability'],expected['reconstruction_error']],rtol=1e-4,atol=1e-7)
                assert data['final_decision']==expected_decision
                ids.append(data['id'])
                probes.append({'dataset':dataset,'final_decision':data['final_decision'],'strategy':data['strategy'],
                               'component_scores_match_week5':True,'inference_seconds':data['inference_seconds'],
                               'http_seconds_including_cold_model_load':duration,'model_version_id':data['model_version_id']})
        assert client.get('/api/dashboard/summary').json()['total']==before+6
        (ROOT/'tmp/week7_control_ids.json').write_text(json.dumps(ids),encoding='utf-8')
        save('model_controls.json',{'verified_utc':datetime.now(timezone.utc).isoformat(),
              'source':'independent complete prepared benchmark feature vectors; NOT extracted from captured/replayed packets',
              'actual_predictions':probes,'raw_feature_vectors_committed':False,'capture_to_model_compatibility':False})
        print('Six actual Docker model controls matched Week 5 across all three datasets; these are prepared-flow controls, not capture predictions')
    finally:
        client.post('/api/auth/logout');client.close()


def persistence():
    client,values=connect()
    tables=['traffic_records','detections','alerts','explanations','capture_sessions','capture_flows']
    url=values['DATABASE_URL'].replace('postgresql+psycopg://','postgresql://')
    def counts():
        with psycopg.connect(url,connect_timeout=5) as db:
            return {table:db.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in tables}
    try:
        assert client.get('/api/monitoring/status').json()['active'] is None
        sessions=client.get('/api/monitoring/sessions?page_size=50').json()['items']
        assert sessions and all(row['status'] in ['completed','stopped','interrupted','failed'] for row in sessions)
        before=counts();summary=client.get('/api/dashboard/summary').json()
        control_ids=json.loads((ROOT/'tmp/week7_control_ids.json').read_text())
        browser=json.loads((ROOT/'tmp/week6_browser_ids.json').read_text())
        live=json.loads((ROOT/'tmp/week7_browser_live.json').read_text())
        replay=json.loads((ROOT/'tmp/week7_browser_replay.json').read_text())
        retained=[live['session_id'],replay['session_id']]
        rows={identifier:client.get('/api/monitoring/sessions/'+identifier).json() for identifier in retained}
        outcomes=[]
        for name,args in [('restart',['restart']),('recreate',['up','-d','--force-recreate','--wait','--wait-timeout','120'])]:
            subprocess.run(['docker','compose','--profile','capture',*args],cwd=ROOT,check=True)
            for _ in range(60):
                try:
                    if client.get('/api/health',timeout=3).status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(1)
            else:raise AssertionError('Application did not recover')
            assert counts()==before and client.get('/api/dashboard/summary').json()==summary
            for identifier,expected in rows.items():
                assert client.get('/api/monitoring/sessions/'+identifier).json()==expected
            for identifier in control_ids:
                assert client.get('/api/detections/'+identifier).status_code==200
            assert client.get('/api/alerts/'+browser['alert_id']).json()['acknowledged'] is True
            assert client.get('/api/auth/me').status_code==200
            outcomes.append({'operation':name,'sql_counts_equal':True,'monitoring_metadata_equal':True,
                             'six_prepared_predictions_retained':True,'acknowledgment_retained':True,'auth_session_retained':True})
            print('Verified monitoring + prepared-flow persistence:',name,flush=True)
        with psycopg.connect(url,connect_timeout=5) as db:
            migration=db.execute('SELECT version_num FROM alembic_version').fetchone()[0]
        assert migration=='w7_0001'
        save('persistence.json',{'verified_utc':datetime.now(timezone.utc).isoformat(),'operations':outcomes,
                               'sql_counts':before,'migration':migration,'named_volume':'ids-week6_postgres_data','volume_removed':False,
                               'no_active_capture_after_recovery':client.get('/api/monitoring/status').json()['active'] is None})
    finally:
        client.post('/api/auth/logout');client.close()


def interruption():
    """Verify that a native worker stops receiving when backend recovery removes its job."""
    client,_=connect()
    def sockets():
        output=subprocess.run(['docker','compose','exec','-T','capture-worker','python','-c',
            "print(max(0,len(open('/proc/net/packet').read().splitlines())-1))"],cwd=ROOT,check=True,capture_output=True,text=True).stdout
        return int(output.strip())
    try:
        assert client.get('/api/monitoring/status').json()['active'] is None and sockets()==0
        result=client.post('/api/monitoring/start',json={'worker_id':'8ed345b7-9e1a-4fb1-8b5f-7717aab70001',
            'interface':'lo','dataset':'cicids2017','authorized':True,'configuration':{'duration':0}})
        assert result.status_code==201
        identifier=result.json()['id']
        for _ in range(30):
            if sockets()==1:break
            time.sleep(.3)
        else:raise AssertionError('Explicit capture did not open its expected socket')
        subprocess.run(['docker','compose','restart','backend'],cwd=ROOT,check=True)
        for _ in range(60):
            try:
                if client.get('/api/health',timeout=3).status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(1)
        else:raise AssertionError('Backend did not recover')
        for _ in range(30):
            if sockets()==0:break
            time.sleep(.3)
        else:raise AssertionError('Worker retained a raw capture socket after its session was interrupted')
        session=client.get('/api/monitoring/sessions/'+identifier).json()
        assert session['status']=='interrupted' and session['error_code']=='backend_restarted'
        assert client.get('/api/monitoring/status').json()['active'] is None
        save('interruption.json',{'verified_utc':datetime.now(timezone.utc).isoformat(),
             'scope':'explicit isolated Linux loopback, no traffic generated in this interruption check',
             'raw_socket_count_before_start':0,'raw_socket_count_during_capture':1,'raw_socket_count_after_backend_recovery':0,
             'session_status':'interrupted','error_code':'backend_restarted','worker_process_survived':True,
             'capture_resumed_automatically':False,'metadata_retained':True})
        print('Verified backend interruption: raw capture socket closed, metadata retained, worker did not resume capture')
    finally:
        client.post('/api/auth/logout');client.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=['controls','interruption','persistence'])
    {'controls':controls,'interruption':interruption,'persistence':persistence}[parser.parse_args().phase]()
