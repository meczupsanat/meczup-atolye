// C8 (ADR-046): çizim gerçek ekranda. Sohbetten "kapak tasarla" denince açık sayfa kareyi Three.js ile çizer, JPEG esere yazılır ve
// sonuç mesajının altında görünür; FFmpeg'siz cihazda paylaşım kartı da aynı yolla JPEG olur. Kare boş değildir, yazısı ve nesnesi vardır.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,os,signal,sys
sys.path[:0]=['test','sunucu']
os.environ['PATH']=os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(p,'ffmpeg')))  # tablette FFmpeg yok
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye(ag=True) as a:
 print(json.dumps({'url':f'http://127.0.0.1:{a.port}','token':'deneme-kodu'}),flush=True)
 signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await (await browser.newContext({viewport:{width:1280,height:800}})).newPage();page.setDefaultTimeout(20000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>/^(blob|data):/.test(route.request().url())||new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const call=(url,body)=>page.evaluate(async([url,body,token])=>{const r=await fetch(url,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});return r.json();},[url,body,info.token]);
  // Kare: ölçü, biçim ve gerçekten çizilmiş mi (sol yarıda yazı, sağ yarıda nesne: zeminden ayrı renkler).
  const kare=(asset)=>page.evaluate(async([asset,token])=>{
   const r=await fetch('/api/eser-indir?id='+asset,{headers:{Authorization:'Bearer '+token}});const raw=new Uint8Array(await r.arrayBuffer());
   const img=await createImageBitmap(new Blob([raw]));const c=new OffscreenCanvas(img.width,img.height).getContext('2d');c.drawImage(img,0,0);
   const renk=(x,y,w,h)=>{const d=c.getImageData(x*img.width|0,y*img.height|0,w*img.width|0,h*img.height|0).data,s=new Set();for(let i=0;i<d.length;i+=16)s.add((d[i]>>4)+','+(d[i+1]>>4)+','+(d[i+2]>>4));return s.size;};
   let ham='';for(let i=0;i<raw.length;i+=8192)ham+=String.fromCharCode(...raw.subarray(i,i+8192));
   return {en:img.width,boy:img.height,bayt:raw.length,jpeg:raw[0]===255&&raw[1]===216,sol:renk(0,0,.45,1),sag:renk(.45,0,.55,1),ust:renk(0,0,1,.33),orta:renk(0,.36,1,.4),ham:btoa(ham)};},[asset,info.token]);
  const sakla=(ad,k)=>{if(process.env.CIZIM_ORNEK)fs.writeFileSync(path.join(process.env.CIZIM_ORNEK,ad),Buffer.from(k.ham,'base64'));};
  const soyle=message=>call('/api/meczup-sohbet',{mode:'gemini',message,request_id:[...crypto.getRandomValues(new Uint8Array(16))].map(b=>b.toString(16).padStart(2,'0')).join(''),include_shared:true,auto_intent:true,k4_direct:true});
  const crypto=require('node:crypto').webcrypto;
  const bekle=async(say)=>{for(let i=0;i<160;i++){const s=await call('/api/meczup-sohbet');const all=Object.values(s.resimler||{});if(all.length>=say)return {s,son:all};await page.waitForTimeout(250);}throw new Error('çizim gelmedi');};
  assert.match((await soyle('Zeytinyağı markası için kapak tasarla')).reply,/başlıyorum/);
  const ilk=await bekle(1);
  assert.equal(ilk.son[0].length,1);assert.match(ilk.son[0][0].name,/zeytinyagi.*kapak.*\.jpg$/);
  const k=await kare(ilk.son[0][0].asset);sakla('kapak.jpg',k);
  assert.deepEqual([k.en,k.boy,k.jpeg],[1280,720,true]);assert.ok(k.bayt<2*1024*1024&&k.bayt>15000,'boyut '+k.bayt);
  assert.ok(k.sol>12&&k.sag>30,`boş kare: sol ${k.sol}, sağ ${k.sag}`);
  // Sonuç mesajının altında görünür.
  if(!await page.locator('.result-images').count())await page.evaluate(()=>{for(const id of ['open-meczup','meczup-open','desk-chat'])document.getElementById(id)?.click();});
  await soyle('düzelt, kırmızı olsun, başlığı “Sızma” olsun');
  const iki=await bekle(2);const yeni=iki.son.find(f=>f[0].asset!==ilk.son[0][0].asset);
  const k2=await kare(yeni[0].asset);sakla('kapak-duzeltilen.jpg',k2);assert.notEqual(k2.ham,k.ham);assert.deepEqual([k2.en,k2.boy],[1280,720]);
  // Paylaşım kartı.
  const post=(await call('/api/karakter-akisi',{action:'generate',topic:'Altın fiyatları',platforms:['Instagram'],body:'Altın bir ayda çok yol aldı; biz hâlâ aynı yerdeyiz.'})).posts[0];
  assert.equal(post.media_kind,'svg_card');
  let kart;for(let i=0;i<160&&kart?.media_kind!=='jpeg';i++){await page.waitForTimeout(250);kart=(await call('/api/karakter-akisi')).cards.flatMap(c=>c.posts).find(p=>p.id===post.id);}
  assert.equal(kart?.media_kind,'jpeg','kart JPEG olmadı');assert.equal(kart.media_asset_id,post.media_asset_id);
  const k3=await kare(post.media_asset_id);sakla('kart.jpg',k3);
  assert.deepEqual([k3.en,k3.boy,k3.jpeg],[1080,1920,true]);assert.ok(k3.ust>30&&k3.orta>10,`kart boş: ${k3.ust}, ${k3.orta}`);
  // Ekrandaki parçalar gerçek dosyayı gösterir.
  await page.evaluate(files=>document.body.append(resultImages(files)),yeni);
  await waitForPageState(page,()=>{const i=[...document.querySelectorAll('.result-images img')].pop();return i.complete&&i.naturalWidth===1280;});
  assert.equal(await page.locator('.result-images button').last().getAttribute('aria-label'),yeni[0].name+' dosyasını indir');
  assert.equal((await call('/api/cizim')).istek,null);
  assert.deepEqual(pageErrors,[]);
  console.log('PASS kapak, düzeltilen kapak ve paylaşım kartı açık ekranda çizilip JPEG olarak kaydedildi',k.bayt,k2.bayt,k3.bayt);
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
