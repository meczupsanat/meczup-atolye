// Normal Ajan değerlendirmeleri flow, real local WAV; no external provider.
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const {chromium}=require('playwright');

(async()=>{
  const fixture=spawn('python',['-u','-c',`
import sys,json,signal,os,io,wave
from pathlib import Path
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
from kurgu01_sample import approved_sample,sample_wave
import atolye,backup_archive
fixture=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fixture.setUp()
artifact=Path(os.environ['KURGU_ARTIFACT_DIR']) if os.environ.get('KURGU_ARTIFACT_DIR') else None
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 data,asset=approved_sample(fixture)
 if artifact:
  artifact.mkdir(parents=True,exist_ok=True)
  (artifact/'esik-ornek-v2.wav').write_bytes(sample_wave())
  with wave.open(io.BytesIO(sample_wave()),'rb') as original:
   original.setpos(48000);pcm=original.readframes(192000)
  with wave.open(str(artifact/'esik-okunan-03-15.wav'),'wb') as clip:
   clip.setnchannels(1);clip.setsampwidth(2);clip.setframerate(16000);clip.writeframes(pcm)
 print(json.dumps({'url':fixture.address,'token':atolye.TOKEN,'data':data,'asset':asset}),flush=True)
 signal.pause()
finally:
 try:
  if artifact:backup_archive.export_archive(atolye.DB.parent,artifact/'KURGU-01-deneme-yedegi.zip')
 finally:fixture.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
  let stderr='',browser;fixture.stderr.on('data',b=>{stderr+=b;});
  try{
    const info=await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('Fixture timeout '+stderr)),15000);
      readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
      fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture exited '+code+': '+stderr));});
    });
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox']});
    const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
    page.setDefaultTimeout(10000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
    await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
    const api=async(url,data)=>{
      const r=await page.request.fetch(info.url+url,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+info.token},...(data?{data}:{})});
      const value=await r.json();assert.equal(r.ok(),true,JSON.stringify(value));return value;
    };
    await page.goto(info.url);
    await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
    const open=async()=>{
      await page.evaluate(async work=>{await showWork(work);},info.data.work);
      await page.locator('details[data-work-other] > summary').click();
      await page.getByRole('button',{name:'Ekip akışı',exact:true}).click();
      await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();
    };
    await open();
    await page.getByText('KURGU-01 · Sesinden sahne planı',{exact:true}).click();
    await page.getByText('Elle seçenekler · ajan deneme okuması',{exact:true}).click();
    await page.getByLabel('Onaylı ses teslimi ve sürümü',{exact:true}).selectOption(info.data.source_job);
    await page.getByLabel('Kaynak giriş (saniye)',{exact:true}).fill('3');
    await page.getByLabel('Kaynak çıkış (saniye)',{exact:true}).fill('15');
    await page.getByLabel('Sahne planı brifi',{exact:true}).fill(info.data.brief);
    const bodies=[];let lost=false;
    await page.route('**/api/ajan-kurgu01',async route=>{
      bodies.push(route.request().postDataJSON());
      if(!lost){lost=true;const response=await route.fetch();assert.equal(response.status(),200);await route.abort('failed');}
      else await route.continue();
    });
    const run=page.getByRole('button',{name:'Sesi yerelde oku ve sahne planını kaydet',exact:true});
    await run.click();await run.waitFor({state:'visible'});await assert.doesNotReject(()=>run.click());
    await page.waitForFunction(()=>document.body.textContent.includes('KURGU-01 · esik-ornek-v2.wav'));
    assert.equal(bodies.length,2);assert.deepEqual(bodies[0],bodies[1]);
    await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();
    await page.getByText('KURGU-01 · esik-ornek-v2.wav · Video Kurgucusu',{exact:true}).click();
    await page.getByText(/Değerlendirme bekliyor · KURGU-01/).click();
    await page.getByText('Ses okuma kanıtı ve sahne zaman çizelgesi',{exact:true}).click();
    await page.getByText('Diğer · geliştirici kanıtı',{exact:true}).click();
    const download=page.waitForEvent('download');await page.getByRole('button',{name:'Kanıtı JSON olarak indir',exact:true}).click();
    const downloaded=await download;assert.equal((await downloaded.failure()),null);
    const evidence=JSON.parse(fs.readFileSync(await downloaded.path(),'utf8'));
    assert.equal(evidence.source.asset,info.asset);assert.equal(evidence.source.version,2);
    assert.equal(evidence.measurement.first_frame,48000);assert.equal(evidence.measurement.frames_read,192000);
    assert.equal(evidence.scenes.at(-1).output_out_ms,12000);
    const state=await api('/api/ekip?'+new URLSearchParams({work:info.data.work}));
    assert.equal(state.evaluations.length,1);assert.equal(state.evaluations[0].runs.length,1);
    const saved=state.evaluations[0].runs[0];
    if(process.env.KURGU_ARTIFACT_DIR){
      const dir=process.env.KURGU_ARTIFACT_DIR;
      fs.writeFileSync(path.join(dir,'KURGU-01-okuma-kaniti.json'),JSON.stringify(evidence,null,2)+'\n');
      fs.writeFileSync(path.join(dir,'KURGU-01-sahne-plani.md'),'# KURGU-01 — ilk deneme\n\nÜretilmiş örnek ses; özgün Eşik kaydı değildir. Bağımsız değerlendirme bekliyor.\n\n```text\n'+saved.output+'\n```\n');
      await page.getByText('Ses okuma kanıtı ve sahne zaman çizelgesi',{exact:true}).scrollIntoViewIfNeeded();
      await page.screenshot({path:path.join(dir,'KURGU-01-degerlendirme.png'),fullPage:true});
    }
    // The same persisted result is reachable after a new page/session render.
    await page.reload();await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
    await open();await page.getByText('KURGU-01 · esik-ornek-v2.wav · Video Kurgucusu',{exact:true}).waitFor();
    const publications=await api('/api/yayin');assert.equal(publications.entries.length,0);
    assert.deepEqual(errors,[]);
    console.log('PASS: normal evaluation form; approved v2 PCM 3–15 seconds; timed scene rationale; JSON download; lost response one run; reload persists; zero publications/providers');
  }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
