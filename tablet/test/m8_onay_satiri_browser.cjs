// M8: window.confirm yerine sayfa içi onay satırı (askInline). Android kabuğu tarayıcı onay penceresini
// göstermiyordu; soru çıkmadan "hayır" sayılıyordu. Burada: masada not silme (Vazgeç / Esc / Sil), Yönetim →
// Kabul sihirbazı → "Baştan başla" ve onaylı kararla çelişen işte "Bilerek devam et" (bağlamsız, ekranın altında).
// Hiçbir tarayıcı penceresi (confirm/alert/prompt) açılmaz.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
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
  const pageErrors=[],dialogs=[];
  page.on('pageerror',error=>pageErrors.push(error.message));
  page.on('dialog',async dialog=>{dialogs.push(dialog.type()+': '+dialog.message());await dialog.dismiss();});
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  // Sonra kaydedilen yol önce eşleşir (Playwright): sahte hafıza uyarısı ucu.
  let acked=0;
  await page.route('**/api/m8-hafiza-deneme',async route=>{
   const body=JSON.parse(route.request().postData()||'{}');
   if(body.memory_ack){acked++;return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({ok:true})});}
   return route.fulfill({status:400,contentType:'application/json',body:JSON.stringify({error:'Hafıza uyarısı: bu iş onaylı “Eşik kapağı sade” kararıyla çelişiyor.'})});
  });
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');

  // M7: kabul paneli açılışta kendisi gelir; sahip gibi küçültüp çalışılır.
  const dock=page.locator('#acceptance-dock');
  await dock.getByRole('button',{name:'Küçült'}).click();
  await dock.locator('.acceptance-pill').waitFor();

  // 1) Masa notu: Sil → satır sorar; Vazgeç ve Esc notu korur; satırdaki Sil siler.
  await page.locator('#meczup-peek').click();  // L20: Notlar sohbet penceresinde
  await page.locator('[data-desk-tab="notes"]').click();
  await page.locator('#note-text').fill('M8 deneme notu');
  await page.locator('#note-form button[type="submit"]').click();
  const note=page.locator('#note-list li').filter({hasText:'M8 deneme notu'});
  await note.waitFor();
  await note.getByRole('button',{name:/^Notu sil/}).click();
  const ask=note.locator('.inline-confirm');
  await ask.getByText('Bu çalışma notu silinsin mi?').waitFor();
  assert.equal(await ask.getAttribute('role'),'alertdialog');
  for(const name of ['Sil','Vazgeç']){const box=await ask.getByRole('button',{name,exact:true}).boundingBox();assert.ok(box.height>=48&&box.width>=48,name+' 48 px altında');}
  await ask.getByRole('button',{name:'Vazgeç'}).click();
  await page.waitForFunction(()=>!document.querySelector('.inline-confirm'));
  await note.getByRole('button',{name:/^Notu sil/}).click();
  await ask.waitFor();
  await page.keyboard.press('Escape');
  await page.waitForFunction(()=>!document.querySelector('.inline-confirm'));
  assert.equal(await note.count(),1);
  await note.getByRole('button',{name:/^Notu sil/}).click();
  await ask.getByRole('button',{name:'Sil',exact:true}).click();
  await waitForPageState(page,async()=>(await api('/api/masa-notlari')).notes.length===0);
  await note.waitFor({state:'detached'});

  // 2) Kabul sihirbazı: Yönetim → "Baştan başla" sayfa içinde sorar; Vazgeç oturumu korur, onay yenisini açar.
  const before=await page.evaluate(()=>api('/api/kabul'));
  assert.ok(before.session);
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) #open-management').click();
  const section=page.locator('details').filter({has:page.locator('summary',{hasText:/^Kabul sihirbazı/})});
  await section.locator('summary').click();
  await section.getByRole('button',{name:'Baştan başla',exact:true}).click();
  const again=section.locator('.inline-confirm');
  await again.getByText(/^Yarım oturum kapatılıp/).waitFor();
  await again.getByRole('button',{name:'Vazgeç'}).click();
  await page.waitForFunction(()=>!document.querySelector('.inline-confirm'));
  assert.equal((await page.evaluate(()=>api('/api/kabul'))).session.id,before.session.id);
  await section.getByRole('button',{name:'Baştan başla',exact:true}).click();
  await again.getByRole('button',{name:'Baştan başla',exact:true}).click();
  await waitForPageState(page,async id=>(await api('/api/kabul')).session.id!==id,before.session.id);

  // 3) Onaylı kararla çelişen iş: soru bağlamsız (ekranın altında) gelir; Vazgeç hatayı bırakır, onay memory_ack ile yineler.
  await page.keyboard.press('Escape');
  const refused=page.evaluate(()=>api('/api/m8-hafiza-deneme',{kind:'deneme'}).then(()=>'geçti',error=>error.message));
  const floating=page.locator('.inline-confirm-floating');
  await floating.getByText(/Bilerek devam edilsin mi\?$/).waitFor();
  await floating.getByRole('button',{name:'Vazgeç'}).click();
  assert.match(await refused,/^Hafıza uyarısı/);
  assert.equal(acked,0);
  const accepted=page.evaluate(()=>api('/api/m8-hafiza-deneme',{kind:'deneme'}));
  await floating.getByRole('button',{name:'Bilerek devam et'}).click();
  assert.deepEqual(await accepted,{ok:true});
  assert.equal(acked,1);

  assert.deepEqual(dialogs,[]);
  assert.deepEqual(pageErrors,[]);
  console.log('m8 onay satiri browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
