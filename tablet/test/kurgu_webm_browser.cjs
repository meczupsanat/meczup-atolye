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
  const api=async(path,data)=>{
    const response=await page.request.fetch(info.url+path,{
      method:data?'POST':'GET',headers:{Authorization:'Bearer '+info.token},
      ...(data?{data}:{})
    });
    const result=await response.json();
    assert.equal(response.ok(),true,JSON.stringify(result));
    return result;
  };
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
  const ffmpeg=process.env.FFMPEG_EXE||'ffmpeg';
  const inspected=spawnSync(ffmpeg,['-hide_banner','-i',videoFile],
    {encoding:'utf8',timeout:25000});
  const codecInfo=inspected.stderr||'';
  assert.match(codecInfo,/Video: (vp8|vp9)/i,'decoded VP8/VP9 video stream required');
  assert.match(codecInfo,/Audio: opus/i,'approved WAV must be encoded as Opus audio');
  assert.match(codecInfo,/320x180/,'expected real canvas dimensions');
  const frameDecode=spawnSync(ffmpeg,['-nostdin','-v','error','-i',videoFile,
    '-an','-frames:v','1','-f','image2pipe','-vcodec','png','pipe:1'],
    {encoding:null,timeout:25000,maxBuffer:4*1024*1024});
  assert.equal(frameDecode.status,0,String(frameDecode.stderr));
  assert.ok(frameDecode.stdout.length>1000,'real video frame must decode');
  assert.equal(frameDecode.stdout.subarray(0,8).toString('hex'),'89504e470d0a1a0a');
  const pcm=spawnSync(ffmpeg,['-nostdin','-v','error','-i',videoFile,
    '-vn','-ac','1','-ar','16000','-f','s16le','pipe:1'],
    {encoding:null,timeout:25000,maxBuffer:12*1024*1024});
  assert.equal(pcm.status,0,String(pcm.stderr));
  const samples=pcm.stdout.length/2,duration=samples/16000;
  assert.ok(duration>0.2&&duration<121,'invalid decoded audio duration '+duration);
  assert.ok(Math.abs(duration-info.duration_ms/1000)<1.5,
    'severe decoded audio timeline drift '+duration);
  let energy=0;
  for(let k=0;k<pcm.stdout.length;k+=2){
    const sample=pcm.stdout.readInt16LE(k)/32768;energy+=sample*sample;
  }
  const rms=Math.sqrt(energy/Math.max(1,samples));
  assert.ok(rms>0.0001,'decoded Opus audio is silent');
  const data={streams:[{codec_type:'video',codec_name:'VP8/VP9',width:320,height:180},
    {codec_type:'audio',codec_name:'Opus'}],decoded_duration_s:duration,
    decoded_pcm_samples:samples,decoded_audio_rms:rms,
    decoded_png_bytes:frameDecode.stdout.length};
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
  // Real browser-generated VP8/Opus bytes are now uploaded through the existing
  // authenticated, idempotent local work-file path. Binding has a SECOND explicit
  // signed approval; losing the successful HTTP response must not duplicate it.
  const statusBefore=await api('/api/kurgu-webm-arsiv?'+new URLSearchParams({work:info.work}));
  assert.equal(statusBefore.items.length,0);
  await frame.getByRole('button',{name:'Bu gerçek WebM videoyu eserin taslaklarına kaydet'}).click();
  await frame.getByText('Dosya yüklendi; kaynak bağlantısını ayrıca onayla').waitFor();
  const statusUnbound=await api('/api/kurgu-webm-arsiv?'+new URLSearchParams({work:info.work}));
  assert.equal(statusUnbound.items.length,0,'mere upload must not claim provenance/approval');
  await frame.getByLabel('Bu dosyanın yalnız taslak olarak esere bağlanmasını onaylıyorum').check();
  const binds=[];let dropped=false;
  await page.route('**/api/kurgu-webm-bagla',async route=>{
    binds.push(route.request().postDataJSON());
    if(!dropped){
      dropped=true;const response=await route.fetch();assert.equal(response.status(),200);
      await route.abort('failed');
    }else await route.continue();
  });
  const approve=frame.getByRole('button',{name:'Kaynak özetiyle esere bağlamayı ayrıca onayla'});
  await approve.click();await approve.waitFor({state:'visible'});
  await page.waitForFunction(()=>[...document.querySelectorAll('button')].find(
     button=>button.textContent==='Kaynak özetiyle esere bağlamayı ayrıca onayla'&&!button.disabled));
  await approve.click();
  await frame.getByText('Önceki kaynak kaydı bulundu').waitFor(); // second response is a replay
  assert.equal(binds.length,2);
  assert.deepEqual(binds[0],binds[1],'failed-response retry must reuse signed approval + request ID');
  const savedList=await api('/api/kurgu-webm-arsiv?'+new URLSearchParams({work:info.work}));
  assert.equal(savedList.items.length,1);
  const saved=savedList.items[0];
  assert.equal(saved.manifest.kind,'kurgu04-work-archive');
  assert.equal(saved.manifest.approved,false);
  assert.equal(saved.manifest.published,false);
  assert.equal(saved.manifest.video.sha256,require('node:crypto').createHash('sha256')
    .update(fs.readFileSync(videoFile)).digest('hex'));
  assert.equal(saved.manifest.video.header_checks.frames_decoded,false,
    'server must not claim a real decode without FFmpeg');
  assert.ok(saved.manifest.source.speakers.A.sha256);
  assert.ok(saved.manifest.source.speakers.B.sha256);
  assert.ok(saved.manifest.source.speakers.C.sha256);
  const stored=await page.request.get(info.url+'/api/eser-indir?'+new URLSearchParams({id:saved.asset}),
    {headers:{Authorization:'Bearer '+info.token}});
  assert.equal(stored.ok(),true);
  assert.deepEqual(await stored.body(),fs.readFileSync(videoFile));

  // KURGU-06: the EXACT archived REAL WebM is opened in the project center,
  // played with Chromium video+audio, annotated at a watched timecode and
  // optionally routed to Kurgu. No task until the explicit checkbox.
  await page.evaluate(async work=>{await showWork(work);},info.work);
  await page.getByText('KURGU-06 · Gerçek WebM videolarını izle ve zaman kodlu düzeltme yaz',{exact:true}).click();
  await page.getByRole('button',{name:'Kaydedilmiş gerçek WebM’yi aç ve izle'}).click();
  const videoPlayer=page.locator('video[aria-label="KURGU-06 kaydedilmiş WebM inceleme oynatıcısı"]');
  await videoPlayer.waitFor({state:'visible'});
  await page.waitForFunction(()=>{
    const player=document.querySelector('video[aria-label="KURGU-06 kaydedilmiş WebM inceleme oynatıcısı"]');
    return player && player.readyState>=1 && player.videoWidth===320 && player.videoHeight===180;
  });
  const playedTime=await videoPlayer.evaluate(async video=>{
    await video.play();
    return await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('Real WebM review did not play')),5000);
      video.addEventListener('timeupdate',()=>{
        if(video.currentTime>0.16){
          clearTimeout(timer);video.pause();video.currentTime=0.14;resolve(video.currentTime);
        }
      });
    });
  });
  assert.ok(playedTime>0,'actual WebM must be playable in Chromium');
  const noTask=page.getByLabel('Ayrıca Kurgu odasına düzeltme görevi aç (varsayılan kapalı)');
  assert.equal(await noTask.isChecked(),false);
  await page.getByLabel('Yalnız izlediğim kesite ait not').fill('A konuşmacısı geçişini kulakla kontrol et.');
  await page.getByRole('button',{name:'İzlediğim zaman koduna gözlem kaydet'}).click();
  await page.getByText('Zaman kodlu gözlemin esere kaydedildi; yeni iş oluşturulmadı.').waitFor();
  let reviews=await api('/api/proje-merkez?'+new URLSearchParams({work:info.work}));
  let original=reviews.comments.filter(c=>c.asset===saved.asset);
  assert.equal(original.length,1);
  assert.ok(original[0].at_ms>=0&&original[0].at_ms<info.duration_ms);
  assert.equal(original[0].digest,saved.manifest.video.sha256);
  assert.equal(original[0].job,null);
  const openTasksBefore=reviews.jobs.filter(j=>j.title==='Sürüme bağlı yorum');
  assert.equal(openTasksBefore.length,0);

  // Lose the HTTP response to a successful comment+one room task. Retry must
  // use the same idempotency request; human action is never duplicated.
  await page.getByLabel('Yalnız izlediğim kesite ait not').fill('B konuşmacısı girişi düzeltilecek.');
  await page.getByLabel('Ayrıca Kurgu odasına düzeltme görevi aç (varsayılan kapalı)').check();
  await page.getByLabel('Gözlem türü').selectOption('Düzeltme gerekli');
  let lostReview=false;const reviewRequests=[];
  await page.route('**/api/proje-islem',async route=>{
    reviewRequests.push(route.request().postDataJSON());
    if(!lostReview){
      lostReview=true;
      const response=await route.fetch();
      assert.equal(response.status(),200);
      await route.abort('failed');
    }else await route.continue();
  });
  const commentSubmit=page.getByRole('button',{name:'İzlediğim zaman koduna gözlem kaydet'});
  await commentSubmit.click();
  await page.waitForFunction(()=>[...document.querySelectorAll('button')].some(
    b=>b.textContent==='İzlediğim zaman koduna gözlem kaydet'&&!b.disabled));
  await commentSubmit.click();
  await page.getByText('Zaman kodlu düzeltme Kurgu odasına iş olarak aktarıldı.').waitFor();
  assert.equal(reviewRequests.length,2);
  assert.deepEqual(reviewRequests[0],reviewRequests[1],'lost comment response must replay one room job');
  reviews=await api('/api/proje-merkez?'+new URLSearchParams({work:info.work}));
  original=reviews.comments.filter(c=>c.asset===saved.asset);
  assert.equal(original.length,2);
  const routed=original.find(c=>c.job);
  assert.ok(routed);
  assert.equal(routed.digest,saved.manifest.video.sha256);
  assert.equal(reviews.jobs.filter(j=>j.title==='Sürüme bağlı yorum').length,1);
  const kurguJob=reviews.jobs.find(j=>j.id===routed.job);
  assert.equal(kurguJob.room,'Kurgu');
  assert.equal(kurguJob.state,'Açık');
  const returnToPlay=page.getByRole('button',{name:'Oynatıcıyı kapat'});
  await returnToPlay.click();
  await page.waitForFunction(()=>!document.querySelector(
    'video[aria-label="KURGU-06 kaydedilmiş WebM inceleme oynatıcısı"]'));

  const response=await page.request.get(info.url+'/api/yayin',
    {headers:{Authorization:'Bearer '+info.token}});
  assert.equal(response.status(),200);
  assert.equal((await response.json()).entries.length,0);
  if(process.env.KURGU_WEBM_ARTIFACT_DIR) {
    const dir=process.env.KURGU_WEBM_ARTIFACT_DIR;
    fs.mkdirSync(dir,{recursive:true});
    fs.copyFileSync(videoFile,path.join(dir,'KURGU-04-konusmaci-kartlari.webm'));
    fs.writeFileSync(path.join(dir,'KURGU-04-yerel-webm-kanit.json'),
      JSON.stringify({manifest,archived:saved.manifest,notes:original.map(c=>({at_ms:c.at_ms,digest:c.digest,job:!!c.job})),probe:data,real_chromium:true,synthetic_permitted_audio:true},null,2)+'\n');
  }
  assert.deepEqual(offsite,[]);
  assert.deepEqual(errors,[]);
  console.log('PASS: Chromium real canvas->VP8 WebM and source WAV->Opus audio, portable FFmpeg decoded video+audible PCM, verified work archive + actual playback, SHA-bound timecodes and one explicit Kurgu job after lost response; no offsite/publications');
 }finally{
  if(browser)await browser.close();
  proc.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exitCode=1});
