// C10a (ADR-049): FFmpeg'siz cihazda yerleşen klibin karesini açık ekran çıkarır (gerçek Chrome, gerçek H.264 klip); sonraki
// sahnenin kartı kareyi gösterir, istem kopyalanınca kare bir kez iner. Karta yeni düğme gelmez.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,subprocess,tempfile,os
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,cinecode_studio,flow_requests
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
cinecode_studio.ffmpeg_available=lambda: False
clip=os.path.join(tempfile.mkdtemp(),'flow-klip.mp4')
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','color=c=red:s=720x1280:d=1.5:r=24','-f','lavfi','-i','color=c=green:s=720x1280:d=2.5:r=24',
 '-filter_complex','[0:v][1:v]concat=n=2:v=1[v]','-map','[v]','-c:v','libx264','-pix_fmt','yuv420p',clip],check=True)
with atolye.database() as db:
 db.execute('BEGIN IMMEDIATE')
 flow_requests.from_stage(db,atolye.asset_root(),fx.work,'kurgu-isi','KARAKTER → Nuri · görünüş: a man in his sixties, grey beard, yellow raincoat\\n'
  'FLOW → Sahne 1 · 4 sn · dikey · ses: yok · kişi: Nuri · istem: Nuri mends a net\\nFLOW → Sahne 2 · 4 sn · dikey · ses: yok · kişi: Nuri · istem: Nuri walks home\\n')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'clip':clip,'work':fx.work}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1280,height:800},acceptDownloads:true});
  await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:info.url});
  const page=await context.newPage();page.setDefaultTimeout(20000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  const cards=page.locator('.today-brief .flow-card');await cards.nth(1).waitFor();
  assert.equal(await page.locator('.flow-card-examples').count(),0);
  await cards.first().locator('input[type=file]').setInputFiles(info.clip);
  await page.waitForFunction(()=>document.querySelectorAll('.today-brief .flow-card').length===1);
  // Kareyi açık ekran kendisi çıkarır; kart yenilenince görünür.
  const ornek=await page.evaluate(async work=>{
   for(let n=0;n<60;n++){
    const r=await fetch('/api/flow-istek?work='+work,{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
    const row=(await r.json()).requests.find(x=>x.state==='bekliyor');
    if(row.ornekler.length)return row;
    await new Promise(ok=>setTimeout(ok,500));
   }
  },info.work);
  assert.ok(ornek,'kare gelmedi');
  await page.reload();await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  const card=page.locator('.today-brief .flow-card'),img=card.locator('.flow-card-examples img');await img.waitFor();
  const kare=await img.evaluate(async el=>{await el.decode();const c=document.createElement('canvas');c.width=el.naturalWidth;c.height=el.naturalHeight;const x=c.getContext('2d');x.drawImage(el,0,0);return [c.width,c.height,...x.getImageData(c.width/2,c.height/2,1,1).data];});
  console.log('kare',kare,'·',await card.locator('.flow-card-examples').textContent());
  assert.deepEqual(kare.slice(0,2),[720,1280]);
  assert.ok(kare[3]>90&&kare[2]<60,'klibin ortası (yeşil) bekleniyordu: '+kare);
  assert.match(await card.locator('.flow-card-examples').textContent(),/Nuri: Sahne 1 klibinden/);
  assert.match(await card.locator('.flow-card-prompt').inputValue(),/yellow raincoat[\s\S]*Match Nuri to the attached reference image/);
  assert.deepEqual(await card.locator('button').allTextContents(),['İstemi kopyala','Klibi getir','Gerek yok']);
  const [indi]=await Promise.all([page.waitForEvent('download'),card.getByRole('button',{name:'İstemi kopyala',exact:true}).click()]);
  assert.equal(indi.suggestedFilename(),'ornek-Nuri.jpg');
  if(process.env.C10_ORNEK){fs.mkdirSync(process.env.C10_ORNEK,{recursive:true});await card.screenshot({path:path.join(process.env.C10_ORNEK,'kart.png')});}
  let ikinci=false;page.on('download',()=>{ikinci=true;});
  await card.getByRole('button',{name:'İstemi kopyala',exact:true}).click();
  assert.match(await page.evaluate(()=>navigator.clipboard.readText()),/Nuri/);await page.evaluate(()=>new Promise(ok=>setTimeout(ok,500)));
  assert.equal(ikinci,false);
  assert.deepEqual(pageErrors,[]);
  console.log('s18_ayni_kisi_browser: OK');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
