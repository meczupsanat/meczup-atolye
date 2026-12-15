const {waitForPageState}=require('./browser_wait.cjs');
// Real work editor -> one bounded multi-room start -> one explicit human review.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_episode_workflow import EpisodeWorkflowTests
import atolye,personal_runtime
fx=EpisodeWorkflowTests();fx.setUp();stop=threading.Event()
atolye.API_KEY='fixture-only'
atolye.gemini_model_options=lambda:{'kapsamli':'gemini-3.8-flash'}
def worker():
 while not stop.wait(0.08):personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=fx.model)
thread=threading.Thread(target=worker,daemon=True);thread.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 signal.pause()
finally:stop.set();thread.join(2);fx.doCleanups()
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
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('workflow');
  await section.getByLabel('Dil ve altyazı hazırlığı · Yazı Atölyesi',{exact:true}).check();
  await section.getByLabel('Platform paylaşım taslakları · Sosyal Medya Odası',{exact:true}).check();
  await section.getByLabel('Hazırlık modeli',{exact:true}).selectOption('gemini|gemini-3.8-flash');
  await section.getByLabel('Bölümün kaynak metni ve zamanlama SRT’si seçilen modele gitsin',{exact:true}).check();
  // M3b-4: eser metni gidiyor ve model tarifeli → önizleme (tutar + kapsam) kalır.
  await section.getByRole('button',{name:'Hazırlığı başlat',exact:true}).click();
  await section.getByRole('button',{name:'Bu kapsamla bütün hazırlığı başlat',exact:true}).waitFor();
  assert.equal((await page.evaluate(work=>api(queryPath('/api/bolum-hazirlik',{work})),info.work)).items.length,0);
  await section.getByRole('button',{name:'Bu kapsamla bütün hazırlığı başlat',exact:true}).click();
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-hazirlik',{work}))).items[0]?.ready_for_review,info.work);
  // M3: elle "yenile" düğmesi kalktı; liste 2 sn'de bir kendiliğinden yenilenir.
  await section.locator('[data-episode-workflow][data-ready="true"]').waitFor({timeout:15000});
  const run=section.locator('[data-episode-workflow]');await run.locator(':scope > summary').click();
  await run.getByRole('button',{name:'Bütün teslimleri birlikte incele',exact:true}).click();
  await run.getByLabel('Toplu incelemeyi yapan',{exact:true}).fill('Sentetik insan incelemesi');
  await run.getByLabel('Dosya, anlam, zamanlama ve çıktı inceleme notu',{exact:true}).fill('Tarayıcı örneğinin metin ve zamanları dosyalarla karşılaştırıldı.');
  await run.getByLabel('Listelenen bütün oda dosyalarını ve dil çıktılarını inceledim',{exact:true}).check();
  assert.equal((await page.evaluate(work=>api(queryPath('/api/bolum-paketi',{work})),info.work)).ready,false);
  const acceptance=page.waitForResponse(response=>response.url().endsWith('/api/bolum-hazirlik-islem')&&response.request().method()==='POST'&&response.request().postDataJSON().action==='accept');
  await run.getByRole('button',{name:'Bu teslimlere tek inceleme kararı ver',exact:true}).click();
  const acceptedResponse=await acceptance;const receipt=await acceptedResponse.json();assert.equal(acceptedResponse.status(),200,JSON.stringify(receipt));
  assert.equal(receipt.artifacts.length,6,JSON.stringify(receipt));
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-paketi',{work}))).ready,info.work);
  const state=await page.evaluate(work=>api(queryPath('/api/bolum-paketi',{work})),info.work);
  assert.equal(state.artifacts.length,6);assert.ok(state.artifacts.every(row=>row.state==='approved'),JSON.stringify(state.artifacts.map(row=>({slot:row.slot,state:row.state,review:row.review,reasons:row.reasons}))));
  // M17-c3: toplu kabulle yerel dil paketi bir kez kendiliğinden sabitlenir; yayın yetkisi yok.
  assert.equal(state.packages.length,1);assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,0);
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  await assertCleanScreen(page,'episode_workflow · page');
  assert.deepEqual(errors,[]);console.log('PASS: one bounded multi-room preparation decision, real existing workers/files, no premature jobs before consent, one explicit batch human review, one local package frozen by itself, no publish authority.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
