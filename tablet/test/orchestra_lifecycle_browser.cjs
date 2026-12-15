// S14: orchestra plan, 5-line owner report and blocked-run report appear on the chain card by
// themselves; the Orkestra panel only reviews the automatic records and the latest DEVİR.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
from unittest.mock import patch
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,atelier_hierarchy,personal_runtime
import atelier_hierarchy;atelier_hierarchy.TEST_STAND_IN=True  # L4: zincir mekaniği sahte modelle (üretimde kapalı)
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
def drive(worker):
 for _ in range(12):
  st=personal_runtime.cycle(atolye.database,atolye.asset_root(),worker=worker)
  if isinstance(st,dict) and st.get('kind') in ('idle','awaiting_owner_approval','blocked'):break
ok=fx.api('/api/hiyerarsi-islem',{'action':'launch','work':fx.work,'route':'room','room':'Müzisyen',
  'goal':'Cover şarkı için telif kontrolü yapıp sakin akustik aranjman hazırla.'})
drive('s14-ok')
stop=fx.api('/api/hiyerarsi-islem',{'action':'launch','work':fx.work,'route':'room','room':'Kurgu',
  'goal':'Gece sahnesi için ışık planı hazırla.'})
with patch.object(atelier_hierarchy,'local_specialist_synthesis',side_effect=ValueError('Kaynak dosya okunamadı')):
 drive('s14-stop')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const shots=process.env.MECZUP_082_ARTIFACT_DIR;
  // 1. Chain cards: plan line (0 token), owner report first, blocked report on the stopped chain.
  await page.locator('#start-personal-work').click();
  const cards=page.locator('.chain-package');await cards.first().waitFor();
  const done=cards.filter({hasText:'Son onayını bekliyor'});await done.waitFor();
  assert.match(await done.locator('.orchestra-plan').textContent(),/Orkestra \(0 token\): Müzik.* E2×R3 · Başka eser \/ telifli malzeme/);
  assert.match(await done.textContent(),/Ne oldu: 1 aşama tamamlandı; 1 aşama R3 \(yüksek risk\)\.[\s\S]*Sıradaki adım:/);
  const stopped=page.locator('.orchestra-blocked');await stopped.waitFor();
  assert.match(await stopped.textContent(),/Kurgu.* aşaması durdu: Kaynak dosya okunamadı[\s\S]*Sıradaki adım:/);
  if(shots)await page.screenshot({path:path.join(shots,'s14-zincir-karti.png'),fullPage:true});
  // 2. The Orkestra panel lists the automatic records and the latest automatic DEVİR, review only.
  const data=await page.evaluate(work=>api(queryPath('/api/orkestra',{work})),info.work);
  assert.ok(data.lifecycle.records.some(r=>r.kind==='blocked'));
  assert.equal(data.lifecycle.handoff.reason,'Çalışma durdu');
  assert.deepEqual(errors,[]);
  console.log('PASS: S14 chain card shows 0-token orchestra plan, 5-line owner report and blocked-run report; panel exposes automatic records and DEVİR.');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
