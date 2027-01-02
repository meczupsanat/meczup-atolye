// Tur 5 (25, 31): kapanan pencere arkasında dinleyici ve istek bırakmaz, yenilenirken kapatılan pencere geri açılmaz; cevap akarken yarım
// cümle çeviriye gitmez; İngilizce kipte yazma alanının ipucu da İngilizcedir. Hepsi tek sayfada, ücretsiz katman taklidiyle.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from m9c_fixture import seed
info=seed('en')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
print(json.dumps(info),flush=True)
signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 const kusur=[];const bak=(tamam,soz)=>{console.log((tamam?'  tamam · ':'  KUSUR · ')+soz);if(!tamam)kusur.push(soz);};
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),40000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});fixture.once('exit',()=>reject(Error(stderr)));}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const ceviri=[],istek=[];let yavas=false;
  await page.route('**/*',async r=>{const u=new URL(r.request().url());if(u.hostname!=='127.0.0.1')return r.abort();
   if(u.pathname.startsWith('/api/'))istek.push(u.pathname);
   if(u.pathname==='/api/ceviri')ceviri.push(...JSON.parse(r.request().postData()).texts);
   if(yavas&&u.pathname==='/api/yayin')await new Promise(x=>setTimeout(x,900));
   await r.continue().catch(()=>{});});
  await page.addInitScript(token=>{sessionStorage.setItem('meczup-code',token);localStorage.setItem('meczup-dil','en');
   window.dinleyen=new Set();const ekle=window.addEventListener.bind(window),cikar=window.removeEventListener.bind(window);
   window.addEventListener=(t,f,o)=>{if(t==='resize')dinleyen.add(f);return ekle(t,f,o);};
   window.removeEventListener=(t,f,o)=>{dinleyen.delete(f);return cikar(t,f,o);};},info.token);
  await page.goto(info.admin);await page.waitForFunction(()=>['Bağlı','Connected'].includes(document.getElementById('connection').textContent));

  // 31: ipucu
  const kutu=page.locator('.chat-frame.is-docked [data-chat-input]');await kutu.waitFor();await page.waitForTimeout(600);
  const ipucu=await kutu.getAttribute('placeholder');bak(/^(Talk to Meczup|Type)/.test(ipucu),'ipucu: '+ipucu);
  await page.setViewportSize({width:760,height:900});await page.waitForTimeout(700);
  const dar=await kutu.getAttribute('placeholder');bak(/^(Talk to Meczup|Type)/.test(dar),'dar ekranda ipucu: '+dar);
  assert.ok(await kutu.evaluate(a=>{const p=document.createElement('canvas').getContext('2d'),s=getComputedStyle(a);p.font=s.fontWeight+' '+s.fontSize+' '+s.fontFamily;
   return p.measureText(a.placeholder).width<=a.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight);}),'ipucu kutuya sığmıyor: '+dar);
  await page.setViewportSize({width:1280,height:900});

  // 25: cevap akarken
  await page.evaluate(()=>{window.apiAkis=async(yol,govde,parca)=>{for(const s of ['Zeytin ağacı ','kurak yerde ','de yaşar, ','çünkü kökü ','derine iner.']){parca(s);await new Promise(r=>setTimeout(r,450));}};});
  await page.evaluate(()=>showMeczupChat('',true));await page.waitForTimeout(500);ceviri.length=0;
  await page.locator('.chat-frame.is-docked [data-chat-input]').fill('Zeytin neden kurakta yaşar?');
  await page.locator('.chat-frame.is-docked .chat-send').click();await page.waitForTimeout(3200);
  const yarim=ceviri.filter(t=>t.startsWith('Zeytin ağacı'));bak(!yarim.length,'cevap akarken çeviriye giden yarım metin: '+yarim.length);

  // 25: pencereler
  await page.evaluate(()=>chatWorkspace.meczupWindow(false));
  const sayi=()=>page.evaluate(()=>({boyut:dinleyen.size,degisim:degisimDinleyicileri.size}));
  const kapat=()=>page.evaluate(()=>{if(deskDialog.open)deskDialog.close();});
  const pencere={
   'oda sohbeti':async()=>{await page.evaluate(()=>showConversation('Redaktör','Yazar'));await page.waitForTimeout(500);
    await page.evaluate(()=>document.querySelector('.chat-frame:not(.is-docked) .chat-window-controls button:last-child').click());},
   'Gelişim':async()=>{await page.evaluate(()=>showDevelopmentAudit());await kapat();},
   'eser sayfası':async()=>{await page.evaluate(async()=>showProjectCenter((await api('/api/eserler')).works[0].id));await page.waitForTimeout(300);await kapat();},
   'yayın takvimi':async()=>{await page.evaluate(()=>showPublication());await kapat();}};
  for(const [ad,ac] of Object.entries(pencere)){
   await ac();await page.waitForTimeout(400);const once=await sayi();for(let i=0;i<4;i++)await ac();await page.waitForTimeout(400);const sonra=await sayi();
   istek.length=0;await page.evaluate(()=>degisimDinleyicileri.forEach(d=>d()));await page.waitForTimeout(1200);
   const bos=istek.filter(x=>!['/api/olaylar','/api/atolye','/api/cizim','/api/meczup-sohbet-surum','/api/kendi-kurgu','/api/sahip-dokunusu','/api/ceviri','/api/kabul-sihirbazi','/api/bugun'].includes(x));
   bak(sonra.boyut===once.boyut&&sonra.degisim===once.degisim&&!bos.length,
    ad+' 4 kez açılıp kapandı · boyut dinleyicisi '+once.boyut+'→'+sonra.boyut+' · yenileyici '+once.degisim+'→'+sonra.degisim+' · kapalıyken istek '+bos.length+(bos.length?' ('+[...new Set(bos)].join(' ')+')':''));
  }
  await page.evaluate(()=>showPublication());yavas=true;
  await page.evaluate(()=>degisimDinleyicileri.forEach(d=>d()));await page.waitForTimeout(200);await kapat();await page.waitForTimeout(1600);yavas=false;
  bak(!await page.evaluate(()=>deskDialog.open),'yenilenirken kapatılan pencere geri açılmadı');
  assert.deepEqual(errors,[]);assert.deepEqual(kusur,[]);
  console.log('Tur 5: kapanan pencereler, akan cevap ve ipucu PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
