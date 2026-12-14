// S25-a (7c): eser belirsizse tek satır soru (son eser · başka eser · yeni eser / araştırma);
// Meczup yalnız ilgili odaları seçer, kim kimi bekler zincir kartında tek satır; "Geri al" zinciri durdurur.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
fx.api('/api/eser',{'title':'Tecrit','kind':'Video','rooms':['Kurgu']})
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
  const chat=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  const input=chat.locator('textarea[data-chat-input]');await input.waitFor();
  // Yol haritası 8: eseri belirsiz emir son esere bağlanmaz ve sorulmaz; Atölye yeni esere kendisi ad verir.
  await input.fill('kapak hazırla');await input.press('Control+Enter');
  const first=chat.locator('.chat-launch.is-launched');await first.waitFor();
  assert.match(await first.textContent(),/Seçilen odalar: Görsel ve Kurgu \(kapak\)/);
  await chat.getByText(/Bu işe “Kapak” adını verdim; Eserler penceresinde görebilirsin\./).waitFor();
  const nameField=first.getByRole('textbox',{name:'Eserin adı',exact:true});
  assert.equal(await nameField.inputValue(),'Kapak');
  const rename=first.getByRole('button',{name:'Adını değiştir',exact:true});
  assert.ok((await rename.boundingBox()).height>=48);
  await nameField.fill('Tecrit kapağı');await rename.click();
  await chat.locator('.chat-launch-name').waitFor({state:'detached'});
  assert.ok(await page.evaluate(async()=>(await api('/api/eserler')).works.some(w=>w.title==='Tecrit kapağı')));
  // Meczup yalnız gereken odaları seçer ve kim kimi bekler bilgisini yazar.
  await input.fill('Eşik Bölüm 2 için klip hazırla, açıklamasını da yaz');await input.press('Control+Enter');
  await page.waitForFunction(()=>document.querySelectorAll('.meczup-dialogue .chat-launch.is-launched').length===2);
  const second=chat.locator('.chat-launch.is-launched').last();
  const line=await second.textContent();
  assert.match(line,/Müzik Atölyesi \(klip müziği\)/);
  assert.match(line,/Yazı Atölyesi \(açıklama\)/);
  assert.match(line,/Görsel ve Kurgu, Müzik Atölyesi teslimini bekler/);
  assert.doesNotMatch(line,/Pazarlama|Sosyal Medya|Analiz/,'klip artık 6 odalı tam süreç açmaz');
  // "Kaldığımız yer" çipi: soru değil; az önce konuşulan eseri gösterir, dokununca değiştirilir.
  const chip=chat.locator('.chat-context-chip');
  await page.waitForFunction(()=>document.querySelector('.chat-context-chip')?.textContent.trim()==='◉ Eşik');
  assert.match(await chip.getAttribute('aria-label'),/Kaldığımız yer: Eşik \(az önce konuştuğumuz eser\)/);
  assert.ok((await chip.boundingBox()).height>=48);
  await chip.click();
  const menu=chat.locator('.chat-context-menu');await menu.waitFor();
  await menu.getByRole('button',{name:'Serbest sohbet',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('.chat-context-chip')?.textContent.trim()==='◉ Serbest sohbet');
  // Serbest sohbette eser adı geçmeyen emir hiçbir esere bağlanmaz; tek satır soru gelir.
  await input.fill('afiş hazırla');await input.press('Control+Enter');
  await page.waitForFunction(()=>document.querySelectorAll('.meczup-dialogue .chat-launch.is-offered .work-choice').length===1);
  await chat.locator('.chat-context-chip').click();
  await chat.locator('.chat-context-menu').getByRole('button',{name:'Meczup seçsin',exact:true}).click();
  await page.waitForFunction(()=>!/Serbest/.test(document.querySelector('.chat-context-chip')?.textContent||''));
  // "Bir hedef üzerinde çalış": odak yokken sessizce bir esere açılmaz; son eser = en son iş yürütülen.
  await page.locator('#start-personal-work').click();
  const choice=page.locator('.studio-panel .work-choice, dialog .work-choice').filter({hasText:'Hangi eser için?'}).last();
  await choice.waitFor();
  await choice.getByRole('button',{name:'Son eser (Eşik)',exact:true}).click();
  const plan=page.locator('.room-plan').filter({hasText:'Görsel ve Kurgu, Müzik Atölyesi teslimini bekler'}).first();
  await plan.waitFor();
  assert.match(await plan.textContent(),/^Seçilen odalar: /);
  const card=page.locator('.chain-package').filter({has:plan});
  // S25-b: odanın seçtiği ajanlar ve canlı durum (kim çalışıyor, kim kimi bekliyor) kartta.
  assert.match(await card.locator('.agent-line').textContent(),/^Ajanlar: .*Müzik Atölyesi: Müzisyen → Aranjör/);
  const live=card.locator('.chain-live');
  if(await live.count())assert.match(await live.textContent(),/Çalışıyor: |Bekliyor: |Teslim etti: /);
  await card.locator('.room-plan-row').getByRole('button',{name:'Geri al',exact:true}).click();
  await page.locator('.chain-package strong').filter({hasText:'Geri alındı'}).first().waitFor();
  assert.deepEqual(pageErrors,[]);
  console.log('PASS: eser sorusu tek satır (son/başka/yeni), son eser seçimi, oda seçimi + bekleme satırı, hedef panelinde soru, kartta ajan seçimi + canlı durum + Geri al, Kaldığımız yer çipi + serbest sohbet');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
