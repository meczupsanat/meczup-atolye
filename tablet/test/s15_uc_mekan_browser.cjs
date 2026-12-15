// S15 (6aa): 3B mekân — gömülü three.js (r187) yalnız planda 3B sahne varsa yüklenir; eserin görselleri gerçek
// derinlikte çizilir ve 2.5D oynatıcının tuvaline kopyalanır (canlı oynatma + kayıt aynı yol). Ağ yok.
// Yavaş cihaz kaydı varsa 3B sahne 2.5D çizilir; "3B’yi yine dene" tek dokunuş.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
from test_s8_mp4_istasyonu import png,wav
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
back=fx.asset('oda.png',png('blue'));sil=fx.asset('siluet.png',png('green'))
board=fx.api('/api/cinecode-islem',{'action':'create','work':fx.work,'title':'Eşik 3B','aspect':'16:9','snap_to_bars':False,
 'scenes':[{'asset':back,'source_kind':'space_3d','duration_ms':3000,'camera':'dolly_in','atmosphere':'amber_lamp','depth_layers':[sil]},
           {'asset':back,'source_kind':'painted_frame','duration_ms':1000,'camera':'still_hold'}]})
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work,'board':board['id']}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',
   args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(20000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  const requests=[];
  await page.route('**/*',route=>{const u=new URL(route.request().url());requests.push(u.pathname);return u.origin===info.url?route.continue():route.abort();});
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  // Uygulama açılışında three.js yüklenmez (yalnız 3B sahnesi olan plan açılınca).
  assert.ok(!requests.includes('/three.core.js'),'three.js açılışta yüklenmemeli');
  const mount=async()=>page.evaluate(async({work,board})=>{
   document.getElementById('s15-host')?.remove();
   const host=document.createElement('div');host.id='s15-host';document.body.prepend(host);
   await mountCinecodeLiveStudio({id:work},{id:board},host,()=>{});
  },info);
  await mount();
  await page.waitForFunction(()=>window.MeczupSpace&&window.MeczupSpace.revision==='187');
  assert.ok(requests.includes('/three.module.js')&&requests.includes('/three.core.js')&&requests.includes('/uc-mekan.js'));
  // Oynat: 3B sahne WebGL ile çizilip 2.5D tuvaline kopyalanır.
  await page.locator('#s15-host').getByRole('button',{name:'▶ Sesli Oynat / Duraklat'}).click();
  await page.waitForTimeout(1500);
  const sample=await page.evaluate(()=>{
   const c=document.querySelector('#s15-host canvas.cinecode-live-canvas');const ctx=c.getContext('2d');
   const pick=(x,y)=>[...ctx.getImageData(Math.round(c.width*x),Math.round(c.height*y),1,1).data].slice(0,3);
   return {centre:pick(0.5,0.05),low:pick(0.4,0.92),lamp:pick(0.9,0.22),dark:pick(0.08,0.05)};
  });
  if(process.env.SHOT)await page.locator('#s15-host canvas.cinecode-live-canvas').screenshot({path:process.env.SHOT+'/s15-3b.png'});
  // Arka plan mavi görsel, alt orta yeşil siluet katmanı (zemine oturur), sağ üstte amber lamba parıltısı.
  assert.ok(sample.centre[2]>sample.centre[1]&&sample.centre[2]>40,'arka plan çizilmedi: '+JSON.stringify(sample));
  assert.ok(sample.low[1]>sample.low[2]&&sample.low[1]>40,'ön katman çizilmedi: '+JSON.stringify(sample));
  assert.ok(sample.lamp[0]>sample.dark[0]+20,'lamba parıltısı yok: '+JSON.stringify(sample));
  // Yavaş cihaz kaydı: 3B sahne 2.5D çizilir; tek dokunuşla yeniden denenir.
  await page.evaluate(()=>localStorage.setItem('meczup-3b-yavas',JSON.stringify({fps:12,at:'x'})));
  await mount();
  const perf=page.locator('#s15-host .cinecode-space-perf');
  await perf.getByText(/3B bu cihazda akıcı değil \(ort\. 12 kare\/sn\)/).waitFor();
  await perf.getByRole('button',{name:'3B’yi yine dene'}).click();
  assert.equal(await page.evaluate(()=>localStorage.getItem('meczup-3b-yavas')),null);
  assert.equal((await perf.textContent()).trim(),'');
  // Dış ağ isteği yok.
  assert.ok(requests.every(p=>!p.startsWith('http')));
  assert.deepEqual(pageErrors,[]);
  console.log('S15 3B mekân: gömülü three.js r187, gerçek derinlikte çizim, yavaş cihazda 2.5D ve yeniden dene ✓');
 }finally{
  if(browser)await browser.close();
  fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1);});
