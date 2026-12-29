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
  // L18 (Ö48): rapor Bugün'ün dar sütununda değil, geniş Finans masası penceresinde okunur.
  assert.equal(await card.locator('.finance-report-body').count(),0);
  const heights=await card.locator('button').evaluateAll(els=>els.map(e=>Math.round(e.getBoundingClientRect().height)));
  assert.ok(heights.every(h=>h>=48),'48 px: '+heights);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/s10-bugun.png'});
  await card.getByRole('button',{name:'Raporu oku',exact:true}).click();
  const desk=page.locator('#desk-dialog .finance-desk');
  await desk.locator('.finance-report-body').waitFor();
  const body=await desk.locator('.finance-report-body').textContent();
  assert.match(body,/Teknik görünüm/);
  assert.doesNotMatch(body,/BAŞLIK/);  // başlık pencerenin başında
  // Ham satırlar yerine yalnız kayda geçenler (listede olmayan TSLA ve anahtarsız BIST100 görünmez).
  assert.equal(await desk.locator('.finance-report-lines li').count(),3);
  assert.equal(await desk.locator('.finance-report-lines li').first().textContent(),'Öngörü · Bitcoin (BTC/USD) · aşağı · 7 gün · güven orta · RSI aşırı alımda');
  assert.doesNotMatch(body,/BIST100|ÖNGÖRÜ →/);
  // Silsileyle haber Meczup sohbetinde bir kez.
  const chat=await page.evaluate(async()=>{
   const r=await fetch('/api/meczup-sohbet',{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
   return (await r.json()).turns.filter(t=>t.mode==='bildirim').map(t=>t.answer);
  });
  assert.equal(chat.length,1);
  assert.match(chat[0],/^Finans \(Makro Analist\) bildirdi · Piyasa: Günlük piyasa özeti hazır/);
  // Finans masası: araç tablosu, tek sanal portföy, açık öngörüler, karne, strateji denemesi.
  await desk.locator('.finance-table:not(.finance-compare)').waitFor();
  assert.equal(await desk.locator('.finance-table:not(.finance-compare) tr').count(),16);  // başlık + 15 araç (D15: gram altın; GEL-026-D3: Nikkei)
  assert.match(await desk.textContent(),/Al-sat yok/);
  assert.match(await desk.textContent(),/RSI: son 14 günün hızı/);
  const rsi=await desk.locator('.finance-table:not(.finance-compare) tr:nth-child(2) td:nth-child(6)').textContent();
  assert.match(rsi,/^\d+,\d$/);  // Tur 5 küçüğü: noktalı değil
  assert.match(await desk.locator('.finance-portfolio').textContent(),/Sanal portföy/);
  const width=await page.locator('#desk-dialog').evaluate(e=>Math.round(e.getBoundingClientRect().width));
  assert.ok(width>=900,'geniş pencere: '+width);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/l18-masa.png'});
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
  const lab=desk.locator('details',{hasText:'Strateji denemesi'});
  await lab.locator('summary').click();
  await lab.getByRole('button',{name:'Geçmişte dene',exact:true}).click();
  await lab.locator('li',{hasText:'10/30 gün'}).waitFor();
  assert.match(await lab.locator('li').first().textContent(),/strateji [+−]?%.*al ve tut [+−]?%.*işlem/);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/s10-masa.png'});
  await page.locator('#desk-close').click();
  // Tamam: kart Bugün'den kalkar.
  if(!await page.locator('.today-brief .finance-card').isVisible())await page.locator('#open-today').click();
  await page.locator('.today-brief .finance-card').getByRole('button',{name:'Tamam',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('.today-brief .finance-card'));
  // Oda sohbetinde yalnız tek satır; masa oradan da geniş pencerede açılır.
  await page.evaluate(()=>showConversation('finance'));
  const line=page.locator('.finance-desk-line');
  await line.getByText(/Piyasa · /).waitFor();
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'/l18-sohbet.png'});
  await line.getByRole('button',{name:'Finans masası',exact:true}).click();
  await page.locator('#desk-dialog .finance-portfolio').waitFor();
  assert.deepEqual(pageErrors,[]);
  console.log('S10 finans masası: Bugün kartı, rapor, masa, geri çek, karne ✓');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
