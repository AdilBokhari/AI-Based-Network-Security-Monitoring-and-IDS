"""Final read-only Week 7 evidence audit; preserves prior models/notebooks/results."""
from datetime import datetime,timezone
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import xml.etree.ElementTree as ET
from PIL import Image
from dotenv import dotenv_values
import httpx
import psycopg
from validate_week6_delivery import sha,command,test_count,read

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/monitoring'


def audit():
    assert command('git','branch','--show-current')=='Week-7-Live-Traffic-Capture-and-Flow-Extraction'
    protected=['src/models','src/anomaly_detection','src/hybrid_ids','src/data_preprocessing','notebooks','reports/week2',
               'results/model_evaluation','results/anomaly_detection','results/hybrid_ids','results/application',
               'configs','requirements.txt','.gitattributes','backend/requirements.txt','backend/requirements.in',
               'docs/screenshots/week6']
    assert command('git','diff','603293e','--',*protected)=='','Prior protected implementation/evidence changed'
    previous=read(ROOT/'results/application/validation.json')
    for notebook in previous['prior_notebooks_unchanged']:
        assert sha(ROOT/'notebooks'/notebook['notebook'])==notebook['sha256']
    prior=read(ROOT/'results/hybrid_ids/preflight.json')['prior_supervised_models']
    for entry in prior:
        metadata=read(ROOT/entry['directory']/'metadata.json')
        assert sha(ROOT/entry['directory']/metadata['model_file'])==entry['model_sha256']
    for dataset in ['cicids2017','cse_cic_ids2018','unsw_nb15']:
        config=read(ROOT/f'models/hybrid_ids/{dataset}/configuration.json')
        ae=config['components']['autoencoder'];folder=ROOT/ae['directory']
        assert sha(folder/'model.pt')==ae['model_sha256'] and sha(folder/'preprocessing.joblib')==ae['preprocessing_sha256']
        for record in read(ROOT/f'results/hybrid_ids/{dataset}/shap_summary.json'):
            assert sha(ROOT/record['array_path'])==record['array_sha256']
    offline=test_count(ROOT/'tmp/week7_offline_tests.xml',152)
    backend=test_count(ROOT/'tmp/week6_backend_tests.xml',45)
    monitoring=test_count(ROOT/'tmp/week7_backend_tests.xml',24)
    ui=read(ROOT/'tmp/week7_frontend_tests.json')
    assert ui['success'] and ui['numPassedTests']==18 and ui['numFailedTests']==ui['numPendingTests']==0
    browser=read(ROOT/'tmp/week7_all_e2e.json')['stats']
    assert browser['expected']==6 and browser['unexpected']==browser['skipped']==browser['flaky']==0
    core={}
    for case in ET.parse(ROOT/'tmp/week7_offline_tests.xml').getroot().findall('.//testcase'):
        name=case.attrib['classname'].split('.')[-1]
        if name.startswith('test_week7_'):core[name]=core.get(name,0)+1
    assert sum(core.values())==55 and offline-sum(core.values())==97
    contracts=read(OUT/'compatibility.json')['contracts']
    assert sum(c['required_count'] for c in contracts)==187 and all(not c['compatible'] for c in contracts)
    controls=read(OUT/'model_controls.json')
    assert len(controls['actual_predictions'])==6 and all(row['component_scores_match_week5'] for row in controls['actual_predictions'])
    interruption=read(OUT/'interruption.json')
    assert interruption['raw_socket_count_during_capture']==1 and interruption['raw_socket_count_after_backend_recovery']==0
    assert interruption['capture_resumed_automatically'] is False and interruption['metadata_retained']
    persistence=read(OUT/'persistence.json')
    assert [row['operation'] for row in persistence['operations']]==['restart','recreate']
    assert persistence['volume_removed'] is False and persistence['no_active_capture_after_recovery']
    for row in persistence['operations']:
        assert all(value is True for key,value in row.items() if key!='operation')
    replay=read(ROOT/'tmp/week7_browser_replay.json');live=read(ROOT/'tmp/week7_browser_live.json')
    assert replay['packets']==11 and replay['flows']==4 and replay['predictions']==0
    assert live['packets']==8 and live['flows']>=1 and live['predictions']==0 and live['status']=='stopped'
    command('docker','compose','--profile','capture','config','--quiet')
    services={}
    for service in ['db','backend','frontend','capture-worker']:
        inspect=json.loads(command('docker','inspect','ids-week6-'+service+'-1'))[0]
        assert inspect['State']['Running']
        if service!='capture-worker':assert inspect['State']['Health']['Status']=='healthy'
        services[service]={'running':True,'image_id':inspect['Image'],'health':inspect['State'].get('Health',{}).get('Status','worker uses API heartbeat')}
        if service=='capture-worker':
            host=inspect['HostConfig']
            assert host['Privileged'] is False
            assert {value.removeprefix('CAP_') for value in host['CapDrop']}=={'ALL'}
            assert {value.removeprefix('CAP_') for value in host['CapAdd']}=={'NET_RAW'}
            assert host['ReadonlyRootfs'] and host['NetworkMode']!='host'
            assert not any(m['Destination'] in ['/app/models','/app/artifacts','/var/run/docker.sock'] for m in inspect['Mounts'])
            assert not any(value.startswith(('DATABASE_URL=','POSTGRES_PASSWORD=','JWT_SECRET=')) for value in inspect['Config']['Env'])
    backend_mounts=json.loads(command('docker','inspect','--format','{{json .Mounts}}','ids-week6-backend-1'))
    assert all(any(m['Destination']==destination and m['RW'] is False for m in backend_mounts) for destination in ['/app/models','/app/artifacts','/app/results/hybrid_ids'])
    code="""import hashlib,json,pathlib
root=pathlib.Path('/app')
files=[*(root/'backend').rglob('*.py'),*(root/'src/traffic_capture').rglob('*.py')]
print(json.dumps({str(p.relative_to(root)):hashlib.sha256(p.read_bytes().replace(b'\\r\\n',b'\\n')).hexdigest() for p in files}))"""
    container=json.loads(command('docker','compose','exec','-T','backend','python','-c',code))
    local={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
           for folder in ['backend','src/traffic_capture'] for p in (ROOT/folder).rglob('*.py')}
    assert container==local,'Running backend/capture code differs from delivered source'
    values=dotenv_values(ROOT/'.env')
    with httpx.Client(base_url='http://127.0.0.1:8086',timeout=20,trust_env=False) as client:
        assert client.get('/monitoring').status_code==200
        assert client.get('/api/monitoring/status').status_code==401
        login=client.post('/api/auth/login',json={'username':values['IDS_ADMIN_USERNAME'],'password':values['IDS_ADMIN_PASSWORD']})
        assert login.status_code==200;client.headers['Authorization']='Bearer '+login.json()['access_token']
        status=client.get('/api/monitoring/status').json();assert status['active'] is None
        available=client.get('/api/monitoring/interfaces').json()['items']
        assert any(i['worker_id']=='8ed345b7-9e1a-4fb1-8b5f-7717aab70001' and i['name']=='lo' and i['capture_available'] for i in available)
        assert all(not row['compatible'] for row in client.get('/api/monitoring/compatibility').json()['items'])
        paths=client.get('/openapi.json').json()['paths']
        operations=[{'path':path,'method':method.upper()} for path,items in paths.items() for method in items if method in ['get','post','patch']]
        assert len(operations)==40 and sum(row['path'].startswith('/api/monitoring') for row in operations)==18
        # Prove current built UI assets match a local production build, not an older frontend image.
        assets={}
        for file in (ROOT/'frontend/dist').rglob('*'):
            if file.is_file():
                name=file.relative_to(ROOT/'frontend/dist').as_posix()
                response=client.get('/'+name);assert response.status_code==200
                assert hashlib.sha256(response.content).hexdigest()==sha(file),'Served UI asset mismatch: '+name
                assets[name]=sha(file)
        assert client.post('/api/auth/logout').status_code==200
    url=values['DATABASE_URL'].replace('postgresql+psycopg://','postgresql://')
    with psycopg.connect(url,connect_timeout=5) as db:
        counts={table:db.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in persistence['sql_counts']}
        assert counts==persistence['sql_counts']
        assert db.execute('SELECT version_num FROM alembic_version').fetchone()[0]=='w7_0001'
        assert db.execute('SELECT count(*) FROM capture_flows WHERE detection_id IS NOT NULL').fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM capture_flows WHERE processing_status <> 'blocked_feature_parity'").fetchone()[0]==0
    screenshots=[]
    for path in sorted((ROOT/'docs/screenshots/week7').glob('*.png')):
        with Image.open(path) as picture:picture.verify()
        with Image.open(path) as picture:
            screenshots.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'width':picture.width,'height':picture.height})
    assert len(screenshots)==7
    native=(ROOT/'tmp/week7_native_interfaces.json').read_bytes()
    inventory=json.loads(native.decode('utf-16' if native.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'))
    assert inventory and all(not row['capture_available'] for row in inventory)
    result={'audited_utc':datetime.now(timezone.utc).isoformat(),'branch':command('git','branch','--show-current'),
            'base_commit':command('git','rev-parse','603293e'),
            'status':'capture/replay integration verified; capture-derived model prediction acceptance INCOMPLETE',
            'tests':{'previous_offline':97,'new_capture_core':55,'previous_backend_regression':backend,'new_monitoring_api_db':monitoring,
                     'frontend':ui['numPassedTests'],'real_browser':browser['expected'],'total_passed':offline+backend+monitoring+ui['numPassedTests']+browser['expected'],
                     'failed':0,'skipped':0,'core_by_module':core},
            'services':services,'capture_worker_only_net_raw':True,'artifact_mounts_read_only':True,
            'running_backend_capture_source_matches':True,'source_sha256':local,'served_ui_build_sha256':assets,
            'api_operations':operations,'previous_tree_weights_unchanged':len(prior),'previous_autoencoders_unchanged':3,
            'previous_shap_arrays_unchanged':12,'prior_notebooks_unchanged':previous['prior_notebooks_unchanged'],
            'prior_week6_evidence_preserved':True,'native_platform':platform.platform(),'native_admin':bool(ctypes.windll.shell32.IsUserAnAdmin()) if platform.system()=='Windows' else None,
            'native_scapy_installed':bool(importlib.util.find_spec('scapy')),'native_interface_count':len(inventory),
            'windows_physical_capture_verified':False,'live_demo':{k:v for k,v in live.items() if k!='session_id'},
            'pcap_demo':{k:v for k,v in replay.items() if k!='session_id'},'prepared_model_controls':6,
            'capture_model_compatible_datasets':[],'interruption_verified':interruption,'sql_counts':counts,'migration':'w7_0001','screenshots':screenshots,
            'unverified_requirements':['captured-flow actual IDS prediction','capture-associated alert/SHAP','Windows physical-interface capture','high-rate/kernel-drop characterization','durable queue recovery']}
    (OUT/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('WEEK 7 DELIVERY AUDIT PASSED:',result['tests']['total_passed'],'automated tests; 40 API operations; 4 services; 7 screenshots; capture-to-model gate correctly remains CLOSED')
    return result


if __name__=='__main__':audit()
