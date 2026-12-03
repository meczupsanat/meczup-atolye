// S23/S24: strip -> move a legacy "Karar" note -> link a series -> room chat opens a scoped decision.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,memory_seed
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
fx.api('/api/sohbet',{'work':fx.work,'room':'Kurgu','agent':'Video Kurgucusu','message':'Kapanış nasıl olsun?','mode':'local','include_memory':True,'include_history':False})
fx.api('/api/hafiza',{'work':fx.work,'room':'Kurgu','agent':'','kind':'Karar','note':'Eşik kapanışında tek mum yanar. Başka ışık yok.'})
fx.api('/api/eser',{'title':'İç Çöküş','kind':'Video','rooms':['Kurgu']})
with atolye.database() as db:memory_seed.load(db,{'confirmed':True,'exclude':[]})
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
  const shots=process.env.MEMORY_SHOTS;
  // 1. One strip collects the waiting suggestions: a legacy note + two unlinked works named in series decisions.
  const strip=page.locator('#memory-seed-strip button');
  await strip.waitFor();assert.match(await strip.textContent(),/Hafıza önerisi bekliyor · 3/);
  await strip.click();
  const legacy=page.locator('.memory-legacy');await legacy.waitFor();
  assert.match(await legacy.locator('h3').textContent(),/1 öneri/);
  assert.match(await legacy.locator('.memory-scope-fixed').textContent(),/Bu eser: Eşik/);
  assert.equal(await page.locator('.memory-series-suggestion').count(),2);
  const suggestion=page.locator('.memory-series-suggestion').filter({hasText:'İç Çöküş'});
  assert.match(await suggestion.textContent(),/İç Çöküş · “Ses ve Yankı” serisine bağlansın mı\?/);
  if(shots)await page.screenshot({path:shots+'/4-eski-kararlar.png'});
  // 2. Move the legacy note into a scoped decision.
  await legacy.getByRole('button',{name:'Kapsamlı karara taşı'}).click();
  await page.waitForFunction(()=>[...document.querySelectorAll('.memory-section h3')].some(h=>h.textContent.startsWith('Kararlar · 18 geçerli')));
  assert.equal(await page.locator('.memory-legacy').count(),0);
  const moved=page.locator('.memory-decision.memory-active').filter({hasText:'Eşik kapanışında tek mum yanar.'});
  assert.match(await moved.locator('span.sub').first().textContent(),/Tek eser · Eşik/);
  // 3. Link both suggested works; the strip disappears once nothing waits.
  await suggestion.getByRole('button',{name:'Bağla',exact:true}).click();
  await page.waitForFunction(()=>document.querySelectorAll('.memory-series-suggestion').length===1);
  assert.equal(await page.locator('#memory-seed-strip').count(),1);
  await page.locator('.memory-series-suggestion').getByRole('button',{name:'Bağla',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('.memory-series-suggestion'));
  assert.equal(await page.locator('#memory-seed-strip').count(),0);
  if(shots)await page.screenshot({path:shots+'/5-seri-bagi.png'});
  await page.locator('#desk-close').click();
  // 4. Room chat: "Karar olarak kaydet" opens a scoped decision, not a plain note.
  await page.evaluate(work=>showConversation('Kurgu','Video Kurgucusu',work),info.work);
  const chat=page.getByRole('dialog',{name:'Video Kurgucusu sohbeti',exact:true});
  await chat.locator('.chat-turn-menu summary').first().click();
  await chat.getByRole('button',{name:'Karar olarak kaydet',exact:true}).first().click();
  const draft=chat.locator('.memory-decision-draft');await draft.waitFor();
  assert.match(await draft.locator('.memory-scope-fixed').textContent(),/Bu eser: Eşik/);
  await draft.getByLabel('Başlık',{exact:true}).fill('Kapanış temposu');
  if(!(await draft.getByLabel('Karar',{exact:true}).inputValue()).trim())await draft.getByLabel('Karar',{exact:true}).fill('Kapanış yavaş biter.');
  if(shots)await page.screenshot({path:shots+'/6-oda-karari.png'});
  await draft.getByRole('button',{name:'Kararı onaylayıp kaydet'}).click();
  await page.waitForFunction(()=>!document.querySelector('.memory-decision-draft'));
  const data=await page.evaluate(()=>api('/api/hafiza-katmanlari'));
  const saved=data.decisions.find(d=>d.title==='Kapanış temposu');
  assert.ok(saved);assert.equal(saved.state,'active');assert.equal(saved.scope_kind,'work');
  assert.equal(saved.scope_key,info.work);assert.equal(saved.scope_title,'Eşik');
  // The moved note stays in the room memory, marked as moved.
  await chat.getByText('Kapsamlı karara taşındı · Hafıza panelinde').first().waitFor({state:'attached'});
  assert.deepEqual(errors,[]);
  console.log('memory unify browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
