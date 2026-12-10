// M9-c / M9-d: ekran dili tek katmandan. English seçiliyken masanın her aracında ve telefonun her sekmesinde
// görünen metin İngilizce (çeviri ücretsiz katman taklidiyle; sahibin yazdığı çeviriye gitmez); Türkçe seçiliyken
// dışarıdan gelen İngilizce içerik Türkçeye çevrilir, çift tıklayınca aslı görünür. M9C_RAPOR=1 bulguları listeler.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const REPORT=process.env.M9C_RAPOR==='1';
function start(lang){
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from m9c_fixture import seed
info=seed(${JSON.stringify(lang)})
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
print(json.dumps(info),flush=True)
signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const ready=new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('fixture '+stderr)),30000);
  readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
  fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 return {fixture,ready};
}
// Görünen metin düğümleri (data-ceviri="yok" alanı, giriş alanları, kod hariç) içinde Türkçe kalan.
const leftovers=page=>page.evaluate(()=>{
 const out=[];const it=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 for(let n=it.nextNode();n;n=it.nextNode()){
  const el=n.parentElement;const t=n.data.trim();if(!t||!el)continue;
  if(el.closest('[data-ceviri="yok"],script,style,textarea,code,pre,[hidden],dialog:not([open])'))continue;
  if(!el.getClientRects().length)continue;
  if(MeczupDil.turkceMi(t))out.push(t.slice(0,90));
 }
 return [...new Set(out)];
});
(async()=>{
 let browser;const procs=[];
 try{
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  // --- English ---
  const en=start('en');procs.push(en.fixture);const info=await en.ready;
  const desk=await browser.newPage({viewport:{width:1280,height:900}});desk.setDefaultTimeout(15000);
  const errors=[];desk.on('pageerror',e=>errors.push(e.message));
  await desk.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await desk.addInitScript(token=>{sessionStorage.setItem('meczup-code',token);if(!localStorage.getItem('meczup-dil'))localStorage.setItem('meczup-dil','en');},info.token);
  await desk.goto(info.admin);
  await desk.waitForFunction(()=>['Bağlı','Connected'].includes(document.getElementById('connection').textContent));
  assert.equal(await desk.evaluate(()=>document.documentElement.lang),'en');
  // Çekirdek sözlük (modelsiz de): Ayarlar ve gezinme.
  assert.equal((await desk.locator('#desk-settings h2').textContent()).trim(),'Settings');
  assert.equal(await desk.locator('#quick-brief').getAttribute('placeholder'),'Talk to Meczup… Saying hello starts no task.');
  const settle=async()=>{await desk.waitForTimeout(400);await desk.waitForFunction(()=>MeczupDil._durum().pending===0);await desk.waitForTimeout(500);};
  const findings=[];
  const collect=async where=>{
   await desk.evaluate(()=>document.querySelectorAll('details:not([open])').forEach(d=>d.open=true));await settle();
   for(const t of await leftovers(desk))findings.push(where+': '+t);
  };
  const closeDialog=()=>desk.evaluate(()=>{const d=document.getElementById('desk-dialog');if(d.open)d.close();});
  await collect('Ana ekran');
  await desk.evaluate(()=>document.getElementById('open-today').click());await collect('Bugün');
  for(const id of ['open-tasks','open-works','open-guide','open-atlas','open-development','open-publication']){
   await closeDialog();await desk.evaluate(id=>document.getElementById(id).click(),id);await collect(id);
  }
  // Sohbet: sahibin mesajı çeviriye gitmez, olduğu gibi kalır.
  await closeDialog();
  await desk.evaluate(()=>document.getElementById('open-settings').click());await collect('Ayarlar');
  if(REPORT){console.log(findings.join('\n'));}
  assert.deepEqual(findings,[],'English kipte Türkçe kalan metin');
  assert.deepEqual(errors,[]);
  // Telefon da aynı dili kullanır (seçim sunucuda).
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.setDefaultTimeout(15000);
  phone.on('pageerror',e=>errors.push('telefon: '+e.message));
  await phone.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>window.MeczupDil&&MeczupDil.dil()==='en'&&['Bağlı','Connected'].includes(document.getElementById('connection').textContent));
  for(const tab of await phone.locator('[data-phone-tab]').evaluateAll(t=>t.map(x=>x.dataset.phoneTab))){
   await phone.locator(`[data-phone-tab="${tab}"]`).click();await phone.waitForTimeout(600);
   await phone.waitForFunction(()=>MeczupDil._durum().pending===0);await phone.waitForTimeout(500);
   for(const t of await leftovers(phone))findings.push('Telefon · '+tab+': '+t);
  }
  if(REPORT){console.log(findings.join('\n'));}
  assert.deepEqual(findings,[],'telefonda English kipte Türkçe kalan metin');
  // Ayarlar'dan Türkçeye dönülür (sunucuya yazılır, ekran yeniden kurulur).
  await desk.evaluate(()=>{const r=document.querySelector('input[name="ui-language"][value="tr"]');r.checked=true;r.dispatchEvent(new Event('change'));});
  await desk.waitForFunction(()=>window.MeczupDil&&MeczupDil.dil()==='tr'&&document.getElementById('connection').textContent==='Bağlı');
  assert.equal((await desk.locator('#desk-settings h2').textContent()).trim(),'Ayarlar');
  // --- M9-d: Türkçe kipte dışarıdan gelen İngilizce içerik çevrilir, aslı çift tıkla ---
  const sentence='New grant call opens for artists across the region';
  await desk.evaluate(t=>{const p=document.createElement('p');p.id='m9d';p.textContent=t;document.body.prepend(p);},sentence);
  await desk.waitForFunction(()=>document.getElementById('m9d').textContent.startsWith('Türkçe çeviri'));
  await desk.locator('#m9d').dblclick();
  assert.equal(await desk.locator('#m9d').textContent(),sentence);
  await desk.locator('#m9d').dblclick();
  assert.match(await desk.locator('#m9d').textContent(),/^Türkçe çeviri/);
  // Sahibin kendi yazdığı İngilizce çeviriye gitmez.
  await desk.evaluate(t=>{const p=document.createElement('p');p.id='m9d-owner';p.dataset.ceviri='yok';p.textContent=t;document.body.prepend(p);},sentence);
  await desk.waitForTimeout(1200);
  assert.equal(await desk.locator('#m9d-owner').textContent(),sentence);
  assert.deepEqual(errors,[]);
  console.log('m9c dil browser ok');
 }finally{
  if(browser)await browser.close();
  for(const p of procs)p.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
