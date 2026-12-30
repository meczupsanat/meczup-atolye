// Tur 4 (20): sayfa ile Android arasındaki köprü. Bildirimden açılışta istek, sayfa hazır olana kadar kaybolmaz; tablette metin
// kaydı (uzunu da) kaydetme ekranına gider. Android yerine onun sayfaya yolladığı satırın kendisi (TabletActivity) çalıştırılır.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const java=fs.readFileSync(path.resolve(__dirname,'../app/src/main/java/sanat/meczup/tablet/TabletActivity.java'),'utf8');
const govde=java.split('private void deliverOpenRequest()')[1].split('\n    }\n')[0];
const satir=key=>[...govde.split('evaluateJavascript(')[1].split(/,\s*(?:null|\w+ ->)/)[0].matchAll(/"((?:[^"\\]|\\.)*)"|JSONObject\.quote\(key\)/g)].map(m=>m[1]===undefined?JSON.stringify(key):JSON.parse('"'+m[1]+'"')).join('');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.ver('Kuş evleri üzerine kısa bir yazı yaz')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),90000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1280,height:800},reducedMotion:'reduce'});const page=await context.newPage();page.setDefaultTimeout(15000);
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>{sessionStorage.setItem('meczup-code','deneme-kodu');window.cihaz=[];window.dosya=[];
   window.AtolyeDevice={postMessage:m=>cihaz.push(m)};window.AtolyeFiles={postMessage:m=>dosya.push(JSON.parse(m))};});
  // Sahip Bugün'de bekleyen satırın bildirimine dokunur; uygulama o an açılmaktadır.
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  await page.waitForFunction(()=>[...document.querySelectorAll('#today-grid li[data-key]')].some(n=>n.dataset.key));
  const key=await page.evaluate(()=>[...document.querySelectorAll('#today-grid li[data-key]')].find(n=>n.dataset.key).dataset.key);
  // Android isteği "true" cevabına kadar elinde tutar: sayfa boşken ve bağlanmadan önce "true" denmemeli.
  await page.goto('about:blank');
  assert.notEqual(await page.evaluate(satir(key)),true);
  let birak;const kapi=new Promise(r=>birak=r);await page.route('**/api/atolye',async r=>{await kapi;await r.continue();});
  await page.goto(info.url);  // onPageFinished: sayfa yüklendi, Atölye daha cevap vermedi
  assert.equal(await page.evaluate(satir(key)),false,'istek sayfa hazır olmadan alındı sayılıyor');
  assert.equal((await page.evaluate(()=>cihaz)).includes('hazir'),false);
  birak();
  await page.waitForFunction(()=>cihaz.includes('hazir'));  // sayfa hazır olduğunu kendisi söyler, Android yeniden yollar
  assert.equal(await page.evaluate(satir(key)),true);
  await page.locator('#today-grid li.is-target').waitFor();
  assert.equal(await page.evaluate(()=>document.querySelector('#today-grid li.is-target').dataset.key),key);
  // Metin kaydı: tablette tarayıcı indirmesi yoktur, hepsi kaydetme ekranına gider.
  const uzun='ğ'.repeat(3501);
  await page.evaluate(m=>downloadBlob(new Blob([m],{type:'application/json'}),'is.json'),uzun);
  await page.evaluate(()=>saveLedgerCsv({records:[],production:[],payments:[]}));
  await page.waitForFunction(()=>dosya.length===2);
  const [is,csv]=await page.evaluate(()=>dosya);assert.deepEqual(is,{text:uzun,name:'is.json'});
  assert.equal(csv.name,'meczup-eser-muhasebesi.csv');assert.equal(csv.text.startsWith('\uFEFF"Tarih","Kaynak"'),true);
  await assert.rejects(page.evaluate(()=>downloadBlob(new Blob(['x'.repeat(1000001)],{type:'text/plain'}),'cok.txt')),/uzun/);
  await assert.rejects(page.evaluate(()=>downloadBlob(new Blob([new Uint8Array(9)],{type:'video/webm'}),'a.webm')),/esere/);
  console.log('Tur 4: bildirimden açılış beklenir, uzun metin kaydedilir PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
