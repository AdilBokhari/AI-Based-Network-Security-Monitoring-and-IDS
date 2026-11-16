// Isolated UI/network-contract tests. Real model/database behavior is tested separately.
import {beforeEach,afterEach,describe,it,expect,vi} from 'vitest';
import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {MemoryRouter} from 'react-router-dom';
import {AuthProvider} from './context/Auth';
import {AppRoutes} from './App';
import {tokenStore} from './services/api';

const id='00000000-0000-4000-8000-000000000001';
const detection={id,traffic_id:id,batch_id:id,dataset:'cicids2017',created_at:'2026-11-15T15:00:00Z',final_decision:1,strategy:'confidence_aware',score:.7,boundary:.35,score_semantics:'Uncalibrated ranking score',event_type:'supervised_attack_signal',rf_probability:.8,xgb_probability:.7,rf_prediction:1,xgb_prediction:1,ae_error:.2,ae_threshold:.3,ae_prediction:0,anomaly_ratio:2/3,rf_category:'Attack',xgb_category:'Attack',inference_seconds:.001,batch_inference_seconds:.001,model_version_id:'abc123',explanation_available:true,metadata:{},ground_truth:null,selected_configuration:{strategy:'confidence_aware'},features:{flow_duration:1}};
const model={dataset:'cicids2017',available:true,status:'loaded',version:'abc123',selected_strategy:{strategy:'confidence_aware'},explanation_support:true,feature_schema:{numeric:['flow_duration'],categorical:[],categories:{},feature_count:1,numeric_policy:'Finite numbers only'},components:{}};
let calls:{path:string;method:string;body:unknown}[];
let failedSummary=false;let expired=false;let acknowledged=false;let rows:typeof detection[]=[];
beforeEach(()=>{sessionStorage.clear();calls=[];failedSummary=false;expired=false;acknowledged=false;rows=[];
  vi.stubGlobal('fetch',vi.fn(async(input:string,options:RequestInit={})=>{
    const url=new URL(input,'http://localhost');const path=url.pathname.replace('/api','');const method=options.method||'GET';const body=typeof options.body==='string'?JSON.parse(options.body):null;calls.push({path:path+url.search,method,body});
    let status=200;let value:unknown={};
    if(path==='/health')value={models:{ready:true},database:{connected:true,migrated:true}};
    else if(path==='/auth/login'){if(body.password==='wrong'){status=401;value={error:{message:'The username or password is incorrect.'}};}else value={access_token:'unit-test-token',user:{id,username:'analyst'}};}
    else if(path==='/auth/me'){if(expired){status=401;value={error:{message:'Session expired'}};}else value={id,username:'analyst'};}
    else if(path==='/auth/logout')value={message:'Session revoked'};
    else if(path==='/models')value={items:[model],limits:{max_batch_records:64,max_request_bytes:2097152}};
    else if(path==='/dashboard/summary'){if(failedSummary){status=503;value={error:{message:'Database operation failed.'}};}else value={total:2,benign:1,suspicious:1,suspicious_share:.5,active_alerts:1,labeled_records:0,false_positive_count:null,false_positive_rate:null,reference_recall:null,datasets:[],strategies:[]};}
    else if(path==='/dashboard/trends'||path==='/dashboard/attack-distribution')value={items:[]};
    else if(path==='/predictions'&&method==='POST')value=detection;
    else if(path.startsWith('/alerts/')&&method==='PATCH'){acknowledged=body.acknowledged;value={acknowledged};}
    else if(path==='/alerts')value={items:acknowledged?[]:[{id,detection_id:id,dataset:'cicids2017',created_at:detection.created_at,severity:'high',alert_type:'supervised_attack_signal',acknowledged:false}],total:acknowledged?0:1,page:1,page_size:20,total_pages:1};
    else if(path.endsWith('/explanation'))value={family:'random_forest',explained_class:'malicious',output_space:'probability',base_value:.3,model_output:.8,sum_contributions:.5,contributions:[{feature:'flow_duration',value:.5}],seconds:.01,background_rows:32,max_additivity_error:0,interpretation:'Not a causal or full hybrid explanation.',cached:false};
    else if(path.startsWith('/detections/'))value=detection;
    else if(path==='/detections')value={items:rows,total:rows.length?2:0,page:Number(url.searchParams.get('page')||1),page_size:20,total_pages:rows.length?2:1};
    else {status=404;value={error:{message:'Unknown unit-test route'}};}
    return new Response(JSON.stringify(value),{status,headers:{'Content-Type':'application/json'}});
  }));
});
afterEach(()=>vi.unstubAllGlobals());
function open(path='/',authenticated=true){if(authenticated)tokenStore.set('unit-test-token');return render(<MemoryRouter initialEntries={[path]}><AuthProvider><AppRoutes/></AuthProvider></MemoryRouter>);}

