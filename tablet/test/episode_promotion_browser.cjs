// The existing editor enables a bounded local event policy; no extra publishing authority.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_episode_promotion import EpisodePromotionTests
from test_episode_feedback import NOW
import atolye,episode_promotion,episode_feedback
fx=EpisodePromotionTests();fx.setUp();stop=threading.Event()
def worker():
 while not stop.wait(0.08):episode_promotion.cycle(atolye.database,atolye.asset_root(),stop)
thread=threading.Thread(target=worker,daemon=True);thread.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'release':fx.fx.release}),flush=True)
 for line in sys.stdin:
  if line.strip()=='public':fx.fx.public()
  if line.strip()=='measure':episode_feedback.cycle(atolye.database,atolye.asset_root(),fx.fx,now=NOW)
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('campaign');
  await section.getByLabel('Organik hazırlığın yayın kararı',{exact:true}).selectOption(info.release);
  // M3b-4: yerel organik hazırlık maliyetsiz; kapsam önizlemesi ara adımı yok, tek dokunuş.
  assert.equal((await page.evaluate(work=>api(queryPath('/api/bolum-tanitim',{work})),info.work)).items.length,0);
  await section.getByRole('button',{name:'Yerel tanıtım hazırlığını başlat',exact:true}).click();
  assert.equal(await section.getByRole('button',{name:'Bu yerel olay hazırlığını başlat',exact:true}).count(),0);
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-tanitim',{work}))).items[0]?.events.length===1,info.work);
  const state=(await page.evaluate(work=>api(queryPath('/api/bolum-tanitim',{work})),info.work)).items[0];
  const card=section.locator('[data-promotion-scope="'+state.id+'"]');await card.waitFor();await card.locator(':scope > summary').click();
  await card.getByText(/^Bölümün organik tanıtım hazırlığı · Açık/).waitFor();
  await section.getByLabel('Yerel olay takibi süresi (gün)',{exact:true}).fill('45');
  fixture.stdin.write('public\n');
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-tanitim',{work}))).items[0]?.events.length===2,info.work);
  await card.getByText(/^Yayımlanan bölümün çok dilli sosyal hazırlığı · Açık/).waitFor();fixture.stdin.write('measure\n');
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-tanitim',{work}))).items[0]?.events.length===3,info.work);
  await card.getByText(/^Bölüm ölçümünden sonraki organik deneme · Açık/).waitFor();
  assert.equal(await section.getByLabel('Yerel olay takibi süresi (gün)',{exact:true}).inputValue(),'45');
  const jobs=(await page.evaluate(work=>api(queryPath('/api/ekip',{work})),info.work)).jobs;
  for(const event of (await page.evaluate(work=>api(queryPath('/api/bolum-tanitim',{work})),info.work)).items[0].events){
   const job=jobs.find(row=>row.id===event.job);assert.ok(job);assert.equal(job.state,'Açık');assert.equal(job.versions.length,0);assert.ok(job.brief.includes(JSON.parse(event.source).dossier.asset));
  }
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,2);
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  await card.getByRole('button',{name:'Yeni yerel tanıtım işlerini durdur',exact:true}).click();
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-tanitim',{work}))).items[0]?.state==='cancelled',info.work);
  assert.deepEqual(errors,[]);console.log('PASS: existing editor, inert preview, bounded local event consent, package/public/measurement evidence as existing open room job inputs, no fabricated expert delivery, preserved draft fields, no extra publication, narrow layout and explicit stop.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
