// Genuine Docker UI/API/database/worker workflows. Capture-derived model inference is blocked.
import {test,expect,type Page} from '@playwright/test';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {execFileSync} from 'node:child_process';
const root=resolve(import.meta.dirname,'../..');
const env=Object.fromEntries(readFileSync(resolve(root,'.env'),'utf8').split(/\r?\n/).filter(line=>/^[A-Z_]+=/.test(line)).map(line=>{const index=line.indexOf('=');return [line.slice(0,index),line.slice(index+1)];}));
const shots=resolve(root,'docs/screenshots/week7');mkdirSync(shots,{recursive:true});
async function login(page:Page){await page.goto('/monitoring');await page.getByLabel('Username',{exact:true}).fill(env.IDS_ADMIN_USERNAME);await page.getByLabel('Password',{exact:true}).fill(env.IDS_ADMIN_PASSWORD);await page.getByRole('button',{name:'Sign in to Aegis'}).click();await expect(page.getByRole('heading',{name:'Watch the flow. Keep the evidence.'})).toBeVisible();}
async function shot(page:Page,name:string){await page.evaluate(()=>scrollTo(0,0));await page.screenshot({path:resolve(shots,name+'.png'),fullPage:true,animations:'disabled'});}
async function headers(page:Page){return {Authorization:'Bearer '+await page.evaluate(()=>sessionStorage.getItem('aegis-access-token'))};}

test('PCAP upload, real extraction, compatibility block, persisted evidence, mobile layout',async({page,request})=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));await login(page);
  await expect(page.getByText('Capture flows are currently unclassified.')).toBeVisible();
  await page.getByLabel('Capture file',{exact:true}).setInputFiles(resolve(root,'tmp/week7_demo.pcap'));
  await page.getByRole('button',{name:'Upload PCAP',exact:true}).click();await expect(page.getByRole('button',{name:'Discard upload'})).toBeVisible();
  await shot(page,'01-pcap-ready');
  await page.getByRole('button',{name:'Start replay',exact:true}).click();
  await expect(page.getByRole('button',{name:'Inspect flow 1'})).toBeVisible({timeout:30000});
  const list=await (await request.get('http://127.0.0.1:8086/api/monitoring/sessions',{headers:await headers(page)})).json();
  const session=list.items.find((s:{source:string;kind:string})=>s.kind==='pcap'&&s.source==='week7_demo.pcap');
  await expect.poll(async()=>{const result=await request.get(`http://127.0.0.1:8086/api/monitoring/sessions/${session.id}`,{headers:await headers(page)});return (await result.json()).status;}).toBe('completed');
  const stored=await (await request.get(`http://127.0.0.1:8086/api/monitoring/sessions/${session.id}`,{headers:await headers(page)})).json();
  expect(stored.statistics.packets).toBe(11);expect(stored.flows_stored).toBe(4);expect(stored.flows_processed).toBe(0);expect(stored.flows_blocked).toBe(4);
  await shot(page,'02-replay-complete');
  await page.getByRole('button',{name:'Inspect flow 1'}).click();await expect(page.getByRole('heading',{name:'Flow 1 evidence'})).toBeVisible();
  await expect(page.getByText('Open detection / SHAP')).toHaveCount(0);
  await shot(page,'03-flow-evidence');
  await page.setViewportSize({width:390,height:844});await page.getByRole('button',{name:'Close evidence'}).click();await shot(page,'04-mobile-monitoring');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);expect(errors).toEqual([]);
  writeFileSync(resolve(root,'tmp/week7_browser_replay.json'),JSON.stringify({session_id:session.id,packets:11,flows:4,predictions:0,reason:'feature_parity_blocked'}));
});

