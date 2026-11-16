// Genuine browser → Nginx → FastAPI → frozen Week 5 models → PostgreSQL workflows.
// Credentials and derived raw features are read only from ignored local files.
import {test,expect,type Page,type APIRequestContext} from '@playwright/test';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
const root=resolve(import.meta.dirname,'../..');
const env=Object.fromEntries(readFileSync(resolve(root,'.env'),'utf8').split(/\r?\n/).filter(line=>/^[A-Z_]+=/.test(line)).map(line=>{const index=line.indexOf('=');return [line.slice(0,index),line.slice(index+1)];}));
const fixtures=JSON.parse(readFileSync(resolve(root,'tmp/week6_fixtures.json'),'utf8'));
const shots=resolve(root,process.env.IDS_E2E_SCREENSHOTS_DIR||'tmp/week7_prior_screenshots');mkdirSync(shots,{recursive:true});
async function login(page:Page){await page.goto('/login');await page.getByLabel('Username',{exact:true}).fill(env.IDS_ADMIN_USERNAME);await page.getByLabel('Password',{exact:true}).fill(env.IDS_ADMIN_PASSWORD);await page.getByRole('button',{name:'Sign in to Aegis'}).click();await expect(page.getByRole('heading',{name:'A clearer view of your traffic.'})).toBeVisible();}
async function authHeaders(page:Page){const token=await page.evaluate(()=>sessionStorage.getItem('aegis-access-token'));return {Authorization:'Bearer '+token};}
const navigation=(page:Page,name:string)=>page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name,exact:false});
async function screenshot(page:Page,name:string){await page.evaluate(()=>window.scrollTo(0,0));await page.screenshot({path:resolve(shots,name+'.png'),fullPage:true,animations:'disabled'});}

test('genuine prediction, persistence, both SHAP families, alert acknowledgment and dashboard update',async({page,request})=>{
  const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
  await page.goto('/traffic');await expect(page.getByRole('heading',{name:'Welcome back'})).toBeVisible();await screenshot(page,'01-login');
  await page.getByLabel('Username',{exact:true}).fill(env.IDS_ADMIN_USERNAME);await page.getByLabel('Password',{exact:true}).fill('deliberately-invalid');await page.getByRole('button',{name:'Sign in to Aegis'}).click();await expect(page.getByRole('alert')).toContainText('incorrect');
  await page.getByLabel('Password',{exact:true}).fill(env.IDS_ADMIN_PASSWORD);await page.getByRole('button',{name:'Sign in to Aegis'}).click();await expect(page.getByRole('heading',{name:'Every flow. Every signal.'})).toBeVisible();
  const headers=await authHeaders(page);const before=await (await request.get('/api/dashboard/summary',{headers})).json();
  await navigation(page,'Analyze flows').click();await page.getByLabel('Flow features JSON').fill(JSON.stringify(fixtures.cicids2017[1].features,null,2));
  const saved=page.waitForResponse(response=>response.url().endsWith('/api/predictions')&&response.request().method()==='POST');await page.getByRole('button',{name:'Analyze record',exact:true}).click();const response=await saved;expect(response.status()).toBe(201);const detection=await response.json();
  expect(detection.final_decision).toBe(1);expect(detection.rf_probability).toBeCloseTo(fixtures.cicids2017[1].expected.rf_probability,5);
  const stored=await request.get('/api/detections/'+detection.id,{headers});expect(stored.status()).toBe(200);expect((await stored.json()).features).toEqual(fixtures.cicids2017[1].features);
  await page.getByRole('link',{name:'Investigate detection'}).click();await expect(page.getByRole('heading',{name:'Follow the evidence.'})).toBeVisible();
  for(const family of ['random_forest','xgboost']){
    await page.getByLabel('Explanation model').selectOption(family);
    const generated=page.waitForResponse(response=>response.url().includes('/explanation?family='+family));await page.getByRole('button',{name:'Generate explanation'}).click();const result=await generated;expect(result.status()).toBe(200);const explanation=await result.json();
    expect(explanation.output_space).toBe('probability');expect(explanation.base_value+explanation.sum_contributions).toBeCloseTo(explanation.model_output,4);expect(explanation.contributions.length).toBe(76);await expect(page.getByText('Units: probability')).toBeVisible();
  }
  await screenshot(page,'03-detection-explanation');
  const alerts=await (await request.get('/api/alerts?q='+detection.id,{headers})).json();expect(alerts.total).toBe(1);const alert=alerts.items[0];
  await navigation(page,'Alerts').click();const row=page.getByRole('row').filter({hasText:alert.id.slice(0,8)});await row.getByRole('button',{name:'Acknowledge'}).click();await expect(row).toHaveCount(0);expect((await (await request.get('/api/alerts/'+alert.id,{headers})).json()).acknowledged).toBe(true);await screenshot(page,'04-alerts');
  await navigation(page,'Overview').click();await expect(page.getByRole('heading',{name:'A clearer view of your traffic.'})).toBeVisible();const after=await (await request.get('/api/dashboard/summary',{headers})).json();expect(after.total).toBe(before.total+1);
  await expect(page.locator('.metric').filter({hasText:'FLOWS ANALYZED'}).locator('strong')).toHaveText(new Intl.NumberFormat('en-US').format(after.total));await screenshot(page,'02-overview');
  await page.setViewportSize({width:390,height:844});await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);await screenshot(page,'07-mobile-overview');
  await page.getByRole('button',{name:'Sign out'}).click();await expect(page.getByRole('heading',{name:'Welcome back'})).toBeVisible();expect((await request.get('/api/auth/me',{headers})).status()).toBe(401);
  writeFileSync(resolve(root,'tmp/week6_browser_ids.json'),JSON.stringify({detection_id:detection.id,alert_id:alert.id,before_total:before.total,after_total:after.total}));expect(errors).toEqual([]);
});

