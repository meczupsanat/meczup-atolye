// M18-b: ajanın sahipten istediği malzeme Bugün'de "Onay bekliyor" altında görünür (sohbetteki sorunun aynısı);
// cevap kutusu + "Cevabı gönder" ile ajana gider, satır kalkar. Sohbette Meczup'un tek satırı.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import atolye,meczup_ihtiyac
from test_m18_ajan_ihtiyaci import OwnerNeed
f=OwnerNeed('test_parse');f.setUp()
run,model=f.start()
with atolye.database() as db:
  need=meczup_ihtiyac.items(db)[0]['id']
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'admin':f.fx.address,'token':atolye.TOKEN,'need':need}),flush=True)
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
  await desk.locator('#open-today').click();
  const row=desk.locator(`#today-grid li[data-key="ihtiyac:${info.need}"]`);
  await row.waitFor();
  const text=await row.textContent();
  assert.match(text,/Meczup soruyor/);
  assert.match(text,/Seslendirme için kendi ses kaydını ekler misin\?/);
  assert.match(text,/Senden istiyor · Sosyal Medya/);
  assert.doesNotMatch(text,/İHTİYAÇ/);
  assert.deepEqual(await row.locator('button:not(.today-item)').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Cevabı gönder','Hayır']);
  await row.getByRole('textbox',{name:'Cevabın'}).fill('Kayıt eserde: kayit.m4a');
  await row.getByRole('button',{name:'Cevabı gönder',exact:true}).click();
  await row.waitFor({state:'detached'});
  assert.deepEqual(pageErrors,[]);
  console.log('M18 ihtiyaç browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
