import pytest
from traffic_capture.demo import frame
from traffic_capture.packets import parse_packet
from traffic_capture.flows import FlowManager, Moments


def test_bidirectional_tcp_flow_statistics_and_flags():
    manager=FlowManager()
    manager.add(parse_packet(frame(flags=2),1))
    manager.add(parse_packet(frame('192.0.2.20','192.0.2.10',443,12000,flags=18),1.25))
    manager.add(parse_packet(frame(flags=16),2))
    row=manager.finish()[0]
    assert (row['packets'],row['ip_bytes'],row['duration_us'])==(3,120,1e6)
    assert row['forward']['packets']==2 and row['backward']['packets']==1
    assert row['forward']['iat_us']['sum']==1e6
    assert row['iat_us']['mean']==500000
    assert row['iat_us']['std_population']==250000
    assert row['tcp_flags']['syn']==2 and row['tcp_flags']['ack']==2
    assert row['ip_length']['std_population']==0


def test_single_packet_has_unavailable_rate_and_iat_not_fabricated_zero():
    manager=FlowManager();manager.add(parse_packet(frame(protocol=17),1));row=manager.finish()[0]
    assert row['duration_us']==0 and row['packets_per_second'] is None
    assert row['iat_us']['mean'] is None and row['backward']['initial_tcp_window'] is None


@pytest.mark.parametrize('idle,active,later,reason',[(1,10,2,'idle_timeout'),(10,10,12,'active_timeout')])
def test_expiry(idle,active,later,reason):
    manager=FlowManager(idle,active);manager.add(parse_packet(frame(),1))
    assert manager.expire(later)[0]['finish_reason']==reason
    assert not manager.flows


def test_capacity_cleanup_multiple_flows_and_udp():
    manager=FlowManager(max_flows=1);manager.add(parse_packet(frame(),1))
    expired=manager.add(parse_packet(frame(sport=12001,protocol=17),2))
    assert expired[0]['finish_reason']=='capacity_eviction'
    assert len(manager.flows)==1 and manager.finish()[0]['protocol']=='udp'


def test_tcp_reset_finalizes_and_out_of_order_is_reported():
    manager=FlowManager();manager.add(parse_packet(frame(),2))
    assert manager.add(parse_packet(frame(),1))==[] and manager.out_of_order==1
    assert manager.add(parse_packet(frame(flags=4),3))[0]['finish_reason']=='tcp_reset'


def test_stable_population_and_sample_variance():
    moments=Moments()
    for value in [1,2,3,4]:moments.add(value)
    assert moments.view()['mean']==2.5
    assert moments.view()['std_population']==pytest.approx(1.25**.5)
    assert moments.view()['std_sample']==pytest.approx((5/3)**.5)
