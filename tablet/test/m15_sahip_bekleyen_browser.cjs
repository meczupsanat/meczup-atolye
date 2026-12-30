// M15: sohbette sorulan "İş olarak başlatayım mı?" Bugün'de ("Onay bekliyor") ve telefonda Onay'da da görünür;
// hangi yerden cevaplanırsa sohbet satırı da kapanır. Android bildirimine dokununca (atolyeOpen) Bugün açılır ve
// ilgili satıra gidilir. Telefonda sekme başlığında bekleyen sayı.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_phone_deliveries import PhoneDeliveriesTest
import atolye
f=PhoneDeliveriesTest();f.setUp()
fx=f.fx
def ask(message):
  return fx.api('/api/meczup-sohbet',{'mode':'local','message':message,'include_shared':False,
    'include_plan_status':False,'auto_intent':True,'request_id':atolye.studio.identifier()})['id']
first=ask('Eşik için kısa bir tanıtım metni yazabilir misin?')
second=ask('Eşik için kısa bir özet yazabilir misin?')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'phone':f.address,'admin':fx.address,'code':f.code,'token':atolye.TOKEN,'first':first,'second':second}),flush=True)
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
  await desk.addInitScript(()=>{window.confirm=()=>{throw new Error('window.confirm çağrıldı');};});
  await desk.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await desk.goto(info.admin);
  await desk.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const chat=desk.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await desk.evaluate(()=>chatWorkspace.meczupWindow(true));  // L20: sohbet haritanın üstünde açılan pencere
  await chat.locator('.chat-launch.is-offered').nth(1).waitFor();
  // Bugün: "Onay bekliyor" altında soru satırı + Başlat / Sohbet olarak kalsın.
  await desk.locator('#open-today').click();
  const first=desk.locator(`#today-grid li[data-key="soru:${info.first}"]`);
  await first.waitFor();
  assert.match(await first.textContent(),/Sohbet sorusu/);
  assert.match(await first.textContent(),/Eşik için kısa bir tanıtım metni yazabilir misin\?/);
  assert.match(await first.textContent(),/İş olarak başlatayım mı\? · Meczup sohbeti/);
  assert.doesNotMatch(await first.textContent(),/\d{4}-\d{2}-\d{2}T/);
  assert.deepEqual(await first.locator('button:not(.today-item)').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Başlat','Sohbet olarak kalsın']);
  await first.getByRole('button',{name:'Sohbet olarak kalsın',exact:true}).click();
  await first.waitFor({state:'detached'});
  // Sohbet satırı kendiliğinden kapanır (aynı kayıt; sohbet değişiklik damgasıyla yenilenir).
  await chat.locator('.chat-launch.is-dismissed').waitFor({timeout:12000});
  assert.equal(await chat.locator('.chat-launch.is-offered').count(),1);
  // Bildirime dokunma: Bugün kapalıyken atolyeOpen satıra götürür.
  await desk.locator('#open-today').click();
  await desk.waitForFunction(()=>document.getElementById('open-today').getAttribute('aria-expanded')==='false');
  await desk.evaluate(key=>window.atolyeOpen('onay',key),'soru:'+info.second);
  const target=desk.locator(`#today-grid li.is-target[data-key="soru:${info.second}"]`);
  await target.waitFor();
  assert.ok(await target.isVisible());
  // Telefon: Onay'da aynı soru; sekme başlığında sayı; telefondan "Başlat" → masadaki sohbet satırı "İş başladı".
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.setDefaultTimeout(15000);
  phone.on('pageerror',error=>pageErrors.push('telefon: '+error.message));
  await phone.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await phone.waitForFunction(()=>/^\(1\) /.test(document.title));
  await phone.locator('[data-phone-tab="approvals"]').click();
  const card=phone.locator(`[data-phone-card="soru:${info.second}"]`);
  await card.waitFor();
  assert.match(await card.locator('summary').textContent(),/Meczup sohbeti → Sen.*Eşik için kısa bir özet yazabilir misin\?.*İş olarak başlatayım mı\?/);
  // Güvenli bağlantıda (burada 127.0.0.1; cihazda Tailscale HTTPS) tek satırlık bildirim izni teklifi; LAN http'de çıkmaz.
  assert.match(await phone.locator('#phone-notice-offer').textContent(),/haber vereyim mi\? Bildirimleri aç/);
  assert.equal(await phone.evaluate(()=>window.isSecureContext),true);
  await card.locator('summary').click();
  // L14 (Ö17): soru başlıkta yazar, açılan kartta ikinci kez yazılmaz.
  const body=await card.locator('.phone-approval-body').innerText();
  assert.ok(!body.includes('Eşik için kısa bir özet yazabilir misin?'),'soru iki kez: '+body);
  await card.getByRole('button',{name:'Başlat',exact:true}).click();
  await card.waitFor({state:'detached'});
  await phone.waitForFunction(()=>!/^\(\d+\) /.test(document.title));
  await chat.locator('.chat-launch.is-launched, .chat-launch.is-running').first().waitFor({timeout:12000});
  assert.equal(await chat.locator('.chat-launch.is-offered').count(),0);
  assert.deepEqual(pageErrors,[]);
  await assertCleanScreen(desk,'m15_sahip_bekleyen · desk');await assertCleanScreen(phone,'m15_sahip_bekleyen · phone');
  console.log('M15 sahibi bekleyenler browser: PASS');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
