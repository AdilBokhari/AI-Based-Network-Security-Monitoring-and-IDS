import {useEffect,useState} from 'react';
import {Activity,Check,FileUp,Radio,ShieldAlert,Square,Workflow} from 'lucide-react';
import {Link} from 'react-router-dom';
import {api,errorText} from '../services/api';
import {useData} from '../hooks/useData';
import {Badge,Empty,ErrorBox,Loading,Metric,number,PageTitle,Pager,Panel,Refresh,when} from '../components/UI';
import {DATASETS} from '../types';
import '../styles/monitoring.css';

type Interface={worker_id:string;worker_name:string;name:string;platform:string;scope:string;online:boolean;capture_available:boolean;reason?:string};
type Session={id:string;kind:string;source:string;dataset:string;status:string;started_at:string|null;created_at:string;ended_at:string|null;flows_stored:number;flows_processed:number;flows_blocked:number;benign:number;suspicious:number;statistics:Record<string,number>;error_code:string|null;prediction_note:string;alerts:{id:string;detection_id:string;severity:string}[]};
type Flow={id:string;sequence:number;source_ip:string;destination_ip:string;source_port:number;destination_port:number;protocol:string;packets:number;ip_bytes:number;processing_status:string;reason:string;detection_id:string|null;features?:Record<string,unknown>};
type Page<T>={items:T[];total:number;page:number;pages:number};
const active=(status:string)=>['pending','running','stopping'].includes(status);

