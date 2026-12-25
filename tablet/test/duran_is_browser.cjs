// Cihazda görüldü: duran iş "çalışıyor" görünüyordu ve Tasarı odasına dokununca düğmeler çıkmadan genel görünüme
// dönülüyordu. Burada: üst çubuk "1 iş durdu", Bugün'de "İşlem gerekiyor" altında neden + Yeniden dene; sohbet
// satırında Durdu + Yeniden dene + Geri al (M26: denemeyle düzelmeyen neden; geçici olan sessizce yeniden denenir); açık odaya yeniden dokunmak odayı kapatmaz, oda düğmeleri görünür.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,atelier_hierarchy,personal_runtime,stopped_runs
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
r=fx.api('/api/meczup-sohbet',{'mode':'local','message':'antropoloji üzerine kısa bir yazı yaz','include_shared':False,
  'include_plan_status':False,'auto_intent':True,'request_id':atolye.studio.identifier()})
with atolye.database() as db:
  db.execute("UPDATE personal_runs SET state='blocked',error='Gemini HTTP 403. Anahtarın bu modele izni yok.' WHERE id=?",(r['launch']['run'],))
  db.execute("UPDATE personal_tool_operations SET state='blocked' WHERE run=?",(r['launch']['run'],))
with atolye.database() as db:
  db.execute('BEGIN IMMEDIATE');stopped_runs.cycle(db)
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
  const page=await browser.newPage({viewport:{width:760,height:900}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.waitForFunction(()=>/1 iş durdu/.test(document.getElementById('atelier-live-status').textContent));
  assert.doesNotMatch(await page.locator('#atelier-live-status').textContent(),/iş çalışıyor/);
  // Sohbet satırı: Durdu + neden + Yeniden dene + Geri al.
  const chat=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await page.evaluate(()=>chatWorkspace.meczupWindow(true));  // L20: sohbet haritanın üstünde açılan pencere
  const launch=chat.locator('.is-blocked').first();
  await launch.waitFor();
  assert.match(await launch.textContent(),/Durdu · Gemini HTTP 403\. Anahtarın bu modele izni yok/);
  // L6 (K4): konusu tek eserle (Eşik) ortak olmayan iş yeni esere gider; adı Atölye verdiği için "Adını değiştir".
  assert.deepEqual(await launch.locator('button').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Yeniden dene','Geri al','Adını değiştir']);
  // L7 (Ö1): "Sakin" ile "durdu" birlikte yazılmaz; hapa dokununca duran iş açılır
  // (Bugün → İşlem gerekiyor: neden + Yeniden dene).
  assert.doesNotMatch(await page.locator('#atelier-live-status').textContent(),/Sakin/);
  await page.locator('#atelier-live-status').click();
  const lane=page.locator('#today-grid [data-today-lane="blocked"]');
  await lane.waitFor();
  assert.equal(await lane.evaluate(node=>node.open),true);
  const row=lane.locator('li',{hasText:'antropoloji üzerine kısa bir yazı yaz'});
  assert.match(await row.textContent(),/Durdu · Gemini HTTP 403\. Anahtarın bu modele izni yok/);
  await row.getByRole('button',{name:'Yeniden dene',exact:true}).click();
  await page.waitForFunction(()=>!/iş durdu/.test(document.getElementById('atelier-live-status').textContent));
  await page.locator('#open-today').click();
  // Açık odaya yeniden dokunmak odayı kapatmaz; oda düğmeleri görünür.
  const tasari=page.locator('[data-graph-room="Tasarı"].graph-room');
  await tasari.click();await tasari.click();
  assert.equal(await page.locator('#map-title').textContent(),'Tasarı Odası');
  assert.ok(await page.locator('#room-chat').isVisible());
  assert.equal(await page.locator('#assign-room').count(),0);  // M17: iş oda sohbetinde verilir
  await page.locator('#back-to-rooms').click();
  assert.equal(await page.locator('#map-title').textContent(),'Çalışma odaları');
  assert.deepEqual(pageErrors,[]);
  console.log('Duran iş browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
