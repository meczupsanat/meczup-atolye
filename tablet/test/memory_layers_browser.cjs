// S5/S6: first-open strip -> review starting memory -> exclude one -> load -> one-tap revoke.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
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
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const strip=page.locator('#memory-seed-strip button');
  await strip.waitFor();assert.match(await strip.textContent(),/17 karar/);
  if(process.env.MEMORY_SHOTS)await page.screenshot({path:process.env.MEMORY_SHOTS+'/1-serit.png'});
  await strip.click();
  const card=page.locator('.memory-seed');await card.waitFor();
  assert.equal(await card.locator('input[type=checkbox]').count(),17);
  await card.locator('input[data-seed="17"]').uncheck();
  if(process.env.MEMORY_SHOTS)await page.screenshot({path:process.env.MEMORY_SHOTS+'/2-baslangic.png'});
  await card.getByRole('button',{name:'Seçilenleri onaylı karar olarak yükle'}).click();
  const heading=page.locator('.memory-section h3').filter({hasText:/^Kararlar/});
  await page.waitForFunction(()=>[...document.querySelectorAll('.memory-section h3')].some(h=>h.textContent.startsWith('Kararlar · 16 geçerli')));
  assert.equal(await page.locator('#memory-seed-strip').count(),0);
  const first=page.locator('.memory-decision.memory-active').first();
  await first.getByRole('button',{name:'Geri al'}).click();
  await page.waitForFunction(()=>document.querySelectorAll('.memory-decision.memory-revoked').length===1);
  assert.match(await heading.textContent(),/15 geçerli/);
  if(process.env.MEMORY_SHOTS)await page.screenshot({path:process.env.MEMORY_SHOTS+'/3-kararlar.png',fullPage:false});
  assert.deepEqual(errors,[]);
  console.log('memory layers browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
