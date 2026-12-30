// Tur 6 (Ö4): Ayarlar'da yalnız ayar durur, üç başlık altında yedi satır. Bakılıp okunan üç pencere (Haftalık plan, Gündem ve Fırsatlar,
// Google raporları) "Çalışma araçları"ndadır, "Dosya biçimleri" Yönetim'in içinden açılır. Hiçbiri kaybolmaz, hepsi eskisi gibi açılır.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const DUZEN=[['Bağlantı',['Bağlantılar','Telefon bağlantısı']],['Meczup nasıl çalışsın',['Kurallar ve kurulum','Sohbet ve görev']],['Atölye',['Dil','Sunucu ve yedekleme','Yönetim']]];
(async()=>{
 const kusur=[];const bak=(tamam,soz)=>{console.log((tamam?'  tamam · ':'  KUSUR · ')+soz);if(!tamam)kusur.push(soz);};
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.eser('Fener','Kitap')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const errors=[];
  for(const [ad,w,h] of [['yatay',1280,800],['dikey',800,1280],['bölünmüş',640,800],['kısa',1280,430]]){
   const context=await browser.newContext({viewport:{width:w,height:h},reducedMotion:'reduce'}),page=await context.newPage();
   page.setDefaultTimeout(6000);page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.addInitScript(()=>{sessionStorage.setItem('meczup-code','deneme-kodu');window.AtolyeDevice={postMessage(){}};});  // tabletteki gibi: sunucu ve yedekleme görünür
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   const ayarlar=()=>page.locator('#open-settings').click();
   await ayarlar();await page.locator('#desk-settings:not([inert])').waitFor();await page.waitForTimeout(300);
   const duzen=await page.evaluate(()=>{const cik=[];for(const n of document.querySelectorAll('#desk-settings > :not(h2)')){if(!n.checkVisibility())continue;
     if(n.tagName==='H3')cik.push([n.textContent.trim(),[]]);else{if(!cik.length)cik.push(['(başlıksız)',[]]);cik.at(-1)[1].push((n.querySelector('summary')||n).textContent.trim());}}return cik;});
   bak(JSON.stringify(duzen)===JSON.stringify(DUZEN),`${ad}: Ayarlar'ın düzeni ${duzen.map(d=>d[0]+' '+d[1].length).join(', ')}`);
   const satir=await page.evaluate(()=>[...document.querySelectorAll('#desk-settings > button, #desk-settings > details > summary')].map(n=>{const r=n.getBoundingClientRect(),p=n.closest('.desk-rail').getBoundingClientRect();
     const o=document.createRange();o.selectNodeContents(n);return {boy:Math.round(r.height),yazi:Math.round(o.getBoundingClientRect().left),tasan:r.right>p.right+1||n.scrollWidth>n.clientWidth+1,kalin:getComputedStyle(n).fontWeight,punto:getComputedStyle(n).fontSize};}));
   bak(satir.every(s=>s.boy>=48&&!s.tasan),`${ad}: her satır en az 48 piksel ve sığıyor`);
   bak(new Set(satir.map(s=>[s.yazi,s.kalin,s.punto].join())).size===1,`${ad}: pencere açan satırla yerinde açılan satır aynı görünüyor`);
   if(process.env.GORUNTU)await page.screenshot({path:`${process.env.GORUNTU}/t6-ayarlar-${w}x${h}.png`});
   if(ad==='yatay'){  // yerinde açılan satırın içi çalışır
    await page.locator('#desk-settings summary').filter({hasText:'Telefon bağlantısı'}).click();
    bak(await page.locator('#pair-phone').isVisible(),'Telefon bağlantısı yerinde açılıyor');
   }
   await ayarlar();
   for(const [id,baslik] of [['open-weekly','Haftalık iş planı'],['open-bulletin','Gündem ve Fırsatlar'],['open-google-reports','Google raporları']]){
    let sonuc='tamam';
    try{await page.locator('.secondary-tools > summary').click();const dugme=page.locator('.secondary-tools-menu #'+id);await dugme.waitFor({state:'visible',timeout:2500});
     if(process.env.GORUNTU&&id==='open-weekly')await page.screenshot({path:`${process.env.GORUNTU}/t6-araclar-${w}x${h}.png`});
     await dugme.click();await page.locator('#desk-dialog[open] h2').filter({hasText:baslik}).first().waitFor();
     if(await page.evaluate(()=>document.querySelector('.secondary-tools').open))sonuc='liste açık kaldı';
    }catch(e){sonuc=e.message.split('\n')[0];await page.keyboard.press('Escape');}
    bak(sonuc==='tamam',`${ad}: Çalışma araçları → ${baslik} · ${sonuc}`);
    await page.evaluate(()=>{const d=document.getElementById('desk-dialog');if(d.open)document.getElementById('desk-close').click();document.querySelector('.secondary-tools').open=false;});
   }
   let bicim='tamam';
   try{await ayarlar();await page.locator('#desk-settings #open-management').click();const icinde=page.locator('#desk-dialog[open] #open-formats');await icinde.waitFor({timeout:4000});await icinde.click();
    await page.getByRole('heading',{name:'Dosya biçimleri',exact:true}).waitFor();await page.locator('.studio-back-btn').click();await page.locator('#desk-dialog[open] h2').filter({hasText:'Yönetim'}).waitFor();
   }catch(e){bicim=e.message.split('\n')[0];}
   bak(bicim==='tamam',`${ad}: Yönetim → Dosya biçimleri → geri · ${bicim}`);
   await context.close();
  }
  assert.deepEqual(errors,[]);assert.deepEqual(kusur,[]);
  console.log('Tur 6: Ayarlar toplandı PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
