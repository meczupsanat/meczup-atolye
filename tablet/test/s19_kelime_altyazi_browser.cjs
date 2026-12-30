// C10b (ADR-050): altyazıda satır baştan görünür, söylenen kelime parlar (oynatıcı ve 2.5D önizleme, gerçek Chrome). Kelime
// söylenmezken görünüş eskisinin aynısıdır; zaman tahminiyse ekranda yazar.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,cinecode_studio
from test_cinecode_and_mcp_production import synthetic_png,synthetic_beat_wav
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
kare=fx.asset('kare.png',synthetic_png());wav=fx.asset('ezgi.wav',synthetic_beat_wav(bpm=120,seconds=8))
board=fx.api('/api/cinecode-islem',{'action':'create','work':fx.work,'title':'Ezgi','aspect':'9:16','audio_asset':wav,'scenes':[
 {'asset':kare,'duration_ms':4000,'lyric':'Rüzgâr eser iskelede','show_caption':True},
 {'asset':kare,'duration_ms':4000,'lyric':'Bu çok uzun bir satırdır, eskisi gibi tek satırda kalır ve kutunun enine sığmak için daralır','show_caption':True}]})
fx.api('/api/cinecode-islem',{'action':'approve_style_frames','work':fx.work,'storyboard':board['id'],'frame_indices':[0,1],'confirmed':True})
with atolye.database() as db:
 onizleme=cinecode_studio.build_film_html(db,atolye.asset_root(),fx.work,board['id'])['preview']['asset']
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work,'board':board['id'],'html':(atolye.asset_root()/onizleme).read_text()}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await (await browser.newContext({viewport:{width:1280,height:900}})).newPage();page.setDefaultTimeout(20000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const out=await page.evaluate(async ({work,board})=>{
   const spec=await api('/api/cinecode-islem',{work,action:'player_spec',storyboard:board});
   const cap=spec.caption,[x0,y0,x1,y1]=cap.box,W=spec.width,H=spec.height;
   const kare=(sahne,t)=>{const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');x.fillStyle='#223';x.fillRect(0,0,W,H);altyaziCiz(x,W,H,cap,spec.scenes[sahne].altyazi,t);return c;};
   const eski=metin=>{const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');x.fillStyle='#223';x.fillRect(0,0,W,H);
    x.fillStyle='rgba(8,12,22,0.62)';x.fillRect(W*x0,H*y0,W*(x1-x0),H*(y1-y0));x.fillStyle='#f7ebd2';x.font=Math.round(H*cap.size)+'px Georgia,serif';x.textAlign='center';
    x.fillText(metin,W*(x0+x1)/2,H*cap.baseline,W*cap.max_width);return c;};
   const px=c=>c.getContext('2d').getImageData(0,0,W,H).data;
   const say=c=>{const d=px(c);let sicak=0,sol=W,sag=0;for(let i=0;i<d.length;i+=4)if(d[i]>200&&d[i+1]>150&&d[i+2]<150){sicak++;const x=(i/4)%W;sol=Math.min(sol,x);sag=Math.max(sag,x);}return {sicak,sol,sag};};
   const fark=(a,b)=>{const p=px(a),q=px(b);let n=0;for(let i=0;i<p.length;i+=4)if(Math.abs(p[i]-q[i])+Math.abs(p[i+1]-q[i+1])+Math.abs(p[i+2]-q[i+2])>90)n++;return n;};
   const k=spec.scenes[0].altyazi[0].kelime,orta=w=>(w[1]+w[2])/2;
   const uzun=spec.scenes[1].altyazi[0].kelime;
   return {kelime:k,once:say(kare(0,10)),ilk:say(kare(0,orta(k[0]))),ucuncu:say(kare(0,orta(k[2]))),fark:[fark(kare(0,10),eski(spec.scenes[0].lyric)),fark(kare(1,10),eski(spec.scenes[1].lyric))],
    uzunSon:say(kare(1,orta(uzun[uzun.length-1]))),kutu:[W*x0,W*x1],ornek:kare(0,orta(k[2])).toDataURL('image/png'),tahmini:spec.soz_tahmini};
  },info);
  console.log(JSON.stringify({...out,ornek:undefined}));
  if(process.env.C10_ORNEK){fs.mkdirSync(process.env.C10_ORNEK,{recursive:true});fs.writeFileSync(path.join(process.env.C10_ORNEK,'altyazi.png'),Buffer.from(out.ornek.split(',')[1],'base64'));}
  assert.equal(out.once.sicak,0);
  assert.ok(out.ilk.sicak>60&&out.ucuncu.sicak>60);
  assert.ok(out.ilk.sag<out.ucuncu.sol,'yalnız söylenen kelime, kendi yerinde parlar');
  assert.ok(out.uzunSon.sicak>20&&out.uzunSon.sag<=out.kutu[1],'daralan uzun satırda da yerinde');
  assert.ok(out.fark.every(n=>n<60),'kelime söylenmezken görünüş değişti: '+out.fark);
  assert.equal(out.tahmini,true);
  // Oynatıcı: ekranda "tahmini" yazar, kendi çizimi de aynı işlevden geçer.
  await page.evaluate(async ({work,board})=>{const host=document.createElement('div');host.id='c10';document.body.append(host);await mountCinecodeLiveStudio({id:work},{id:board},host);},info);
  await page.locator('#c10 canvas').first().waitFor();
  assert.match(await page.locator('#c10').textContent(),/kelimelerin zamanı tahmini/);
  // 2.5D önizleme dosyası tek başına açılır ve aynı işlevi taşır.
  const tek=await (await browser.newContext({viewport:{width:900,height:1400}})).newPage();tek.on('pageerror',error=>pageErrors.push('önizleme: '+error.message));
  await tek.setContent(info.html);
  assert.match(await tek.locator('.bar').textContent(),/Kelime zamanları tahmini/);
  const sicak=await tek.evaluate(k=>{render((k[1]+k[2])/2);const d=ctx.getImageData(0,0,canvas.width,canvas.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]>200&&d[i+1]>150&&d[i+2]<150)n++;return n;},out.kelime[2]);
  assert.ok(sicak>60,'önizlemede kelime parlamadı: '+sicak);
  assert.deepEqual(pageErrors,[]);
  console.log('s19_kelime_altyazi_browser: OK');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
