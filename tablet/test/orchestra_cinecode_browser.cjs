// Real browser test: Rues orchestra 99% brake, Trend Radar pitch approval, Painted-Frame 2.5D + HTML preview, narrow layout.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_cinecode_and_mcp_production import CinecodeAndMcpProductionTests
import atolye,inspiration_atlas,workspace_tools as studio
fx=CinecodeAndMcpProductionTests('test_beat_grid_detects_bpm_bars_and_aligns_lyrics');fx.setUp()
with atolye.database() as db:
 inspiration_atlas.source(db,{'work':fx.work,'url':'https://example.org/t1','kind':'article','title':'Akustik siluet trendi','access_state':'user_excerpt','evidence':'Anadolu akustik vokal ve karanlik siluet klipler yukseliyor.'})
 inspiration_atlas.source(db,{'work':fx.work,'url':'https://example.org/t2','kind':'article','title':'Siluet anlatim ornegi','access_state':'user_excerpt','evidence':'Yuz gostermeyen siluet karakterler ve akustik piyano ilgisi artiyor.'})
 pub_id=studio.identifier();now=studio.stamp()
 db.execute("INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,created,approved,series,result,mode) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
  (pub_id,'YouTube','Meczup Test Kanalı','Eşik Özel','Açıklama',fx.work,None,now,'Özel video yüklendi',now,now,None,'https://www.youtube.com/watch?v=vidUi083Tst','youtube_private'))
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'wav':fx.wav,'frame1':fx.frame1,'frame2':fx.frame2,'pub':pub_id}),flush=True)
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

  // 0. MatePad real-device UX regressions: full-height stage, floating tools menu, clean left rail, compact docked chat without keyboard steal, no Fed button in Tasarı
  await page.waitForSelector('.chat-frame.is-docked');
  const activeTag=await page.evaluate(()=>document.activeElement?.tagName||'');
  assert.notEqual(activeTag,'TEXTAREA');
  assert.equal(await page.locator('#personal-home').isVisible(),false);
  assert.equal(await page.locator('#desk-dock #start-personal-work').isVisible(),true);
  const beforeGraph=await page.locator('#room-graph').boundingBox();
  assert.ok(beforeGraph&&beforeGraph.height>=450,JSON.stringify(beforeGraph));
  await page.getByText('Çalışma araçları',{exact:true}).click();
  assert.equal(await page.locator('#open-atlas').isVisible(),true);
  assert.equal(await page.locator('#open-routines').isVisible(),true);
  assert.equal(await page.locator('#right-rail #open-formats').count(),1);  // M17: Ayarlar'da (L19: sağlayıcı formu yerine dosya biçimleri)
  const afterGraph=await page.locator('#room-graph').boundingBox();
  assert.ok(Math.abs(beforeGraph.y-afterGraph.y)<=1&&Math.abs(beforeGraph.height-afterGraph.height)<=1,JSON.stringify({beforeGraph,afterGraph}));
  await page.getByText('Çalışma araçları',{exact:true}).click();
  await page.locator('#open-today').click();
  await page.locator('#today-work').waitFor({state:'visible'});
  const selectBox=await page.locator('#today-work').boundingBox();
  assert.ok(selectBox&&selectBox.width>=130,JSON.stringify(selectBox));
  assert.equal(await page.locator('#today-project-center').count(),0);
  await page.locator('#today .today-brief').waitFor();  // özet yüklenmeden okunmasın (yük altında yarış)
  const todayText=await page.locator('#today').evaluate(el=>el.textContent||'');
  assert.equal(todayText.includes('İlk eserini aç'),false);
  // S12 (e): boş Bugün dört "0" yerine Meczup'un günlük özetini gösterir.
  assert.equal(todayText.includes('Meczup’un özeti'),true);
  await page.locator('#open-today').click();
  // Verify Meczup chat dock resizes freely past 300px without #desk-bottom clipping
  const dockHandle=page.getByRole('separator',{name:'Meczup sohbet alanının yüksekliği'});
  await dockHandle.focus();
  for(let i=0;i<6;i++) await page.keyboard.press('ArrowUp');
  const resizedDock=await page.locator('.chat-frame.is-docked').boundingBox();
  const bottomBox=await page.locator('#desk-bottom').boundingBox();
  assert.ok(resizedDock&&resizedDock.height>=300,JSON.stringify(resizedDock));
  assert.ok(bottomBox&&bottomBox.height>=resizedDock.height,JSON.stringify({resizedDock,bottomBox}));
  for(let i=0;i<6;i++) await page.keyboard.press('ArrowDown');

  // Verify workless room/agent chat opens cleanly without 'Bu odaya erişim verilmiş bir eser ekle' wall.
  // M17 (GEL-026-A2): ayrı "Görev ver" yok; tek kutu + köşede model ("Otomatik").
  await page.evaluate(()=>showConversation('Tasarı','Proje Yürütücüsü',''));
  const agentDialog=page.getByRole('dialog',{name:'Proje Yürütücüsü sohbeti',exact:true});
  await agentDialog.waitFor();
  assert.equal(await agentDialog.getByRole('button',{name:'Görev ver',exact:true}).count(),0);
  assert.equal(await agentDialog.getByLabel('Mesaj',{exact:true}).isVisible(),true);
  await agentDialog.getByRole('button',{name:'Proje Yürütücüsü sohbetini kapat',exact:true}).click();

  await page.evaluate(work=>showConversation('Tasarı','',work),info.work);
  const tasariDialog=page.getByRole('dialog',{name:'Tasarı Odası sohbeti',exact:true});
  await tasariDialog.waitFor();
  const tasariText=await tasariDialog.evaluate(el=>el.textContent||'');
  assert.equal(tasariText.includes('Fed kaynak takibi'),false);
  assert.equal(tasariText.includes('Fed duyurularını getir'),false);
  assert.equal(tasariText.includes('Otomatik piyasa ve makro takibi'),false);
  await tasariDialog.getByRole('button',{name:'@Araştırmacı',exact:true}).click();
  assert.ok((await tasariDialog.getByLabel('Mesaj',{exact:true}).inputValue()).includes('@Araştırmacı'));
  await tasariDialog.getByRole('button',{name:'Tasarı Odası sohbetini kapat',exact:true}).click();
  await page.evaluate(work=>showConversation('finance','',work),info.work);
  const financeDialog=page.getByRole('dialog',{name:'Finans sohbeti',exact:true});
  await financeDialog.waitFor();
  const financeText=await financeDialog.evaluate(el=>el.textContent||'');
  assert.equal(financeText.includes('Otomatik piyasa ve makro takibi'),true);
  assert.equal(financeText.includes('Fed duyurularını getir'),false);
  await financeDialog.getByRole('button',{name:'Finans sohbetini kapat',exact:true}).click();

  // S12 (b): Meczup sohbetinde yalnız "Dosya ekle" ve "Gönder"; niyeti Meczup anlar.
  const meczupDlg=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await meczupDlg.getByRole('button',{name:'Gönder',exact:true}).waitFor();
  for(const old of ['Meczup yönetsin','Çok odalı plan','Talimata çevir','🚀 Talimatı başlat','Canlı AI kapalı · Gemini bağla'])
    assert.equal(await meczupDlg.getByRole('button',{name:old,exact:true}).count(),0,old);
  // S12 (c): model durumu üst çubukta, anlaşılır dille.
  assert.match(await page.locator('#model-status').textContent(),/Model bağlı değil/);
  // L6 (K7): sohbetteki "Dosya ekle" tablette de dosyayı sohbete ekler; ayrı "dosya bırak" penceresi açılmaz.
  const [chooser]=await Promise.all([page.waitForEvent('filechooser'),
    meczupDlg.getByRole('button',{name:'Dosya ekle',exact:true}).click()]);
  assert.equal(chooser.isMultiple(),true);
  assert.equal(await page.getByRole('heading',{name:'Meczup’a dosya bırak',exact:true}).count(),0);
  // Eski düğmelerin açtığı ekranlar masadan erişilebilir kalır.
  await page.locator('#start-personal-work').click();
  await page.getByRole('heading',{name:'Meczup · Birlikte çalışalım',exact:true}).waitFor();
  await page.locator('#desk-close').click();
  // M3-soru (1): eski elle plan ekranı (Meczup Planı) kalktı; masada girişi yok.
  assert.equal(await page.locator('#open-meczup-plan').count(),0);

  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();
  await page.getByRole('button',{name:'Meczup’la bu eseri yönet',exact:true}).waitFor();
  await page.locator('details[data-work-other] > summary').click();
  await page.getByText(/Gelişmiş \/ Manuel araçlar/).waitFor();
  const section=page.locator('[data-episode]');await section.locator(':scope > summary').click();

  // 1. Smart Next Step card + Quick-jump pill -> Orchestra 99% free-tier limit UI + one-click DEVIR handoff
  await section.locator('.next-step-card').waitFor();
  await section.locator('.quick-pills').getByRole('button',{name:'Orkestra & DEVIR',exact:true}).click();
  // M3b-5b: %99 freni genel ayar; elle sınır Ayarlar → Kurallar ve kurulum'da (m3b_kurulum_browser). Bölüm ekranında yalnız durum.
  await page.evaluate(()=>api('/api/orkestra-islem',{action:'free_limit',resource:'gemini_free',label:'Gemini Ücretsiz',limit_units:100,used_units:0}));
  await section.getByRole('button',{name:'Orkestra & DEVIR',exact:true}).click();
  await section.getByText('Ücretsiz kaynak %99 freni',{exact:true}).click();
  await section.getByText(/Gemini Ücretsiz.*0\/99/).waitFor();
  assert.equal(await section.getByRole('button',{name:'Ücretsiz %99 sınırını kaydet',exact:true}).count(),0);
  await section.getByText(/Kurallar ve kurulum/).first().waitFor();
  // S14: otomatik orkestra kayıtları panelde yalnız inceleme için görünür.
  await section.getByText(/^Otomatik orkestra kayıtları \(\d+\)$/).waitFor();
  // M17: elle "şimdi yenile" yok; bölüm açılınca güncel özet kendiliğinden gelir.
  const devirResp=page.waitForResponse(r=>r.url().includes('/api/devir-ozeti'));
  await section.getByText('Kısa devir özeti (DEVİR)',{exact:true}).click();
  assert.equal((await devirResp).status(),200);
  assert.equal(await section.getByRole('button',{name:'Devir özetini şimdi yenile',exact:true}).count(),0);
  await section.getByText(/DEVİR ÖZETİ · Eşik/).waitFor();

  // 2. Trend Radar synthesize -> explicit owner approval -> real job
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('trend_radar');
  const synth=page.waitForResponse(r=>r.url().endsWith('/api/trend-radar-islem')&&r.request().postDataJSON().action==='synthesize');
  await section.getByRole('button',{name:'Kaynaklardan trend ve proje önerisi üret',exact:true}).click();
  assert.equal((await synth).status(),200);
  const pitchSummary=section.locator('details > summary').filter({hasText:/Trend önerisi:.*Bekliyor/}).first();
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
  // M17-c2: tarz onayıyla 2.5D önizleme kendiliğinden üretilir; elle "üret" düğmesi yok.
  assert.equal(await section.getByRole('button',{name:'2.5D HTML önizleme üret (sıfır kredi)',exact:true}).count(),0);
  await section.getByRole('button',{name:'2.5D HTML önizlemeyi indir',exact:true}).waitFor();
  const downloaded=page.waitForEvent('download');
  await section.getByRole('button',{name:'2.5D HTML önizlemeyi indir',exact:true}).click();
  const htmlText=fs.readFileSync(await (await downloaded).path(),'utf8');
  assert.ok(htmlText.includes('<canvas id="stage"'));
  assert.ok(htmlText.includes('data:image/png;base64,'));
  await section.getByRole('button',{name:'Burada oynat (2.5D)',exact:true}).click();
  const frame=section.frameLocator('iframe[sandbox="allow-scripts"]');
  await frame.locator('#stage').waitFor();
  await section.getByRole('button',{name:'Önizlemeyi kapat',exact:true}).click();

  // 4. Growth pane: cross-work series, multi-platform metrics (veri yok honesty), interactive YouTube Extras UI
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('growth');
  await section.getByText(/Eser serisi ve çapraz bölüm öğrenmesi/).click();
  await section.getByLabel('Yeni seri adı',{exact:true}).fill('Eşik Serisi');
  const linked=page.waitForResponse(r=>r.url().endsWith('/api/seri-buyume-islem')&&r.request().postDataJSON().action==='link_series');
  await section.getByRole('button',{name:'Seri oluştur ve eseri bağla',exact:true}).click();
  assert.equal((await linked).status(),200);
  // M21-c: elle ölçüm formu yok; ölçümü Atölye bağlı hesaptan kendisi yazar (aynı kayıt). Kayıt arka planda düşer, liste gösterir.
  await section.getByText(/Çoklu platform ölçümleri/).click();
  assert.equal(await section.getByRole('button',{name:'Ölçüm kaydı ekle',exact:true}).count(),0);
  await page.evaluate(work=>api('/api/seri-buyume-islem',{action:'record_metrics',work,platform:'Instagram',account:'@meczupsanat',
   post_ref:'https://www.instagram.com/reel/AbCdEf123/',period_days:7,views:840,likes:null}),info.work);
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('trend_radar');
  await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption('growth');
  await section.getByText(/Çoklu platform ölçümleri \(1\)/).click();
  await section.getByText(/Instagram.*840.*veri yok/).waitFor();

  // 4b. Interactive YouTube Extras UI (auto-populated private video -> preview publishAt & thumbnail/playlist)
  await section.getByText(/YouTube zamanlı yayın \(publishAt\), kapak\/seri/).click();
  // M17-c2: bölüm açılınca zamanlı yayın önizlemesi kendisi gelir.
  const prevSched=page.waitForResponse(r=>r.url().endsWith('/api/youtube-ek-islem')&&r.request().postDataJSON().action==='preview_schedule');
  await section.getByText('Zamanlı yayın ayarla (publishAt)',{exact:true}).click();
  assert.equal((await prevSched).status(),200);
  await section.getByText(/vidUi083Tst.*publishAt/).waitFor();
  await section.getByText('Kapak görseli (≤2 MB) ve seri oynatma listesi (PL...)',{exact:true}).click();
  // M17-c2: seçim bitince kapak / seri önizlemesi kendisi gelir (son seçimin önizlemesi beklenir).
  const prevExtras=page.waitForResponse(r=>r.url().endsWith('/api/youtube-ek-islem')&&r.request().postDataJSON().action==='preview_extras'&&r.request().postDataJSON().playlist_id==='PLMeczupEsikSeries01');
  await section.getByLabel('Küçük resim dosyası',{exact:true}).selectOption(info.frame1);
  await section.getByLabel('Oynatma listesi kimliği (PL...)',{exact:true}).fill('PLMeczupEsikSeries01');
  assert.equal((await prevExtras).status(),200);
  await section.getByText(/küçük resim.*oynatma listesi/i).waitFor();

  // 5. Narrow screen responsiveness check (390px)
  await page.setViewportSize({width:390,height:844});
  const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));
  assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  assert.deepEqual(errors,[]);
  await assertCleanScreen(page,'orchestra_cinecode · page');
  console.log('PASS: orchestra 99% brake, DEVIR handoff, trend radar, painted-frame Cinecode 2.5D, growth & interactive YouTube extras UI, and 390px narrow layout.');
 }finally{await browser?.close();fixture.kill('SIGTERM');lines.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
