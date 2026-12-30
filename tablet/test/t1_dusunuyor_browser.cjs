// Tur 1, madde 2 (G2): cevap beklenirken "Düşünüyor…" görünür, ilk söz gelince yerini cevaba bırakır; hiçbir model cevap
// vermezse Meczup kendi cevaplar ve üst çubuktaki "Gemini bağlı" yeşil kalmaz.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_t1_sohbet_takilmasin import Duzen,HELIUM
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Duzen() as a:
    a.gemini.tepki=lambda model:(1.2,200)
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    sys.stdin.readline()
    a.gemini.tepki=lambda model:(8,200)
    print(json.dumps({'yavas':True}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 const lines=readline.createInterface({input:fixture.stdout});
 const next=()=>new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
  lines.once('line',l=>{clearTimeout(t);resolve(JSON.parse(l));});});
 try{
  const info=await next();
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.evaluate(()=>showMeczupChat('',true));
  const say=async text=>{await page.locator('[data-chat-input]').last().fill(text);await page.locator('.chat-send').last().click();};
  const waiting=page.locator('.meczup-dialogue-turn.is-meczup.is-pending');
  await page.locator('[data-chat-input]').waitFor();
  await say('Sence sabah erken kalkmak insana iyi gelir mi?');
  await waiting.filter({hasText:'Düşünüyor…'}).waitFor({timeout:1100});
  if(process.env.GORUNTU)await page.screenshot({path:process.env.GORUNTU+'/dusunuyor.png'});
  await page.locator('.meczup-dialogue-turn').filter({hasText:'Seni duydum'}).last().waitFor();
  await page.waitForFunction(()=>!document.querySelector('.meczup-dialogue-turn.is-pending'));
  assert.equal(await page.getByText('Düşünüyor…',{exact:true}).count(),0);
  assert.equal(await page.locator('#model-status').getAttribute('data-level'),'ok');
  const slow=next();fixture.stdin.write('\n');await slow;
  await say('Peki akşam geç yatmak nasıl bir alışkanlık sence?');
  await page.locator('.meczup-dialogue-turn').filter({hasText:'Model şu an cevap vermiyor'}).last().waitFor();
  await page.waitForFunction(()=>document.getElementById('model-status').dataset.level==='warn');
  assert.match(await page.locator('#model-status').textContent(),/Gemini cevap vermiyor/);
  if(process.env.GORUNTU)await page.screenshot({path:process.env.GORUNTU+'/cevap-yok.png'});
  assert.equal(await page.evaluate(()=>ekranMetni('Sohbet gemini-helium · yedek gemini-4-hydrogen')),'Sohbet Gemini Helium · yedek Gemini 4 Hydrogen');
  // Oda sohbeti de aynı şeyi söyler (eskiden model beklenirken "Gemini yanıtı bekleniyor…" ya da "Hafıza okunuyor…" yazıyordu).
  await page.evaluate(()=>showConversation('Redaktör','Redaktör'));
  await page.getByLabel('Mesaj',{exact:true}).fill('Bu yazının girişi sence nasıl olmalı?');
  await page.locator('.chat-panel:visible').filter({has:page.getByLabel('Mesaj',{exact:true})}).getByRole('button',{name:'Gönder',exact:true}).click();
  await page.waitForFunction(()=>[...document.querySelectorAll('.chat-status')].some(x=>x.textContent),null,{timeout:1100});
  assert.equal(await page.evaluate(()=>[...document.querySelectorAll('.chat-status')].map(x=>x.textContent).find(Boolean)),'Düşünüyor…');
  await page.waitForFunction(()=>![...document.querySelectorAll('.chat-status')].some(x=>x.textContent));
  assert.deepEqual(errors,[]);
  console.log('Tur 1: "Düşünüyor…" ve model hâli PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
