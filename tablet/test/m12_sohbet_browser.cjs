// M12: sohbet — gönderince kutu hemen boşalır (mesaj hemen görünür), Meczup cevabı Markdown'la, "yarım kalan"
// tek satır (Yeniden dene / Bırak), telefonda dosya ekleme (sohbete tek tur düşer) ve ⚙ ayar katmanı.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from m12_fixture import seed
info=seed()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
print(json.dumps(info),flush=True)
signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),30000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(JSON.parse(l));});fixture.once('exit',c=>reject(Error(c+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:900}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.addInitScript(t=>sessionStorage.setItem('meczup-code',t),info.token);
  await page.goto(info.admin);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.evaluate(()=>showMeczupChat('',true));
  const input=page.locator('[data-chat-input]');await input.waitFor();
  // Markdown
  const md=page.locator('.meczup-md').filter({hasText:'birinci madde'});
  assert.equal(await md.locator('strong').first().textContent(),'Kalın');
  assert.equal(await md.locator('em').first().textContent(),'italik');
  assert.equal(await md.locator('code').first().textContent(),'kod');
  assert.equal(await md.locator('ul > li').count(),2);
  assert.equal(await md.locator('ol > li').count(),1);
  assert.equal(await md.locator('a').getAttribute('href'),'https://example.org/yol');
  assert.ok(!(await md.textContent()).includes('**'));
  // Yarım kalan tek satır (L20: sohbet penceresinde; kapalıyken alt satır haber verir)
  assert.match(await page.locator('#meczup-peek').textContent(),/yarım kalan istek var/);
  await page.locator('#meczup-peek').click();
  const line=page.locator('.chat-unresolved');
  assert.match(await line.textContent(),/Yarım kalan 1 istek · son: “Bölüm 2 için ne düşünüyorsun\?”/);
  assert.equal(await page.getByText('Bu isteğin durumunu kontrol et',{exact:true}).count(),0);
  await line.getByRole('button',{name:'Bırak',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('.chat-unresolved'));
  // Gönderince kutu hemen boşalır, mesaj hemen görünür (cevap gecikse de).
  await page.route('**/api/meczup-sohbet',async r=>{await new Promise(x=>setTimeout(x,1500));await r.continue();});
  await page.evaluate(()=>{const s=[...document.querySelectorAll('select')].find(x=>[...x.options].some(o=>o.value==='local'));s.value='local';s.dispatchEvent(new Event('change'));});
  await input.fill('Merhaba Meczup');
  await page.locator('.chat-send').click();
  await page.waitForFunction(()=>document.querySelector('[data-chat-input]').value==='',null,{timeout:800});
  await page.locator('.meczup-dialogue-turn.is-pending').filter({hasText:'Merhaba Meczup'}).waitFor({timeout:800});
  await page.waitForFunction(()=>!document.querySelector('.meczup-dialogue-turn.is-pending'));
  await page.locator('.meczup-dialogue-turn.is-user').filter({hasText:'Merhaba Meczup'}).waitFor();
  await page.unroute('**/api/meczup-sohbet');
  // Gönderilemezse mesaj kutuya geri döner.
  await page.route('**/api/meczup-sohbet',r=>r.fulfill({status:400,contentType:'application/json',body:JSON.stringify({error:'Deneme hatası'})}));
  await page.locator('[data-chat-input]').fill('Geri gelsin');
  await page.locator('.chat-send').click();
  await page.waitForFunction(()=>document.querySelector('[data-chat-input]').value==='Geri gelsin');
  assert.equal(await page.locator('.meczup-dialogue-turn.is-pending').count(),0);
  await page.unroute('**/api/meczup-sohbet');
  // Telefon: 📎 ile dosya eklenir; sohbete tek tur düşer. ⚙ ayar katmanı.
  const phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});phone.setDefaultTimeout(15000);
  phone.on('pageerror',e=>errors.push('telefon: '+e.message));
  await phone.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const clip=phone.getByRole('button',{name:'Dosya ekle',exact:true});await clip.waitFor();
  const [chooser]=await Promise.all([phone.waitForEvent('filechooser'),clip.click()]);
  await chooser.setFiles({name:'gufte-taslak.txt',mimeType:'text/plain',buffer:Buffer.from('Gölgenin içinde bir ses\n')});
  const turn=phone.locator('.meczup-dialogue-turn').filter({hasText:'📎 gufte-taslak.txt'});await turn.waitFor();
  // L6 (K7): sohbette eser konuşulmadıysa dosya son esere sessizce girmez; Meczup sorar, sahip eserin adını söyler.
  await phone.locator('.meczup-dialogue-turn').filter({hasText:'Eklediğin dosyayı hangi esere ekleyeyim?'}).last().waitFor();
  await phone.locator('#phone-chat-host textarea[data-chat-input]').fill('Eşik');
  await phone.getByRole('button',{name:'Gönder',exact:true}).click();
  await phone.locator('.meczup-dialogue-turn').filter({hasText:'eserine eklendi'}).last().waitFor();
  await phone.locator('summary[aria-label="Sohbet ayarları"]').click();
  const box=await phone.locator('.chat-settings-body').boundingBox();const entry=await phone.locator('.chat-entry-row').boundingBox();
  assert.ok(box.y+box.height<=entry.y+1,'ayar katmanı yazma satırının üstünde');
  assert.deepEqual(errors,[]);
  console.log('m12 sohbet browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exit(1);});
