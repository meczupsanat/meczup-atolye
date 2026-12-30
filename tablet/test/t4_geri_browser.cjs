// Tur 4 (19): Android'in geri hareketi önce ekranda en üstte duranı kapatır; kapatacak bir şey kalmayınca false döner ve uygulama arkaya gider.
// Aynı deneme geri hareketinin yazılan sözü silmediğini ve onay sorusuna "evet" demediğini de sınar.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.eser('Fener Bekçisi')
    a.soyle('Merhaba Meczup')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  for(const [width,height] of [[1280,800],[800,1280]]){
   const context=await browser.newContext({viewport:{width,height},reducedMotion:'reduce'});const page=await context.newPage();page.setDefaultTimeout(15000);
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.locator('#chat-dock-slot textarea[data-chat-input]').waitFor();
   // Uygulamanın çağırdığı satırın aynısı (TabletActivity)
   const geri=()=>page.evaluate('!!(window.atolyeBack && window.atolyeBack())');
   const acik=s=>page.locator(s).evaluateAll(n=>n.some(x=>x.checkVisibility()));
   assert.equal(await geri(),false,'ana ekranda kapatacak bir şey yok');
   // pencere: içinden gidilen yerde önce geldiği pencereye döner, sonra kapanır
   await page.evaluate(()=>studioSection('Bağlantılar'));await page.evaluate(()=>studioSection('Google raporları'));
   assert.equal(await geri(),true,'pencere varken uygulama kapanıyor');
   assert.equal(await page.locator('.studio-back-btn').count(),0);assert.equal(await acik('#desk-dialog'),true);
   assert.equal(await geri(),true);assert.equal(await acik('#desk-dialog'),false);
   // üst üste iki pencere: en son öne gelen kapanır, altındaki durur
   await page.locator('#open-works').click();await page.getByRole('heading',{name:'Eserler',exact:true}).waitFor();
   await page.locator('#desk-close').click();
   await page.locator('#meczup-peek').click();await page.locator('#desk-bottom.is-open .chat-send').waitFor();
   await page.locator('#desk-bottom textarea[data-chat-input]').fill('yarım kalan söz');
   await page.evaluate(()=>openDesk(byId('queue'),'Görevler'));
   assert.equal(await geri(),true);assert.equal(await acik('#desk-dialog'),false);assert.equal(await acik('#desk-bottom.is-open'),true);
   await page.locator('#desk-bottom .chat-context-chip').click();
   assert.equal(await geri(),true);assert.equal(await page.locator('.chat-context-choice').count(),0);assert.equal(await acik('#desk-bottom.is-open'),true);
   assert.equal(await geri(),true);assert.equal(await acik('#desk-bottom.is-open'),false);
   assert.equal(await page.locator('#chat-dock-slot textarea[data-chat-input]').inputValue(),'yarım kalan söz');
   assert.equal(await geri(),false);
   // oda sohbeti, onay sorusu ("hayır" sayılır), telefon eşleştirme
   await page.evaluate(()=>showConversation('Redaktör','Redaktör'));await page.locator('.chat-frame:not(.is-docked) form.chat-composer').waitFor();
   await page.evaluate(()=>{window.cevap='yok';askInline('Silinsin mi?',document.querySelector('.chat-frame:not(.is-docked) .chat-send, .chat-frame:not(.is-docked) button[type=submit]')).then(v=>window.cevap=v);});
   assert.equal(await geri(),true);assert.equal(await page.evaluate(()=>window.cevap),false);assert.equal(await acik('.chat-frame:not(.is-docked)'),true);
   assert.equal(await geri(),true);assert.equal(await page.locator('.chat-frame:not(.is-docked)').count(),0);
   await page.evaluate(()=>document.getElementById('phone-pairing').showModal());
   assert.equal(await geri(),true);assert.equal(await acik('#phone-pairing'),false);
   // klip ekranı, Bugün ve Ayarlar, oda ve ajan
   await page.evaluate(()=>{const s=document.createElement('div');s.className='result-video-screen';const b=document.createElement('button');b.onclick=()=>s.remove();s.append(b);document.body.append(s);});
   assert.equal(await geri(),true);assert.equal(await page.locator('.result-video-screen').count(),0);
   for(const d of ['#open-today','#open-settings']){await page.locator(d).click();assert.equal(await geri(),true);assert.equal(await page.locator(d).getAttribute('aria-expanded'),'false');}
   await page.evaluate(()=>selectRoom('Tasarı'));await page.locator('.agent-object').first().click();await page.locator('#agent-detail').waitFor();
   assert.equal(await geri(),true);assert.equal(await acik('#agent-detail'),false);assert.equal(await page.evaluate(()=>selectedRoom),'Tasarı');
   assert.equal(await geri(),true);assert.equal(await page.evaluate(()=>selectedRoom),'Meczup');
   assert.equal(await geri(),false);
   // Ekran dönünce sayfa artık yeniden yüklenmez: açık pencereler yeni ölçüye kendileri sığar, yazılan söz durur.
   await page.evaluate(()=>showConversation('Redaktör','Redaktör'));await page.locator('.chat-frame:not(.is-docked) form.chat-composer').waitFor();
   await page.locator('.chat-frame:not(.is-docked) textarea[data-chat-input]').fill('dönünce kalsın');
   await page.evaluate(()=>chatWorkspace.meczupWindow(true));await page.evaluate(()=>openDesk(byId('queue'),'Görevler'));
   for(const [w,h] of [[height,width],[600,960],[width,height]]){
    await page.setViewportSize({width:w,height:h});await page.waitForTimeout(400);
    const tasan=await page.evaluate(()=>[...document.querySelectorAll('#desk-dialog[open],#desk-bottom.is-open,.chat-frame:not(.is-docked)')].filter(n=>{const r=n.getBoundingClientRect(),u=document.querySelector('header.top').getBoundingClientRect().bottom;
     return r.left<-1||r.right>innerWidth+1||r.top<u-1||r.bottom>innerHeight+1;}).map(n=>n.id||n.className));
    assert.deepEqual(tasan,[],`${width}→${w}: ekrana sığmayan pencere`);
   }
   assert.equal(await page.locator('.chat-frame:not(.is-docked) textarea[data-chat-input]').inputValue(),'dönünce kalsın');
   assert.deepEqual(errors,[]);await context.close();
  }
  console.log('Tur 4: geri hareketi en üsttekini kapatır, ana ekranda uygulamayı arkaya bırakır PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
