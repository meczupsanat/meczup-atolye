// ADR-069: oda sohbeti açıkken biten işin sonucu pencereye kendiliğinden düşer; sahip yazarken taslağı silinmez.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.gemini.metin=lambda _:'Kıyıdaki fener her gece aynı saatte yanar ve kimse onu kimin yaktığını sormaz.'
    a.gemini.delay=lambda p:4 if 'ajanısın' in p[:200] else 0
    a.eser('Deniz feneri')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),90000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1176,height:754}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('button[data-graph-room="Redaktör"]').click();await page.locator('#room-chat').click();
  const pencere=page.locator('.chat-frame:not(.is-docked)'),kutu=pencere.locator('textarea[data-chat-input]');await kutu.waitFor();
  await kutu.fill('Deniz feneri için kısa bir yazı yaz');await pencere.getByRole('button',{name:'Gönder',exact:true}).click();
  await pencere.locator('.chat-launch').first().waitFor();
  await kutu.fill('yarım kalan söz');  // yazarken sonuç gelir
  await page.waitForTimeout(16000);
  assert.equal(await kutu.inputValue(),'yarım kalan söz');
  await page.locator('#map-title').click();await kutu.evaluate(n=>n.blur());
  await pencere.locator('.chat-transcript').getByText('Kıyıdaki fener her gece aynı saatte yanar ve kimse onu kimin yaktığını sormaz.').first().waitFor({timeout:40000});
  assert.equal(await kutu.inputValue(),'yarım kalan söz');
  assert.equal(await page.locator('.chat-frame:not(.is-docked)').count(),1);
  assert.deepEqual(errors,[]);console.log('PASS: açık oda sohbetine sonuç kendiliğinden düştü, taslak durdu.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