export default function Monitoring(){
  const status=useData<{active:Session|null;total_sessions:number;total_flows:number;note:string}>('/monitoring/status');
  const interfaces=useData<{items:Interface[];note:string}>('/monitoring/interfaces');
  const [historyPage,setHistoryPage]=useState(1);
  const history=useData<Page<Session>>('/monitoring/sessions?page='+historyPage);
  const [selected,setSelected]=useState('');
  const [dataset,setDataset]=useState('cicids2017');
  const [iface,setIface]=useState('');
  const [duration,setDuration]=useState(30);
  const [speed,setSpeed]=useState(0);
  const [authorized,setAuthorized]=useState(false);
  const [file,setFile]=useState<File>();
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [flowPage,setFlowPage]=useState(1);
  const [detail,setDetail]=useState<Flow>();
  const [clock,setClock]=useState(Date.now());
  const session=useData<Session>(selected?'/monitoring/sessions/'+selected:null);
  const flows=useData<Page<Flow>>(selected?`/monitoring/sessions/${selected}/flows?page=${flowPage}`:null);
  const current=selected?session.data:status.data?.active;
  const isActive=Boolean(status.data?.active);
  const refresh=()=>{status.reload();interfaces.reload();history.reload();session.reload();flows.reload();};
  useEffect(()=>{const timer=window.setInterval(()=>{if(!document.hidden){status.reload();history.reload();interfaces.reload();if(selected){session.reload();flows.reload();}setClock(Date.now());}},3000);return()=>window.clearInterval(timer);},[selected,status.reload,history.reload,interfaces.reload,session.reload,flows.reload]);
  async function act(task:()=>Promise<void>){setBusy(true);setError('');try{await task();refresh();}catch(e){setError(errorText(e));}finally{setBusy(false);}}
  function select(id:string){setSelected(id);setFlowPage(1);setDetail(undefined);}
  async function startLive(){const target=interfaces.data?.items.find(i=>`${i.worker_id}|${i.name}`===iface);if(!target)return;const result=await api<Session>('/monitoring/start',{method:'POST',body:JSON.stringify({worker_id:target.worker_id,interface:target.name,dataset,authorized,configuration:{duration}})});select(result.id);}
  async function upload(){if(!file)return;const form=new FormData();form.append('file',file);const result=await api<Session>('/monitoring/pcap/upload?dataset='+dataset,{method:'POST',body:form});select(result.id);}
  const packetCount=current?.statistics.packets||0;
  const elapsed=current?.started_at?Math.max(0,Math.floor(((current.ended_at?new Date(current.ended_at).getTime():clock)-new Date(current.started_at).getTime())/1000)):0;
  return <>
    <PageTitle eyebrow="CAPTURE & REPLAY" title="Watch the flow. Keep the evidence." description="Explicit, authorized monitoring with transparent feature compatibility."><Refresh onClick={refresh}/></PageTitle>
    <div className="context-strip monitor-context"><span><i/>{status.data?.active?'SESSION ACTIVE':'MONITORING IDLE'}</span><p>Header metadata only. No automatic capture or packet-payload storage.</p></div>
    {error&&<ErrorBox message={error}/>} {status.error&&<ErrorBox message={status.error} retry={status.reload}/>}
    <div className="notice monitor-gate"><ShieldAlert size={20}/><div><strong>Capture flows are currently unclassified.</strong><p>All three trained schemas require feature semantics that this header extractor cannot yet verify. Flows are stored with a compatibility block. No missing values, model scores, alerts or explanations are invented. Prepared-flow analysis remains available under <Link to="/analyze">Analyze flows</Link>.</p></div></div>
    <div className="metric-grid"><Metric label="PACKETS OBSERVED" value={number(packetCount)} note="Selected session, includes unsupported packets" icon={<Radio size={18}/>}/><Metric label="FLOWS EXTRACTED" value={number(current?.statistics.flows_extracted||0)} note={`${number(current?.flows_stored||0)} persisted flow records`} icon={<Workflow size={18}/>}/><Metric label="MODEL PREDICTIONS" value={number(current?.flows_processed||0)} note={`${number(current?.flows_blocked||0)} blocked by compatibility`} accent="amber" icon={<ShieldAlert size={18}/>}/><Metric label="SESSION DURATION" value={elapsed+'s'} note={current?`${current.kind.toUpperCase()} · ${current.status}`:'Select or start a session'} icon={<Activity size={18}/>}/></div>
    <div className="monitor-controls">
      <Panel title="Live capture" subtitle="Only an online, explicitly armed worker can capture.">
        <div className="monitor-form"><label className="field"><span>Network interface</span><select value={iface} onChange={e=>setIface(e.target.value)}><option value="">Select an armed interface</option>{interfaces.data?.items.map(i=><option key={i.worker_id+i.name} value={`${i.worker_id}|${i.name}`} disabled={!i.capture_available}>{i.worker_name} / {i.name} · {i.online?'online':'offline'}{!i.capture_available?' · unavailable':''}</option>)}</select></label>
        {!interfaces.data?.items.length&&<p className="muted">No worker is registered. Start an explicitly configured host worker or the isolated Docker capture profile; see the local runbook.</p>}
        {interfaces.error&&<ErrorBox message={interfaces.error} retry={interfaces.reload}/>}
        {iface&&<p className="muted">{interfaces.data?.items.find(i=>`${i.worker_id}|${i.name}`===iface)?.scope}</p>}
        <div className="two-fields"><label className="field"><span>Dataset contract</span><select value={dataset} onChange={e=>setDataset(e.target.value)}>{Object.entries(DATASETS).map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label><label className="field"><span>Capture duration (seconds; 0 continuous)</span><input type="number" min="0" max="3600" value={duration} onChange={e=>setDuration(Number(e.target.value))}/></label></div>
        <label className="monitor-consent"><input type="checkbox" checked={authorized} onChange={e=>setAuthorized(e.target.checked)}/><span>I am authorized to monitor this interface and its traffic metadata.</span></label>
        <button className="button primary" disabled={busy||isActive||!iface||!authorized||!interfaces.data?.items.some(i=>`${i.worker_id}|${i.name}`===iface&&i.capture_available)} onClick={()=>act(startLive)}><Radio size={16}/>Start monitoring</button></div>
      </Panel>
      <Panel title="PCAP replay" subtitle="Classic PCAP · Ethernet or raw IP · maximum 1.5 MB.">
        <div className="monitor-form"><label className="field"><span>Capture file</span><input type="file" accept=".pcap" onChange={e=>setFile(e.target.files?.[0])}/></label><p className="muted">Uploaded bytes are private and temporary. They are deleted after replay or discard; only derived metadata enters PostgreSQL.</p><button className="button secondary" disabled={busy||!file||file.size>1500000} onClick={()=>act(upload)}><FileUp size={16}/>Upload PCAP</button>{file&&file.size>1500000&&<ErrorBox message="PCAP files must be at most 1,500,000 bytes."/>}
        <label className="field"><span>Replay speed</span><select value={speed} onChange={e=>setSpeed(Number(e.target.value))}><option value={0}>As fast as possible</option><option value={1}>Original timing (1×)</option><option value={10}>10×</option><option value={100}>100×</option></select></label>
        <button className="button primary" disabled={busy||isActive||current?.status!=='uploaded'||current?.kind!=='pcap'} onClick={()=>act(async()=>{await api(`/monitoring/pcap/${current!.id}/start`,{method:'POST',body:JSON.stringify({speed})});})}><Activity size={16}/>Start replay</button></div>
      </Panel>
    </div>
    {selected&&session.error&&<ErrorBox message={session.error} retry={session.reload}/>}
    {current&&<Panel title="Session evidence" subtitle={`${current.kind.toUpperCase()} / ${current.source}`} action={<Badge positive={current.status==='failed'||current.status==='interrupted'}>{current.status}</Badge>}>
      <div className="monitor-session"><div><span>Session ID</span><code>{current.id}</code></div><div><span>Dataset</span><strong>{DATASETS[current.dataset as keyof typeof DATASETS]}</strong></div><div><span>Processing</span><strong>{current.benign} benign · {current.suspicious} suspicious · {current.flows_blocked} unclassified</strong></div><div><span>Reliability</span><strong>{current.statistics.failed_submissions||0} failed submissions · {current.statistics.queue_dropped||0} queue drops</strong></div><div><span>Throughput</span><strong>{(current.statistics.packets_per_second||0).toFixed(1)} packets/s · {(current.statistics.flows_per_second||0).toFixed(1)} flows/s</strong></div><div><span>Queue</span><strong>{current.statistics.queue_size||0} waiting · peak {current.statistics.queue_peak||0}</strong></div></div>
      {current.kind==='pcap'&&active(current.status)&&<progress aria-label="Replay progress" value={current.statistics.progress||0} max="1"/>}
      {current.error_code&&<ErrorBox message={'Session stopped: '+current.error_code}/>}
      {(active(current.status)||current.status==='uploaded')&&<button className="button secondary" disabled={busy||current.status==='stopping'} onClick={()=>act(async()=>{await api(`/monitoring/sessions/${current.id}/stop`,{method:'POST'});})}><Square size={15}/>{current.status==='uploaded'?'Discard upload':'Stop session'}</button>}
      {current.alerts.length>0&&<div className="monitor-alerts">{current.alerts.map(alert=><Link key={alert.id} to={'/detections/'+alert.detection_id}>Review {alert.severity} alert</Link>)}</div>}
    </Panel>}
    <Panel title="Session history" subtitle="Persisted capture and replay activity; no automatic resumption.">
      {history.error?<ErrorBox message={history.error} retry={history.reload}/>:history.loading&&!history.data?<Loading/>:!history.data?.items.length?<Empty title="No monitoring sessions yet">Upload a deterministic PCAP or explicitly start an armed capture.</Empty>:<><div className="table-scroll"><table><thead><tr><th>Session</th><th>Source</th><th>Started</th><th>Status</th><th>Flows</th><th>Predictions</th></tr></thead><tbody>{history.data.items.map(row=><tr key={row.id}><td><button className="text-button mono" onClick={()=>select(row.id)}>{row.id.slice(0,8)}</button><small className="monitor-kind">{row.kind.toUpperCase()}</small></td><td>{row.source}</td><td>{when(row.created_at)}</td><td><Badge>{row.status}</Badge></td><td>{row.flows_stored}</td><td>{row.flows_processed} / {row.flows_blocked} blocked</td></tr>)}</tbody></table></div><Pager page={historyPage} total={history.data.total} totalPages={history.data.pages} onChange={setHistoryPage}/></>}
    </Panel>
    {selected&&<Panel title="Extracted flows" subtitle="Native header statistics retain explicit units and directional semantics.">
      {flows.error?<ErrorBox message={flows.error} retry={flows.reload}/>:flows.loading&&!flows.data?<Loading/>:!flows.data?.items.length?<Empty title="No finalized flows">Active flows finalize on idle/active timeout, capacity eviction, reset, or stop.</Empty>:<><div className="table-scroll"><table><thead><tr><th>Flow</th><th>Endpoints</th><th>Protocol</th><th>Packets</th><th>IP bytes</th><th>Model result</th></tr></thead><tbody>{flows.data.items.map(row=><tr key={row.id}><td><button className="text-button" onClick={()=>act(async()=>setDetail(await api<Flow>('/monitoring/flows/'+row.id)))}>Inspect flow {row.sequence}</button></td><td className="mono">{row.source_ip}:{row.source_port}<br/>→ {row.destination_ip}:{row.destination_port}</td><td>{row.protocol.toUpperCase()}</td><td>{row.packets}</td><td>{number(row.ip_bytes)}</td><td>{row.detection_id?<Link to={'/detections/'+row.detection_id}>Open detection / SHAP</Link>:<Badge>Unclassified · parity blocked</Badge>}</td></tr>)}</tbody></table></div><Pager page={flowPage} total={flows.data.total} totalPages={flows.data.pages} onChange={setFlowPage}/></>}
      {detail&&<div className="monitor-flow-detail"><h3>Flow {detail.sequence} evidence</h3><p>{detail.reason}</p><details open><summary>Extracted header features</summary><pre>{JSON.stringify(detail.features,null,2)}</pre></details><button className="text-button" onClick={()=>setDetail(undefined)}>Close evidence</button></div>}
    </Panel>}
    <p className="muted monitor-end"><Check size={14}/>Capture/replay activity is separate from prepared-flow model predictions. A compatibility block is never counted as benign.</p>
  </>;
}
