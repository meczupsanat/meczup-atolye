// S26: Bugün'de "Flow'da üret" kartı — istem hazır, biçim/süre/ses başlıkta; istemi kopyala; karttan getirilen
// klip istendiği sahneye kendiliğinden yerleşir, kart kapanır; 2.5D plan kartında "Geri al" ile yuva geri gelir.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,subprocess,tempfile,os
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
from test_cinecode_and_mcp_production import synthetic_png
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
frame=fx.asset('oda.png',synthetic_png())
board=fx.api('/api/cinecode-islem',{'action':'create','work':fx.work,'title':'Eşik Flow','aspect':'9:16','scenes':[
 {'asset':frame,'duration_ms':2000},
 {'source_kind':'flow_pending','duration_ms':4000,'description':'Yüzü görünmeyen siluet kapıyı açar','audio':True,'audio_note':'kapı gıcırtısı'}]})
clip=os.path.join(tempfile.mkdtemp(),'flow-klip.mp4')
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','color=c=navy:s=720x1280:d=4:r=24','-f','lavfi','-i','sine=duration=4',
 '-c:a','aac','-shortest','-c:v','libx264','-pix_fmt','yuv420p',clip],check=True)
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
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:info.url});
  const page=await context.newPage();page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  const card=page.locator('.today-brief .flow-card');await card.waitFor();
  const head=await card.locator('.flow-card-head').textContent();
  assert.match(head,/^Flow’da üret · Sahne 2 · Dikey 9:16 · 4 sn · ses: var \(kapı gıcırtısı\)$/);
  assert.match(await page.locator('.today-brief li').first().textContent(),/Flow’da üretilecek 1 sahne/);
  const prompt=await card.locator('.flow-card-prompt').inputValue();
  assert.match(prompt,/Yüzü görünmeyen siluet kapıyı açar/);
  const buttons=await card.locator('button').evaluateAll(els=>els.map(e=>[e.textContent.trim(),Math.round(e.getBoundingClientRect().height)]));
  assert.deepEqual(buttons.map(b=>b[0]),['İstemi kopyala','Klibi getir','Gerek yok']);
  assert.ok(buttons.every(b=>b[1]>=48),'48 px: '+JSON.stringify(buttons));
  await card.getByRole('button',{name:'İstemi kopyala',exact:true}).click();
  assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),prompt);
  // Klibi getir: dosya seçilince yüklenir ve sahnesine yerleşir; kart Bugün'den kalkar.
  await card.locator('input[type=file]').setInputFiles(info.clip);
  await page.waitForFunction(()=>!document.querySelector('.today-brief .flow-card'));
  const placed=await page.evaluate(async work=>{
   const r=await fetch('/api/flow-istek?work='+work,{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
   return (await r.json()).requests[0];
  },info.work);
  assert.equal(placed.state,'yerlesti');
  assert.ok(placed.checks.lines.some(line=>/Klibin kendi sesi kullanılır/.test(line)));  // L17: planda şarkı yok
  // Geri al (API, kartla aynı yol): yuva yeniden açılır, Bugün'de kart döner.
  await page.evaluate(async id=>{
   await fetch('/api/flow-istek',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code'),'Content-Type':'application/json'},
    body:JSON.stringify({action:'undo',id})});
  },placed.id);
  await page.locator('#open-today').click();await page.locator('#open-today').click();
  await page.locator('.today-brief .flow-card').waitFor();
  assert.deepEqual(pageErrors,[]);
  console.log('flow_s26_browser: OK');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
