// Normal work editor -> local MP4 and bilingual Instagram scope -> one decision.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
from unittest.mock import patch
sys.path[:0]=['test','sunucu']
from test_instagram_local import InstagramLocalTests
import atolye,social_posts
fx=InstagramLocalTests();fx.setUp()
guard=patch.object(social_posts,'request',side_effect=AssertionError('Gerçek platform çağrıldı'));guard.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'package':fx.package,'video':fx.video}),flush=True)
 signal.pause()
finally:guard.stop();fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('release');
  await section.getByLabel('Yayınlanacak bölüm paketi',{exact:true}).selectOption(info.package);
  await section.locator('summary').filter({hasText:/^Instagram$/}).click();
  await section.getByLabel('Instagram bu karara dahil',{exact:true}).check();
  await section.getByLabel('Instagram işlem türü',{exact:true}).selectOption('instagram_reel');
  assert.equal(await section.getByLabel('Instagram hedef hesap',{exact:true}).inputValue(),'12345');
  assert.equal(await section.getByLabel('Instagram dosya sürümü',{exact:true}).inputValue(),info.video);
  const before=(await page.evaluate(()=>api('/api/yayin'))).entries.length;
  await section.getByRole('button',{name:'Bölümün yayın hedeflerini birlikte önizle',exact:true}).click();
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).waitFor();
  await section.getByText('Seçilen yerel MP4 Meta hesabına aktarılır; hazır olduğunda bu hesapta Reels yayımlanır.',{exact:true}).waitFor();
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,before);
  const response=page.waitForResponse(row=>row.url().endsWith('/api/bolum-yayin-islem')&&row.request().method()==='POST'&&row.request().postDataJSON().action==='approve');
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).click();
  assert.equal((await response).status(),200);
  const after=(await page.evaluate(()=>api('/api/yayin'))).entries;
  assert.equal(after.length,before+1);
  assert.ok(after.some(row=>row.platform==='Instagram'&&row.mode==='instagram_reel'&&row.asset===info.video&&row.account==='12345'&&row.status==='Planlandı'&&row.body.includes('[tr]')&&row.body.includes('[en]')));
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  assert.deepEqual(errors,[]);console.log('PASS: normal local Instagram editor, verified account/file, bilingual preview without premature draft, one explicit scheduled decision and narrow layout; no external calls.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
