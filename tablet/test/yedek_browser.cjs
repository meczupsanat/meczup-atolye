// S7 gece yedeği: Ayarlar → Kurallar ve kurulum'da (M3b-5b) hedef (Drive varsayılan, tablet içi uyarıyla), bir kez parola, durum satırı
// ve bir geceyi indirilebilir ZIP'e çevirme. "Şimdi yedekle" düğmesi yok (kendiliğinden).
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,nightly_backup
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
nightly_backup.android_conditions=lambda:None
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
signal.signal(signal.SIGUSR1,lambda *_:print(json.dumps(atolye.backup_cycle(force=True)),flush=True))
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN}),flush=True)
 while True:signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=readline.createInterface({input:fixture.stdout});
 const nextLine=()=>new Promise((resolve,reject)=>{lines.once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 try{
  const info=await nextLine();
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) #open-setup').click();
  await page.locator('summary').filter({hasText:/^Gece yedeği$/}).click();
  await page.getByText('Gece yedeği için bir kez yedek parolası belirle.').waitFor();
  await page.locator('summary').filter({hasText:/^Gece yedeği · dikkat$/}).waitFor();
  const target=page.getByLabel('Yedek hedefi',{exact:true});
  assert.equal(await target.inputValue(),'drive');
  await page.getByText(/Meczup Atölye Yedek/).waitFor();
  assert.equal(await page.getByRole('button',{name:/Şimdi yedekle/}).count(),0);
  await page.getByText(/ayrıca \(kâğıtta/).waitFor();
  await target.selectOption('tablet');
  await page.getByText(/cihaz kaybına, bozulmasına/).first().waitFor();
  await page.getByLabel('Yedek parolası (en az 10 karakter)').fill('gece-parolasi-uzun');
  await page.getByLabel('Parolayı yeniden yaz').fill('gece-parolasi-uzun');  // L2 (Ö53)
  // Hedef değişip bölüm yeniden çizilince yazılmış parola silinmez.
  for(const id of ['drive','tablet']){
   const drawn=page.waitForResponse(r=>r.url().endsWith('/api/gece-yedegi')&&r.request().method()==='GET');
   await page.getByLabel('Yedek hedefi',{exact:true}).selectOption(id);await drawn;
   await page.waitForFunction(v=>{const s=[...document.querySelectorAll('select')].find(e=>[...e.options].some(o=>o.value==='tablet'));return s&&!s.disabled&&s.value===v;},id);
  }
  assert.equal(await page.getByLabel('Yedek parolası (en az 10 karakter)').inputValue(),'gece-parolasi-uzun');
  await page.getByRole('button',{name:'Parolayı kaydet'}).click();
  await page.getByText('İlk gece yedeği bekleniyor.').waitFor();
  await page.getByRole('button',{name:'Parolayı değiştir'}).waitFor();
  // Gece döngüsü (Wi-Fi + şarj sağlandı) → durum satırı ve bir geceyi ZIP'e çevirme.
  fixture.kill('SIGUSR1');
  assert.equal((await nextLine()).kind,'done');
  await page.locator('summary').filter({hasText:/^Gece yedeği/}).click();
  await page.locator('summary').filter({hasText:/^Gece yedeği/}).click();
  await page.getByText(/^Son yedek .* UTC · Tablet içi$/).waitFor();
  await page.locator('summary').filter({hasText:'Bir geceyi geri getir'}).click();
  // L2: dolu Atölye'de gece şifreli dosya olarak indirilir (boş kurulumda "Buraya geri yükle").
  const zip=page.getByRole('button',{name:/· Şifreli dosya olarak indir$/});
  await zip.waitFor();assert.equal(await zip.count(),1);
  const file=await page.evaluate(async()=>{const s=await api('/api/gece-yedegi',{action:'snapshots'});
    return api('/api/gece-yedegi',{action:'restore',snapshot:s.snapshots[0].id});});
  assert.equal(file.name,'Meczup-gece-yedegi.meczup');assert.ok(file.bytes>0);
  // 390 genişlikte taşma yok.
  await page.setViewportSize({width:390,height:844});
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  assert.ok(overflow<=1,'yatay taşma: '+overflow);
  assert.deepEqual(pageErrors,[]);
  console.log('yedek browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
