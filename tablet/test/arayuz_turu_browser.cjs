// Yol haritası 19: masa pencereleri görünmeyen çerçevede kendisi açar; sorunlu olan Hata kaydına düşer, hiçbir şey kaydedilmez.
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
  const before=await desk.evaluate(async()=>({works:(await api('/api/eserler')).works.length}));
  const saved=await desk.evaluate(()=>arayuzTuru.run(true));
  assert.ok(saved&&saved.windows>=5,'tur pencereleri açmalı: '+JSON.stringify(saved));
  // Turdan sonra çerçeve kalkar; eser sayısı aynıdır; sahibin penceresi kapalı kalır.
  const after=await desk.evaluate(async()=>({frames:document.querySelectorAll('iframe[title="Arayüz turu"]').length,
    works:(await api('/api/eserler')).works.length,open:document.getElementById('desk-dialog').open,
    done:localStorage.getItem('meczup-arayuz-turu')}));
  assert.equal(after.frames,0);assert.equal(after.works,before.works);assert.equal(after.open,false);
  assert.ok(after.done,'sürüm işaretlenmeli');
  // Aynı sürümde ikinci kez kendiliğinden çalışmaz.
  assert.equal(await desk.evaluate(()=>arayuzTuru.run(false)),null);
  // Tur kipindeki sayfa kayıt isteği göndermez.
  const blocked=await desk.evaluate(async()=>{const f=document.createElement('iframe');f.src='/?tur=1';document.body.append(f);
    await new Promise(r=>f.onload=r);await new Promise(r=>setTimeout(r,500));
    try{await f.contentWindow.api('/api/eser',{title:'Tur',kind:'Video'});return 'gönderildi';}catch(e){return e.message;}finally{f.remove();}});
  assert.equal(blocked,'Arayüz turunda kayıt yapılmaz.');
  assert.deepEqual(pageErrors,[]);
  console.log('PASS arayuz_turu',JSON.stringify(saved));
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
