// Real JPEG and PCM consent preview -> mocked external request -> truthful suggestion.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import base64,json,signal,sys,wave,io
sys.path[:0]=['test','sunucu']
from test_media_review import MediaReviewTests,GEMINI_CALL
import atolye,media_review
fx=MediaReviewTests();fx.setUp()
atolye.API_KEY='fixture-media-key'
atolye.gemini_model=lambda *a,**k:media_review.current_model()
atolye.gemini_request=fx.provider([])
atolye.ask_gemini=GEMINI_CALL
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'video':fx.video}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('media');
  await section.getByLabel('Kaynak medya dosyası',{exact:true}).selectOption(info.video);
  await section.getByLabel('Son zaman (0: ilk 30 saniyeye kadar)',{exact:true}).fill('2');
  await section.getByLabel('Kare aralığı (saniye)',{exact:true}).fill('1');
  await section.getByRole('button',{name:'Gerçek medya örneklerini ve maliyeti gör',exact:true}).click();
  await section.getByRole('button',{name:'Bu örneklerle uzman görüşünü al',exact:true}).waitFor();
  assert.equal(await section.locator('[data-media-frame]').count(),2);
  await page.waitForFunction(()=>[...document.querySelectorAll('[data-media-frame]')].every(node=>node.complete&&node.naturalWidth>0));
  assert.equal(await section.locator('audio').count(),1);
  await page.waitForFunction(()=>document.querySelector('[data-episode] audio')?.readyState>=1);
  assert.equal((await page.evaluate(work=>api(queryPath('/api/medya-denetimleri',{work})),info.work)).items.length,0);
  await section.getByRole('button',{name:'Bu örneklerle uzman görüşünü al',exact:true}).click();
  await section.getByText('Örnek kareler siyah, seçili ses dijital sessizlik içeriyor.',{exact:true}).waitFor();
  await section.getByText('Örneklenmiş aralık için model önerisi · insan kabulü ve yayın değildir.',{exact:true}).waitFor();
  const result=await page.evaluate(work=>api(queryPath('/api/medya-denetimleri',{work})),info.work);
  assert.equal(result.items.length,1);assert.equal(result.items[0].model_findings.findings.length,2);
  assert.equal(result.items[0].human_acceptance,'pending');assert.equal(result.items[0].publication,false);
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,0);
  await page.setViewportSize({width:390,height:844});const bounds=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));assert.ok(bounds.scroll<=bounds.width+3,JSON.stringify(bounds));
  assert.deepEqual(errors,[]);console.log('PASS: actual decoded frame/audio consent preview, no provider result before decision, budgeted mock transport with real bytes, timecoded suggestion and no human/publish claim.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
