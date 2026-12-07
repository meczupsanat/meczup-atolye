const {waitForPageState}=require('./browser_wait.cjs');
// Existing editor -> bounded long SRT -> one exact correction -> real download.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_episode_translation import EpisodeTranslationTests
import atolye,personal_runtime
fx=EpisodeTranslationTests();fx.setUp();stop=threading.Event();events=[]
atolye.API_KEY='fixture-only';atolye.gemini_model_options=lambda:{'kapsamli':'gemini-3.8-flash'}
def worker():
 while not stop.wait(0.04):
  result=personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=fx.model)
  if result['kind']!='idle':events.append(result)
thread=threading.Thread(target=worker,daemon=True);thread.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 for line in sys.stdin:
  if line.strip()=='stats':print(json.dumps({'calls':len(fx.calls),'events':events[-15:]}),flush=True)
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=readline.createInterface({input:fixture.stdout});
 const next=()=>new Promise((resolve,reject)=>{lines.once('line',line=>{try{resolve(JSON.parse(line));}catch(e){reject(e);}});fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 const stats=()=>{const result=next();fixture.stdin.write('stats\n');return result;};
 try{
  const info=await next();browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('translate');
  await section.getByLabel('Çeviri kaynağı',{exact:true}).selectOption('timing');
  await section.getByLabel('Çevirinin hedef dili',{exact:true}).selectOption('en');
  await section.getByLabel('Çeviri modeli',{exact:true}).selectOption('gemini|gemini-3.8-flash');
  await section.getByLabel('Gösterilen kaynak parçaları seçili modele aktarılsın',{exact:true}).check();
  const quoteResponse=page.waitForResponse(row=>row.url().endsWith('/api/bolum-ceviri-islem')&&row.request().postDataJSON().action==='preview');
  await section.getByRole('button',{name:'Parçaları ve toplam çeviri maliyetini gör',exact:true}).click();
  const quote=await quoteResponse;assert.equal(quote.status(),200);const scope=await quote.json();assert.ok(scope.parts>1);assert.ok(scope.maximum_micros>0);
  assert.equal((await stats()).calls,0);assert.equal((await page.evaluate(work=>api(queryPath('/api/bolum-ceviri',{work})),info.work)).items.length,0);
  const start=page.waitForResponse(row=>row.url().endsWith('/api/bolum-ceviri-islem')&&row.request().postDataJSON().action==='start');
  await section.getByRole('button',{name:'Bu parçalı çeviri kapsamını başlat',exact:true}).click();assert.equal((await start).status(),200);
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-ceviri',{work}))).items[0]?.state==='awaiting_review',info.work);
  const before=(await page.evaluate(work=>api(queryPath('/api/bolum-ceviri',{work})),info.work)).items[0];const initialStats=await stats();assert.equal(initialStats.calls,scope.parts,JSON.stringify({stats:initialStats,run:before,stderr}));
  const card=section.locator('[data-translation-run="'+before.id+'"][data-state="awaiting_review"]');await card.waitFor();
  if(!await card.evaluate(node=>node.open))await card.locator(':scope > summary').click();
  await card.locator('summary').filter({hasText:/^Yalnız seçili parçaları düzelt$/}).click();
  await card.getByRole('checkbox',{name:'Parça 1 düzeltmeye dahil',exact:true}).check();
  await card.getByLabel('Seçili parçalar için düzeltme notu',{exact:true}).fill('İlk parçayı daha sakin çevir, Threshold adını ve kaynak zamanlarını koru.');
  const reviseQuote=page.waitForResponse(row=>row.url().endsWith('/api/bolum-ceviri-islem')&&row.request().postDataJSON().action==='revision_preview');
  await card.getByRole('button',{name:'Seçili düzeltmenin yeni maliyetini gör',exact:true}).click();const quoted=await reviseQuote;assert.equal(quoted.status(),200);assert.equal((await quoted.json()).operations.length,1);
  assert.equal((await stats()).calls,scope.parts);
  const reviseStart=page.waitForResponse(row=>row.url().endsWith('/api/bolum-ceviri-islem')&&row.request().postDataJSON().action==='revise');
  await card.getByRole('button',{name:'Yalnız bu parça düzeltmelerini başlat',exact:true}).click();
  assert.equal((await reviseStart).status(),200);
  await waitForPageState(page,async work=>{const row=(await api(queryPath('/api/bolum-ceviri',{work}))).items[0];return row?.state==='awaiting_review'&&row.parts[0].corrections===1&&row.parts.every(p=>p.state==='done')&&row.operations.every(o=>o.state==='done');},info.work);
  const after=(await page.evaluate(work=>api(queryPath('/api/bolum-ceviri',{work})),info.work)).items[0];assert.equal((await stats()).calls,scope.parts+1);
  for(let i=1;i<after.parts.length;i++)assert.deepEqual(after.parts[i].outputs,before.parts[i].outputs);
  await card.getByText('Parça 1 · Tamam · ek düzeltme 1/2',{exact:true}).waitFor();
  const downloaded=page.waitForEvent('download');await card.getByRole('button',{name:'İndir · en-taslak.srt',exact:true}).click();
  const file=await downloaded;const text=fs.readFileSync(await file.path(),'utf8');assert.ok(text.startsWith('1\n00:00:00,000 --> 00:00:00,009\nA quieter line at the Threshold.'));
  assert.equal((text.match(/ --> /g)||[]).length,800);assert.ok(text.includes('800\n00:00:07,990 --> 00:00:07,999'));
  const jobs=(await page.evaluate(work=>api(queryPath('/api/ekip',{work})),info.work)).jobs;assert.equal(jobs.length,1);assert.equal(jobs[0].state,'Onay bekliyor');
  await card.getByRole('button',{name:'Birleşik çeviriyi ve kanıtlarını incele',exact:true}).click();
  await card.getByLabel('Çeviriyi inceleyen kişi',{exact:true}).fill('Sentetik insan incelemesi');
  await card.getByLabel('Anlam, şiirsel ton, sözlük ve zamanlama inceleme notu',{exact:true}).fill('Sentetik kaynak ve çevrilmiş dosyaların terim, sıra ve zaman yapısı karşılaştırıldı.');
  await card.getByLabel('Birleşik çeviriyi ve parça kanıtlarını inceledim',{exact:true}).check();
  const acceptance=page.waitForResponse(row=>row.url().endsWith('/api/bolum-ceviri-islem')&&row.request().postDataJSON().action==='accept');
  await card.getByRole('button',{name:'Bu çeviriye tek inceleme kararı ver',exact:true}).click();assert.equal((await acceptance).status(),200);
  const accepted=(await page.evaluate(work=>api(queryPath('/api/bolum-ceviri',{work})),info.work)).items[0];assert.equal(accepted.accepted,true);
  const languages=await page.evaluate(work=>api(queryPath('/api/bolum-paketi',{work})),info.work);assert.ok(languages.artifacts.some(row=>row.id===accepted.artifact&&row.state==='approved'));
  assert.equal((await stats()).calls,scope.parts+1);
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,0);
  await page.setViewportSize({width:390,height:844});const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  assert.deepEqual(errors,[]);console.log('PASS: existing editor, explicit source/cost scope, long 800-cue SRT, one job, exactly one new call for selected correction, other proofs unchanged, real authenticated SRT download with original times, one explicit human acceptance for delivery and language artifact, and narrow layout.');
 }finally{await browser?.close();fixture.kill('SIGTERM');lines.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
