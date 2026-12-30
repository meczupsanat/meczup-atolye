// Tur 5 (29): giriş ekranı ortada durur ve bağlanmadan çalışmayan düğmeleri göstermez; tek ajanlı odada ajan odanın dibinde kalmaz; dar
// ekranda (bölünmüş ekran dahil) açık odanın hiçbir ajanı sohbet satırının arkasında kalmaz, adlar üst üste binmez; adres yokken QR
// düğmesi görünmez, adres verilince çıkar.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const dugumler=()=>{const k=x=>x.getBoundingClientRect(),g=k(document.getElementById('room-graph')),alt=k(document.getElementById('desk-bottom'));
 const taban=alt.width&&alt.top<g.bottom?alt.top:g.bottom;
 const d=[...document.querySelectorAll('#graph-hub,#graph-nodes .graph-node,#graph-agents .agent-object')].map(n=>({ad:n.getAttribute('aria-label'),
  p:[...n.querySelectorAll('.graph-icon,.graph-label,.graph-signature')].map(k).filter(r=>r.width)}));
 const biner=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>2&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2,binen=[];
 d.forEach((x,i)=>d.slice(i+1).forEach(y=>{if(x.p.some(r=>y.p.some(s=>biner(r,s))))binen.push(x.ad+' × '+y.ad);}));
 return {binen,kesik:d.filter(x=>x.p.some(r=>r.left<g.left-1||r.right>g.right+1||r.top<g.top-1||r.bottom>taban+1)).map(x=>x.ad)};};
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
 const kusur=[];const bak=(tamam,soz)=>{console.log((tamam?'  tamam · ':'  KUSUR · ')+soz);if(!tamam)kusur.push(soz);};
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const errors=[];
  const sayfa=async(width,height)=>{const context=await browser.newContext({viewport:{width,height},reducedMotion:'reduce'}),page=await context.newPage();
   page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());return page;};
  for(const [ad,w,h] of [['yatay',1280,800],['dikey',800,1280],['dar',600,960]]){
   const page=await sayfa(w,h);await page.goto(info.url);await page.locator('#login').waitFor();
   const g=await page.locator('#login').evaluate(x=>{const r=x.getBoundingClientRect();return {sol:r.left,sag:innerWidth-r.right,ust:r.top};});
   bak(Math.abs(g.sol-g.sag)<4&&g.ust>h*.12,`giriş ${ad}: solda ${Math.round(g.sol)}, sağda ${Math.round(g.sag)}, üstte ${Math.round(g.ust)} piksel`);
   bak(!await page.locator('#desk-dock').isVisible(),`giriş ${ad}: bağlanmadan araç düğmesi görünmüyor`);
   if(process.env.GORUNTU)await page.screenshot({path:`${process.env.GORUNTU}/t5-giris-${ad}.png`});
   if(ad==='yatay'){await page.locator('#code').fill('deneme-kodu');await page.locator('#login button').click();
    await page.locator('#desk-dock').waitFor();bak(await page.locator('#open-works').isVisible(),'bağlanınca araçlar geliyor');}
   await page.context().close();
  }
  for(const [ad,w,h] of [['yatay',1280,800],['yarım ekran',640,800],['dar',600,960],['çok dar',480,900]]){
   const page=await sayfa(w,h);await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   const sorun=[];
   for(const oda of await page.evaluate(()=>outerRooms)){
    await page.evaluate(o=>selectRoom(o),oda);await page.locator('#room-about .room-does').waitFor();await page.waitForTimeout(120);
    const d=await page.evaluate(dugumler);for(const x of d.binen)sorun.push(oda+': '+x);for(const x of d.kesik)sorun.push(oda+': '+x+' kesik');
    if(oda==='ledger'){
     const y=await page.evaluate(()=>{const o=x=>{const r=document.querySelector(x+' .graph-icon, '+x+' .graph-signature').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];};
      const u=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]),m=o('#graph-hub'),r=o('.open-room'),a=o('#graph-agents');return [u(m,r),u(r,a)].map(Math.round);});
     bak(y[1]>=y[0]*.55,`tek ajanlı oda ${ad}: Meczup→oda ${y[0]}, oda→ajan ${y[1]} piksel`);
    }
    if(process.env.GORUNTU&&['ledger','social'].includes(oda))await page.screenshot({path:`${process.env.GORUNTU}/t5-${oda}-${ad}.png`});
   }
   bak(!sorun.length,`harita ${ad} (${w}×${h}): binen ya da kesilen ${sorun.length}${sorun.length?' · '+sorun.slice(0,4).join(' · '):''}`);
   if(ad==='dar'){ // ekran boyu değişince (klavye, bölme) açık ajan kartı kapanmaz
    await page.evaluate(()=>selectRoom('Redaktör'));await page.waitForTimeout(200);await page.locator('#graph-agents .agent-object').first().click();
    await page.locator('#agent-detail').waitFor();await page.setViewportSize({width:w,height:820});await page.waitForTimeout(300);
    bak(await page.locator('#agent-detail').isVisible()&&await page.locator('.agent-object[aria-pressed=true]').count()===1,'boy değişince ajan kartı açık kaldı');
    const d=await page.evaluate(dugumler);bak(!d.binen.length&&!d.kesik.length,'yeni boya göre yeniden dizildi');
   }
   if(ad==='yatay'){
    const eslesme=page.waitForResponse('**/api/telefon-eslestir');await page.evaluate(()=>document.getElementById('pair-phone').click());await eslesme;await page.waitForTimeout(150);
    bak(!await page.locator('#create-phone-pairing').isVisible(),'adres yokken QR düğmesi görünmüyor');
    bak(await page.locator('#phone-remote-url').isVisible(),'adresin yazılacağı yer açık');
    if(process.env.GORUNTU)await page.screenshot({path:`${process.env.GORUNTU}/t5-qr.png`});
    if(await page.locator('#phone-remote-url').isVisible()){
     await page.locator('#phone-remote-url').fill('http://100.64.0.1:8766');await page.locator('#save-phone-remote').click();
     await page.locator('#create-phone-pairing').waitFor();bak(true,'adres kaydedilince QR düğmesi geldi');
     await page.locator('#create-phone-pairing').click();await page.locator('#phone-pairing-result canvas').waitFor();
    }
   }
   await page.context().close();
  }
  assert.deepEqual(errors,[]);assert.deepEqual(kusur,[]);
  console.log('Tur 5: giriş, tek ajanlı oda, dar harita ve QR PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
