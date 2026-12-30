// S16 kabul sihirbazı: panelde Evet/Hayır/Not, Atölye'de gezinirken panel yerinde kalır, yeniden açılışta
// kaldığı adımdan sürer. C5 (ADR-040): kapalıyken üst çubukta "Kabul 0/3"; açılınca harita kenara çekilir, hiçbir zaman örtülmez; Yönetim'de rapor ve onaylı hata taslağı. M7: yeni sürümün açılışında sihirbaz kendisi
// başlar (Bugün'de "Başla" / "Şimdilik değil" yok); eski sürümden kalan deneme dokunuşu yargı istemez.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
with atolye.database() as db:
 db.execute("INSERT INTO owner_touches(at,device,screen,card,category) VALUES('2026-11-23T10:00:00+00:00','phone','sohbet','gonder','talimat')")
atolye.on_launch()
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
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  const page=await context.newPage();page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  // M7: yeni sürümün açılışında oturum kendisi açıldı; Bugün'de "Başla" kartı yok. C5: harita bütün, kabul yalnız üst çubukta.
  const dock=page.locator('#acceptance-dock'),pill=page.locator('#acceptance-pill');
  await pill.waitFor();
  assert.equal(await pill.textContent(),'Kabul 0/3');
  const map=()=>page.evaluate(()=>{const box=s=>{const r=document.querySelector(s).getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom};};
   const g=box('#room-graph'),nodes=[...document.querySelectorAll('#graph-nodes .graph-node, #graph-hub')].map(n=>{const r=n.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom};});
   const cover=s=>{const n=document.querySelector(s);if(!n||n.hidden)return false;const d=box(s);return [g,...nodes].some(r=>!(r.r<=d.l||r.l>=d.r||r.b<=d.t||r.t>=d.b));};
   return {width:g.r-g.l,nodes:nodes.length,covered:cover('#acceptance-dock')||cover('#acceptance-pill')};});
  const whole=await map();
  assert.equal(await dock.isVisible(),false);assert.equal(whole.covered,false);assert.ok(whole.nodes>=11);assert.ok(whole.width>1100,'harita daralmış');
  await pill.click();
  await dock.getByText(/^Yap: /).waitFor();await page.waitForTimeout(450);
  let beside=await map();
  assert.equal(beside.covered,false,'panel haritayı örtüyor');assert.ok(beside.width>700,'harita panelden küçük');
  await dock.getByRole('button',{name:'Paneli öbür kenara al'}).click();await page.waitForTimeout(450);
  beside=await map();assert.equal(beside.covered,false,'sağdaki panel haritayı örtüyor');
  await dock.getByRole('button',{name:'Paneli öbür kenara al'}).click();await page.waitForTimeout(450);
  // M7-a: panel ve hapı alttaki çalışma satırının (sohbet/not) üstüne binmez.
  const clear=async()=>{const d=await dock.boundingBox(),b=await page.locator('#desk-bottom').boundingBox();return d.y+d.height<=b.y+1;};
  assert.ok(await clear(),'kabul paneli alt satırın üstüne biniyor');
  // L14 (K2): panel ve hapı incelenen pencerenin (Eserler) ve açık Bugün panelinin üstüne binmez.
  const apart=()=>page.evaluate(()=>{const d=document.getElementById('acceptance-dock').getBoundingClientRect();
   const hit=r=>r.width>0&&!(r.right<=d.left||r.left>=d.right||r.bottom<=d.top||r.top>=d.bottom);
   const g=document.getElementById('desk-dialog'),t=document.querySelector('.desk-rail.is-open > section');
   return {dialog:!!g.open&&hit(g.getBoundingClientRect()),today:!!t&&hit(t.getBoundingClientRect())};});
  const settle=()=>page.waitForTimeout(450);
  await page.locator('#open-works').click();await page.locator('#desk-dialog[open]').waitFor();await settle();
  assert.deepEqual(await apart(),{dialog:false,today:false},'panel pencerenin üstünde');
  await page.locator('#desk-close').click();
  await page.locator('#open-today').click();await settle();
  assert.deepEqual(await apart(),{dialog:false,today:false},'panel Bugün’ün üstünde');
  await page.locator('#open-today').click();await settle();
  assert.equal((await map()).covered,false,'panel haritayı örtüyor');
  await dock.getByRole('button',{name:'Küçült'}).click();await settle();
  assert.equal(await dock.isVisible(),false);assert.equal((await map()).width,whole.width);
  await pill.click();
  await dock.getByText(/^Yap: /).waitFor();
  await page.locator('#open-today').click();
  await page.waitForTimeout(500);
  assert.equal(await page.locator('.acceptance-card').count(),0);
  assert.equal(await page.getByRole('button',{name:'Şimdilik değil'}).count(),0);
  // Eski sürümden kalan telefon denemesi "gerçek işte oldu" diye sorulmaz; izleniyor.
  const opened=await page.evaluate(()=>api('/api/kabul'));
  assert.ok(opened.watching.some(w=>w.id==='s9-talimat'));
  assert.ok(!/Gerçek işte oldu/.test(opened.current.do));
  // S29: Atölye doğrulayabildiğini kendisi doğruladı; sahibe üç adım kaldı, bağlananlar listede kendiliğinden işaretlenir.
  assert.match(await dock.locator('.acceptance-meta').first().textContent(),/^0\/3 adım · Atölye kendisi \d+ denetim yaptı/);
  assert.equal(await dock.locator('.acceptance-links li').count(),7);
  // Dokunma hedefleri ≥ 48 px.
  for(const name of ['Evet','Hayır','Atla','Sonra','Geri','Küçült','Duraklat']){
   const box=await dock.getByRole('button',{name,exact:true}).boundingBox();
   assert.ok(box.height>=48&&box.width>=48,name+' 48 px altında');
  }
  await dock.getByRole('button',{name:'Evet',exact:true}).click();
  await dock.locator('.acceptance-meta').first().getByText(/^1\/3 adım/).waitFor();
  // Panel engellemez: Atölye'de gezinirken (Ayarlar → Yönetim) yerinde kalır ve cevap verilebilir.
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) #open-management').click();
  await page.getByText(/^Kabul sihirbazı/).first().waitFor();
  assert.ok(await dock.isVisible());
  await dock.locator('textarea').fill('Eşik eksik görünüyor');
  await dock.getByRole('button',{name:'Hayır',exact:true}).click();
  await dock.locator('.acceptance-meta').first().getByText(/^2\/3 adım · .*1 hayır/).waitFor();
  // Küçült → hap; yeniden aç.
  await dock.getByRole('button',{name:'Küçült'}).click();
  assert.equal(await pill.textContent(),'Kabul 2/3');
  await pill.click();
  await dock.getByText(/^Yap: /).waitFor();
  // Yeniden açılış: kaldığı adımdan sürer (sihirbaz panelini kendiliğinden geri getirir).
  const before=await page.evaluate(()=>api('/api/kabul'));
  await page.reload();
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await dock.getByText(/^Yap: /).waitFor();
  const after=await page.evaluate(()=>api('/api/kabul'));
  assert.equal(after.current.id,before.current.id);
  assert.equal(after.progress.done,2);
  // Duraklat → panel gizlenir, Bugün kartı "Sürdür" der (yalnız o; dokununca panel geri gelir).
  await dock.getByRole('button',{name:'Duraklat'}).click();
  await page.waitForFunction(()=>document.getElementById('acceptance-dock').hidden);
  assert.equal(await pill.count(),0);
  await page.locator('#open-today').click();
  const card=page.locator('.acceptance-card');
  await card.getByText(/duraklatıldı$/).waitFor();
  assert.deepEqual(await card.getByRole('button').allTextContents(),['Sürdür']);
  await card.getByRole('button',{name:'Sürdür'}).click();
  await dock.getByText(/^Yap: /).waitFor();
  await dock.getByRole('button',{name:'Duraklat'}).click();
  await page.waitForFunction(()=>document.getElementById('acceptance-dock').hidden);
  // Yönetim → Kabul sihirbazı: rapor ve onaylı hata taslağı.
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) #open-management').click();
  const section=page.locator('details').filter({has:page.locator('summary',{hasText:/^Kabul sihirbazı/})});
  await section.locator('summary').click();
  await section.getByRole('button',{name:'Sürdür'}).waitFor();
  await section.getByText(/1 hayır/).first().waitFor();
  await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:info.url});
  await section.getByRole('button',{name:'Onayla ve kopyala'}).click();
  await section.getByText(' · onaylandı').waitFor();
  const drafts=await page.evaluate(()=>api('/api/kabul',{action:'drafts'}));
  assert.equal(drafts.items.length,1);assert.equal(drafts.items[0].state,'approved');
  assert.match(drafts.items[0].body,/Eşik eksik görünüyor/);
  assert.match(drafts.items[0].body,/\*\*Cihaz:\*\* Tablet/);
  assert.deepEqual(pageErrors,[]);
  console.log('s16 kabul browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
