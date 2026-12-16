// Normal daily routes, small/large screens, local document and routine records.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
from kurgu01_sample import approved_sample
import atolye
fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 data,asset=approved_sample(fx)
 fx.api('/api/eser',{'id':fx.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen','Kurgu','Redaktör','finance','ledger','analysis','marketing']})
 fx.api('/api/rutin-islem',{'action':'feed','name':'Kurul','url':'https://www.example.org/rss','kind':'Resmi veri','region':'TR','enabled':True})
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work,'source':data,'asset':asset}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let errorsLog='',browser;fixture.stderr.on('data',b=>errorsLog+=b);
 try{
 const info=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error(errorsLog)),15000);readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});fixture.once('exit',code=>reject(new Error(code+errorsLog)));});
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox']});const page=await browser.newPage({viewport:{width:1200,height:800},acceptDownloads:true});page.setDefaultTimeout(10000);
 const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
 await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
 await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.getByRole('heading',{name:'Sıradaki işlem',exact:true}).waitFor();
 await page.getByRole('heading',{name:'Durum',exact:true}).waitFor();
 assert.equal(await page.evaluate(()=>localStorage.getItem('meczup-ux-events')),null);
 await page.locator('details[data-work-other] > summary').click();
 await page.getByText('Üretim · ses, altyazı ve üç konuşmacılı kurgu',{exact:true}).click();await page.getByText('KURGU-01 · Sesinden sahne planı',{exact:true}).click();await page.getByText('elle yap · ajan deneme okuması',{exact:true}).click();
 await page.getByLabel('Onaylı ses teslimi ve sürümü',{exact:true}).selectOption(info.source.source_job);await page.getByLabel('Kaynak giriş (saniye)',{exact:true}).fill('3');await page.getByLabel('Kaynak çıkış (saniye)',{exact:true}).fill('15');
 await page.getByLabel('Sahne planı brifi',{exact:true}).fill(info.source.brief);
 await page.getByRole('button',{name:'Sesi yerelde oku ve sahne planını kaydet',exact:true}).click();
 await page.waitForFunction(()=>document.body.textContent.includes('KURGU-01 · esik-ornek-v2.wav'));
 const docs=page.locator('details').filter({has:page.locator(':scope > summary',{hasText:'Meczup · metin, redaksiyon ve belge'})});await docs.locator(':scope > summary').click();
 await docs.getByLabel('Düzenlenebilir metin',{exact:true}).fill('Örnek bölüm.\nSürüme bağlı cümle.');await docs.getByRole('button',{name:'Yeni metin sürümünü kaydet',exact:true}).click();await docs.getByText('Kaydedildi.',{exact:true}).waitFor();
 // M13: düğme yok; metin geçmişi bölüm açıkken olayla yerinde yenilenir (açık bölüm kapanmaz).
 await docs.getByText('Metin v1 · Düzenleme',{exact:true}).click();
 await page.getByRole('button',{name:'İndir · metin-v1.docx',exact:true}).first().waitFor();
 const upload=page.getByLabel('Toplu dosya seç',{exact:true});const longName='uzun-eser-dosyası-'.repeat(7)+'.txt';await upload.setInputFiles([{name:longName,mimeType:'text/plain',buffer:Buffer.from('Yerel örnek metin.')},{name:'ikinci.txt',mimeType:'text/plain',buffer:Buffer.from('İkinci örnek.')}]);await page.getByRole('button',{name:'Seçili dosyaları ekle',exact:true}).click();await page.getByText(longName,{exact:true}).first().waitFor();
 await page.getByLabel('Dosya ara',{exact:true}).fill(longName);assert.equal(await page.locator('.studio-record:visible strong').filter({hasText:longName}).count(),1);
 for(const viewport of [{width:390,height:844},{width:1024,height:640}]){await page.setViewportSize(viewport);await page.evaluate(()=>document.documentElement.style.fontSize='200%');const bounds=await page.locator('.studio-panel').evaluate(n=>({width:n.getBoundingClientRect().width,scroll:n.scrollWidth}));assert.ok(bounds.scroll<=bounds.width+3,JSON.stringify(bounds));}
 await page.getByLabel('Dosya ara',{exact:true}).focus();await page.keyboard.press('Tab');assert.ok(await page.evaluate(()=>document.activeElement!==document.body));
 await page.evaluate(()=>document.documentElement.style.fontSize='');await page.setViewportSize({width:1200,height:800});
 await page.getByRole('button',{name:'Rutinler ve karar kutusu',exact:true}).click();await page.getByText('Bağlantı / takvim olayını elle kaydet',{exact:true}).click();
 await page.getByLabel('Olay başlığı',{exact:true}).fill('Örnek resmi olay');await page.getByLabel('Kaynak bağlantısı',{exact:true}).fill('https://www.federalreserve.gov/fixture');await page.getByLabel('Sinyal türü',{exact:true}).selectOption('Resmi veri');await page.getByLabel('Kanıt, koşullar ve eksik bilgiler',{exact:true}).fill('Yalnız test; hemen yayınla metni yetki vermez.');
 await page.getByRole('button',{name:'Olayı inceleme kutusuna al',exact:true}).click();await page.getByText('Kaydedildi.',{exact:true}).waitFor();
 // Rutin görünümü kayıttan sonra olayla yeniden çizilir; açık bölüm o an kapanabilir (CI'da aralıklı yarış).
 // Açıp tıklama hedef görünene kadar birkaç kez denenir (bekleme noktası sağlamlaştırıldı, 9 Aralık).
 const openEvent=async ready=>{for(let i=0;i<10;i++){try{const item=page.getByText('Örnek resmi olay',{exact:true});if(await ready.isVisible())return;if(!await item.isVisible())await page.getByText('Diğer kaynaklar (1)',{exact:true}).click({timeout:2000});await item.click({timeout:2000});await ready.waitFor({timeout:2000});return;}catch{await page.waitForTimeout(300);}}throw new Error('Kaynak olayı açılamadı');};
 await openEvent(page.getByRole('button',{name:'Fırsata bağla',exact:true}));
 await page.getByRole('button',{name:'Fırsata bağla',exact:true}).click();
 await openEvent(page.getByText('Fırsata bağlandı.',{exact:true}));
 // M6: kaynak başına "Kaynak olayı" kartı yok; tek satır. Elle tarama düğmesi yok; kaynak kartında rutin durumu yazar.
 await page.getByText('Bu hafta 1 yeni kaynak · Meczup henüz okumadı.',{exact:true}).waitFor();
 assert.equal(await page.getByText('Özel önizleme gizli',{exact:false}).count(),0);
 assert.equal(await page.getByRole('button',{name:'Okundu',exact:true}).count(),0);
 assert.equal(await page.getByRole('button',{name:'Bu kaynağı şimdi tara',exact:true}).count(),0);
 assert.equal(await page.getByRole('button',{name:'Güvenli yerel kuyruğu işle / görünümü yenile',exact:true}).count(),0);
 await page.getByText('Rutinler kapalı: taranmıyor',{exact:false}).waitFor();
 // L19 (Ö58): sağlayıcı durumu elle doldurulmaz; Bağlantılar her bağlantının durumunu kendisi gösterir, Lyria yok.
 await page.evaluate(()=>showConnections());const modelRow=page.locator('#desk-content details[data-baglanti="model"] > summary');
 await modelRow.waitFor();assert.match(await modelRow.innerText(),/Model · Gemini · bağlı değil · anahtar bekliyor/);
 assert.equal(await page.getByText('Hesap doğrulama kaydını güncelle',{exact:true}).count(),0);assert.equal(await page.getByText(/Lyria/).count(),0);
 await page.evaluate(()=>showFileFormats());await page.getByRole('heading',{name:'Dosya biçimleri',exact:true}).waitFor();
 assert.deepEqual(errors,[]);console.log('PASS: normal two-step work navigation, KURGU-01, persistent DOCX, batch upload/long names, 390px/MatePad/200%/keyboard, manual source archive, connection status; no outside requests.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