describe('authentication and navigation',()=>{
  it('returns to the requested protected page after sign-in',async()=>{open('/traffic',false);await screen.findByRole('heading',{name:'Welcome back'});await userEvent.type(screen.getByLabelText('Username'),'analyst');await userEvent.type(screen.getByLabelText('Password'),'valid unit password');await userEvent.click(screen.getByRole('button',{name:/Sign in to Aegis/}));expect(await screen.findByRole('heading',{name:'Every flow. Every signal.'})).toBeInTheDocument();});
  it('redirects an anonymous visitor to sign-in',async()=>{open('/traffic',false);expect(await screen.findByRole('heading',{name:'Welcome back'})).toBeInTheDocument();expect(calls.some(c=>c.path.startsWith('/detections'))).toBe(false);});
  it('shows login failures and accepts a successful login',async()=>{open('/login',false);const user=userEvent.setup();await user.type(screen.getByLabelText('Username'),'analyst');await user.type(screen.getByLabelText('Password'),'wrong');await user.click(screen.getByRole('button',{name:/Sign in to Aegis/}));expect(await screen.findByRole('alert')).toHaveTextContent('incorrect');await user.clear(screen.getByLabelText('Password'));await user.type(screen.getByLabelText('Password'),'valid unit password');await user.click(screen.getByRole('button',{name:/Sign in to Aegis/}));expect(await screen.findByRole('heading',{name:'A clearer view of your traffic.'})).toBeInTheDocument();expect(tokenStore.get()).toBe('unit-test-token');});
  it('clears expired persisted authentication',async()=>{expired=true;open('/');expect(await screen.findByRole('heading',{name:'Welcome back'})).toBeInTheDocument();expect(tokenStore.get()).toBeNull();});
  it('revokes and clears the session on logout',async()=>{open('/');await screen.findByRole('heading',{name:'A clearer view of your traffic.'});await userEvent.click(screen.getByRole('button',{name:'Sign out'}));expect(await screen.findByRole('heading',{name:'Welcome back'})).toBeInTheDocument();expect(tokenStore.get()).toBeNull();expect(calls.some(c=>c.path==='/auth/logout'&&c.method==='POST')).toBe(true);});
});

describe('dashboard and history',()=>{
  it('keeps unverified reference metrics distinct from predictions',async()=>{open('/');expect(await screen.findByText('Ground-truth metrics stay separate.')).toBeInTheDocument();expect(screen.getByText(/Reference FPR: Unavailable/)).toBeInTheDocument();expect(screen.getByText('Prediction share, not measured recall')).toBeInTheDocument();});
  it('shows a service error and supports retry',async()=>{failedSummary=true;open('/');expect(await screen.findByRole('alert')).toHaveTextContent('Database operation failed.');failedSummary=false;await userEvent.click(screen.getByRole('button',{name:'Retry'}));expect(await screen.findByText('Ground-truth metrics stay separate.')).toBeInTheDocument();});
  it('updates dataset and pagination query state',async()=>{rows=[detection];open('/traffic');await screen.findByRole('heading',{name:'Every flow. Every signal.'});await screen.findByRole('button',{name:'Next page'});await userEvent.click(screen.getByRole('button',{name:'Next page'}));await waitFor(()=>expect(calls.some(c=>c.path.includes('page=2'))).toBe(true));await userEvent.selectOptions(screen.getByLabelText('Dataset'),'unsw_nb15');await waitFor(()=>expect(calls.some(c=>c.path.includes('dataset=unsw_nb15')&&c.path.includes('page=1'))).toBe(true));});
  it('renders an empty history state',async()=>{open('/traffic');expect(await screen.findByText('No records yet')).toBeInTheDocument();});
});

describe('analysis and investigation',()=>{
  it('submits a JSON record and links to its saved detection',async()=>{open('/analyze');await screen.findByText('Before you submit');await waitFor(()=>expect(screen.getByRole('button',{name:'Analyze record'})).toBeEnabled());fireEvent.change(screen.getByLabelText('Flow features JSON'),{target:{value:'{"flow_duration":1}'}});await userEvent.click(screen.getByRole('button',{name:'Analyze record'}));expect(await screen.findByText('Analysis saved')).toBeInTheDocument();expect(screen.getByRole('link',{name:'Investigate detection'})).toHaveAttribute('href','/detections/'+id);expect(calls.find(c=>c.path==='/predictions')?.body).toMatchObject({dataset:'cicids2017',features:{flow_duration:1}});});
  it('acknowledges an alert and refreshes its status',async()=>{open('/alerts');await screen.findByRole('button',{name:'Acknowledge'});await userEvent.click(screen.getByRole('button',{name:'Acknowledge'}));expect(await screen.findByText('No alerts in this view')).toBeInTheDocument();expect(calls.some(c=>c.method==='PATCH'&&c.path==='/alerts/'+id)).toBe(true);});
  it('renders model signals and requests the real explanation contract',async()=>{open('/detections/'+id);await screen.findByRole('heading',{name:'Follow the evidence.'});await userEvent.click(screen.getByRole('button',{name:/Generate explanation/}));expect(await screen.findByText('Units: probability')).toBeInTheDocument();expect(screen.getByText('Not a causal or full hybrid explanation.')).toBeInTheDocument();expect(screen.getByText('flow_duration')).toBeInTheDocument();});
});
