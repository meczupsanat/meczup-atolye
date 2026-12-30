// Tur 6 (Ö3): oda, ajan, eser türü, Bugün ve Ayarlar işaretleri tabletin yazı tipine bağlı harf değil, çizgi simgedir; bir odadaki
// ajanların simgeleri birbirinden ayrılır. Dallardaki işaretler hiçbir ekran boyunda uzamaz, adların ve simgelerin üstüne binmez.
// Düğme yazılarında renkli yüz ve işaret (✅, ✕, 🎬) yoktur.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const WEB=path.resolve(__dirname,'../sunucu/web');
const harf=()=>{const kotu=[];const bak=(n,ad)=>{if(!n.querySelector('svg')||n.textContent.trim())kotu.push(ad+' "'+n.textContent.trim()+'"');};
 document.querySelectorAll('#graph-nodes .graph-icon,#graph-agents .graph-icon').forEach(n=>bak(n,n.parentElement.getAttribute('aria-label')));
 document.querySelectorAll('.rail-icon').forEach(n=>bak(n,n.closest('button').getAttribute('aria-label')));return kotu;};
const dallar=()=>{const k=x=>x.getBoundingClientRect(),g=k(document.getElementById('room-graph')),kusur=[];
 for(const t of document.querySelectorAll('#graph-links text')){const m=t.getScreenCTM(),oran=m.a/m.d;if(Math.abs(oran-1)>.08)kusur.push('uzayan işaret '+oran.toFixed(2));}
 const isaret=[...document.querySelectorAll('#graph-marks > :not([hidden])')],dugum=[...document.querySelectorAll('.graph-node')].flatMap(n=>[...n.querySelectorAll('.graph-icon,.graph-label,.graph-signature,.graph-badge')].map(x=>[n.getAttribute('aria-label'),k(x)]));
 const biner=(a,b)=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1;
 isaret.forEach((x,i)=>{const r=k(x),s=x.querySelector('svg');if(s&&Math.abs(k(s).width-k(s).height)>1)kusur.push('basık simge');
  if(r.left<g.left||r.right>g.right||r.top<g.top||r.bottom>g.bottom)kusur.push('haritadan taşan işaret');
  for(const [ad,d] of dugum)if(biner(r,d))kusur.push((x.textContent||'işaret')+' × '+ad);
  isaret.slice(i+1).forEach(y=>{if(biner(r,k(y)))kusur.push('üst üste iki işaret: '+x.textContent+JSON.stringify([r.left,r.top,r.right,r.bottom].map(Math.round))+y.textContent+JSON.stringify([k(y).left,k(y).top].map(Math.round))+' harita '+Math.round(g.width)+'×'+Math.round(g.height));});});
 return {kusur,sayi:isaret.length};};
(async()=>{
 const kusur=[];const bak=(tamam,soz)=>{console.log((tamam?'  tamam · ':'  KUSUR · ')+soz);if(!tamam)kusur.push(soz);};
 const renkli=[];
 for(const ad of fs.readdirSync(WEB).filter(f=>f.endsWith('.js')&&!f.startsWith('three')))
  fs.readFileSync(path.join(WEB,ad),'utf8').split('\n').forEach((s,i)=>{const m=s.match(/['"`][✅⏸✕↩▶⚡\u{1F300}-\u{1FAFF}]\uFE0F? ?[^'"`]*/u);if(m)renkli.push(`${ad}:${i+1} ${m[0]}`);});
 bak(!renkli.length,`düğme yazılarında renkli işaret: ${renkli.length}${renkli.length?' · '+renkli.slice(0,4).join(' · '):''}`);
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    for ad,tur in (('Fener','Kitap'),('Rüzgâr','Şarkı'),('Liman','Video'),('Göç','Araştırma'),('Pusula','Diğer')):a.eser(ad,tur)
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const errors=[];
  for(const [ad,w,h] of [['yatay',1280,800],['dikey',800,1280],['bölünmüş',640,800],['dar',600,960]]){
   const context=await browser.newContext({viewport:{width:w,height:h},reducedMotion:'reduce'}),page=await context.newPage();
   page.setDefaultTimeout(15000);page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.evaluate(()=>document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))));  // ilk kare çizilsin
   const yazi=await page.evaluate(harf),isaret=[];
   const ana=await page.evaluate(dallar);isaret.push(...ana.kusur.map(x=>'ana: '+x));
   for(const oda of await page.evaluate(()=>outerRooms)){
    await page.evaluate(o=>selectRoom(o),oda);await page.locator('#room-about .room-does').waitFor();await page.waitForTimeout(150);
    yazi.push(...await page.evaluate(harf));isaret.push(...(await page.evaluate(dallar)).kusur.map(x=>oda+': '+x));
    if(ad==='yatay')yazi.push(...await page.evaluate(o=>[...(ODA_SIMGE[o]?[]:[o]),...roomAgents(o).filter(x=>!SIMGE[AJAN_SIMGE[x]])].map(x=>x+' simgesiz'),oda));
    if(ad==='yatay'){const [ajan,ayri]=await page.evaluate(()=>{const s=[...document.querySelectorAll('#graph-agents .graph-icon')].map(n=>n.innerHTML);return [s.length,new Set(s).size];});
     if(ajan!==ayri)yazi.push(`${oda}: ${ajan} ajan, ${ayri} ayrı simge`);}
   }
   bak(!yazi.length,`${ad}: harf olarak duran simge ${yazi.length}${yazi.length?' · '+yazi.slice(0,5).join(' · '):''}`);
   bak(!isaret.length,`${ad}: dallarda uzayan ya da binen işaret ${isaret.length}${isaret.length?' · '+isaret.slice(0,5).join(' · '):''}`);
   if(ad==='yatay'){
    bak(ana.sayi>=25,`ana haritada dal işaretleri duruyor (${ana.sayi})`);
    // ekran dönünce ve bölününce işaretler yeni boya uyar
    await page.evaluate(()=>selectRoom('Meczup'));
    for(const [w2,h2] of [[800,1280],[700,560],[1280,800]]){await page.setViewportSize({width:w2,height:h2});await page.waitForTimeout(350);
     const d=await page.evaluate(dallar);bak(!d.kusur.length,`${w2}×${h2} boyuna dönünce: ${d.kusur.slice(0,3).join(' · ')||'temiz'}`);}
    bak((await page.evaluate(dallar)).sayi===ana.sayi,'eski boya dönünce işaretler geri geldi: '+ana.sayi+' → '+(await page.evaluate(dallar)).sayi);
    await page.locator('#open-works').click();await page.locator('.work-card').first().waitFor();
    const tur=await page.evaluate(()=>[...document.querySelectorAll('.work-card-cover')].map(n=>[n.textContent.trim(),n.innerHTML]));
    bak(tur.length===5&&tur.every(t=>!t[0]&&/<svg/.test(t[1]))&&new Set(tur.map(t=>t[1])).size===5,'beş eser türünün beş ayrı çizgi simgesi var');
   }
   if(process.env.GORUNTU){await page.evaluate(()=>{document.getElementById('desk-dialog').close();selectRoom('Meczup');});await page.waitForTimeout(400);await page.screenshot({path:`${process.env.GORUNTU}/t6-${w}x${h}.png`});
    await page.evaluate(()=>selectRoom('Redaktör'));await page.waitForTimeout(400);await page.screenshot({path:`${process.env.GORUNTU}/t6-${w}x${h}-yazi.png`});}
   await context.close();
  }
  assert.deepEqual(errors,[]);assert.deepEqual(kusur,[]);
  console.log('Tur 6: çizgi simgeler ve dal işaretleri PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
