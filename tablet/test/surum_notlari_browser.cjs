// Yol haritası 23: yeni sürümde Bugün'ün başında 'ne değişti?' bağlantısı; dokununca pencere, sonra kalkar.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye
f=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');f.setUp()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'admin':f.address,'token':atolye.TOKEN}),flush=True)
 signal.pause()
finally:f.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const desk=await browser.newPage({viewport:{width:1280,height:800}});desk.setDefaultTimeout(15000);
  const pageErrors=[];desk.on('pageerror',error=>pageErrors.push(error.message));
  await desk.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await desk.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await desk.goto(info.admin);
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await desk.waitForFunction(()=>document.getElementById('open-today').classList.contains('has-release'));
  await desk.click('#open-today');
  const link=desk.locator('#today-grid a.today-release');
  await link.waitFor();
  assert.match(await link.textContent(),/^Yeni sürüm .+: ne değişti\?$/);
  await link.click();
  await desk.waitForFunction(()=>document.getElementById('desk-dialog').open);
  const shown=await desk.evaluate(()=>{const p=studioOpenPanel();return {title:p.dataset.panelTitle,lines:p.querySelectorAll('li').length};});
  assert.equal(shown.title,'Bu sürümde ne değişti');assert.ok(shown.lines>0);
  assert.equal(await desk.locator('#today-grid a.today-release').count(),0);
  assert.equal(await desk.evaluate(()=>document.getElementById('open-today').classList.contains('has-release')),false);
  // Yeniden yüklenince bağlantı gelmez: bu sürüm görüldü.
  await desk.reload();
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  assert.equal(await desk.evaluate(async()=>await checkReleaseNotes()),null);
  assert.equal(await desk.locator('#today-grid a.today-release').count(),0);
  assert.deepEqual(pageErrors,[]);
  console.log('PASS surum_notlari');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
