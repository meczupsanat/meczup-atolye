// Tur 3, 16 (G12): sunucudan JSON yerine başka bir şey gelirse, bağlantı koparsa ya da oturum düşerse sahip Türkçe ne olduğunu görür;
// akışlı sohbette düşen oturum da giriş ekranını açar.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const HTML='<!doctype html><title>502 Bad Gateway</title>';
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.eser('Fener Bekçisi')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const ilk=async(adres,cevap,is)=>{await page.route(adres,cevap);const soz=await page.evaluate(is);await page.unroute(adres);return soz;};
  const hata=govde=>`(async()=>{try{await (${govde});return 'hata yok';}catch(e){return e.message;}})()`;
  const html=r=>r.fulfill({status:502,contentType:'text/html',body:HTML}),kop=r=>r.abort('connectionreset');
  const dosya=`new File(['a'],'a.txt')`,sorun=[];
  const bak=(ne,soz,beklenen)=>{console.log(ne,'→',soz);if(!beklenen.test(soz)||/[A-Za-z]+ (token|fetch|error|JSON)|network/i.test(soz))sorun.push(ne+': '+soz);};
  bak('sayfa isteği, HTML cevap',await ilk('**/api/eserler*',html,hata(`api('/api/eserler')`)),/beklenmeyen bir cevap.*502/);
  bak('sayfa isteği, bağlantı koptu',await ilk('**/api/eserler*',kop,hata(`api('/api/eserler')`)),/Atölye’ye ulaşılamadı/);
  bak('dosya yükleme, HTML cevap',await ilk('**/api/eser-dosya*',r=>r.fulfill({status:413,contentType:'text/html',body:HTML}),hata(`uploadWorkAsset('x',${dosya})`)),/beklenmeyen bir cevap.*413/);
  bak('klip yükleme, bağlantı koptu',await ilk('**/api/eser-dosya*',kop,hata(`flowUploadClip({work:'x',id:'y'},${dosya})`)),/Atölye’ye ulaşılamadı/);
  bak('akış, HTML cevap',await ilk('**/api/meczup-sohbet*',html,hata(`apiAkis('/api/meczup-sohbet',{},()=>{})`)),/beklenmeyen bir cevap.*502/);
  bak('akış, bozuk satır',await ilk('**/api/meczup-sohbet*',r=>r.fulfill({status:200,contentType:'application/x-ndjson',body:'{"delta":"Mer"}\n<html>\n'}),
   hata(`apiAkis('/api/meczup-sohbet',{},()=>{})`)),/yarıda kesildi/);
  // Akışlı sohbette oturum düşerse: giriş ekranı açılır, yazılan söz kaybolmaz
  await page.route('**/api/meczup-sohbet*',r=>r.request().method()==='POST'?r.fulfill({status:401,contentType:'application/json',body:'{"error":"Bağlantı kodu gerekli."}'}):r.continue());
  await page.locator('#chat-dock-slot textarea[data-chat-input]').fill('Bugün ne yapalım?');await page.locator('#chat-dock-slot .chat-send').click();
  await page.waitForTimeout(1200);
  const son=await page.evaluate(()=>({giris:!byId('login').hidden&&byId('workspace').hidden,yazi:document.querySelector('#chat-dock-slot textarea[data-chat-input]').value}));
  console.log('akışta oturum düştü →',JSON.stringify(son));
  if(!son.giris)sorun.push('akışta oturum düşünce giriş ekranı açılmadı');
  if(son.yazi!=='Bugün ne yapalım?')sorun.push('oturum düşünce yazılan söz kayboldu');
  if(process.env.GORUNTU)await page.screenshot({path:process.env.GORUNTU+'/t3-oturum.png'});
  assert.deepEqual(sorun,[]);assert.deepEqual(errors,[]);
  console.log('Tur 3: sunucu cevabı ve oturum PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
