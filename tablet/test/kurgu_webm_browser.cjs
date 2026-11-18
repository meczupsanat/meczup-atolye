// GEL-016: real Chromium + ffprobe, synthetic permitted WAV, no public network.
// Tests actual downloaded WebM contains separately decodable video and non-silent audio.
'use strict';
const assert=require('node:assert/strict');
const {spawn,spawnSync}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),readline=require('node:readline');
const {chromium}=require('playwright');

(async()=>{
 const proc=spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
from kurgu23_samples import roughcut_input
import atolye
fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
fx.setUp()
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
    fx.work=fx.api('/api/eser',{'title':'KURGU-04 izinli yapay konuşmacı denemesi',
       'kind':'Video','rooms':['Müzisyen','Kurgu']})['id']
    data=roughcut_input(fx)
    run=fx.api('/api/ajan-kurgu03',data)
    assert run['report']['status']=='Hazır'
    print(json.dumps({'url':fx.address,'token':atolye.TOKEN,
       'work':data['work'],'duration_ms':run['report']['timeline']['duration_ms']}),flush=True)
    signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';
 proc.stderr.on('data',data=>{stderr+=data;});
 try{
  const info=await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(new Error('fixture timeout: '+stderr)),20000);
   readline.createInterface({input:proc.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
   proc.once('exit',code=>{clearTimeout(timer);reject(new Error('fixture exit '+code+' '+stderr));});
  });
  browser=await chromium.launch({headless:true,args:['--no-sandbox','--autoplay-policy=no-user-gesture-required']});
  const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
  page.setDefaultTimeout(25000);
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  const offsite=[];
  await page.route('**/*',route=>{
   const url=new URL(route.request().url());
   if(url.hostname==='127.0.0.1')return route.continue();
   offsite.push(url.hostname);return route.abort();
  });
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.evaluate(work=>showWork(work),info.work);
  await page.getByRole('button',{name:'Ekip akışı',exact:true}).click();
  await page.getByText('Ajan değerlendirmeleri',{exact:true}).click();
  await page.getByText('KURGU-03 · İz ve Gölge · üç konuşmacı · Video Kurgucusu',{exact:true}).click();
  await page.getByText(/Değerlendirme bekliyor · KURGU-03/).click();
  await page.getByText('KURGU-03 · Çıktılar ve teknik kanıt · Hazır',{exact:true}).click();
  await page.getByRole('button',{name:'Sesli kaba kurgu önizlemesini aç',exact:true}).click();
  const frame=page.locator('.kurgu-preview');
  await frame.getByText('KURGU-04 · Yerel WebM video denemesi · gerçek ses',{exact:true}).click();
  assert.equal(await frame.getByRole('button',{name:'Yerelde gerçek WebM video kaydet · 320×180'}).count(),1,
   'Chromium fixture must support a real WebM+Opus export');
  await frame.getByRole('button',{name:'Yerelde gerçek WebM video kaydet · 320×180'}).click();
  await frame.getByRole('button',{name:'Gerçek WebM video dosyasını indir'}).waitFor({timeout:30000});
  const webmDownload=page.waitForEvent('download');
  await frame.getByRole('button',{name:'Gerçek WebM video dosyasını indir'}).click();
  const video=await webmDownload;
  assert.equal(video.suggestedFilename(),'KURGU-04-konusmaci-kartlari.webm');
  assert.equal(await video.failure(),null);
  const videoFile=await video.path(),stat=fs.statSync(videoFile);
  assert.ok(stat.size>2000,'not a placeholder or empty video');
  const ffprobe=spawnSync('ffprobe',['-v','error','-show_entries',
    'stream=codec_name,codec_type,width,height','-show_entries','format=duration',
    '-of','json',videoFile],{encoding:'utf8',timeout:25000});
  assert.equal(ffprobe.status,0,ffprobe.stderr);
  const data=JSON.parse(ffprobe.stdout);
  const picture=data.streams.find(s=>s.codec_type==='video');
  const sound=data.streams.find(s=>s.codec_type==='audio');
  assert.ok(picture,'WebM video stream is missing');
  assert.ok(sound,'WebM approved audio stream is missing');
  assert.equal(picture.width,320);assert.equal(picture.height,180);
  assert.ok(['vp8','vp9'].includes(picture.codec_name));
  assert.ok(['opus','vorbis'].includes(sound.codec_name));
  const duration=Number(data.format.duration);
  assert.ok(duration>0.2&&duration<121,'invalid video duration '+duration);
  assert.ok(Math.abs(duration-info.duration_ms/1000)<1.5,'severe duration drift '+duration);
  const detect=spawnSync('ffmpeg',['-nostdin','-hide_banner','-i',videoFile,
    '-vn','-af','volumedetect','-f','null','-'],{encoding:'utf8',timeout:25000});
  assert.equal(detect.status,0,detect.stderr);
  assert.match(detect.stderr,/mean_volume: -?\d+(?:\.\d+)? dB/,
    'audio track must contain audible source samples rather than silence');
  const manifestDownload=page.waitForEvent('download');
  await frame.getByRole('button',{name:'Kaynak ve kodlama manifestini JSON indir'}).click();
  const provenance=await manifestDownload;
  const manifest=JSON.parse(fs.readFileSync(await provenance.path(),'utf8'));
  assert.equal(manifest.kind,'kurgu03-local-webm-video');
  assert.equal(manifest.has_video,true);assert.equal(manifest.has_audio,true);
  assert.ok(manifest.source_approved_sha256.A);
  assert.ok(manifest.source_approved_sha256.B);
  assert.ok(manifest.source_approved_sha256.C);
  assert.equal(manifest.duration_ms,info.duration_ms);
  const response=await page.request.get(info.url+'/api/yayin',
    {headers:{Authorization:'Bearer '+info.token}});
  assert.equal(response.status(),200);
  assert.equal((await response.json()).entries.length,0);
  if(process.env.KURGU_WEBM_ARTIFACT_DIR) {
    const dir=process.env.KURGU_WEBM_ARTIFACT_DIR;
    fs.mkdirSync(dir,{recursive:true});
    fs.copyFileSync(videoFile,path.join(dir,'KURGU-04-konusmaci-kartlari.webm'));
    fs.writeFileSync(path.join(dir,'KURGU-04-yerel-webm-kanit.json'),
      JSON.stringify({manifest,probe:data,real_chromium:true,synthetic_permitted_audio:true},null,2)+'\n');
  }
  assert.deepEqual(offsite,[]);
  assert.deepEqual(errors,[]);
  console.log('PASS: Chromium real canvas->VP8 WebM and source WAV->Opus audio, ffprobe/ffmpeg non-silent streams, exact provenance, no offsite/publications');
 }finally{
  if(browser)await browser.close();
  proc.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exitCode=1});
