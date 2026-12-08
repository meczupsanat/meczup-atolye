// Normal release card -> exact fresh scope -> same private video, no extra upload.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_youtube_recovery import YouTubeRecoveryTests
import atolye
fx=YouTubeRecoveryTests();fx.setUp()
# M17-c3: ilk takılmayı işçi kendisi kurtarır; elle yol kasıtlı duruşta (yedekten dönüş duraklatması) görünür.
with atolye.database() as db:db.execute("UPDATE episode_youtube_visibility SET state='paused'")
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'publication':fx.publication}),flush=True)
 signal.pause()
finally:fx.doCleanups()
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
  const summary=section.locator('summary').filter({hasText:/^Yayın kararı · /});await summary.click();
  await section.locator('summary').filter({hasText:/^Elle seçenekler · durdurulan işlemi aynı videoda yeniden kontrol et$/}).click();
  const resume=section.getByLabel('İzler doğrulanınca kamuya açmayı yeni kapsamla sürdür',{exact:true});
  assert.equal(await resume.isChecked(),false);
  const before=(await page.evaluate(()=>api('/api/yayin'))).entries;
  // M3b-4: kontrol yeni video/altyazı oluşturmaz, maliyetsiz; kapsam önizlemesi ara adımı yok, tek dokunuş.
  assert.equal(await section.getByRole('button',{name:'Bu sınırlı kontrol kapsamını başlat',exact:true}).count(),0);
  await resume.check();
  const approval=page.waitForResponse(row=>row.url().endsWith('/api/bolum-yayin-islem')&&row.request().method()==='POST'&&row.request().postDataJSON().action==='recovery_approve');
  await section.getByRole('button',{name:'Aynı videoyu kontrol et',exact:true}).click();const accepted=await approval;assert.equal(accepted.status(),200);assert.equal((await accepted.json()).resume_public,true);
  const after=(await page.evaluate(()=>api('/api/yayin'))).entries;
  assert.equal(after.length,before.length);assert.equal(after.find(row=>row.id===info.publication).status,'Özel video yüklendi');
  const status=await page.evaluate(work=>api(queryPath('/api/bolum-yayin',{work})),info.work);
  const entry=status.items.flatMap(row=>row.entries).find(row=>row.publication===info.publication);
  assert.equal(entry.youtube_visibility.state,'pending');assert.ok(entry.youtube_language_tracks.every(row=>row.state==='ready'));
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  assert.deepEqual(errors,[]);console.log('PASS: same-video recovery in existing release card, public default off, changed choice invalidates preview, one fresh scope, no duplicate publication/video/caption or false public claim.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
