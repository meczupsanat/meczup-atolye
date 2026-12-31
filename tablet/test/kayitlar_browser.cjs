// S21 Sonraki tur kutusu + S20 otomatik hata kaydı (Gelişim'de görünür, tek dokunuşla karar).
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,scope_brake
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
with atolye.database() as db:
 scope_brake.capture(db,'Sonraki tur önerisi: Telefon ekranına sesli özet eklensin.',source='Meczup',room='analysis',agent='Meczup')
 scope_brake.capture(db,'Sonraki tur önerisi: Eski bir haber — Tasarı Odası: uzun yorum',source='Araştırmacı')
 assert scope_brake.eskileri_kapat(db)==1
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  // S20: yakalanmamış bir ekran hatası kendiliğinden kaydedilir (yazılan içerik değil, adımlar).
  await page.getByText('Çalışma araçları',{exact:true}).click();await page.locator('#open-development').click();
  await page.getByText(/^Sonraki tur · özellik önerileri/).waitFor();
  await page.evaluate(()=>setTimeout(()=>{throw new TypeError('Deneme hatası "Gizli eser adı"');},0));
  await waitForPageState(page,async()=>(await api('/api/hata-kaydi')).items.length===1);
  const log=await page.evaluate(()=>api('/api/hata-kaydi'));
  const item=log.items[0];
  assert.equal(item.origin,'web');assert.equal(item.screen,'Atölye gelişimi');
  assert.ok(!/Gizli eser adı/.test(item.message),'tırnak içi içerik ayıklanır');
  assert.ok(item.steps.some(s=>/Gelişim/.test(s)),'son adımlar kaydedilir');
  assert.equal(pageErrors.length,1);  // yalnız bizim attığımız deneme hatası
  // S21: kutu Gelişim'de; öneri sahibin kararıyla sonraki tura saklanır ve geri alınır.
  await page.getByText(/^Sonraki tur · özellik önerileri · 1 yeni/).click();
  const row=page.locator('.next-round-list li').filter({hasText:'Telefon ekranına sesli özet eklensin.'});
  await row.getByRole('button',{name:'Sonraki tura sakla'}).click();
  await row.getByText(/Sonraki turda · Meczup/).waitFor();
  await row.getByRole('button',{name:'Geri al'}).click();
  await row.getByText(/Yeni · Meczup/).waitFor();
  // Satırda iç kod değil odanın adı yazar; aynı ad iki kez yazılmaz.
  await row.getByText('Yeni · Meczup · Analiz Masası',{exact:true}).waitFor();
  // Eski biçimli kayıt kapalı bölümde durur; sahibi "Geri al" ile geri getirebilir.
  const old=page.locator('li').filter({hasText:'Eski bir haber'});
  assert.equal(await old.isVisible(),false);
  await page.locator('summary').filter({hasText:'Kapatılan eski kayıtlar · 1'}).click();
  await old.getByRole('button',{name:'Geri al'}).click();
  await page.locator('summary').filter({hasText:'Kapatılan eski kayıtlar'}).waitFor({state:'detached'});
  // S20 kartı / M17-c6: taslak düğmesi yok; bölüm açılınca taslak kendisi yazılır.
  await page.locator('summary').filter({hasText:/^Hata kaydı/}).click();
  await page.getByText(/^Hata kaydı · 1 yeni/).waitFor();
  await page.locator('summary').filter({hasText:/^GitHub hata taslağı$/}).click();
  await page.locator('details pre').filter({hasText:/^# /}).waitFor();
  await waitForPageState(page,async()=>(await api('/api/hata-kaydi')).items[0].state==='drafted');
  // Tur 6: liste yeniden çizilince (açılıştaki ikinci okuma geç gelirse) sahibin açtığı taslak kapanmaz.
  await page.evaluate(()=>{const kutu=[...document.querySelectorAll('details')].find(d=>/^Hata kaydı/.test(d.firstElementChild.textContent));window.eskiTaslak=kutu.querySelector('pre');kutu.dispatchEvent(new Event('toggle'));});
  await page.waitForFunction(()=>!window.eskiTaslak.isConnected);await page.locator('details pre').filter({hasText:/^# /}).waitFor();
  // Tur 5b: yanlışlıkla yoksayılan hata aynı yerden geri açılır.
  await page.getByRole('button',{name:'Yoksay'}).click();
  await page.locator('summary').filter({hasText:/^Yoksayılanlar · 1$/}).click();
  await page.getByText('Kayıtlı hata yok.').waitFor();
  await page.getByRole('button',{name:'Yeniden aç'}).click();
  await page.getByText(/^Hata kaydı · 1 yeni/).waitFor();
  assert.equal(await page.locator('summary').filter({hasText:/^Yoksayılanlar/}).count(),0);
  // S28: dokunuşlar sayılır (düğme adı saklanmaz), oda karnesinde "Sahip dokunuşu" satırı görünür.
  await page.evaluate(()=>flushOwnerTouches(false));
  await waitForPageState(page,async()=>(await api('/api/sahip-dokunusu')).total>=4);
  const touch=await page.evaluate(()=>api('/api/sahip-dokunusu'));
  assert.ok(touch.categories.duzeltme>=1,'Geri al → düzeltme');
  assert.ok(touch.categories.gezinme>=1,'özet açma → gezinme');
  assert.ok(touch.categories.elle>=1 || touch.categories.onay>=1 || touch.categories.diger>=1);
  await page.evaluate(()=>showDevelopmentAudit());  // M3b-5b: oda karnesi rapor, Gelişim'de
  const card=page.locator('details.scorecard-section');
  await card.locator('summary').first().click();
  await card.locator('.scorecard-touch-line').filter({hasText:/^Sahip dokunuşu: \d+/}).waitFor();
  console.log('kayitlar browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
