// Oda değiştirirken harita zıplamaz: oda açıklaması sunucudan geç ve uzun gelse de haritanın yeri ve boyu aynı kalır,
// Meçzup düğümü ve öbür odalar gidip gelmez. Açıklamanın tamamı küçük alanın içinde okunur.
// Bugün paneli açıkken alttaki "yarım kalan istek" başlığı kesilmez.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  for(const [ad,width,height] of [['yatay',1176,754],['dikey',754,1176]]){
   const page=await browser.newPage({viewport:{width,height}});page.setDefaultTimeout(15000);
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   // Gerçek veri gibi: açıklama uzun ve geç gelir.
   await page.route('**/api/oda-kart*',async r=>{const res=await r.fetch(),kart=await res.json();
    if(!r.request().url().includes('agent='))kart.findings=[1,2,3].map(i=>({title:'Uzun bir araştırma bulgusunun başlığı burada yer alıyor '+i,publisher:'Kaynak',url:'https://example.org/'+i,note:''}));
    await new Promise(x=>setTimeout(x,300));await r.fulfill({response:res,json:kart});});
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.evaluate(()=>document.fonts.ready);
   await page.locator('button[data-graph-room="Kurgu"]').click();
   await page.locator('#room-about').filter({hasText:'Son bulgular'}).waitFor();await page.waitForTimeout(800);
   for(const oda of ['finance','Müzisyen','mail']){
    const olcum=await page.evaluate(async oda=>{
     const g=document.getElementById('room-graph'),hub=document.getElementById('graph-hub');
     const diger=[...document.querySelectorAll('#graph-nodes .graph-room')].filter(n=>n.dataset.graphRoom!==oda&&n.dataset.slot!=='open');
     const al=()=>[g,hub,...diger].map(e=>e.getBoundingClientRect().y);
     const kare=[al()],boy=[g.clientHeight];document.querySelector(`button[data-graph-room="${oda}"]`).click();const t0=performance.now();
     await new Promise(res=>{const f=()=>{kare.push(al());boy.push(g.clientHeight);performance.now()-t0<1200?requestAnimationFrame(f):res();};requestAnimationFrame(f);});
     // Gidip gelme: dikeyde kat edilen toplam yol eksi baştan sona net yer değiştirme.
     const bosa=i=>kare.slice(1).reduce((t,k,n)=>t+Math.abs(k[i]-kare[n][i]),0)-Math.abs(kare.at(-1)[i]-kare[0][i]);
     return {harita:Math.round(bosa(0)),merkez:Math.round(bosa(1)),oda:Math.round(Math.max(...diger.map((_,i)=>bosa(i+2)))),
      boy:Math.max(...boy)-Math.min(...boy)};},oda);
    console.log(ad,oda,JSON.stringify(olcum));
    assert.ok(olcum.harita<=2&&olcum.merkez<=4&&olcum.oda<=4&&olcum.boy<=2,`${ad}/${oda}: oda değişirken harita zıplıyor ${JSON.stringify(olcum)}`);
    await page.locator('#room-about').filter({hasText:'Son bulgular'}).waitFor();
   }
   // Uzun açıklama kesilip kaybolmaz: alanın içinde kaydırılır.
   assert.ok(await page.locator('#room-about').evaluate(b=>{b.scrollTop=1e6;const son=b.lastElementChild.getBoundingClientRect(),k=b.getBoundingClientRect();return son.bottom<=k.bottom+1;}),ad+': açıklamanın sonu okunamıyor');
   await page.locator('#graph-hub').click();
   assert.equal(await page.locator('#room-about').isVisible(),false);
   assert.deepEqual(errors,[]);await page.close();
  }
  for(const [width,height] of [[1176,754],[1307,840]]){
   const page=await browser.newPage({viewport:{width,height}});page.setDefaultTimeout(15000);
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.route('**/api/meczup-sohbet?*',async r=>{const res=await r.fetch(),j=await res.json();
    j.unresolved_requests=[{request_id:'yarim-1',state:'failed',message:'Sence bunlardan hangileri bizim için değerli?'}];await r.fulfill({response:res,json:j});});
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.locator('#meczup-peek > strong').filter({hasText:'Yarım kalan istek'}).waitFor();
   await page.locator('#open-today').click();await page.waitForTimeout(600);
   const kesik=await page.evaluate(()=>{const k=document.getElementById('meczup-peek'),b=k.firstElementChild,d=k.getBoundingClientRect(),r=b.getBoundingClientRect();
    return {yazi:b.scrollWidth-b.clientWidth,alt:Math.round(k.lastElementChild.getBoundingClientRect().bottom-d.bottom),ust:Math.round(d.top-r.top)};});
   console.log(width,'başlık',JSON.stringify(kesik));
   assert.ok(kesik.yazi<=0&&kesik.alt<=0&&kesik.ust<=0,width+': yarım kalan istek başlığı kesiliyor '+JSON.stringify(kesik));
   await page.close();
  }
  console.log('Tablet ekranı: harita yerinde, başlık tam PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