test('explicit isolated Linux loopback capture, safe stop and persisted status',async({page,request})=>{
  await login(page);
  const available=await (await request.get('http://127.0.0.1:8086/api/monitoring/interfaces',{headers:await headers(page)})).json();
  const target=available.items.find((i:{worker_name:string;name:string;capture_available:boolean})=>i.worker_name==='isolated-linux-lab'&&i.name==='lo'&&i.capture_available);
  expect(target).toBeTruthy();
  await page.getByRole('combobox',{name:'Network interface',exact:true}).selectOption(`${target.worker_id}|lo`);
  await page.getByLabel('Capture duration (seconds; 0 continuous)',{exact:true}).fill('0');
  await page.getByRole('checkbox').check();await page.getByRole('button',{name:'Start monitoring',exact:true}).click();
  await expect.poll(async()=>{const result=await request.get('http://127.0.0.1:8086/api/monitoring/status',{headers:await headers(page)});return (await result.json()).active?.status;}).toBe('running');
  // Only self-generated UDP datagrams inside this worker's own loopback namespace.
  const traffic="import socket,time; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.bind(('127.0.0.1',19077)); c=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); c.settimeout(2); time.sleep(.5); [(c.sendto(b'lab',('127.0.0.1',19077)),(lambda r:s.sendto(r[0],r[1]))(s.recvfrom(32)),c.recvfrom(32),time.sleep(.05)) for _ in range(4)]; c.close(); s.close(); print('Sent four isolated request/reply pairs')";
  execFileSync('docker',['compose','exec','-T','capture-worker','python','-c',traffic],{cwd:root,stdio:'pipe',timeout:15000});
  await expect.poll(async()=>{const result=await request.get('http://127.0.0.1:8086/api/monitoring/status',{headers:await headers(page)});return (await result.json()).active?.statistics?.packets||0;}).toBeGreaterThanOrEqual(8);
  await expect(page.locator('.metric').filter({hasText:'PACKETS OBSERVED'}).locator('strong')).toHaveText('8');
  await shot(page,'05-live-capture');
  await page.getByRole('button',{name:'Stop session',exact:true}).click();
  await expect(page.getByRole('button',{name:'Inspect flow 1'})).toBeVisible({timeout:30000});
  await expect.poll(async()=>{const result=await request.get('http://127.0.0.1:8086/api/monitoring/status',{headers:await headers(page)});return (await result.json()).active;}).toBeNull();
  await shot(page,'06-live-stopped');
  const list=await (await request.get('http://127.0.0.1:8086/api/monitoring/sessions',{headers:await headers(page)})).json();
  const row=list.items.find((s:{kind:string})=>s.kind==='live');expect(row.flows_stored).toBeGreaterThan(0);expect(row.flows_processed).toBe(0);
  writeFileSync(resolve(root,'tmp/week7_browser_live.json'),JSON.stringify({session_id:row.id,packets:row.statistics.packets,flows:row.flows_stored,predictions:row.flows_processed,status:row.status,scope:'isolated Docker Linux loopback; not Windows physical capture'}));
});

test('original-time PCAP replay can be interrupted and flushed',async({page,request})=>{
  await login(page);await page.getByLabel('Capture file',{exact:true}).setInputFiles(resolve(root,'tmp/week7_paced.pcap'));
  await page.getByRole('button',{name:'Upload PCAP',exact:true}).click();await expect(page.getByRole('button',{name:'Discard upload'})).toBeVisible();
  await page.getByRole('combobox',{name:'Replay speed',exact:true}).selectOption('1');await page.getByRole('button',{name:'Start replay',exact:true}).click();
  await expect(page.getByRole('button',{name:'Stop session',exact:true})).toBeVisible();await page.getByRole('button',{name:'Stop session',exact:true}).click();
  await expect.poll(async()=>{const result=await request.get('http://127.0.0.1:8086/api/monitoring/status',{headers:await headers(page)});return (await result.json()).active;}).toBeNull();
  await expect(page.getByRole('button',{name:'Inspect flow 1'})).toBeVisible();
  await shot(page,'07-replay-stopped');
});
