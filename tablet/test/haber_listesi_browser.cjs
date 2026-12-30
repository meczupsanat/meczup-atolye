// Sahip haber okumaz (8 Aralık: yalnız sonuç). Taramanın seçtiği haber Bugün'de, Rutinler'de ve Gündem ve Fırsatlar'da başlık ya da sayı olarak
// dizilmez; sahibe yalnız dönüştüğü şey (kart, öneri, fırsat) gelir. Sahibin kendi eklediği kaynak yerinde durur.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import deneme_duzeni
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
deneme_duzeni.HABERLER[:]=['Köy okulunun kütüphanesi için 940 imza toplandı','Kıyı kasabasında eski iskele onarılıyor','Ünlü oyuncu yazlık evini sattı']
with Atolye(ag=True) as a:
    a.gemini.haber=lambda t:['is'] if 'Köy' in t else ['paylasim'] if 'iskele' in t else []
    a.api('/api/karakter-akisi',{'action':'radar_scan_now'})
    assert a.bekle(lambda:a.oku('SELECT COUNT(*) FROM source_events')[0][0]>=2),'haber kaydedilmedi'
    a.api('/api/rutin-islem',{'action':'manual_event','title':'Benim eklediğim kaynak','url':'https://example.org/benim','published':'','kind':'Editör önerisi','body':'Not.'})
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/','kaynak':[r[0] for r in a.oku('SELECT title FROM source_events')]}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),90000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  assert.equal(info.kaynak.length,3,'kayıtlar durur: '+info.kaynak);
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1176,height:754}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const sonuc={},temiz=(yer,yazi)=>{sonuc[yer]=[/yeni kaynak/.test(yazi)&&'sayı',/iskele onarılıyor/.test(yazi)&&'başlık'].filter(Boolean);};
  await page.locator('#open-today').click();await page.locator('.today-brief li').first().waitFor();
  temiz('Bugün',await page.locator('.today-brief').innerText());  // karta dönüşen haber kart olarak durur
  await page.evaluate(()=>showStudioRoutines());await page.locator('.rutin-listesi').waitFor();
  const rutin=await page.locator('#desk-content').innerText();temiz('Rutinler',rutin);
  await page.evaluate(()=>showRoomResource('analysis'));
  await page.waitForFunction(()=>!/Yükleniyor/.test(document.getElementById('resource-status').textContent));
  temiz('Gündem ve Fırsatlar',await page.locator('#room-resource').evaluate(n=>n.textContent));
  assert.deepEqual(sonuc,{'Bugün':[],'Rutinler':[],'Gündem ve Fırsatlar':[]});
  assert.match(rutin,/Diğer kaynaklar \(1\)/);  // yalnız sahibin eklediği
  assert.deepEqual(errors,[]);
  console.log('PASS haber_listesi');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
