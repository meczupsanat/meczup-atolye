// S12 tasarım: boş sohbet daralır, yalnız Dosya ekle + Gönder, Meczup niyeti anlar ve iş tek dokunuşla geri alınır;
// üst çubuk aktif çalışanları, oda düğümü rozeti, Bugün özeti, eser kartları, QR, 48 px dokunma alanı.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.PHONE_LAN_URL='http://192.168.1.20:8766/telefon'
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
  // (a)+(b) L20: harita ana ekran; sohbet kapalıyken tek satır. Yalnız Dosya ekle + Gönder.
  const chat=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await chat.getByRole('button',{name:'Gönder',exact:true}).waitFor();
  const emptyBox=await page.locator('#desk-bottom').boundingBox();
  assert.ok(emptyBox.height<=80,'boş sohbet daralmalı: '+JSON.stringify(emptyBox));
  // İş düğmesi yok: yalnız Dosya ekle + Gönder (+ 7c sonrası "Kaldığımız yer" çipi: bağlam, iş değil).
  const chatButtons=await page.locator('.chat-frame.is-docked .chat-composer button:visible:not(.chat-context-chip)').evaluateAll(els=>els.map(e=>e.getAttribute('aria-label')||e.textContent.trim()));
  assert.deepEqual(chatButtons,['Dosya ekle','Gönder']);
  // (c) Üst çubuk: boşta sakin; model durumu anlaşılır.
  await page.waitForFunction(()=>/^Sakin · 10 oda hazır/.test(document.getElementById('atelier-live-status').textContent));
  assert.match(await page.locator('#model-status').textContent(),/Model bağlı değil/);
  // (e)+(g) Bugün: simge yazıyla; boşken dört 0 yerine Meczup özeti.
  assert.equal((await page.locator('#open-today .rail-caption').textContent()).trim(),'Bugün');
  await page.locator('#open-today').click();
  await page.locator('#today-grid .today-brief').waitFor();
  assert.match(await page.locator('#today-grid .today-brief').textContent(),/Meczup’un özeti/);
  assert.equal(await page.locator('#today-grid [data-today-lane]').count(),0,'boşken bölüm yok');
  await page.locator('#open-today').click();
  // (b) Açık talimatı Meczup başlatır; tek dokunuşla geri alınır ve yeniden başlatılır.
  const input=chat.locator('textarea[data-chat-input]');
  await input.fill('Eşik için klip girişi hazırla');await input.press('Control+Enter');
  const launch=chat.locator('.chat-launch.is-launched');await launch.waitFor();
  assert.match(await launch.textContent(),/İş başladı · /);
  // (c)+(d) Üst çubuk aktif çalışanı sayar; oda düğümünde rozet.
  await page.waitForFunction(()=>/^1 oda · \d+ ajan · 1 iş çalışıyor/.test(document.getElementById('atelier-live-status').textContent));
  await page.locator('.graph-room.is-running .graph-badge').first().waitFor();
  await launch.getByRole('button',{name:'Geri al',exact:true}).click();
  const undone=chat.locator('.chat-launch.is-undone');await undone.waitFor();
  await page.waitForFunction(()=>/^Sakin · 10 oda hazır/.test(document.getElementById('atelier-live-status').textContent));
  await undone.getByRole('button',{name:'Yeniden başlat',exact:true}).click();
  await chat.locator('.chat-launch.is-launched').waitFor();
  // Sohbet iş açmaz.
  await input.fill('Merhaba, nasılsın?');await input.press('Control+Enter');
  await chat.getByText('Merhaba, nasılsın?',{exact:true}).waitFor();
  await chat.locator('.meczup-dialogue-turn.is-assistant').filter({hasText:'Buradayım.'}).waitFor();  // cevap gelmeden yollanan söz öne geçebilir
  assert.equal(await chat.locator('.chat-launch').count(),1);
  // Sıkılaştırılmış niyet: "-alım" iş başlatmaz, tek satırla sorar; "evet" başlatır.
  await input.fill('Eşik için kapak hazırlayalım');await input.press('Control+Enter');
  const offered=chat.locator('.chat-launch.is-offered');await offered.waitFor();
  assert.match(await offered.textContent(),/İş olarak başlatayım mı\?/);
  assert.equal(await offered.getByRole('button',{name:'Başlat',exact:true}).count(),1);
  assert.equal(await offered.getByRole('button',{name:'Sohbet kalsın',exact:true}).count(),0);
  await input.fill('evet');await input.press('Control+Enter');
  await chat.locator('.chat-launch.is-accepted').waitFor();
  assert.equal(await chat.locator('.chat-launch.is-launched').count(),2);
  // Ayarlar → "Emir kipinde de önce sor": açıkken açık emir de yalnız sorulur.
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) summary').filter({hasText:'Sohbet ve görev'}).click();
  // M3b-5: bağlam önizlemesi ve oda değerlendirmesi formlarda değil, burada; varsayılan kapalı, cihazda kalıcı.
  for(const label of ['Göndermeden önce bağlamı ayrı önizle','Ajan teslimlerini ayrıca oda modeliyle değerlendir'])
    assert.equal(await page.getByLabel(label,{exact:true}).isChecked(),false);
  assert.equal(await chat.getByText('Göndermeden önce bağlamı ayrı önizle').count(),0);
  await page.getByLabel('Göndermeden önce bağlamı ayrı önizle',{exact:true}).check();
  assert.equal(await page.evaluate(()=>ownerPref('baglam-onizle')),true);
  await page.getByLabel('Göndermeden önce bağlamı ayrı önizle',{exact:true}).uncheck();
  await page.getByLabel('Emir kipinde de önce sor').check();
  await page.getByText('Meczup artık emir kipinde de önce soracak.').waitFor();
  await page.locator('#open-settings').click();
  await input.fill('Eşik için afiş hazırla');await input.press('Control+Enter');
  await chat.getByText('Bunu iş olarak başlatabilirim; ayarın gereği önce soruyorum.').waitFor();
  assert.equal(await chat.locator('.chat-launch.is-offered').count(),1);
  assert.equal(await chat.locator('.chat-launch.is-launched').count(),2);
  await page.locator('#open-settings').click();
  await page.getByLabel('Emir kipinde de önce sor').uncheck();
  await page.locator('#open-settings').click();
  // Mesajdan talimata: her mesajın altında soluk sıra (⋯ yok), hepsi ≥48 px.
  const userTurn=text=>chat.locator('.meczup-dialogue-turn.is-user').filter({has:page.getByText(text,{exact:true})});
  const hello=userTurn('Merhaba, nasılsın?');
  await hello.locator('.chat-tools button').first().waitFor();  // ayar değişince sohbet yeniden çizilir
  assert.deepEqual(await hello.locator('.chat-tools button').evaluateAll(els=>els.map(e=>e.getAttribute('aria-label'))),
    ['Kopyala','Seslendir','Talimata çevir','Seç']);
  assert.equal(await chat.getByLabel('Mesaj seçenekleri',{exact:true}).count(),0);
  const tiny=await chat.locator('.chat-tools button').evaluateAll(els=>els.map(e=>e.getBoundingClientRect()).filter(r=>r.height<48||r.width<48).length);
  assert.equal(tiny,0,'mesaj araçları en az 48 px');
  // Ctrl+tık tek tek, Shift+tık aralık; şerit geçici; Esc bırakır.
  const strip=chat.getByRole('region',{name:'Seçili mesajlar'});
  await hello.getByText('Merhaba, nasılsın?',{exact:true}).click({modifiers:['Control']});
  await strip.getByText('1 mesaj',{exact:true}).waitFor();
  // Seçim sırasında sohbet yenilenirse (iş ilerledi, bildirim düştü) Shift+tık yine ilk seçilenden başlar.
  await hello.evaluate(node=>{node.dataset.eski='1';});
  await page.evaluate(()=>showMeczupChat('',true,false));
  await page.waitForFunction(()=>!document.querySelector('.meczup-dialogue-turn[data-eski]'));
  await strip.getByText('1 mesaj',{exact:true}).waitFor();
  await userTurn('evet').getByText('evet',{exact:true}).click({modifiers:['Shift']});
  assert.match(await strip.locator('.chat-select-count').textContent(),/^[4-9] mesaj$/);
  await page.keyboard.press('Escape');
  await strip.waitFor({state:'hidden'});
  // Klavye/fare: Ctrl basılıyken sürükleyerek seçilen metin parça olur ve altınla işaretlenir.
  const helloText=hello.locator('.meczup-dialogue-text');await helloText.scrollIntoViewIfNeeded();const box=await helloText.boundingBox();
  await page.keyboard.down('Control');
  await page.mouse.move(box.x+2,box.y+box.height/2);await page.mouse.down();
  await page.mouse.move(box.x+60,box.y+box.height/2,{steps:6});await page.mouse.up();
  await page.keyboard.up('Control');
  await strip.getByText('1 parça',{exact:true}).waitFor();
  assert.ok((await hello.locator('mark.chat-part').textContent()).length>0);
  await strip.getByRole('button',{name:'Seçimi bırak',exact:true}).click();
  assert.equal(await hello.locator('mark.chat-part').count(),0);
  // Dokunmatik: uzun basma mesajı seçer.
  await helloText.evaluate(node=>{const r=node.getBoundingClientRect();
    node.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerType:'touch',clientX:r.left+5,clientY:r.top+5}));});
  await strip.getByText('1 mesaj',{exact:true}).waitFor({timeout:3000});
  await helloText.evaluate(node=>node.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerType:'touch'})));
  await page.keyboard.press('Escape');
  await strip.waitFor({state:'hidden'});
  await hello.evaluate(node=>node.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerType:'mouse'})));
  // Sağ tık: Talimata çevir / Derle / Kopyala.
  await hello.getByText('Merhaba, nasılsın?',{exact:true}).click({button:'right'});
  const menu=page.getByRole('menu',{name:'Mesaj işlemleri'});
  assert.deepEqual(await menu.getByRole('menuitem').evaluateAll(els=>els.map(e=>e.textContent.trim())),['Talimata çevir','Derle','Kopyala']);
  await page.keyboard.press('Escape');
  // "Seç" + şerit → Derle (model yok: parçalar sırayla) → düzelt → Çalıştır; "Geri al" en alttaki seçili mesajın altına düşer.
  await hello.getByRole('button',{name:'Seç',exact:true}).click();
  await strip.getByRole('button',{name:'Derle',exact:true}).click();
  const draft=chat.locator('.chat-compile textarea');await draft.waitFor();
  assert.equal(await draft.inputValue(),'Merhaba, nasılsın?');
  await draft.fill('Eşik için selamlaşma sahnesi hazırla');
  await chat.locator('.chat-compile').getByRole('button',{name:'Çalıştır',exact:true}).click();
  const converted=chat.locator('.meczup-dialogue-turn.is-assistant .chat-launch.is-launched').filter({hasText:'Talimat çalışıyor'});
  await converted.waitFor();
  await strip.waitFor({state:'hidden'});
  await converted.getByRole('button',{name:'Geri al',exact:true}).click();
  await chat.locator('.chat-launch.is-undone').first().waitFor();
  assert.equal(await converted.count(),0);
  // Tek mesaj: "Talimata çevir" tek dokunuşla başlatır; sorulmuş satırın yerine geçer (çift iş yok).
  await userTurn('Eşik için afiş hazırla').getByRole('button',{name:'Talimata çevir',exact:true}).click();
  await chat.locator('.chat-launch.is-launched').filter({hasText:'Talimat çalışıyor'}).waitFor();
  assert.equal(await chat.locator('.chat-launch.is-offered').count(),0);
  // (e) Doluyken özet üstte, yalnız dolu bölümler.
  await page.locator('#open-today').click();
  await page.locator('#today-grid [data-today-lane]').first().waitFor();
  assert.equal(await page.locator('#today-grid .today-brief').count(),1);
  await page.locator('#open-today').click();
  // (f) Eserler kart olarak.
  await page.locator('#open-works').click();
  const card=page.locator('.work-card').first();await card.waitFor();
  assert.match(await card.textContent(),/Sıradaki: /);
  await page.getByRole('button',{name:'Eşik',exact:true}).waitFor();
  await page.locator('#desk-close').click();
  // (h) Telefon eşleştirmesi önce QR: eşli telefon yokken diyalog açılınca QR hazır.
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) summary').filter({hasText:'Telefon bağlantısı'}).click();
  await page.locator('#desk-settings:not([inert]) #pair-phone').click();
  await page.locator('#phone-pairing-result canvas').first().waitFor();
  assert.equal(await page.locator('#phone-pairing-result details.pairing-manual').count(),1);
  await page.locator('#phone-pairing form[method=dialog] button').click();
  await page.locator('#open-settings').click();
  // (i) Ana yüzeyde görünür düğmeler en az 44×44 (hedef 48); sohbet ve ray düğmeleri 48.
  const small=await page.evaluate(()=>[...document.querySelectorAll('#desk-dock > button, #desk-bottom > nav button, #desk-bottom > button, .rail-toggle, .chat-entry-row > button, .top-status-bar > *')]
    .filter(el=>el.offsetParent).map(el=>[el.id||el.textContent.trim().slice(0,20),el.getBoundingClientRect()])
    .filter(([,r])=>r.height<44||r.width<44).map(([n,r])=>n+':'+Math.round(r.width)+'x'+Math.round(r.height)));
  assert.deepEqual(small,[]);
  assert.deepEqual(pageErrors,[]);
  console.log('s12 tasarım browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
