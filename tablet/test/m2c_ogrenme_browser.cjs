// M2c: Bugün'de öğrenilmiş iniş tek satır + Geri al / Tamam; karakter önerisi tek satır + Ekle / Hayır;
// haftalık model çağrısı satırı. Ekranda model kimliği ya da iç anahtar yok.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,meczup_self,model_learning
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
with atolye.database() as db:
  for i in range(model_learning.DESCEND_AFTER):
    db.execute("INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
      ('r%d'%i,atolye.studio.stamp(),'run%d'%i,0,1,fx.work,'Kurgu','','denetim','review','gemini-4-hydrogen','standard',0,'approved','2026-12-05T10:0%d:00+00:00'%i))
    db.execute("INSERT INTO model_usage VALUES(?,?,?,?,?,?,?,?,?,?,?)",
      ('u%d'%i,'','','Sohbet','gemini-4-hydrogen','Tamamlandı',0,1,1,'',atolye.studio.stamp()))
  model_learning.evaluate(db,[('Kurgu','','denetim')])
  meczup_self.capture_character(db,'Karakter önerisi: Meczup acıyı süslemez, olduğu gibi söyler.',source='sohbet, 5 Ara 14:10')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  const brief=page.locator('#today-grid .today-brief');
  await brief.waitFor();
  const text=await brief.textContent();
  assert.doesNotMatch(text,/model çağrısı/);  // ADR-066: sayaç yalnız Gelişim'de
  assert.match(text,/Öğrendim: Görsel ve Kurgu denetimi son 5 işte hep "geçti" dedi, sen de onayladın; artık modelsiz, kural denetimiyle \(0 token\) yapılıyor\./);
  assert.match(text,/Karakterime ekleyeyim mi: “Meczup acıyı süslemez, olduğu gibi söyler\.” \(sohbet, 5 Ara 14:10\)/);
  assert.doesNotMatch(text,/gemini-|denetim:|baslik|learning/);
  const learned=brief.locator('li',{hasText:'Öğrendim:'});
  assert.deepEqual(await learned.locator('button').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Geri al','Tamam']);
  const character=brief.locator('li',{hasText:'Karakterime ekleyeyim mi'});
  assert.deepEqual(await character.locator('button').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Ekle','Hayır']);
  await learned.getByRole('button',{name:'Geri al',exact:true}).click();
  await learned.waitFor({state:'detached'});
  await character.getByRole('button',{name:'Ekle',exact:true}).click();
  await character.waitFor({state:'detached'});
  // Yeniden açınca ikisi de gelmez (geri alındı / eklendi).
  await page.locator('#open-today').click();await page.locator('#open-today').click();
  await brief.waitFor();
  const after=await page.locator('#today-grid .today-brief').textContent();
  assert.doesNotMatch(after,/Öğrendim:|Karakterime ekleyeyim mi/);
  assert.deepEqual(pageErrors,[]);
  console.log('M2c öğrenme browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
