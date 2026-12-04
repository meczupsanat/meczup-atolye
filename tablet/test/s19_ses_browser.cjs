// S19: sesle talimat — tablette Android ses tanıma köprüsü (AtolyeVoice), telefonda tarayıcının ses tanıması.
// Söylenen metin yazma satırına düşer (gönderen sahip); köprü/tanıma yoksa düğme hiç görünmez.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_phone_deliveries import PhoneDeliveriesTest
import atolye
atolye.kick_suno=lambda:None
f=PhoneDeliveriesTest('test_paired_phone_reviews_exact_audio_version_delivery_and_subtitle_files_only');f.setUp()
atolye.API_KEY=''
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'phone':f.address,'admin':f.fx.address,'code':f.code,'token':atolye.TOKEN}),flush=True)
 signal.pause()
finally:f.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const errors=[];
  const local=page=>page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  // 1) Tablet (masa): köprü yokken düğme yok.
  let desk=await browser.newPage({viewport:{width:1280,height:800}});desk.on('pageerror',e=>errors.push(e.message));await local(desk);
  await desk.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  await desk.goto(info.admin);
  const chat=desk.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await chat.getByRole('button',{name:'Gönder',exact:true}).waitFor();
  assert.equal(await chat.getByRole('button',{name:'Sesle söyle'}).count(),0);
  await desk.close();
  // 2) Tablet köprüsü (Android RecognizerIntent taklidi): metin yazma satırına düşer, gönderilmez.
  desk=await browser.newPage({viewport:{width:1280,height:800}});desk.on('pageerror',e=>errors.push(e.message));await local(desk);
  await desk.addInitScript(token=>{
   sessionStorage.setItem('meczup-code',token);
   window.voiceCalls=[];
   window.AtolyeVoice={postMessage(m){window.voiceCalls.push(m);setTimeout(()=>this.onmessage({data:JSON.stringify({text:'Eşik için kapak hazırla'})}),30);}};
  },info.token);
  await desk.goto(info.admin);
  const chat2=desk.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  const mic=chat2.getByRole('button',{name:'Sesle söyle'});await mic.waitFor();
  assert.ok((await mic.boundingBox()).height>=48);
  const box=chat2.locator('textarea[data-chat-input]');
  await box.fill('Not:');
  await mic.click();
  await desk.waitForFunction(()=>document.querySelector('textarea[data-chat-input]').value==='Not: Eşik için kapak hazırla');
  assert.deepEqual(await desk.evaluate(()=>window.voiceCalls),['listen']);
  assert.equal(await chat2.locator('.meczup-dialogue-turn.is-user').count(),0,'ses metni kendiliğinden gönderilmez');
  // Köprü hata dönerse tek satır uyarı.
  await desk.evaluate(()=>{window.AtolyeVoice.postMessage=function(){setTimeout(()=>this.onmessage({data:JSON.stringify({error:'Bu cihazda ses tanıma bulunamadı; klavyenin mikrofonunu kullanabilirsin.'})}),30);};});
  await mic.click();
  await desk.getByText('Bu cihazda ses tanıma bulunamadı; klavyenin mikrofonunu kullanabilirsin.').waitFor();
  // 3) Telefon: tarayıcının ses tanıması (127.0.0.1 güvenli bağlam) — taklit tanıyıcı.
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.on('pageerror',e=>errors.push(e.message));await local(phone);
  await phone.addInitScript(()=>{
   window.webkitSpeechRecognition=class{start(){window.speechLang=this.lang;setTimeout(()=>{this.onresult?.({results:[[{transcript:'Tecrit için açıklama yaz'}]]});this.onend?.();},30);}stop(){this.onend?.();}};
   window.SpeechRecognition=window.webkitSpeechRecognition;
  });
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const pmic=phone.locator('#phone-chat-host').getByRole('button',{name:'Sesle söyle'});await pmic.waitFor();
  await pmic.click();
  await phone.waitForFunction(()=>document.querySelector('#phone-chat-host textarea[data-chat-input]').value==='Tecrit için açıklama yaz');
  assert.equal(await phone.evaluate(()=>window.speechLang),'tr-TR');
  const small=await phone.evaluate(()=>[...document.querySelectorAll('#phone-chat-host .chat-entry-row > *')].filter(n=>n.getBoundingClientRect().height<47.5).map(n=>n.textContent));
  assert.deepEqual(small,[]);
  assert.equal(await phone.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(errors,[]);
  console.log('PASS: S19 — tablette köprüyle, telefonda tarayıcı tanımasıyla ses → yazma satırı (gönderilmez); köprü yoksa düğme yok; hata tek satır');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
