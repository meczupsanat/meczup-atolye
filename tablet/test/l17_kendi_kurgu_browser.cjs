// L17 (Ö34): FFmpeg olmayan cihazda son Flow klibi yerleşince açık Atölye ekranı klibi kendisi kaydeder; hiçbir
// düğmeye basılmaz. Klip sohbete "Meczup · sonuç" olarak gelir ve orada izlenir.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,threading,time
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,cinecode_studio
from urllib.parse import urlencode
from test_cinecode_and_mcp_production import synthetic_png,synthetic_beat_wav
from test_flow_requests import clip_bytes
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
cinecode_studio.ffmpeg_available=lambda:False
frame=fx.asset('oda.png',synthetic_png())
board=fx.api('/api/cinecode-islem',{'action':'create','work':fx.work,'title':'Eşik Flow','aspect':'9:16','scenes':[
 {'asset':frame,'duration_ms':1000},
 {'source_kind':'flow_pending','duration_ms':2000,'description':'Siluet kapıyı açar','audio':True,'audio_note':'kapı'}]})
def loop():
 while True:
  try:
   if atolye.kurgu_cycle():atolye.WAKE.set()
  except Exception as exc:print(exc,file=sys.stderr)
  time.sleep(.3)
threading.Thread(target=loop,daemon=True).start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 sys.stdin.readline()
 rid=board['scenes'][1]['flow_request']
 fx.api('/api/eser-dosya?'+urlencode({'work':fx.work,'name':'sahne2.mp4','flow_request':rid}),binary=clip_bytes(360,640,2))
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--autoplay-policy=no-user-gesture-required']});
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  const page=await context.newPage();page.setDefaultTimeout(20000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const read=url=>page.evaluate(async url=>(await fetch(url,{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}})).json(),url);
  assert.equal((await read('/api/kendi-kurgu')).record,null);
  fixture.stdin.write('klip\n');
  // Sahip hiçbir şeye basmaz: kayıt başlar, biter, sonuç sohbete düşer.
  await page.locator('.kendi-kurgu-host').waitFor({state:'attached',timeout:40000});
  const box=await page.locator('.kendi-kurgu-host').boundingBox();
  assert.ok(box.x+box.width<=0,'kayıt ekranda görünmez '+JSON.stringify(box));
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'-kayit.png'});
  await page.evaluate(()=>chatWorkspace.meczupWindow(true));  // L20: sohbet haritanın üstünde açılan pencere
  const result=page.locator('.meczup-dialogue-turn.is-result');await result.first().waitFor({timeout:40000});
  assert.match(await result.first().textContent(),/klibi hazır: 3 sn, 2 sahne\./);
  await page.waitForFunction(()=>!document.querySelector('.kendi-kurgu-host'));
  const [board]=(await read('/api/cinecode?work='+info.work)).storyboards;
  assert.ok(board.rendered_mp4_asset||board.rendered_webm_asset);
  assert.equal(await result.count(),1);
  // Flow klibinin sesi kayda girdi (eskiden sayfanın güvenlik kuralı blob: okumasını kesiyor, ses sessizce düşüyordu).
  const loud=await page.evaluate(async id=>{const raw=await (await fetch('/api/eser-indir?id='+id,{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}})).arrayBuffer();
   const buffer=await new AudioContext().decodeAudioData(raw),data=buffer.getChannelData(0),half=Math.floor(buffer.sampleRate*0.7);let first=0,last=0;
   data.forEach((v,i)=>{if(i<half)first=Math.max(first,Math.abs(v));else last=Math.max(last,Math.abs(v));});return [first,last];},board.rendered_mp4_asset||board.rendered_webm_asset);
  assert.ok(loud[1]>0.02&&loud[1]>loud[0]*3,'klip sesi kendi sahnesinde duyulur '+JSON.stringify(loud));
  await result.getByRole('button',{name:'Klibi izle',exact:true}).click();
  const video=page.locator('.result-video-screen video');await video.waitFor();
  await page.waitForFunction(()=>{const v=document.querySelector('.result-video-screen video');return v.videoWidth===720&&v.videoHeight===1280&&v.currentTime>0;});
  // Kaydedilen kareler boş değil (Flow klibi lacivert, boyalı kare renkli).
  const lit=await page.evaluate(async()=>{const v=document.querySelector('.result-video-screen video');const c=document.createElement('canvas');c.width=36;c.height=64;const x=c.getContext('2d');x.drawImage(v,0,0,36,64);return x.getImageData(0,0,36,64).data.filter((n,i)=>i%4!==3&&n>12).length;});
  assert.ok(lit>50,'kare dolu: '+lit);
  if(process.env.SHOT)await page.screenshot({path:process.env.SHOT+'-sonuc.png'});
  const size=await video.boundingBox();assert.ok(size.height>500&&size.y>=0&&size.y+size.height<=800,'klip bütün görünür '+JSON.stringify(size));
  await page.locator('.result-video-screen').getByRole('button',{name:'Kapat',exact:true}).click();
  assert.equal(await page.locator('.result-video-screen').count(),0);
  await result.getByRole('button',{name:'Klibi izle',exact:true}).waitFor();
  assert.deepEqual(pageErrors,[]);
  console.log('l17_kendi_kurgu_browser: OK');
 }catch(error){console.error(stderr.slice(-1500));throw error;}
 finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
