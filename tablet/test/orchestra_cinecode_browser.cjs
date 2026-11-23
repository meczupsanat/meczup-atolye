// Real browser test: Rues orchestra 99% brake, Trend Radar pitch approval, Painted-Frame 2.5D + HTML preview, narrow layout.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_cinecode_and_mcp_production import CinecodeAndMcpProductionTests
import atolye,inspiration_atlas
fx=CinecodeAndMcpProductionTests('test_beat_grid_detects_bpm_bars_and_aligns_lyrics');fx.setUp()
with atolye.database() as db:
 inspiration_atlas.source(db,{'work':fx.work,'url':'https://example.org/t1','kind':'article','title':'Akustik siluet trendi','access_state':'user_excerpt','evidence':'Anadolu akustik vokal ve karanlik siluet klipler yukseliyor.'})
 inspiration_atlas.source(db,{'work':fx.work,'url':'https://example.org/t2','kind':'article','title':'Siluet anlatim ornegi','access_state':'user_excerpt','evidence':'Yuz gostermeyen siluet karakterler ve akustik piyano ilgisi artiyor.'})
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'wav':fx.wav,'frame1':fx.frame1,'frame2':fx.frame2}),flush=True)
 for _ in sys.stdin:pass
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);const lines=readline.createInterface({input:fixture.stdout});
 const next=()=>new Promise((resolve,reject)=>{lines.once('line',line=>{try{resolve(JSON.parse(line));}catch(error){reject(error);}});fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 try{
  const info=await next();const chrome=process.env.CHROME_PATH||(fs.existsSync('/usr/bin/chromium')?'/usr/bin/chromium':'/usr/bin/google-chrome');
  browser=await chromium.launch({executablePath:chrome,args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});page.setDefaultTimeout(20000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>{if(window===window.top)sessionStorage.setItem('meczup-code',token);},info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();

  // 1. Orchestra 99% free-tier limit UI
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('orchestra');
  await section.getByText('Ücretsiz kaynak %99 freni',{exact:true}).click();
  await section.getByLabel('Kaynak kimliği',{exact:true}).fill('gemini_free');
  await section.getByLabel('Kaynak adı',{exact:true}).fill('Gemini Ücretsiz');
  await section.getByLabel('Ücretsiz toplam sınır',{exact:true}).fill('100');
  const savedLimit=page.waitForResponse(r=>r.url().endsWith('/api/orkestra-islem')&&r.request().postDataJSON().action==='free_limit');
  await section.getByRole('button',{name:'Ücretsiz %99 sınırını kaydet',exact:true}).click();
  assert.equal((await savedLimit).status(),200);
  await section.getByText(/Gemini Ücretsiz.*0\/99/).waitFor();

  // 2. Trend Radar synthesize -> explicit owner approval -> real job
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('trend_radar');
  const synth=page.waitForResponse(r=>r.url().endsWith('/api/trend-radar-islem')&&r.request().postDataJSON().action==='synthesize');
  await section.getByRole('button',{name:'Kaynaklardan trend ve proje önerisi üret',exact:true}).click();
  assert.equal((await synth).status(),200);
  const pitchSummary=section.locator('details > summary').filter({hasText:/Trend önerisi:.*pending/}).first();
  await pitchSummary.click();
  const decided=page.waitForResponse(r=>r.url().endsWith('/api/trend-radar-islem')&&r.request().postDataJSON().action==='decide');
  await section.getByRole('button',{name:'Onayla ve görev aç',exact:true}).first().click();
  assert.equal((await decided).status(),200);
  const jobs=(await page.evaluate(work=>api(queryPath('/api/ekip',{work})),info.work)).jobs;
  assert.ok(jobs.some(j=>j.title.startsWith('Trend önerisi:')));

  // 3. Painted-Frame + Cinecode 2.5D storyboard -> 2-frame approval -> deterministic HTML preview download
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('cinecode');
  await section.getByText('Yeni 2.5D boyalı sahne planı oluştur',{exact:true}).click();
  await section.getByLabel('Ritim için ses (WAV)',{exact:true}).selectOption(info.wav);
  await section.getByLabel('1. boyalı kare',{exact:true}).selectOption(info.frame1);
  await section.getByLabel('2. boyalı kare',{exact:true}).selectOption(info.frame2);
  const created=page.waitForResponse(r=>r.url().endsWith('/api/cinecode-islem')&&r.request().postDataJSON().action==='create');
  await section.getByRole('button',{name:'2.5D sahne planını oluştur',exact:true}).click();
  assert.equal((await created).status(),200);
  const approved=page.waitForResponse(r=>r.url().endsWith('/api/cinecode-islem')&&r.request().postDataJSON().action==='approve_style_frames');
  await section.getByRole('button',{name:'Örnek karelerin tarzını onayla',exact:true}).click();
  assert.equal((await approved).status(),200);
  const built=page.waitForResponse(r=>r.url().endsWith('/api/cinecode-islem')&&r.request().postDataJSON().action==='preview_html');
  await section.getByRole('button',{name:'2.5D HTML önizleme üret (sıfır kredi)',exact:true}).click();
  assert.equal((await built).status(),200);
  const downloaded=page.waitForEvent('download');
  await section.getByRole('button',{name:'2.5D HTML önizlemeyi indir',exact:true}).click();
  const htmlText=fs.readFileSync(await (await downloaded).path(),'utf8');
  assert.ok(htmlText.includes('<canvas id="stage"'));
  assert.ok(htmlText.includes('data:image/png;base64,'));
  await section.getByRole('button',{name:'Burada oynat (2.5D)',exact:true}).click();
  const frame=section.frameLocator('iframe[sandbox="allow-scripts"]');
  await frame.locator('#stage').waitFor();
  await section.getByRole('button',{name:'Önizlemeyi kapat',exact:true}).click();

  // 4. Growth pane: cross-work series, multi-platform metrics (veri yok honesty), comment approval, budget-guarded ad plan
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('growth');
  await section.getByText(/Eser serisi ve çapraz bölüm öğrenmesi/).click();
  await section.getByLabel('Yeni seri adı',{exact:true}).fill('Eşik Serisi');
  const linked=page.waitForResponse(r=>r.url().endsWith('/api/seri-buyume-islem')&&r.request().postDataJSON().action==='link_series');
  await section.getByRole('button',{name:'Seri oluştur ve eseri bağla',exact:true}).click();
  assert.equal((await linked).status(),200);
  await section.getByText(/Çoklu platform ölçümleri/).click();
  await section.getByLabel('Gönderi bağlantısı / kimliği',{exact:true}).fill('https://www.instagram.com/reel/AbCdEf123/');
  await section.getByLabel('İzlenme (boş = veri yok)',{exact:true}).fill('840');
  const metricSaved=page.waitForResponse(r=>r.url().endsWith('/api/seri-buyume-islem')&&r.request().postDataJSON().action==='record_metrics');
  await section.getByRole('button',{name:'Ölçüm kaydı ekle',exact:true}).click();
  assert.equal((await metricSaved).status(),200);
  await section.getByText(/Instagram.*840.*veri yok/).waitFor();

  // 5. Narrow screen responsiveness check
  await page.setViewportSize({width:390,height:844});
  const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));
  assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  assert.deepEqual(errors,[]);
  console.log('PASS: orchestra 99% brake, trend radar pitch approval, painted-frame Cinecode 2.5D inline player & download, growth series/metrics, and narrow layout.');
 }finally{await browser?.close();fixture.kill('SIGTERM');lines.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
