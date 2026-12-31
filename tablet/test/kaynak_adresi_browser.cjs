// ADR-070: bulunan kaynağın uzun adresi yazılmaz, sitenin adı bağlantı olur; onay bekleyen Bugün'ün başındadır; Ayarlar açık oda sohbetinin üstünde açılır.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
URL='https://news.google.com/rss/articles/CBMi'+'Q'*220+'?oc=5'
with Atolye() as a:
    a.gemini.sohbet=lambda said:'Şunu buldum. Kaynak: '+URL+' ve https://ornek.org/kisa .'
    a.soyle('Bağlamalı nöbet haberini gördün mü?')
    w=a.eser('Deniz feneri')
    a.gemini.metin=lambda _:'Kıyıdaki fener her gece aynı saatte yanar ve kimse onu kimin yaktığını sormaz.\\n\\nKaynaklar: '+URL
    a.ver('Deniz feneri için kısa bir yazı yaz')
    a.api('/api/meczup-sohbet')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/','adres':URL}),flush=True)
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
  const shot=async ad=>process.env.SHOTS&&page.screenshot({path:path.join(process.env.SHOTS,ad+'.png')});
  await page.locator('#open-today').click();await page.locator('#today-grid [data-today-lane="approval"]').waitFor();
  const sira=await page.locator('#today-grid > *').evaluateAll(n=>n.map(x=>x.dataset.todayLane||x.className));
  assert.ok(sira.indexOf('approval')<=(sira.includes('today-brief')?sira.indexOf('today-brief'):99),sira.join());
  await page.locator('#open-today').click();await page.evaluate(()=>showMeczupChat());
  const log=page.locator('#desk-bottom .chat-transcript');await log.getByText(/Şunu buldum/).waitFor();
  assert.ok(!(await log.innerText()).includes('CBMi'),'uzun adres yazıyor');
  const bag=log.getByRole('link',{name:'Google Haberler'}).first();assert.equal(await bag.getAttribute('href'),info.adres);
  assert.match(await log.innerText(),/https:\/\/ornek\.org\/kisa/);assert.match(await log.innerText(),/Meczup · sonuç · Deniz fener/);
  assert.ok(!(await page.locator('#meczup-peek-text').textContent()).includes('CBMi'));await shot('kaynak');
  await page.evaluate(()=>chatWorkspace.meczupWindow(false));
  await page.locator('button[data-graph-room="Redaktör"]').click();await page.locator('#room-chat').click();
  await page.locator('.chat-frame:not(.is-docked) textarea[data-chat-input]').waitFor();
  await page.locator('#open-settings').click();await page.waitForTimeout(700);
  const ustte=await page.evaluate(()=>{const p=document.getElementById(document.getElementById('open-settings').getAttribute('aria-controls')),r=p.getBoundingClientRect();
   return [.2,.5,.8].every(y=>p.parentElement.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height*y)));});await shot('ayarlar');
  assert.ok(ustte,'oda sohbeti Ayarlar’ın üstünü kapatıyor');
  assert.deepEqual(errors,[]);console.log('PASS: kaynak adı kısa, onay başta, Ayarlar üstte.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
