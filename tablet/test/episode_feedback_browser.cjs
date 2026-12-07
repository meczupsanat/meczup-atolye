const {waitForPageState}=require('./browser_wait.cjs');
// One existing release decision -> bounded read-only analysis -> real report download.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_episode_feedback import EpisodeFeedbackTests,OBSERVED,NOW
import atolye,episode_feedback
fx=EpisodeFeedbackTests();fx.setUp();stop=threading.Event();advance=threading.Event()
def worker():
 while not stop.wait(0.08):
  if not advance.is_set():continue
  with atolye.database() as db:
   pending=db.execute("SELECT publication FROM episode_feedback WHERE state='waiting_public'").fetchall()
  for row in pending:
   fx.publication=row[0];fx.public()
  episode_feedback.cycle(atolye.database,atolye.asset_root(),fx,stop,now=NOW)
thread=threading.Thread(target=worker,daemon=True);thread.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'package':fx.fx.package}),flush=True)
 for line in sys.stdin:
  if line.strip()=='advance':advance.set()
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('release');
  await section.getByLabel('Yayınlanacak bölüm paketi',{exact:true}).selectOption(info.package);
  await section.locator('summary').filter({hasText:/^YouTube$/}).click();
  await section.getByLabel('YouTube bu karara dahil',{exact:true}).check();
  await section.getByLabel('YouTube işlem türü',{exact:true}).selectOption('youtube_private');
  await section.locator('summary').filter({hasText:/^YouTube görünürlük, beyan ve ölçüm seçenekleri$/}).click();
  await section.getByLabel('YouTube son görünürlük kararı',{exact:true}).selectOption('public');
  assert.equal(await section.getByLabel('YouTube ölçümü: ilk 1 takvim günü',{exact:true}).isChecked(),false);
  await section.getByLabel('YouTube ölçümü: ilk 1 takvim günü',{exact:true}).check();
  await section.getByRole('button',{name:'Bölümün yayın hedeflerini birlikte önizle',exact:true}).click();
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).waitFor();
  const before=await page.evaluate(work=>api(queryPath('/api/bolum-yayin',{work})),info.work);
  assert.ok(before.items.every(row=>row.entries.every(entry=>entry.analysis===null)));
  const response=page.waitForResponse(row=>row.url().endsWith('/api/bolum-yayin-islem')&&row.request().method()==='POST'&&row.request().postDataJSON().action==='approve');
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).click();
  const saved=await response;assert.equal(saved.status(),200);const receipt=await saved.json();
  const card=section.locator('[data-release-id="'+receipt.id+'"]');await card.waitFor();
  if(!await card.evaluate(node=>node.open))await card.locator(':scope > summary').click();
  await card.getByText(/Analiz odası · waiting_public/).waitFor();
  const draftTime='2030-01-02T03:04';await section.getByLabel('Hedef zaman (cihazın saat dilimi)',{exact:true}).fill(draftTime);
  fixture.stdin.write('advance\n');
  await waitForPageState(page,async({work,release})=>(await api(queryPath('/api/bolum-yayin',{work}))).items.find(row=>row.id===release)?.entries[0].analysis?.state==='delivered',{work:info.work,release:receipt.id});
  try{
    await card.getByText('1 günlük ölçüm · Hazır · 1/3 deneme',{exact:true}).waitFor();
  }catch(error){
    console.error('Measurement card diagnostics',JSON.stringify({card:await card.evaluate(node=>({open:node.open,text:node.textContent})),
      state:await page.evaluate(work=>api(queryPath('/api/bolum-yayin',{work})),info.work),errors,fixture:stderr}));throw error;
  }
  const download=page.waitForEvent('download');await card.getByRole('button',{name:'İndir · bolum-yayin-olcum-raporu.json',exact:true}).click();
  const file=await download;const report=JSON.parse(fs.readFileSync(await file.path(),'utf8'));
  assert.equal(report.package,info.package);assert.equal(report.human_review,'pending');assert.equal(report.periods.length,1);assert.equal(report.periods[0].state,'ready');
  const jobs=(await page.evaluate(work=>api(queryPath('/api/ekip',{work})),info.work)).jobs;
  assert.equal(jobs.filter(row=>row.agent==='Performans Analisti'&&row.state==='Onay bekliyor').length,1);
  assert.equal(await section.getByLabel('Hedef zaman (cihazın saat dilimi)',{exact:true}).inputValue(),draftTime);
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  await assertCleanScreen(page,'episode_feedback · page');
  assert.deepEqual(errors,[]);console.log('PASS: folded optional measurements, one release decision, controlled waiting-to-delivered update in the same open editor with next draft fields preserved, actual synthetic reports, one analysis delivery, authenticated download and narrow layout; no live accounts.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
