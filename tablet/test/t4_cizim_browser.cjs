// Tur 4 (22): açık ekranın çizimi. Çizilen fotoğrafın belleği hemen bırakılır (çizim düşse de), görünmeyen arayüz turu çizim yapmaz,
// Atölye'ye hiç ulaşılamayan turda yakalanmayan hata kalmaz ve sonraki tur yine çizer.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const context=await browser.newContext({viewport:{width:1280,height:800}});const page=await context.newPage();page.setDefaultTimeout(20000);
  await page.addInitScript(()=>{sessionStorage.setItem('meczup-code','deneme-kodu');window.acilan=0;window.kapanan=0;window.kacan=[];
   const kur=createImageBitmap;window.createImageBitmap=async(...a)=>{const i=await kur(...a);window.acilan++;return i;};
   const kapa=ImageBitmap.prototype.close;ImageBitmap.prototype.close=function(){window.kapanan++;return kapa.call(this);};
   addEventListener('unhandledrejection',e=>kacan.push(String(e.reason?.message||e.reason)));});
  const foto=Buffer.from(await (await context.newPage()).evaluate(async()=>{const c=new OffscreenCanvas(1280,853);c.getContext('2d').fillRect(0,0,900,853);
   return [...new Uint8Array(await (await c.convertToBlob({type:'image/jpeg'})).arrayBuffer())];}));
  let kuyruk=[],gelen=0,turda=0,kapali=false;const sorulan=[];
  await context.route('**/*',async r=>{const u=new URL(r.request().url());
   if(!/^(blob|data):/.test(u.href)&&u.origin!==info.url)return r.abort();
   if(u.pathname==='/api/cizim'){const tur=new URL(r.request().frame().url()).searchParams.get('tur')==='1';
    if(tur){turda++;return r.fulfill({json:{istek:null}});}
    if(kapali)return r.abort();
    if(r.request().method()==='POST'){sorulan.push(r.request().postDataJSON());kuyruk.shift();return r.fulfill({json:{ok:true}});}
    return r.fulfill({json:{istek:kuyruk[0]||null}});}
   if(u.pathname==='/api/cizim-sonuc'){gelen++;kuyruk.shift();return r.fulfill({json:{ok:true}});}
   if(u.pathname==='/api/eser-indir')return r.fulfill({body:foto,contentType:'image/jpeg'});
   return r.continue();});
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const kare=(no,ek={})=>({id:'a'.repeat(32),no,kare:{en:1280,boy:720,baslik:'Kıyı',palet:{ust:'#123044',alt:'#0d1a24',yer:'#22303a',vurgu:'#e8ba76',yazi:'#f6f2ea'},parcalar:[],tohum:1,gorsel:{asset:'b'.repeat(32)},...ek}});
  const say=()=>page.evaluate(()=>({acilan,kapanan}));
  kuyruk=[kare(0),kare(1),kare(2)];await page.evaluate(()=>siradakiniCiz());
  assert.equal(gelen,3,JSON.stringify(sorulan));let s=await say();assert.equal(s.acilan,3);assert.equal(s.kapanan,3,'çizilen fotoğrafların belleği bırakılmadı: '+JSON.stringify(s));
  kuyruk=[kare(3,{palet:null})];await page.evaluate(()=>siradakiniCiz());  // çizim yarıda düşer, nedeni söylenir
  assert.equal(sorulan.length,1);s=await say();assert.equal(s.kapanan,s.acilan,'düşen çizimin fotoğrafı bellekte kaldı');
  kapali=true;kuyruk=[kare(4)];await page.evaluate(()=>{degisinceCalistir(siradakiniCiz,{enAz:0,yedek:200}).simdi();});await page.waitForTimeout(700);
  assert.deepEqual(await page.evaluate(()=>kacan),[]);
  kapali=false;for(let i=0;i<50&&gelen<4;i++)await page.waitForTimeout(200);assert.equal(gelen,4,'bağlantı gelince çizim sürmedi');
  // Arayüz turunun görünmeyen çerçevesi: kayıt yapamadığı yerde çizmez de.
  await page.evaluate(()=>{const f=document.createElement('iframe');f.src='/?tur=1';document.body.append(f);});
  await page.waitForFunction(()=>{const d=document.querySelector('iframe').contentDocument;return d?.getElementById('connection')?.textContent==='Bağlı';});
  await page.frames().find(f=>f.url().includes('tur=1')).evaluate(()=>{for(const f of [...degisimDinleyicileri])f();});await page.waitForTimeout(2500);
  assert.equal(turda,0,'arayüz turu da çizim kuyruğuna baktı: '+turda);
  console.log('Tur 4: çizim belleği bırakılır, arayüz turu çizmez PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
