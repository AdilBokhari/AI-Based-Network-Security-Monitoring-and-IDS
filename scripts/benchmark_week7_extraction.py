"""Measure a bounded synthetic header workload, without training or model claims."""
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
from time import perf_counter
import tracemalloc

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from traffic_capture.demo import demo_records,write_pcap,frame
from traffic_capture.pcap import PcapReader,replay
from traffic_capture.processing import Extractor
from threading import Event

path=ROOT/'tmp/week7_workload.pcap'
write_pcap(path,demo_records(2000))
write_pcap(ROOT/'tmp/week7_paced.pcap',[(1700000000,frame()),(1700000010,frame(flags=16))])
count=0
def collect(rows):
    global count
    count+=len(rows)
tracemalloc.start()
tick=perf_counter()
extractor=Extractor(collect,{'max_flows':256,'batch_size':32,'queue_capacity':4096})
for timestamp,data,link,progress in replay(PcapReader(path),Event(),0):
    extractor.accept(timestamp,data,link,progress)
extractor.finish()
seconds=perf_counter()-tick
_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
assert extractor.packets==6002 and count==2001 and extractor.batch.dropped==extractor.batch.failed==0
output={'measured_utc':datetime.now(timezone.utc).isoformat(),'workload':'synthetic header-only classic PCAP; 2000 TCP flows and one UDP flow',
        'packets':extractor.packets,'flows':count,'elapsed_seconds':seconds,'packets_per_second':extractor.packets/seconds,
        'flows_per_second':count/seconds,'python_tracemalloc_peak_bytes':peak,'flow_table_limit':256,
        'queue_capacity':4096,'queue_peak':extractor.batch.peak,'queue_dropped':extractor.batch.dropped,
        'failed_submissions':extractor.batch.failed,'submission':'in-process counting sink, not HTTP or model inference',
        'limits':'One local bounded synthetic run with allocation tracing; excludes kernel drops, live throughput and detector inference.'}
folder=ROOT/'results/monitoring';folder.mkdir(exist_ok=True)
(folder/'performance.json').write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8',newline='\n')
print(f"Measured {output['packets']} packets / {count} flows in {seconds:.3f}s; {peak/1024/1024:.2f} MiB traced Python peak; no queue loss")
