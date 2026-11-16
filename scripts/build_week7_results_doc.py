"""Write the execution report from audited evidence; never mark blocked inference complete."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def build():
    read=lambda name:json.loads((ROOT/'results/monitoring'/name).read_text())
    audit=read('validation.json');performance=read('performance.json');persistence=read('persistence.json');controls=read('model_controls.json')
    tests=audit['tests'];core=tests['core_by_module'];live=audit['live_demo']
    categories=[('Packet capture / queue / transport',core['test_week7_capture'],'Hardware-dependent failure paths use controlled mocks; actual loopback is separately demonstrated'),
                ('PCAP replay',core['test_week7_replay'],'Four endian/timestamp formats, malformed/empty/large files, pacing/interruption/progress'),
                ('Packet parsing / flow extraction',core['test_week7_packets']+core['test_week7_flows'],'TCP/UDP/IPv4/IPv6/VLAN, independent counts/bytes/IAT/deviation/flags/expiry/bounds'),
                ('Feature compatibility',core['test_week7_compatibility'],'Actual 76/77/34 saved schemas and fail-closed adapters; not semantic parity success'),
                ('New backend monitoring APIs',tests['new_monitoring_api_db']-4,'Real PostgreSQL and model readiness; auth/owner/start/stop/validation/partial batches/outage/leases'),
                ('New database-focused cases',4,'Unique retry/content conflict, pagination/history, migration/index state and concurrent terminal/stop serialization; no double counting'),
                ('Frontend',tests['frontend'],'18 isolated UI/network-contract tests, including six monitoring cases'),
                ('End-to-end browser',tests['real_browser'],'Three existing actual-model workflows plus PCAP extraction, live loopback, paced replay stop'),
                ('Prior offline regression',tests['previous_offline'],'All original preprocessing/model/AE/fusion/SHAP unit cases retained'),
                ('Prior backend/DB/model regression',tests['previous_backend_regression'],'Actual pipelines and supervised SHAP; migration-head expectation advanced to w7_0001')]
    assert sum(row[1] for row in categories)==tests['total_passed']
    lines=['# Week 7 execution, evidence and remaining acceptance gates','',
           '**Capture/replay and monitoring integration are implemented and verified. The complete live IDS prediction objective remains incomplete.** No current capture-derived dataset contract has verified parity with the frozen model features, so all captured flows remain unclassified. Native Windows physical-interface capture is also unverified without its driver/permissions. These are explicitly open requirements, not successful model predictions.','',
           f"Audited UTC: `{audit['audited_utc']}`. Branch: `{audit['branch']}`, based on Week 6 `{audit['base_commit'][:7]}`. Spaces in the requested title were replaced because Git rejects them. Commit and remote verification are reported at publication.",'',
           '## Implementation and decisions','',
           '- `src/traffic_capture/`: standard-library classic-PCAP parser/replay, header parser, Linux AF_PACKET/optional Windows Scapy capture, bounded bidirectional statistics/expiry, API-only transport/worker, queue/retry accounting, synthetic header fixture generator and separate fail-closed dataset adapters.',
           '- `backend/app/api/monitoring.py`, monitoring schemas/service/ORM and `w7_0001`: 18 authenticated operations, worker/owner controls, one-active-session constraint, private temporary upload handling, SQL session/flow counts, idempotent partial batches and history. Existing prepared prediction APIs/models remain in place.',
           '- `frontend/src/pages/Monitoring.tsx`: lazy connected monitoring page, interface/consent/start/stop, replay/pacing/discard, visible-only polling, statistics/errors, history/pagination/native flow evidence and nullable genuine detection links. The shared fetch hook now associates data with its request path and aborts obsolete requests.',
           '- Existing Compose default services/ports/volume remain. An opt-in isolated worker reuses the image with only NET_RAW, read-only filesystem, no host network/model mounts/DB credentials and explicit loopback arming. Starting the worker or application never starts capture.',
           '- Actual Windows interface discovery ran without capture. Scapy/Npcap/TShark were absent and the operator was not an administrator. The Linux loopback demonstration does not imply Windows host capture.',
           '- No model training, preprocessing refit, replacement predictions, packet-payload inspection/storage from live capture, public attack traffic, cloud deployment or distributed streaming was introduced. Historical Week 6 screenshots/results and original ML source/configuration/notebooks are preserved.','',
           '## Packet, replay and model outcomes','',
           f"The browser uploaded a genuine synthetic header-only PCAP through Nginx/FastAPI, replayed **{audit['pcap_demo']['packets']} packets into {audit['pcap_demo']['flows']} flows**, persisted them in PostgreSQL and displayed their feature-parity blocks. It inspected native feature evidence and verified the 390px layout without document overflow. Original-time replay was also stopped while waiting for the next packet, and incomplete flow metadata was flushed.",'',
           f"An explicitly authorized Start action selected only the isolated Linux worker's `lo` interface. Four self-generated UDP request/reply pairs produced **{live['packets']} observed packets and {live['flows']} persisted flow**, followed by an explicit Stop and retained history. This was benign traffic within the same container, not a port scan or a Windows physical interface. No attack classification was expected or forced.",'',
           'All captured/replayed flows have **zero model predictions** and no associated alert/SHAP because compatibility is blocked. Their zero benign/suspicious counts mean there were no classifications; they are not benign labels. All 187 required features were inspected against the saved contracts. CIC extractor/version/unit/bulk/subflow/active semantics remain unverified; UNSW additionally requires application/history semantics. The per-field matrix records candidates and observed derivative ranges without treating them as training-only/live validity bounds.','',
           'Six independent complete prepared benchmark vectors were separately submitted to the unchanged prediction API. All three actual frozen pipelines matched Week 5 component probabilities/reconstruction scores and selected decisions. Those inputs were **not extracted from the PCAP**. The retained browser regression also generated real RF/XGB SHAP, acknowledged an actual model alert and exercised partial JSON/CSV model batches. This proves earlier inference remains functional, not that live feature compatibility was achieved.','',
           '| Prepared control dataset | Actual controls | Selected strategy | HTTP latency including cold loads (s) |','| --- | ---: | --- | --- |']
    for dataset in ['cicids2017','cse_cic_ids2018','unsw_nb15']:
        rows=[row for row in controls['actual_predictions'] if row['dataset']==dataset]
        lines.append(f"| {dataset} | {len(rows)} | {rows[0]['strategy']} | "+', '.join(f"{row['http_seconds_including_cold_model_load']:.4f}" for row in rows)+' |')
    lines+=['','## Tests actually executed','',
            '| Test category | Tests executed | Passed | Failed | Notes |','| --- | ---: | ---: | ---: | --- |']
    for name,count,note in categories:lines.append(f'| {name} | {count} | {count} | 0 | {note} |')
    lines += [f"| **Automated total** | **{tests['total_passed']}** | **{tests['total_passed']}** | **0** | **0 skipped collected tests; open acceptance requirements remain below** |",'',
              'Docker validation is recorded as four execution checks rather than added to the pytest/browser total: configuration/image/health/permission/source/UI-asset checks, an active-worker backend interruption, ordinary restart persistence, and force-recreation persistence. All four passed. The interruption check observed one raw capture socket while explicitly started, then zero after backend recovery removed its active session; the worker process remained available without resuming capture. Four existing single-class/undefined-metric warnings and existing Starlette/httpx TestClient deprecation warnings remain documented; they were not hidden or presented as failures.','',
              'Commands used (actual artifacts/ignored fixtures and running project PostgreSQL are required):','',
              '```powershell',
              '.venv/Scripts/python.exe -m pytest tests -q --basetemp=tmp/week7_tests --junitxml=tmp/week7_offline_tests.xml',
              '.venv/Scripts/python.exe scripts/run_week6_backend_tests.py',
              '.venv/Scripts/python.exe scripts/run_week7_backend_tests.py',
              'npm.cmd --prefix frontend run test -- --reporter=json --outputFile=../tmp/week7_frontend_tests.json',
              'npm.cmd --prefix frontend run build',
              '.venv/Scripts/python.exe scripts/benchmark_week7_extraction.py',
              '.venv/Scripts/python.exe -m src.traffic_capture.demo tmp/week7_demo.pcap --flows 3',
              'docker compose --profile capture up --build -d',
              'npm.cmd --prefix frontend run test:e2e',
              '.venv/Scripts/python.exe scripts/validate_week7_runtime.py controls',
              '.venv/Scripts/python.exe scripts/validate_week7_runtime.py interruption',
              '.venv/Scripts/python.exe scripts/validate_week7_runtime.py persistence',
              '.venv/Scripts/python.exe scripts/validate_week7_delivery.py',
              '```','',
              'API tests use only `ids_week6_test` and `ids_week7_test`, with explicit guards against the demonstration DB. Browser/control commands add labeled benchmark/demo records; counts reflect those runs, not live traffic volumes or new accuracy estimates. Hardware/transport mocks are confined to isolated tests, not runtime inference.','',
              '## Performance and persistence','',
              f"The bounded synthetic extraction run processed **{performance['packets']} packets / {performance['flows']} flows in {performance['elapsed_seconds']:.3f} seconds** ({performance['packets_per_second']:.1f} packets/s, {performance['flows_per_second']:.1f} flows/s), with **{performance['python_tracemalloc_peak_bytes']/1024/1024:.2f} MiB traced Python peak**, queue peak {performance['queue_peak']}, no drops and no failed deliveries. Its sink only counted batches in-process; it did not include HTTP, SQL or inference. Tracemalloc is not process/container RSS and does not include kernel/NIC buffers. This one workload is not a high-rate or real-time guarantee.",'',
              'The live/replay session records retain measured packet/flow throughput, elapsed time, HTTP submission timing, queue peak/size, rejects and delivery failures. Rates include the artificial traffic schedule and UI/stop delays; they are observations, not capacity benchmarks. Capture and HTTP use different bounded threads; flow expiry currently scans a bounded table.','',
              'Both restart and force-recreation retained exact monitoring metadata and SQL counts, six specifically checked prepared detections, acknowledgment state and the authenticated session. No volume deletion occurred. Migration is `w7_0001`, volume `ids-week6_postgres_data`. Running backend/capture canonical source hashes match the workspace, served UI assets match the local production build, three main services are healthy and the worker is running/heartbeating with its minimum configured capability.','',
              '| Final demonstration table | Rows |','| --- | ---: |']
    for table,count in persistence['sql_counts'].items():lines.append(f'| `{table}` | {count} |')
    lines += ['','Counts include successful verification iterations; screenshots can show earlier snapshots. Model/traffic records include independent prepared controls and previous Week 6 data; capture-flow rows remain separately unclassified. Upload bytes/queues do not persist across recreation and capture never auto-resumes.','',
              '## Reviewed application screenshots','']
    for row in audit['screenshots']:
        path=row['path'].replace('docs/','',1)
        lines.append(f"- [{Path(path).name}]({path}) — {row['width']} × {row['height']}")
    lines += ['','## Unfinished requirements and Week 8 priorities','',
              '1. **Capture-derived actual hybrid IDS predictions, linked model alerts and supervised SHAP are not delivered.** All three live adapters are closed. Resolve trusted extractor/version/unit provenance, acquire independent paired PCAP/CSV evidence, reproduce every required feature and edge case, then review and test an enabled model gate. Do not drop trained columns, fill unavailable fields with zeros, or claim an unrelated benchmark vector came from the PCAP.',
              '2. **Native Windows physical-interface capture is not verified.** Provision the authorized capture driver/library and proper permissions, then validate exact interface identity, direction, offload/duplicate behavior and header parity on the intended host. Current live evidence is isolated Docker Linux loopback only.',
              '3. Kernel/NIC drops, IPv6 extension/fragment handling, additional link formats/protocols, high-rate backpressure and formal security/accessibility/load testing remain unverified/unsupported. Synthetic throughput is not a live SLA.',
              '4. Queues are bounded memory-only. Forced shutdown/prolonged outage may lose undelivered flows; no durable spool/exactly-once transport is claimed. Operational retention/backups, least-privilege dedicated analyst setup, TLS for remote workers and production hardening remain outside this local demonstration.',
              '5. Scores remain uncalibrated, severity heuristic and submitted references unverified. Dataset provenance/generalization/withheld-attack limitations from earlier weeks persist. No new training, cloud deployment or public attack demonstration was performed.','',
              'Runbooks: [capture](LIVE_TRAFFIC_CAPTURE.md), [flow calculations](FLOW_EXTRACTION.md), [187-field compatibility](LIVE_FEATURE_COMPATIBILITY.md), [architecture/API/schema](WEEK7_ARCHITECTURE.md). Safe evidence is under `results/monitoring/`; raw captures, feature fixtures, IDs, credentials and full logs stay local/ignored.','']
    (ROOT/'docs/WEEK7_VALIDATION.md').write_text('\n'.join(lines),encoding='utf-8',newline='\n')
    print('Generated actual Week 7 report:',tests['total_passed'],'tests; explicit incomplete capture-to-model gate')


if __name__=='__main__':build()
