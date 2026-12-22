// M9: Türkçe seçiliyken ekranda iç anahtar (snake_case), ham kimlik, ISO saat, iç kod başlık ("S18 · …"),
// model kimliği ("gemini-…") ya da ham JSON görünmez. Masadaki her araç ve telefonun her sekmesi açılır,
// bütün katlanır bölümler açılır, görünen metin taranır. Kalıp bulunursa test düşer (CI).
// M9_RAPOR=1 ile düşmeden bütün bulguları listeler.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {scan}=require('./ekran_metni.cjs');
const REPORT=process.env.M9_RAPOR==='1';
// Eser ekranından açılan, yalnız gösteren görünümler (işlem başlatmaz).
const WORK_VIEWS=['Ekip akışı','Üretim teklifleri','Oda ve ajan dosyaları'];
// L20 (Ö37): eser merkezinden kalkan, odasından ya da Çalışma araçları'ndan açılan görünümler.
const DIRECT_VIEWS=['Rutinler','Kampanyalar','Performans','Muhasebe'];  // M17: "Uçtan uca zincir" kalktı (durum ve sonuç sohbette)
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from m9_fixture import seed
info=seed()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps(info),flush=True)
 signal.pause()
finally:info and None
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const findings=[];
 try{
  const info=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('fixture '+stderr)),30000);
    readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});
    fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const desk=await browser.newPage({viewport:{width:1280,height:900}});desk.setDefaultTimeout(15000);
  const pageErrors=[];desk.on('pageerror',error=>pageErrors.push(error.message));
  await desk.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await desk.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  await desk.goto(info.admin);
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const settle=()=>desk.waitForTimeout(700);
  const expandAll=async(root)=>{for(let i=0;i<4;i++){const n=await desk.evaluate(sel=>{const r=document.querySelector(sel)||document.body;
    const closed=[...r.querySelectorAll('details:not([open])')];closed.forEach(d=>d.open=true);return closed.length;},root);if(!n)break;await settle();}};
  const visibleText=root=>desk.evaluate(sel=>(document.querySelector(sel)||document.body).innerText,root);
  const collect=async(where,root)=>{await expandAll(root);for(const f of scan(await visibleText(root)))findings.push({where,...f});};
  const closeDialog=async()=>{await desk.evaluate(()=>{const d=document.getElementById('desk-dialog');if(d.open)d.close();});};
  // Kabul paneli açılışta gelir; taramayı örtmesin diye küçültülür (metni yine taranır).
  await collect('Ana ekran','body');
  await desk.evaluate(()=>document.getElementById('open-today').click());await settle();await collect('Bugün','#today');
  const tools=['open-tasks','open-works','open-guide','open-atlas','open-development','open-publication'];
  for(const id of tools){
   await closeDialog();await desk.evaluate(id=>document.getElementById(id).click(),id);await settle();
   const title=await desk.locator('#'+id).textContent();
   await collect(title.trim(),'#desk-dialog[open]');
   if(id==='open-works'){
    for(const name of info.works){
     const openWork=async()=>{await closeDialog();await desk.evaluate(()=>document.getElementById('open-works').click());await settle();
      await desk.getByRole('button',{name,exact:true}).first().click();await settle();};
     await openWork();await collect('Eser · '+name,'#desk-dialog[open]');
     for(const view of WORK_VIEWS){await openWork();const b=desk.locator('#desk-dialog[open] button').filter({hasText:view}).first();
      if(!(await b.count()))continue;await b.evaluate(x=>x.click());await settle();await collect('Eser · '+name+' · '+view,'#desk-dialog[open]');
     }
     for(const view of DIRECT_VIEWS){await closeDialog();
      await desk.evaluate(async([title,view])=>{const id=(await api('/api/eserler')).works.find(w=>w.title===title).id;
       await ({Rutinler:()=>showStudioRoutines(id),Kampanyalar:()=>showCampaigns({work:id}),Performans:()=>showWorkAnalysis(id),Muhasebe:()=>showWorkLedger(id)})[view]();},[name,view]);
      await settle();await collect('Eser · '+name+' · '+view,'#desk-dialog[open]');
      if(view==='Rutinler')assert.match(await visibleText('#desk-dialog[open]'),/Günlük özet · Kuyrukta[\s\S]*Son başvuru hatırlatması · Kuyrukta|Son başvuru hatırlatması · Kuyrukta[\s\S]*Günlük özet · Kuyrukta/);}
    }
   }
  }
  await closeDialog();
  const settingTools=['open-connections','open-google-reports','open-setup','open-management','open-weekly','open-bulletin'];
  for(const id of settingTools){
   await closeDialog();
   await settle();
   await collect('Ayarlar','#desk-settings');
   await desk.evaluate(id=>document.getElementById(id).click(),id);await settle();
   await collect((await desk.locator('#'+id).textContent()).trim(),'#desk-dialog[open]');
  }
  await closeDialog();
  // Meczup sohbeti (merkez düğüm).
  await desk.evaluate(()=>document.getElementById('graph-hub').click());await settle();await collect('Meczup sohbeti','#desk-dialog[open]');
  // Cihazda görülen cevap (fixture): iç anahtarlar sözcüğe, model kimliği adına döndü; anlam kayıp değil.
  assert.match(await visibleText('#desk-dialog[open]'),/meczup görevleri listesinde iki iş var; güncel kararlar da Pro ile \d{1,2} \S{3} \d{2}:\d{2} tarihinde okundu\./);
  await closeDialog();
  // Telefon: her sekme.
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.setDefaultTimeout(15000);
  phone.on('pageerror',error=>pageErrors.push('telefon: '+error.message));
  await phone.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  for(const tab of await phone.locator('[data-phone-tab]').evaluateAll(t=>t.map(x=>x.dataset.phoneTab))){
   await phone.locator(`[data-phone-tab="${tab}"]`).click();await phone.waitForTimeout(700);
   await phone.evaluate(()=>document.querySelectorAll('details:not([open])').forEach(d=>d.open=true));await phone.waitForTimeout(500);
   for(const f of scan(await phone.evaluate(()=>document.body.innerText)))findings.push({where:'Telefon · '+tab,...f});
  }
  const unique=[...new Map(findings.map(f=>[f.kind+'|'+f.match+'|'+f.where,f])).values()];
  if(REPORT){for(const f of unique)console.log(`[${f.where}] ${f.kind}: ${f.match}  ⟨${f.line}⟩`);console.log('toplam',unique.length);}
  else assert.deepEqual(unique.map(f=>`[${f.where}] ${f.kind}: ${f.match} ⟨${f.line}⟩`),[]);
  assert.deepEqual(pageErrors,[]);
  console.log('m9 ekran metni browser ok');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
