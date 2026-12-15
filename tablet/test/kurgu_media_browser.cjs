// Local real speech fixtures and real handlers; providers and publication blocked.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');
const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
from kurgu23_samples import subtitle_input,roughcut_input
import atolye
fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 data,asset=subtitle_input(fx)
 old=fx.work;fx.work=fx.api('/api/eser',{'title':'İz ve Gölge','kind':'Video','rooms':['Müzisyen','Kurgu']})['id']
 rough=roughcut_input(fx);fx.work=old
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'data':data,'rough':rough}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let stderr='',browser;fixture.stderr.on('data',b=>{stderr+=b;});
 try{
  const info=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error(stderr)),15000);
   readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
   fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture '+code+': '+stderr));});});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});page.setDefaultTimeout(20000);  // S16: tam koşuda yük altında 10 sn sınırına takılıyordu (5a)
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  const api=async(url,data)=>{const response=await page.request.fetch(info.url+url,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+info.token},...(data?{data}:{})});
   const result=await response.json();assert.equal(response.ok(),true,JSON.stringify(result));return result;};
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const open=async(work=info.data.work)=>{await page.evaluate(work=>showWork(work),work);await page.locator('details[data-work-other] > summary').click();await page.getByRole('button',{name:'Ekip akışı',exact:true}).click();await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();};
  await open();await page.getByText('KURGU-02 · Zamanlanmış altyazı',{exact:true}).click();
  await page.getByLabel('Altyazı için onaylı WAV',{exact:true}).selectOption(info.data.source.job);
  await page.getByLabel('Döküm TXT dosyası',{exact:true}).setInputFiles({name:'dokum.txt',mimeType:'text/plain',buffer:Buffer.from(info.data.transcript)});
  await page.getByLabel('Doğrulanmış konuşma dökümü',{exact:true}).inputValue().then(async v=>{if(!v)await page.waitForFunction(()=>document.querySelector('[aria-label="Doğrulanmış konuşma dökümü"]').value.length>0);});
  await page.getByLabel('Bağımsız zamanlı referans JSON (isteğe bağlı)',{exact:true}).setInputFiles({name:'referans.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(info.data.reference))});
  await page.getByRole('button',{name:'Altyazıyı yerelde üret ve kaydet',exact:true}).click();
  await page.waitForFunction(()=>document.body.textContent.includes('KURGU-02 · altyazi-konusma.wav'));
  await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();
  await page.getByText('KURGU-02 · altyazi-konusma.wav · Video Kurgucusu',{exact:true}).click();
  await page.getByText(/Değerlendirme bekliyor · KURGU-02/).click();
  await page.getByText('KURGU-02 · Çıktılar ve teknik kanıt · Hazır',{exact:true}).click();
  const dl=page.waitForEvent('download');await page.getByRole('button',{name:'İndir · KURGU-02-altyazi.srt',exact:true}).click();
  const file=await dl;assert.equal(await file.failure(),null);assert.match(fs.readFileSync(await file.path(),'utf8'),/ --> /);
  const state=await api('/api/ekip?'+new URLSearchParams({work:info.data.work}));const sub=state.evaluations.find(c=>c.title.startsWith('KURGU-02')).runs[0].media_evidence;
  assert.equal(sub.status,'Hazır');assert.equal(sub.cues.length,2);assert.equal(sub.reference.word_errors,0);assert.ok(sub.reference.max_boundary_error_ms<=200);
  await page.reload();await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');await open();
  await page.getByText('KURGU-02 · altyazi-konusma.wav · Video Kurgucusu',{exact:true}).waitFor();
  await open(info.rough.work);await page.getByText('KURGU-03 · Üç konuşmacılı kaba kurgu',{exact:true}).click();
  for(const source of info.rough.sources)await page.getByLabel('Konuşmacı '+source.speaker+' onaylı WAV',{exact:true}).selectOption(source.job);
  await page.getByLabel('Kaba kurgu planı JSON',{exact:true}).setInputFiles({name:'kurgu-plani.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(info.rough.plan))});
  await page.getByText('A/B/C kaynakları plan özetleriyle eşleşiyor.',{exact:true}).waitFor();
  const requests=[];let lost=false;
  await page.route('**/api/ajan-kurgu03',async route=>{requests.push(route.request().postDataJSON());if(!lost){lost=true;const r=await route.fetch();assert.equal(r.status(),200);await route.abort('failed');}else await route.continue();});
  const render=page.getByRole('button',{name:'Üç konuşmacılı kurguyu üret ve kaydet',exact:true});
  const a=info.rough.sources.find(s=>s.speaker==='A'),c=info.rough.sources.find(s=>s.speaker==='C');
  await page.getByLabel('Konuşmacı A onaylı WAV',{exact:true}).selectOption(c.job);
  await page.getByLabel('Konuşmacı C onaylı WAV',{exact:true}).selectOption(a.job);
  const settled=()=>page.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Üç konuşmacılı kurguyu üret ve kaydet'&&!b.disabled));
  await render.click();await settled();assert.equal(requests.length,0,'A/C swap must stop before POST');
  await page.getByLabel('Konuşmacı A onaylı WAV',{exact:true}).selectOption(a.job);
  await render.click();await settled();assert.equal(requests.length,0,'Duplicate source must stop before POST');
  await page.getByLabel('Konuşmacı C onaylı WAV',{exact:true}).selectOption(c.job);
  await render.click();await settled();assert.equal(requests.length,1);await render.click();
  await page.waitForFunction(()=>document.body.textContent.includes('KURGU-03 · İz ve Gölge · üç konuşmacı'));
  assert.equal(requests.length,2);assert.deepEqual(requests[0],requests[1]);
  await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();
  await page.getByText('KURGU-03 · İz ve Gölge · üç konuşmacı · Video Kurgucusu',{exact:true}).click();
  await page.getByText(/Değerlendirme bekliyor · KURGU-03/).click();
  await page.getByText('KURGU-03 · Çıktılar ve teknik kanıt · Hazır',{exact:true}).click();
  await page.getByRole('button',{name:'Sesli kaba kurgu önizlemesini aç',exact:true}).click();
  const frame=page.locator('.kurgu-preview');
  await frame.getByRole('button',{name:/^A ·/}).click();
  const played=await frame.locator('audio').evaluate(async audio=>{await audio.play();if(audio.currentTime>0)return audio.currentTime;
   return await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error('Preview did not play')),5000);audio.addEventListener('timeupdate',()=>{clearTimeout(timer);resolve(audio.currentTime);},{once:true});});});
  assert.ok(played>0);
  // D12: C kısa bir kesit; oynatma onu geçip "pause"a düşebilir. Anlık değeri yoklamak yerine her konuşmacı
  // değişimini (data-speaker yazımını) kaydedip C'nin çizildiği olayı bekle.
  await page.evaluate(()=>{const canvas=document.querySelector('.kurgu-preview canvas');window.__speakers=[canvas.dataset.speaker];
   new MutationObserver(()=>window.__speakers.push(canvas.dataset.speaker)).observe(canvas,{attributes:true,attributeFilter:['data-speaker']});});
  await frame.getByRole('button',{name:/^C ·/}).click();
  await page.waitForFunction(()=>window.__speakers.includes('C'));
  const roughState=await api('/api/ekip?'+new URLSearchParams({work:info.rough.work}));
  const rough=roughState.evaluations.find(c=>c.title.startsWith('KURGU-03')).runs[0].media_evidence;
  assert.equal(rough.status,'Hazır');assert.equal(rough.segments.length,3);assert.equal(roughState.evaluations.length,1);
  if(process.env.KURGU_MEDIA_ARTIFACT_DIR){
   const dir=process.env.KURGU_MEDIA_ARTIFACT_DIR;fs.mkdirSync(dir,{recursive:true});
   fs.writeFileSync(path.join(dir,'KURGU-02-kanit.json'),JSON.stringify(sub,null,2)+'\n');
   fs.writeFileSync(path.join(dir,'KURGU-03-kanit.json'),JSON.stringify(rough,null,2)+'\n');
   for(const report of [sub,rough])for(const output of report.outputs){const response=await page.request.get(info.url+'/api/eser-indir?'+new URLSearchParams({id:output.asset}),{headers:{Authorization:'Bearer '+info.token}});assert.equal(response.ok(),true);fs.writeFileSync(path.join(dir,output.name),await response.body());}
   await page.screenshot({path:path.join(dir,'KURGU-03-degerlendirme.png'),fullPage:true});
  }
  await page.evaluate(()=>{window.__previewAudio=document.querySelector('.kurgu-preview audio');document.getElementById('desk-dialog').close();});
  await page.waitForFunction(()=>window.__previewAudio.paused && !document.querySelector('.kurgu-preview'));
  const aFile=roughState.jobs.find(job=>job.id===a.job).versions[0].asset;
  const duplicate=await api('/api/ekip',{work:info.rough.work,room:'Müzisyen',agent:'Müzisyen',title:'A için ikinci onay kaydı',brief:'Belirsiz eşleme denemesi.'});
  await api('/api/ekip-teslim',{job:duplicate.id,version:0,action:'deliver',asset:aFile,note:'Aynı yerel dosya.'});
  await api('/api/ekip-denetim',{job:duplicate.id,version:1,reviewer:'Bağımsız denetçi',verdict:'Geçti',note:'Yalnız test kaydı.'});
  await api('/api/ekip-teslim',{job:duplicate.id,version:1,action:'approve'});
  await open(info.rough.work);await page.getByText('KURGU-03 · Üç konuşmacılı kaba kurgu',{exact:true}).click();
  await page.getByLabel('Kaba kurgu planı JSON',{exact:true}).setInputFiles({name:'belirsiz-plan.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(info.rough.plan))});
  await page.waitForFunction(()=>document.querySelector('[aria-label="Konuşmacı B onaylı WAV"]').value!=='');
  assert.equal(await page.getByLabel('Konuşmacı A onaylı WAV',{exact:true}).inputValue(),'','Ambiguous A stays blank');
  await page.getByRole('button',{name:'Üç konuşmacılı kurguyu üret ve kaydet',exact:true}).click();assert.equal(requests.length,2);
  assert.equal((await api('/api/yayin')).entries.length,0);assert.deepEqual(errors,[]);
  console.log('PASS: KURGU-02 transcript/reference import/SRT; KURGU-03 exact hashes, swap/duplicate/ambiguous A stopped before POST, playable preview/A-C seek, same-ID recovery; no providers/publication');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
