// 31 Aralık 2026 incelemesi. K5: onaylanan yazı eserinin sayfasında okunur. K7: takvimdeki paylaşım yok edilmez; "Onayı geri al" kartı metniyle
// sahibin onayına getirir. K8: sohbete eklenen görselin üzerindeki yazı sorulunca cevabı gelir, eser açılmaz.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye(sosyal=True) as a:
    a.hesap('x','threads')
    a.gemini.metin=lambda _:'Kuş evleri eski ustaların şehre bıraktığı en ince sözdür.'
    a.ver('Kuş evleri üzerine kısa bir yazı yaz')
    a.soyle('teşekkürler')
    a.gemini.metin=lambda _:'Yağmur camda söz arar.'
    a.api('/api/karakter-akisi',{'action':'generate','topic':'Yağmur','platforms':['X'],'use_ai':True})
    card=next(c for c in a.api('/api/karakter-akisi')['cards'] if c['topic']=='Yağmur')
    a.api('/api/karakter-akisi',{'action':'decide','id':card['id'],'decision':'approve','texts':{p['id']:p['body'] for p in card['posts']}})
    a.gemini.sohbet=lambda said:'Üzerinde “Merhaba Dünya” yazıyor.' if 'yazı' in said else 'Buradayım.'
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/','eser':a.oku('SELECT id FROM works')[0][0]}),flush=True)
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
  const shot=async name=>{if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'.png'});};

  await page.evaluate(id=>showProjectCenter(id),info.eser);await page.locator('[data-project]').waitFor();
  const eser=await page.locator('[data-project]').innerText();await shot('k5-eser');
  assert.match(eser,/şehre bıraktığı en ince sözdür/);
  assert.doesNotMatch(eser,/Henüz dosya yok/);

  await page.evaluate(()=>showPublication());
  const kayit=page.locator('.studio-record',{hasText:'Yağmur camda söz arar.'}).first();await kayit.waitFor();await shot('k7-takvim');
  assert.equal(await kayit.getByRole('button',{name:'İptal et'}).count(),0);
  await kayit.getByRole('button',{name:'Onayı geri al'}).click();
  await page.getByText(/metniyle birlikte onayına döndü/).first().waitFor();await shot('k7-geri');
  await page.locator('#open-today').click();await page.locator('#today-grid > *').first().waitFor();
  await page.getByText('Yağmur camda söz arar.').first().waitFor({state:'attached'});await shot('k7-bugun');

  await page.evaluate(()=>showMeczupChat());
  const kutu=page.locator('.chat-composer textarea');await kutu.waitFor();await kutu.fill('üzerindeki yazıyı yaz bana');
  await page.locator('.chat-composer input[type=file]').setInputFiles({name:'Ekran.png',mimeType:'image/png',buffer:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==','base64')});
  await page.locator('.chat-transcript').getByText('Üzerinde “Merhaba Dünya” yazıyor.').first().waitFor();await shot('k8-gorsel');
  const eserler=await page.evaluate(async()=>(await api('/api/eserler')).works.length);
  assert.equal(eserler,1);
  assert.deepEqual(errors,[]);
  console.log('PASS yazi_ve_takvim');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
