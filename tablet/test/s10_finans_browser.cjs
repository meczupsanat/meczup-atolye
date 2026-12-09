// S10 (6y): Bugün'de günlük piyasa özeti kartı (Finans (Makro Analist) → Meczup), "Raporu oku", Tamam / Geri al;
// Finans odası sohbetinin üstünde piyasa masası (tablo, açık öngörüler, Geri çek, karne). Telefonda Onay'da aynı kart.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,finance_desk
from test_s10_finans import fake_fetch,REPORT
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
result=finance_desk.cycle(atolye.database,fetch=fake_fetch(),model_call=lambda p:REPORT,model_name='gemini-4-hydrogen',force=True)
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'report':result['id']}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  const page=await context.newPage();page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  const card=page.locator('.today-brief .finance-card');
  await card.waitFor();
  assert.equal(await card.locator('.flow-card-from').textContent(),'Finans (Makro Analist) → Meczup');
  assert.match(await card.locator('.flow-card-head').textContent(),/Günlük piyasa özeti · .* · Faiz beklentisi doları destekliyor/);
  assert.match(await card.locator('.flow-card-note').textContent(),/3 öngörü\/öneri tarihli kayda geçti · İsabet karnesi: henüz sonuçlanan öngörü yok · 3 açık/);
  await card.locator('summary',{hasText:'Raporu oku'}).click();
  const body=await card.locator('.finance-report-body').textContent();
  assert.match(body,/Teknik görünüm/);
  assert.doesNotMatch(body,/BAŞLIK/);  // başlık kartın başında
  // Ham satırlar yerine yalnız kayda geçenler (listede olmayan TSLA ve anahtarsız BIST100 görünmez).
  assert.equal(await card.locator('.finance-report-lines li').count(),3);
  assert.equal(await card.locator('.finance-report-lines li').first().textContent(),'Öngörü · Bitcoin (BTC/USD) · aşağı · 7 gün · güven orta · RSI aşırı alımda');
  assert.doesNotMatch(body,/BIST100|ÖNGÖRÜ →/);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/s10-bugun.png'});
  const heights=await card.locator('button, summary').evaluateAll(els=>els.map(e=>Math.round(e.getBoundingClientRect().height)));
  assert.ok(heights.every(h=>h>=48),'48 px: '+heights);
  // Silsileyle haber Meczup sohbetinde bir kez.
  const chat=await page.evaluate(async()=>{
   const r=await fetch('/api/meczup-sohbet',{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
   return (await r.json()).turns.filter(t=>t.mode==='bildirim').map(t=>t.answer);
  });
  assert.equal(chat.length,1);
  assert.match(chat[0],/^Finans \(Makro Analist\) bildirdi · Piyasa: Günlük piyasa özeti hazır/);
  // Finans masası: oda sohbetinin üstünde tablo, açık öngörüler, karne.
  await card.getByRole('button',{name:'Finans masası',exact:true}).click();
  const desk=page.locator('details.finance-desk');
  await desk.waitFor();
  await desk.locator('summary').first().click();
  await desk.locator('.finance-table').waitFor();
  assert.equal(await desk.locator('.finance-table tr').count(),16);  // başlık + 15 araç (D15: gram altın; GEL-026-D3: Nikkei)
  assert.match(await desk.textContent(),/Al-sat yok/);
  const openBox=desk.locator('details',{hasText:'Açık öngörüler (3)'});
  await openBox.locator('summary').click();
  const btc=openBox.locator('.finance-forecast',{hasText:'Bitcoin'});
  assert.match(await btc.textContent(),/Öngörü · Bitcoin \(BTC\/USD\) · aşağı · 7 gün · güven orta/);
  await btc.getByRole('button',{name:'Geri çek',exact:true}).click();
  await desk.locator('details',{hasText:'Açık öngörüler (2)'}).waitFor();
  const karne=desk.locator('details',{hasText:'İsabet karnesi'});
  await karne.locator('summary').click();
  assert.match(await karne.textContent(),/Otomatik al-sat için yeterli değil: 0 sonuçlanmış öngörü \(ölçüt en az 60\)/);
  assert.match(await karne.textContent(),/geri çekilen 1/);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/s10-masa.png'});
  // Tamam: kart Bugün'den kalkar.
  if(!await page.locator('.today-brief .finance-card').isVisible())await page.locator('#open-today').click();
  await page.locator('.today-brief .finance-card').getByRole('button',{name:'Tamam',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('.today-brief .finance-card'));
  assert.deepEqual(pageErrors,[]);
  console.log('S10 finans masası: Bugün kartı, rapor, masa, geri çek, karne ✓');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
