// M22: Meczup'un yazdığı kampanya sonucu Bugün'de "Onay bekliyor" altında; düzeltme kutusu isteğe bağlı,
// boşken "Onayla" sonucu esere bağlar ve kampanyayı kapatır. Kampanya kartında formlar yalnız "Elle seçenekler"de.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import atolye,kampanya_sonuc,meczup_ihtiyac
from test_m22_kampanya_sonucu import M22KampanyaSonucuTest,FakeYouTube
f=M22KampanyaSonucuTest('test_rules');f.setUp()
f.set_brief(metric='İzlenme',target='İlk 7 günde 1.000 izlenme')
f.publish(days_ago=9)
kampanya_sonuc.cycle(atolye.database,FakeYouTube())
need=f.items()[0]['id']
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'admin':f.oc.fx.address,'token':atolye.TOKEN,'need':need,'campaign':f.campaign}),flush=True)
 signal.pause()
finally:f.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const desk=await browser.newPage({viewport:{width:900,height:900}});desk.setDefaultTimeout(15000);
  const pageErrors=[];desk.on('pageerror',error=>pageErrors.push(error.message));
  await desk.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await desk.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await desk.goto(info.admin);
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  // Kampanya kartı: sonuç ve harcama formları ekranda açık durmaz, tek kapalı "Elle seçenekler" altında.
  await desk.evaluate(()=>showCampaigns());
  const card=desk.locator('.studio-record').filter({hasText:'Meczup sonucu yazdı, onayını bekliyor'});
  await card.waitFor();
  const elle=card.locator('details.elle-secenekler');
  assert.equal(await elle.count(),1);
  assert.equal(await elle.evaluate(d=>d.open),false);
  assert.equal(await card.getByRole('button',{name:'Sonucu esere bağla',exact:true}).isVisible(),false);
  assert.equal(await card.getByRole('button',{name:'Kaydı ekle',exact:true}).isVisible(),false);
  await desk.locator('#desk-close').click();
  await desk.locator('#open-today').click();
  const row=desk.locator(`#today-grid li[data-key="ihtiyac:${info.need}"]`);
  await row.waitFor();
  const text=await row.textContent();
  assert.match(text,/Meczup sonucu yazdı/);
  assert.match(text,/1\.500 izlenme/);
  assert.deepEqual(await row.locator('button:not(.today-item)').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Onayla','Hayır']);
  assert.equal(await row.getByRole('textbox',{name:'Düzeltmen (isteğe bağlı)'}).count(),1);
  await row.getByRole('button',{name:'Onayla',exact:true}).click();
  await row.waitFor({state:'detached'});
  const after=await desk.evaluate(async id=>(await api('/api/kampanya')).entries.find(e=>e.id===id),info.campaign);
  assert.equal(after.status,'Kapandı');
  assert.equal(after.learnings.length,1);
  assert.match(after.learnings[0].content.lesson,/Hipotez tuttu/);
  assert.deepEqual(pageErrors,[]);
  console.log('M22 kampanya sonucu browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
