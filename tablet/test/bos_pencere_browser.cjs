// Yol haritası 3: pencere açılıp verisi gelmezse boş kalmasın; nedeni pencerede tek satır yazsın.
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
  // Veri isteği başarısız: pencere açık kalır ama boş değil, nedeni yazıyor.
  const empty=await desk.evaluate(async()=>{
    const control=document.createElement('button');
    await studioAction(control,async()=>{studioSection('Deneme penceresi');throw new Error('Gemini kotası doldu.');});
    const panel=studioOpenPanel();return {title:panel.dataset.panelTitle,line:panel.querySelector('.studio-load-failed')?.textContent};
  });
  assert.deepEqual(empty,{title:'Deneme penceresi',line:'Bu pencere yüklenemedi: Gemini kotası doldu.'});
  // Yarım yüklenen pencere: dolan kısım kalır, eksik kısım söylenir.
  const half=await desk.evaluate(async()=>{
    const control=document.createElement('button');
    await studioAction(control,async()=>{const p=studioSection('Yarım pencere');p.append(element('p','İlk bölüm'));throw new Error('Kaynak listesi alınamadı.');});
    return studioOpenPanel().querySelector('.studio-load-failed')?.textContent;
  });
  assert.equal(half,'Bu pencerenin bir kısmı yüklenemedi: Kaynak listesi alınamadı.');
  // Hata yeni pencere açılmadan olursa pencereye yazılmaz (kısa bildirim yeter).
  const kept=await desk.evaluate(async()=>{
    const before=studioOpenPanel();const control=document.createElement('button');
    await studioAction(control,async()=>{throw new Error('Alan eksik.');});
    return before.querySelectorAll('.studio-load-failed').length;
  });
  assert.equal(kept,1);
  assert.deepEqual(pageErrors,[]);
  console.log('PASS bos_pencere');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
