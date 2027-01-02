// ADR-082: bilgisayar isteyen ses ve video işi açık tablet ekranında. Gerçek dosyalarla: müzik kesme/birleştirme ve ses yüksekliği, kayıt arası
// boşluk, videodan ses çıkarma, altyazı dosyalı dikey kesit ve sohbetten "videoya altyazı ekle" → esere düşen altyazılı video.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,os,pathlib,shutil,signal,subprocess,sys,tempfile
sys.path[:0]=['test','sunucu']
ff=shutil.which('ffmpeg')
def yap(ad,*arg):
 yol=pathlib.Path(tempfile.mkdtemp())/ad
 subprocess.run([ff,'-nostdin','-v','error',*arg,str(yol)],check=True)
 return yol.read_bytes()
video=yap('v.webm','-f','lavfi','-i','color=c=0x204060:s=640x360:r=30:d=4','-f','lavfi','-i','sine=f=440:d=4','-c:v','libvpx','-deadline','realtime','-c:a','libopus')
ton=lambda f,d:yap('s.wav','-f','lavfi','-i',f'sine=f={f}:d={d}:r=48000','-ac','2')
konusma=yap('k.wav','-f','lavfi','-i','aevalsrc=if(between(t\\\\,1\\\\,4)\\\\,0\\\\,0.4*sin(880*t)):d=5:s=48000')
os.environ['PATH']='/nonexistent'
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye(key=False) as a:
 w=a.eser('Sahaf günlüğü','Video',('Kurgu',))
 d={'video':a.yukle(w,'sahaf.webm',video),'srt':a.yukle(w,'sahaf.srt','1\\n00:00:00,000 --> 00:00:01,500\\nBugün sahafa gittim.\\n')}
 m=a.eser('Kayıtlar','Şarkı',('Müzisyen',))
 d.update(sarki=a.yukle(m,'sarki.wav',ton(440,4)),piyano=a.yukle(m,'piyano.wav',ton(660,4)),soz=a.yukle(m,'soz.wav',ton(220,1)),kayit=a.yukle(m,'kayit.wav',konusma))
 print(json.dumps({'url':f'http://127.0.0.1:{a.port}','token':'deneme-kodu','eser':w,**d}),flush=True)
 signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--autoplay-policy=no-user-gesture-required']});
  const page=await (await browser.newContext({viewport:{width:1280,height:800}})).newPage();page.setDefaultTimeout(60000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>/^(blob|data):/.test(route.request().url())||new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const call=(url,body)=>page.evaluate(async([url,body,token])=>{const r=await fetch(url,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});return r.json();},[url,body,info.token]);
  const yap=(ad,args,adlar={})=>page.evaluate(async([ad,args,adlar])=>{const out=[];for(const [name,blob] of await ekranIstasyonu.isler[ad](args,adlar)){
   const o={name,boyut:blob.size};
   if(/json$/.test(name))o.json=JSON.parse(await blob.text());
   else if(/wav$/.test(name)){const s=await new OfflineAudioContext(2,1,48000).decodeAudioData(await blob.arrayBuffer()),k=s.getChannelData(0),tepe=(a,b)=>{let t=0;for(let i=a*48000|0;i<b*48000&&i<k.length;i++)t=Math.max(t,Math.abs(k[i]));return t;};
    Object.assign(o,{sure:s.duration,kanal:s.numberOfChannels,tepe:tepe(0,s.duration),bas:tepe(0,.02),son:tepe(s.duration-.02,s.duration),rms:Math.sqrt(k.reduce((t,x)=>t+x*x,0)/k.length)});}
   else{const v=document.createElement('video');v.muted=true;v.src=URL.createObjectURL(blob);await new Promise((r,x)=>{v.onloadeddata=r;v.onerror=()=>x(Error('kayıt açılmadı'));});
    v.currentTime=1e7;await new Promise(r=>{v.ondurationchange=r;if(Number.isFinite(v.duration))r();});o.sure=v.duration;o.en=v.videoWidth;o.boy=v.videoHeight;
    o.parlak={};for(const t of [.8,o.sure-.5]){v.currentTime=t;await new Promise(r=>{v.onseeked=r;});const c=new OffscreenCanvas(o.en,o.boy).getContext('2d');c.drawImage(v,0,0);const d=c.getImageData(0,o.boy*.5,o.en,o.boy*.5).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]>190&&d[i+1]>180&&d[i+2]>150)n++;o.parlak[t===.8?'bas':'son']=n;}
    const s=await new OfflineAudioContext(2,1,48000).decodeAudioData(await blob.arrayBuffer());o.sesTepe=s.getChannelData(0).reduce((t,x)=>Math.max(t,Math.abs(x)),0);}
   out.push(o);}return out;},[ad,args,adlar]);
  // Müzik: kesme, katman, konuşma altı, geçiş, ses yüksekliği.
  const [m]=await yap('music_process',{asset:info.sarki,name:'sarki · müzik odası.wav',stems:[{asset:info.piyano,gain:-6}],speech:{asset:info.soz},ops:[{op:'kes',start:.5,end:3.5},{op:'gecis',in:.2,out:.5},{op:'eq',preset:'netlik'},{op:'sikistir'},{op:'lufs',target:-16}]});
  console.log('müzik',m);assert.ok(Math.abs(m.sure-3)<.02);assert.equal(m.kanal,2);assert.ok(m.tepe<=.85&&m.tepe>.1);assert.ok(m.bas<m.tepe/3&&m.son<m.tepe/3);
  const [k]=await yap('music_process',{asset:info.sarki,name:'suno.mp3',stems:[],ops:[{op:'kes',start:0,end:2},{op:'kucult'}]});
  assert.equal(k.name,'suno.wav');assert.ok(Math.abs(k.sure-2)<.02);
  // Boşluk: iç sessizlik bulunur ama onaysız dokunulmaz; onayla 600 ms pay kalır.
  const [b,r]=await yap('bosluk_sikilastir',{recordings:[{asset:info.kayit},{asset:info.soz}],gap_ms:700},{[info.kayit]:'kayit.wav',[info.soz]:'soz.wav'});
  console.log('boşluk',b.sure,r.json.inner_silences);assert.ok(Math.abs(b.sure-6.7)<.05);assert.equal(r.json.inner_silences.length,1);
  const s=r.json.inner_silences[0];assert.equal(s.where,'iç');assert.ok(Math.abs(s.start_ms-1000)<40&&Math.abs(s.end_ms-4000)<40);
  const [o]=await yap('bosluk_sikilastir',{recordings:[{asset:info.kayit},{asset:info.soz}],gap_ms:700,cuts:{[info.kayit]:[[s.start_ms,s.end_ms]]}},{[info.kayit]:'kayit.wav',[info.soz]:'soz.wav'});
  assert.equal(o.name,'kayitlar-birlesik-onayli.wav');assert.ok(Math.abs(o.sure-4.3)<.08,'onaylı '+o.sure);
  const [ses]=await yap('ses_cikar',{asset:info.video,hz:16000,sinir:12*1024*1024});assert.ok(Math.abs(ses.sure-4)<.1&&ses.rms>.02);
  // Dikey kesit: 9:16, sesi var, altyazı yalnız kendi süresinde.
  const kutu={box:[.08,.62,.86,.72],baseline:.685,max_width:.74,size:.03};
  const [d,dr]=await yap('dikey_kesit',{asset:info.video,srt:info.srt,kutu,clips:[{no:1,start_ms:0,end_ms:3000}]});
  console.log('dikey',d,dr.json.clips);assert.equal(d.en*16,d.boy*9);assert.ok(Math.abs(d.sure-3)<.5);assert.ok(d.sesTepe>.02);assert.ok(d.parlak.bas>200&&d.parlak.son===0);assert.equal(dr.json.clips[0].captions,true);
  assert.equal((await page.evaluate(a=>ekranIstasyonu.isler.hazir_video(a).catch(e=>e.message),{asset:info.sarki,name:'x.webm',bas:0,son:0,satirlar:[],sinir_ms:6e5})).includes?.('açılamadı')??true,true);
  const istekler=[];page.on('response',async r=>{if(r.url().includes('ekran-istasyonu')){const b=(r.request().postData()||'').slice(0,300);istekler.push([b,(await r.text().catch(()=>'')).slice(0,300)]);}});
  // Baştan sona: sohbette söyle, ekran boşta kalınca kaydeder, esere düşer.
  const soyle=message=>call('/api/meczup-sohbet',{mode:'local',message,include_shared:true,k4_direct:true,request_id:require('node:crypto').randomBytes(16).toString('hex'),auto_intent:true});
  const ilk=await soyle('Sahaf günlüğü eserindeki videoya altyazı ekle');console.log(ilk.reply||ilk);if(/başlatayım mı/.test(ilk.reply))console.log((await soyle('evet')).reply);
  let son=null;for(let i=0;i<45&&!son;i++){const all=JSON.stringify(await call('/api/meczup-sohbet'));son=/altyazı ekledim/i.test(all)&&all;if(!son)await page.waitForTimeout(1000);}
  if(!son)console.log('ELLE',istekler);
  assert.ok(son,'iş bitmedi: '+JSON.stringify((await call('/api/meczup-sohbet')).turns?.slice(-3))+(await page.evaluate(()=>JSON.stringify({m:ekranIstasyonu.mesgul,k:kendiKurgu.mesgul,h:document.hidden,p:isPhone,t:!!token}))));
  const adres=son.match(/"asset":"([0-9a-f]{32})","name":"sahaf[^"]*altyazılı\.(?:webm|mp4)"/)||son.match(/"name":"sahaf[^"]*altyazılı\.(?:webm|mp4)","asset":"([0-9a-f]{32})"/)||[];
  console.log('teslim',son.match(/[^"]{0,160}altyazı ekledim[^"]{0,200}/i)?.[0],adres[1]);
  if(process.env.EKRAN_GORUNTU)await page.screenshot({path:process.env.EKRAN_GORUNTU});
  assert.deepEqual(pageErrors,[]);
  console.log('PASS müzik, boşluk, ses, dikey kesit ve sohbetten istenen altyazılı video açık ekranda yapıldı');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
