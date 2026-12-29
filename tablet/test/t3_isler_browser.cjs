// Tur 3, 17 (G13): İşler penceresi üst çubukla aynı şeyi söyler: süren iş ve bekleyen onay ikisinde de aynı. Eskiden pencere yalnız eski
// görev listesini sayıyordu; sohbetten verilen iş sürerken "Henüz görev yok", iki kart beklerken "0 onay bekliyor" yazıyordu.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_yer_secimi as y
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye(ag=True,sosyal=True) as a:
    y.bagla(a,y.SOZLER)
    y.tara(a,y.TEK,y.BIRKAC)
    a.gemini.delay=lambda istem:90 if 'ajanısın' in istem[:200] else 0
    a.soyle('Kuş evleri üzerine kısa bir yazı yaz')
    assert a.bekle(lambda:a.api('/api/atolye')['liveStatus'].get('jobs') and any(j['active'] for j in a.api('/api/atolye')['agentJobs']),60)
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),100000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});fixture.once('exit',()=>reject(Error(stderr)));}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
  await page.goto(info.url);await page.waitForFunction(()=>/iş çalışıyor.*onay/.test(document.getElementById('atelier-live-status').textContent));
  await page.locator('#open-tasks').click();await page.locator('#queue').waitFor();
  if(process.env.GORUNTU)await page.screenshot({path:process.env.GORUNTU+'/t3-isler.png'});
  const ust=await page.locator('#atelier-live-status').textContent(),pencere=await page.locator('#queue').innerText();
  console.log('üst çubuk:',ust,'\nİşler penceresi:\n'+pencere);
  assert.match(pencere,new RegExp(ust.match(/(\d+) onay/)[1]+' onay bekliyor'));
  assert.match(pencere,/Kuş evleri/);assert.match(pencere,/Çalışıyor/);assert.doesNotMatch(pencere,/Henüz görev yok/);
  assert.match(pencere,/Bugün’de/);  // onaylar nerede
  await page.getByRole('button',{name:'Onaylar',exact:true}).click();
  assert.doesNotMatch(await page.locator('#queue').innerText(),/Kuş evleri/);
  await page.getByRole('button',{name:'Tümü',exact:true}).click();
  await page.locator('#queue .agent-job').filter({hasText:'Kuş evleri'}).first().click();  // iş kendi yerinde açılır
  await page.waitForFunction(()=>document.getElementById('queue').hidden||!document.getElementById('desk-dialog').open||document.querySelector('.chat-frame:not(.is-docked)')||document.querySelector('.desk-chat.is-open'));
  assert.deepEqual(errors,[]);
  console.log('Tur 3: İşler penceresi üst çubukla aynı PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
