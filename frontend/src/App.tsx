import {lazy,Suspense,useState,type FormEvent} from 'react';
import {Activity,ArrowRight,BarChart3,Bell,Box,Check,ChevronRight,FileSearch,LayoutDashboard,LockKeyhole,LogOut,Plus,Shield,ShieldCheck,Workflow} from 'lucide-react';
import {Link,Navigate,NavLink,Outlet,Route,Routes,useLocation} from 'react-router-dom';
import {useAuth} from './context/Auth';
import {useData} from './hooks/useData';
import {errorText} from './services/api';
import {ErrorBox,Loading} from './components/UI';
const Overview=lazy(()=>import('./pages/Overview').then(m=>({default:m.Overview})));
const Traffic=lazy(()=>import('./pages/Overview').then(m=>({default:m.Traffic})));
const Analyze=lazy(()=>import('./pages/Investigation').then(m=>({default:m.Analyze})));
const Details=lazy(()=>import('./pages/Investigation').then(m=>({default:m.Details})));
const Alerts=lazy(()=>import('./pages/Investigation').then(m=>({default:m.Alerts})));
const Analytics=lazy(()=>import('./pages/Investigation').then(m=>({default:m.Analytics})));
const Monitoring=lazy(()=>import('./pages/Monitoring'));
const Models=lazy(()=>import('./pages/Investigation').then(m=>({default:m.Models})));

export function Brand(){return <div className="brand"><span className="brand-symbol"><Shield size={24}/></span><div><strong>AEGIS<span> / </span></strong><small>NETWORK SECURITY</small></div></div>;}

export function Login(){
  const {user,login}=useAuth();const location=useLocation();
  const [username,setUsername]=useState('');const [password,setPassword]=useState('');const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  if(user)return <Navigate to={(location.state as {from?:string})?.from||'/'} replace/>;
  async function submit(e:FormEvent){e.preventDefault();setBusy(true);setError('');try{await login(username,password);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
  return <main className="login-shell"><section className="login-story"><Brand/><div className="story-content"><p className="eyebrow">CLARITY AT EVERY LAYER</p><h1>Your network.<br/><span>In focus.</span></h1><p>One workspace to analyze flows, investigate model signals, and understand every detection.</p><div className="model-orbit" aria-hidden="true"><div className="orbit-core"><ShieldCheck size={46}/><span>Unified detection</span></div><div className="orbit-node node-a"><Activity size={19}/>Random Forest</div><div className="orbit-node node-b"><Workflow size={19}/>XGBoost</div><div className="orbit-node node-c"><Box size={19}/>Autoencoder</div></div></div><p className="story-footer"><LockKeyhole size={14}/>Authenticated analyst access</p></section><section className="login-form-wrap"><form className="login-form" onSubmit={submit}><span className="login-lock"><LockKeyhole size={23}/></span><p className="eyebrow">SECURITY WORKSPACE</p><h2>Welcome back</h2><p>Sign in to review your network-flow detections.</p>{error&&<ErrorBox message={error}/>}<label className="field"><span>Username</span><input autoComplete="username" required value={username} onChange={e=>setUsername(e.target.value)} placeholder="Your username"/></label><label className="field"><span>Password</span><input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password"/></label><button className="button primary wide" disabled={busy}>{busy?<><span className="spinner"/>Signing in…</>:<>Sign in to Aegis<ArrowRight size={18}/></>}</button><p className="login-help">Use the administrator account configured during local setup. Contact your operator if you need access.</p></form><small className="login-disclaimer">Automated model signals support investigation.<br/>They are not proof of malicious activity.</small></section></main>;
}

function Workspace(){
  const {user,pending,logout}=useAuth();const location=useLocation();const health=useData<{models:{ready:boolean}}>('/health');const [logoutError,setLogoutError]=useState('');
  if(pending)return <Loading/>;
  if(!user)return <Navigate to="/login" state={{from:location.pathname+location.search}} replace/>;
  const nav=[['/','Overview',LayoutDashboard],['/traffic','Flow history',Activity],['/analyze','Analyze flows',Plus],['/alerts','Alerts',Bell],['/analytics','Analytics',BarChart3],['/monitoring','Live monitoring',Activity],['/models','Model registry',Box]] as const;
  const current=nav.find(([path])=>path==='/'?location.pathname==='/':location.pathname.startsWith(path))?.[1]||'Detection details';
  return <div className="workspace"><aside className="sidebar"><Link to="/" className="brand-link" aria-label="Aegis overview"><Brand/></Link><p className="nav-label">WORKSPACE</p><nav aria-label="Main navigation">{nav.map(([path,label,Icon])=><NavLink end={path==='/'} to={path} key={path} className={({isActive})=>'nav-item '+(isActive?'active':'')}><Icon size={18}/>{label}{label==='Analyze flows'&&<span className="nav-new">NEW</span>}</NavLink>)}</nav><div className="sidebar-bottom"><div className="review-note"><ShieldCheck size={20}/><strong>Evidence before action</strong><p>Keep model predictions separate from confirmed threats.</p></div><div className="user-block"><div className="avatar">{user.username.slice(0,2).toUpperCase()}</div><div><strong>{user.username}</strong><span>Security analyst</span></div><button aria-label="Sign out" className="icon-button" onClick={()=>logout().catch(e=>setLogoutError(errorText(e)))}><LogOut size={17}/></button></div></div></aside><div className="main-shell"><header className="topbar"><div className="breadcrumb">Workspace<ChevronRight size={14}/><strong>{current}</strong></div><div className="topbar-right"><span className={'connection '+(health.error?'warning':'')}><i/>{health.loading?'Checking services':health.error?'Service needs attention':'Services connected'}</span><span className="environment">LOCAL WORKSPACE</span></div></header><main className="content">{logoutError&&<ErrorBox message={logoutError}/>}<Outlet/></main><footer className="app-footer"><span>AEGIS / NETWORK SECURITY</span><span><Check size={12}/>Explicit capture · Prepared-flow analysis</span></footer></div></div>;
}
export function AppRoutes(){return <Suspense fallback={<Loading/>}><Routes><Route path="/login" element={<Login/>}/><Route element={<Workspace/>}><Route index element={<Overview/>}/><Route path="traffic" element={<Traffic/>}/><Route path="analyze" element={<Analyze/>}/><Route path="detections/:id" element={<Details/>}/><Route path="alerts" element={<Alerts/>}/><Route path="analytics" element={<Analytics/>}/><Route path="monitoring" element={<Monitoring/>}/><Route path="models" element={<Models/>}/><Route path="*" element={<div className="empty"><FileSearch size={32}/><h1>Page not found</h1><Link to="/">Return to overview</Link></div>}/></Route></Routes></Suspense>;}
