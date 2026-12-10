// M4: S28 döngüsü kapandı. Bugün'ün başında "Bugünkü dokunuş N (dün M)"; kod gerektirmeyen otomasyon önerisi
// "Kararını bekleyenler" altında tek dokunuş (pencere açılmaz), uygulanınca özette Geri al / Tamam satırı.
// Bu cihazdaki ayar (bağlam önizlemesi) istemcide değişir, Geri al eski haline getirir; ayar telefonda önerilmez.
// Telefonda sunucu ayarı önerisi (rutin yorum) aynı kaynaktan kart olur; telefondan uygulanır.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_phone_deliveries import PhoneDeliveriesTest
import atolye, autonomy_policy, owner_actions
f=PhoneDeliveriesTest();f.setUp()
fx=f.fx
fx.api('/api/sahip-dokunusu',{'touches':[{'label':'Gemini’ye gönder','card':'baglam-onizleme','screen':'Bugün'}]*5})
with atolye.database() as db:
  autonomy_policy.update_policy(db,{'auto_reply_routine_comments':False})
  now=atolye.studio.stamp()
  for i in range(5):
    db.execute("INSERT INTO live_comments(id,platform,account_id,remote_comment_id,author,body,category,state,approved_by,"
               "created,updated,owner_reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
               (atolye.studio.identifier(),'YouTube','a','r'+str(i),'İzleyici','Harika olmuş','routine','replied','Sen',now,now,
                'Otomatik yorum yanıtı kapalı; sahip onayı bekleniyor.'))
  owner_actions.sweep(db)
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'phone':f.address,'admin':fx.address,'code':f.code,'token':atolye.TOKEN}),flush=True)
 signal.pause()
finally:f.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const desk=await browser.newPage({viewport:{width:1100,height:900}});desk.setDefaultTimeout(15000);
  const pageErrors=[];desk.on('pageerror',error=>pageErrors.push(error.message));
  await desk.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await desk.addInitScript(()=>{window.confirm=()=>{throw new Error('window.confirm çağrıldı');};});
  await desk.addInitScript(token=>{sessionStorage.setItem('meczup-code',token);
    if(!sessionStorage.getItem('m4-pref')){localStorage.setItem('meczup-ayar-baglam-onizle','1');sessionStorage.setItem('m4-pref','1');}},info.token);
  await desk.goto(info.admin);
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await desk.locator('#open-today').click();
  // Bugün'ün başı: dokunuş satırı (gezinme sayılmaz; fixture 5 önizleme onayı yazdı).
  const firstLine=desk.locator('.today-brief li').first();
  await firstLine.waitFor();
  assert.match(await firstLine.textContent(),/^Bugünkü dokunuş \d+ \(dün 0\)\.$/);
  const lane=desk.locator('#today-grid [data-today-lane="approval"]');
  const preview=lane.locator('li').filter({hasText:'bağlam önizlemesi kalksın mı?'});
  await preview.waitFor();
  assert.match(await preview.textContent(),/Otomasyon önerisi/);
  assert.match(await preview.textContent(),/Son 7 günde 5 kez önizlemeyi görüp “gönder” dedin/);
  assert.doesNotMatch(await preview.textContent(),/baglam|onizle|oto:|[0-9a-f]{32}/);
  assert.deepEqual(await preview.locator('button:not(.today-item)').evaluateAll(b=>b.map(x=>x.textContent.trim())),
    ['Önizleme kalksın','Hayır']);
  await preview.locator('button.today-item').click();
  assert.equal(await desk.locator('#desk-dialog[open]').count(),0);
  await preview.getByRole('button',{name:'Önizleme kalksın',exact:true}).click();
  await preview.waitFor({state:'detached'});
  assert.equal(await desk.evaluate(()=>localStorage.getItem('meczup-ayar-baglam-onizle')),'0');
  const applied=desk.locator('.today-brief li').filter({hasText:'Sohbette bağlam önizlemesi kalktı'});
  await applied.waitFor();
  await applied.getByRole('button',{name:'Geri al',exact:true}).click();
  await applied.waitFor({state:'detached'});
  await waitForPageState(desk,()=>localStorage.getItem('meczup-ayar-baglam-onizle')==='1');
  await desk.waitForFunction(()=>/Geri alındı: sohbette bağlam önizlemesi yine açık/.test(document.getElementById('notice').textContent));
  // Telefon: aynı kaynak; cihaz ayarı önerisi yok, rutin yorum önerisi kart; telefondan uygulanır.
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.setDefaultTimeout(15000);
  phone.on('pageerror',error=>pageErrors.push('telefon: '+error.message));
  await phone.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await phone.locator('[data-phone-tab="approvals"]').click();
  const card=phone.locator('[data-phone-card^="oto:"]');
  await card.waitFor();
  assert.equal(await card.count(),1);
  assert.match(await card.locator('summary').textContent(),/Rutin yorum yanıtlarını Meczup versin mi\?.*Otomasyon önerisi/);
  await card.locator('summary').click();
  await card.locator('.phone-approval-body').waitFor();
  assert.match(await card.textContent(),/Son 7 günde 5 rutin yanıtı sen onayladın/);
  await card.getByRole('button',{name:'Meczup yanıtlasın',exact:true}).click();
  await card.waitFor({state:'detached'});
  const rules=await desk.evaluate(()=>api('/api/otonomi-kurallari'));
  assert.equal(rules.policy.auto_reply_routine_comments,true);
  assert.deepEqual(pageErrors,[]);
  console.log('M4 dokunuş döngüsü browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
