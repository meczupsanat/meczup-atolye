// Existing event job -> real copy and subtitled media -> one review -> normal calendar.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_promotion_production import PromotionProductionTests
import atolye,personal_runtime
fx=PromotionProductionTests();fx.setUp();stop=threading.Event()
atolye.API_KEY='synthetic-only';atolye.gemini_model_options=lambda:{'kapsamli':'gemini-3.8-flash'}
def worker():
 while not stop.wait(0.08):personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=fx.model)
thread=threading.Thread(target=worker,daemon=True);thread.start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'job':fx.job,'video':fx.video}),flush=True)
 for line in sys.stdin:
  if line.strip()=='stats':print(json.dumps({'calls':len(fx.calls)}),flush=True)
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);const lines=readline.createInterface({input:fixture.stdout});
 const next=()=>new Promise((resolve,reject)=>{lines.once('line',line=>{try{resolve(JSON.parse(line));}catch(error){reject(error);}});fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 const stats=()=>{const result=next();fixture.stdin.write('stats\n');return result;};
 try{
  const info=await next();browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000},timezoneId:'Europe/Istanbul'});page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('campaign');
  const previews=[];page.on('response',row=>{if(row.url().endsWith('/api/bolum-tanitim-islem')&&row.request().postDataJSON()?.action==='production_preview')previews.push(row);});
  await section.getByText('Ajan üretimi, kesit ve yayın',{exact:true}).click();
  await section.locator('[data-promotion-job="'+info.job+'"]').check();
  await section.getByLabel('Tanıtım üretim modeli',{exact:true}).selectOption('gemini|gemini-3.8-flash');
  await section.getByLabel('İsteğe bağlı tanıtım kaynak MP4',{exact:true}).selectOption(info.video);
  await section.getByLabel('Tanıtım kesiti başlangıcı (saniye)',{exact:true}).fill('0.1');
  await section.getByLabel('Tanıtım kesiti bitişi (saniye)',{exact:true}).fill('1.1');
  await section.getByLabel('Onaylı tanıtım girdileri ve seçili kesit altyazısı gösterilen modele gitsin',{exact:true}).check();
  // M17-c2: önizleme seçim değişince kendisi gelir; ekrandaki onay düğmesi son önizlemeye aittir.
  await section.getByRole('button',{name:'Bu kapsamla mevcut işlerde tanıtım üret',exact:true}).waitFor();
  const response=previews.at(-1);const scope=await response.json();assert.equal(response.status(),200,JSON.stringify(scope));
  assert.equal((await stats()).calls,0);assert.equal(scope.tasks.length,1);assert.ok(scope.maximum_micros>0);
  assert.equal((await page.evaluate(work=>api(queryPath('/api/ekip',{work})),info.work)).jobs.length,1);
  await section.getByRole('button',{name:'Bu kapsamla mevcut işlerde tanıtım üret',exact:true}).click();
  await waitForPageState(page,async({work,id})=>(await api(queryPath('/api/bolum-hazirlik',{work}))).items.find(row=>row.id===id)?.ready_for_review,{work:info.work,id:scope.id});
  assert.equal((await stats()).calls,2);
  const prepared=(await page.evaluate(work=>api(queryPath('/api/bolum-hazirlik',{work})),info.work)).items.find(row=>row.id===scope.id);
  assert.equal(prepared.tasks[0].deliveries[0].job,info.job);
  const clip=prepared.tasks[0].outputs.find(file=>file.name==='tanitim-tr-vertical.mp4');assert.ok(clip);
  const playback=await page.evaluate(async asset=>{
   const response=await fetch(queryPath('/api/eser-indir',{id:asset}),{headers:{Authorization:'Bearer '+token}});
   if(!response.ok)throw Error('Authenticated clip download failed');
   const url=URL.createObjectURL(await response.blob());const video=document.createElement('video');video.muted=true;video.width=320;document.body.append(video);
   try{
    await new Promise((resolve,reject)=>{video.onloadedmetadata=resolve;video.onerror=()=>reject(Error('Actual MP4 could not decode'));video.src=url;});
    await video.play();await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('Actual MP4 did not advance')),5000);const check=()=>{if(video.currentTime>.15){clearTimeout(timer);resolve();}else requestAnimationFrame(check);};check();});
    return {duration:video.duration,width:video.videoWidth,height:video.videoHeight,frames:video.getVideoPlaybackQuality().totalVideoFrames};
   }finally{video.remove();URL.revokeObjectURL(url);}
  },clip.asset);
  assert.equal(playback.width,720);assert.equal(playback.height,1280);assert.ok(playback.frames>0);assert.ok(Math.abs(playback.duration-1)<.25);
  await section.getByRole('button',{name:'Toplu teslim incelemesine geç',exact:true}).click();
  const batch=section.locator('[data-episode-workflow="'+scope.id+'"]');await batch.waitFor();await batch.locator(':scope > summary').click();
  await batch.getByRole('button',{name:'Bütün teslimleri birlikte incele',exact:true}).click();
  await batch.getByLabel('Toplu incelemeyi yapan',{exact:true}).fill('Synthetic human');
  await batch.getByLabel('Dosya, anlam, zamanlama ve çıktı inceleme notu',{exact:true}).fill('Synthetic copy and actual decoded clips were compared with the source.');
  await batch.getByLabel('Listelenen bütün oda dosyalarını ve dil çıktılarını inceledim',{exact:true}).check();
  const accepted=page.waitForResponse(row=>row.url().endsWith('/api/bolum-hazirlik-islem')&&row.request().postDataJSON().action==='accept');
  await batch.getByRole('button',{name:'Bu teslimlere tek inceleme kararı ver',exact:true}).click();assert.equal((await accepted).status(),200);
  await page.waitForFunction(()=>document.querySelector('[data-episode] select')?.value==='');
  if(!await section.evaluate(node=>node.open))await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('campaign');await section.getByText('Ajan üretimi, kesit ve yayın',{exact:true}).click();
  const card=section.locator('[data-promotion-run="'+scope.tasks[0].body.request_id+'"]');await card.waitFor();await card.locator(':scope > summary').click();
  await card.getByText('İncelenen tanıtımı yayın takvimine aktar',{exact:true}).click();
  const localTime=await card.getByLabel('Tanıtım takvimi başlangıcı (cihazın saat dilimi)',{exact:true}).inputValue();
  assert.ok(await page.evaluate(value=>new Date(value).getTime()>Date.now()+20*60000,localTime));
  await card.getByLabel('Tanıtım kaynak ve türev hakkı',{exact:true}).selectOption('Kendi eserim');
  await card.locator('summary').filter({hasText:/^X$/}).click();
  await card.getByLabel('X tanıtımı bu karara dahil',{exact:true}).check();await card.getByLabel('X tanıtım hesabı',{exact:true}).fill('fixture-X');
  await card.getByRole('button',{name:'Bu tanıtım metni ve dosyalarını tek kararla planla',exact:true}).waitFor();
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,1);
  const planned=page.waitForResponse(row=>row.url().endsWith('/api/bolum-tanitim-islem')&&row.request().postDataJSON().action==='publish_approve');
  await card.getByRole('button',{name:'Bu tanıtım metni ve dosyalarını tek kararla planla',exact:true}).click();assert.equal((await planned).status(),200);
  await waitForPageState(page,async()=> (await api('/api/yayin')).entries.length===3);
  const calendar=(await page.evaluate(()=>api('/api/yayin'))).entries.filter(row=>row.platform==='X');assert.equal(calendar.length,2);assert.ok(calendar.every(row=>row.mode==='manual'&&row.status==='Planlandı'&&row.asset));
  await page.setViewportSize({width:390,height:844});const size=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(size.scroll<=size.width+3,JSON.stringify(size));
  await card.getByRole('button',{name:'Bekleyen tanıtım yayınlarını durdur',exact:true}).click();
  await waitForPageState(page,async()=> (await api('/api/yayin')).entries.filter(row=>row.platform==='X').every(row=>row.status==='İptal edildi'));
  assert.equal((await stats()).calls,2);assert.deepEqual(errors,[]);
  console.log('PASS: original room job, explicit source/cost scope, actual subtitled 720x1280 MP4 decoding, two language calls, one batch review, exact media/copy into the existing calendar with one fresh decision, Istanbul future times, narrow layout and stop; no live model or publisher.');
 }finally{await browser?.close();fixture.kill('SIGTERM');lines.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
