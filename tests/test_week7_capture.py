from threading import Event
from unittest.mock import patch
import pytest
from traffic_capture.capture import interfaces,capture
from traffic_capture.processing import BatchProcessor,Extractor
from traffic_capture.demo import frame


def test_interface_enumeration_does_not_arm_or_start_capture():
    with patch('traffic_capture.capture.socket.if_nameindex',return_value=[(1,'lo')]):
        rows=interfaces()
    assert rows[0]['name']=='lo' and not rows[0]['allowed'] and not rows[0]['capture_available']


def test_bad_interface_and_unarmed_capture():
    with patch('traffic_capture.capture.interfaces',return_value=[{'name':'lo'}]):
        with pytest.raises(ValueError,match='unavailable'):capture('bad',Event(),1,lambda *a:None,[])
        with pytest.raises(PermissionError,match='not_armed'):capture('lo',Event(),1,lambda *a:None,[])


def test_permission_failure_is_propagated_without_payload_logging():
    with patch('traffic_capture.capture.interfaces',return_value=[{'name':'lo'}]),patch('traffic_capture.capture.platform.system',return_value='Linux'),patch('traffic_capture.capture.socket.AF_PACKET',17,create=True),patch('traffic_capture.capture.socket.socket',side_effect=PermissionError):
        with pytest.raises(PermissionError):capture('lo',Event(),1,lambda *a:None,['lo'])


def test_capture_already_stopped_does_not_receive():
    stop=Event();stop.set()
    with patch('traffic_capture.capture.interfaces',return_value=[{'name':'lo'}]),patch('traffic_capture.capture.platform.system',return_value='Linux'),patch('traffic_capture.capture.socket.AF_PACKET',17,create=True),patch('traffic_capture.capture.socket.socket') as sock:
        capture('lo',stop,1,lambda *a:None,['lo'])
        sock.return_value.__enter__.return_value.recvfrom.assert_not_called()


def test_transient_retry_then_delivery_and_permanent_failure():
    calls=[]
    class Transient(Exception):transient=True
    def submit(rows):
        calls.append(rows)
        if len(calls)==1:raise Transient()
    batch=BatchProcessor(submit,retries=3,backoff=.001);batch.put({'sequence':1});batch.finish()
    assert len(calls)==2 and batch.sent==1 and batch.failed==0
    def permanent(rows):raise ValueError('invalid')
    batch=BatchProcessor(permanent);batch.put({'sequence':1});batch.finish()
    assert batch.failed==1 and not batch.sent


def test_bounded_queue_overflow_does_not_block_capture():
    hold=Event()
    batch=BatchProcessor(lambda rows:hold.wait(2),batch_size=1,capacity=1)
    for i in range(100):batch.put({'sequence':i})
    hold.set();batch.finish()
    assert batch.dropped>0 and batch.peak<=1
    assert batch.sent+batch.dropped==100


def test_shared_extractor_flushes_incomplete_flows_and_bad_packets():
    rows=[]
    extractor=Extractor(lambda batch:rows.extend(batch))
    extractor.accept(1,frame(),1);extractor.accept(2,b'invalid',1);extractor.finish()
    assert len(rows)==1 and rows[0]['finish_reason']=='capture_stopped'
    assert extractor.stats()['packets']==2 and extractor.stats()['packet_errors']==1


def test_partial_api_acceptance_is_accounted_without_retrying_invalid_rows():
    hold=Event();submitted=[]
    def submit(rows):
        submitted.extend(rows)
        return {'stored':0,'rejected':len(rows)}
    batch=BatchProcessor(submit);batch.put({'sequence':1});batch.finish()
    assert len(submitted)==1 and batch.sent==0 and batch.failed==1


@pytest.mark.parametrize('interface,packets',[('eth0',[(b'outgoing',('eth0',0,4))]),('lo',[(b'outgoing',('lo',0,4)),(b'incoming',('lo',0,0))])])
def test_outgoing_physical_packets_retained_but_loopback_duplicate_removed(interface,packets):
    stop=Event();seen=[]
    def accept(timestamp,data,*args):seen.append(data);stop.set()
    with patch('traffic_capture.capture.interfaces',return_value=[{'name':interface}]),patch('traffic_capture.capture.platform.system',return_value='Linux'),patch('traffic_capture.capture.socket.AF_PACKET',17,create=True),patch('traffic_capture.capture.socket.socket') as sock:
        sock.return_value.__enter__.return_value.recvfrom.side_effect=packets
        capture(interface,stop,1,accept,[interface])
    assert seen==([b'outgoing'] if interface=='eth0' else [b'incoming'])


@pytest.mark.parametrize('origin',['http://example.com','http://127.0.0.1:8126@evil.example','http://localhost:8126/api','https://example.com/?token=bad','https://user:password@example.com'])
def test_worker_origin_validation_rejects_remote_http_userinfo_and_paths(origin):
    from traffic_capture.client import ApiClient
    with pytest.raises(ValueError):ApiClient(origin,token='isolated-unit-token')


@pytest.mark.parametrize('origin',['http://127.0.0.1:8126','http://backend:8000','https://example.com'])
def test_worker_origin_accepts_local_or_https_without_network_access(origin):
    from traffic_capture.client import ApiClient
    client=ApiClient(origin,token='isolated-unit-token');client.close()