test('partial JSON and CSV batches through the actual frontend',async({page})=>{
  await login(page);await navigation(page,'Analyze flows').click();await page.getByLabel('Feature schema / dataset').selectOption('unsw_nb15');await page.getByRole('tab',{name:'JSON batch'}).click();
  const records=[{features:fixtures.unsw_nb15[0].features},{features:{dur:1}},{features:fixtures.unsw_nb15[1].features}];await page.getByLabel('Batch records JSON').fill(JSON.stringify(records));
  const jsonResponse=page.waitForResponse(response=>response.url().endsWith('/predictions/batch'));await page.getByRole('button',{name:'Analyze batch'}).click();const batch=await (await jsonResponse).json();expect([batch.accepted,batch.rejected]).toEqual([2,1]);await expect(page.getByText('Row 2',{exact:true})).toBeVisible();expect(batch.detections.map((row:{final_decision:number})=>row.final_decision)).toEqual([0,1]);
  await page.getByLabel('Feature schema / dataset').selectOption('cse_cic_ids2018');await page.getByRole('tab',{name:'CSV upload'}).click();const features=fixtures.cse_cic_ids2018[1].features;const names=Object.keys(features);const values=names.map(name=>String(features[name]));const bad=[...values];bad[0]='invalid-number';
  await page.getByLabel('Flow CSV file').setInputFiles({name:'validation-flows.csv',mimeType:'text/csv',buffer:Buffer.from(names.join(',')+'\n'+values.join(',')+'\n'+bad.join(',')+'\n')});
  const csvResponse=page.waitForResponse(response=>response.url().includes('/predictions/upload?'));await page.getByRole('button',{name:'Analyze batch'}).click();const csv=await (await csvResponse).json();expect([csv.accepted,csv.rejected]).toEqual([1,1]);await expect(page.getByText('Batch completed')).toBeVisible();await screenshot(page,'08-batch-upload');
});

test('history pagination, filtering, model registry and analytics use real API data',async({page,request})=>{
  const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));await login(page);const headers=await authHeaders(page);
  // Explicit benchmark replays populate pagination; every row is inferred and persisted.
  const records=Array.from({length:21},()=>({features:fixtures.cicids2017[0].features,metadata:{sensor:'Week 6 pagination replay'}}));
  const replay=await request.post('/api/predictions/batch',{headers,data:{dataset:'cicids2017',records}});expect(replay.status()).toBe(200);expect((await replay.json()).accepted).toBe(21);
  await navigation(page,'Flow history').click();await page.getByRole('combobox',{name:'Dataset',exact:true}).selectOption('cicids2017');await expect(page.getByRole('button',{name:'Next page'})).toBeEnabled();const first=await page.locator('tbody tr').first().innerText();await page.getByRole('button',{name:'Next page'}).click();await expect(page.getByText(/Page 2 of/)).toBeVisible();expect(await page.locator('tbody tr').first().innerText()).not.toBe(first);
  await page.getByRole('button',{name:'Previous page'}).click();await expect(page.getByText(/Page 1 of/)).toBeVisible();await page.getByText('Category, strategy and date filters',{exact:true}).click();await page.getByLabel('From (local time)').fill('2020-01-01T00:00');await expect(page).toHaveURL(/start=/);await page.reload();await page.getByText('Category, strategy and date filters',{exact:true}).click();await expect(page.getByLabel('From (local time)')).toHaveValue('2020-01-01T00:00');await page.getByText('Category, strategy and date filters',{exact:true}).click();await expect(page.getByText(/Page 1 of/)).toBeVisible();await screenshot(page,'05-flow-history');
  await navigation(page,'Model registry').click();await expect(page.getByRole('heading',{name:'Know what is making the decision.'})).toBeVisible();await expect(page.getByRole('heading',{name:'UNSW-NB15',exact:true})).toBeVisible();await screenshot(page,'06-model-registry');
  await navigation(page,'Analytics').click();await page.getByRole('combobox',{name:'Dataset',exact:true}).selectOption('cicids2017');await expect(page.getByRole('heading',{name:'Patterns in the evidence.'})).toBeVisible();await expect(page.getByRole('img',{name:'Stored flow counts over time'})).toBeVisible();await screenshot(page,'09-analytics');expect(errors).toEqual([]);
});
