// S23/S24 (automatic): legacy "Karar" note and named works are handled on open; only the
// ambiguous match waits; links undo in one tap; a room-chat reply becomes a decision in one tap.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,memory_seed,workspace_tools as studio
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
fx.api('/api/sohbet',{'work':fx.work,'room':'Kurgu','agent':'Video Kurgucusu','message':'Kapanış nasıl olsun?','mode':'local','include_memory':True,'include_history':False})
fx.api('/api/eser',{'title':'İç Çöküş','kind':'Video','rooms':['Kurgu']})
fx.api('/api/eser',{'title':'Final','kind':'Video','rooms':['Kurgu']})
with atolye.database() as db:
 # A note saved as "Karar" by the 0.83 room chat (before S5).
 db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',(studio.identifier(),fx.work,'','','Karar','Eşik kapanışında tek mum yanar. Başka ışık yok.',None,None,None,studio.stamp()))
 memory_seed.load(db,{'confirmed':True,'exclude':[]})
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
  // 1. On open everything certain is done automatically and reported once.
  await page.waitForFunction(()=>/Hafıza kendiliğinden güncellendi/.test(document.getElementById('notice').textContent));
  const notice=await page.locator('#notice').textContent();
  assert.match(notice,/1 eski karar notu kapsamlı karara taşındı/);
  assert.match(notice,/Eşik, İç Çöküş → Ses ve Yankı serisine bağlandı/);
  // Only the ambiguous match ("Final") waits for the owner.
  const strip=page.locator('#memory-seed-strip button');
  await strip.waitFor();assert.match(await strip.textContent(),/Hafıza önerisi bekliyor · 1/);
  await strip.click();
  const series=page.locator('.memory-series');await series.waitFor();
  assert.equal(await page.locator('.memory-legacy').count(),0);
  assert.equal(await series.locator('.memory-series-linked').count(),2);
  assert.match(await series.locator('.memory-series-linked').first().textContent(),/otomatik bağlandı/);
  const suggestion=series.locator('.memory-series-suggestion');
  assert.match(await suggestion.textContent(),/Final · “Ses ve Yankı” serisine bağlansın mı\?/);
  // L20 (Ö28): bölümler sekmede; bağ önerisi varken önce Bağlar açılır.
  const tab=name=>page.getByRole('tab',{name,exact:true}).click();
  await tab('Kararlar');
  const moved=page.locator('.memory-decision.memory-active').filter({hasText:'Eşik kapanışında tek mum yanar.'});
  assert.match(await moved.locator('span.sub').first().textContent(),/Tek eser · Eşik · Geçerli · eski nottan taşındı/);
  if(shots)await page.screenshot({path:shots+'/4-otomatik-hafiza.png'});
  await tab('Bağlar');
  // 2. One-tap undo of an automatic link: the work returns with a warning.
  await series.locator('.memory-series-linked').filter({hasText:'İç Çöküş'}).getByRole('button',{name:'Bağı kaldır'}).click();
  await page.waitForFunction(()=>[...document.querySelectorAll('.memory-series-unlinked')].some(r=>r.textContent.includes('İç Çöküş')));
  assert.match(await page.locator('.memory-series-unlinked').filter({hasText:'İç Çöküş'}).textContent(),/Seri kararları bu esere ulaşmıyor/);
  // 3. The owner settles the ambiguous one; the strip disappears.
  await page.locator('.memory-series-suggestion').getByRole('button',{name:'Bağla',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('.memory-series-suggestion'));
  assert.equal(await page.locator('#memory-seed-strip').count(),0);
  if(shots)await page.screenshot({path:shots+'/5-seri-bagi.png'});
  await page.locator('#desk-close').click();
  // 4. Room chat: one tap saves the reply as a scoped decision; it can be corrected.
  await page.evaluate(work=>showConversation('Kurgu','Video Kurgucusu',work),info.work);
  const chat=page.getByRole('dialog',{name:'Video Kurgucusu sohbeti',exact:true});
  await chat.locator('.chat-turn-menu summary').first().click();
  await chat.getByRole('button',{name:'Karar olarak kaydet',exact:true}).first().click();
  const saved=chat.locator('.memory-decision-saved');await saved.waitFor();
  assert.match(await saved.textContent(),/Karar kaydedildi.*Tek eser · Eşik/);
  if(shots)await page.screenshot({path:shots+'/6-oda-karari.png'});
  let data=await page.evaluate(()=>api('/api/hafiza-katmanlari'));
  const first=data.decisions.find(d=>d.origin==='chat');
  assert.ok(first);assert.equal(first.state,'active');assert.equal(first.scope_key,info.work);
  await saved.getByRole('button',{name:'Düzelt'}).click();
  const draft=chat.locator('.memory-decision-draft');await draft.waitFor();
  assert.equal(await draft.getByLabel('Başlık',{exact:true}).inputValue(),first.title);
  await draft.getByLabel('Başlık',{exact:true}).fill('Kapanış temposu');
  await draft.getByRole('button',{name:'Düzeltilmiş kararı kaydet'}).click();
  await page.waitForFunction(()=>!document.querySelector('.memory-decision-draft'));
  data=await page.evaluate(()=>api('/api/hafiza-katmanlari'));
  const fixed=data.decisions.find(d=>d.title==='Kapanış temposu');
  assert.equal(fixed.state,'active');assert.equal(fixed.scope_key,info.work);assert.equal(fixed.supersedes,first.id);
  assert.equal(data.decisions.find(d=>d.id===first.id).state,'superseded');
  // The moved legacy note stays in the room memory, marked as moved.
  await chat.getByText('Kapsamlı karara taşındı · Hafıza panelinde').first().waitFor({state:'attached'});
  assert.deepEqual(errors,[]);
  console.log('memory unify browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
