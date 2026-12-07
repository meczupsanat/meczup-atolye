const {waitForPageState}=require('./browser_wait.cjs');
// Real work UI -> two language metadata -> source-bound package -> stale rejection.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');
const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_episode_package import EpisodePackageTests
import atolye
fx=EpisodePackageTests();fx.setUp()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.fx.address,'token':atolye.TOKEN,'work':fx.work,'caption':fx.caption}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1440,height:1000},acceptDownloads:true});page.setDefaultTimeout(12000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-works').click();await page.getByRole('button',{name:'Eşik',exact:true}).click();
  await page.locator('details[data-work-other] > summary').click();
  const section=page.locator('[data-episode]');
  async function openEditor(kind){
   if(!(await section.evaluate(node=>node.open)))await section.locator(':scope > summary').click();
   await section.getByLabel('Bölümde düzenlenecek alan',{exact:true}).selectOption(kind);
  }
  const settled=()=>page.waitForFunction(()=>document.querySelector('[data-episode] select')?.value==='');
  for(const tag of ['tr','en']){
   await openEditor('metadata');await section.getByLabel('Çıktının dili',{exact:true}).selectOption(tag);
   await section.getByLabel('Hedef dilde başlık',{exact:true}).fill(tag==='tr'?'Eşik':'Threshold');
   await section.getByLabel('Hedef dilde açıklama',{exact:true}).fill(tag==='tr'?'Kaynak dil açıklaması.':'English description.');
   await section.getByRole('button',{name:'Dil çıktısını kaydet',exact:true}).click();
   await settled();
   await waitForPageState(page,async({work,tag})=>(await api(queryPath('/api/bolum-paketi',{work}))).artifacts.some(row=>row.slot==='metadata:'+tag+':'),{work:info.work,tag});
   await openEditor('subtitle');await section.getByLabel('Çıktının dili',{exact:true}).selectOption(tag);
   await section.getByLabel('Bu dilin çıktı dosyası',{exact:true}).selectOption(info.caption);
   await section.getByRole('button',{name:'Dil çıktısını kaydet',exact:true}).click();
   await settled();
   await waitForPageState(page,async({work,tag})=>(await api(queryPath('/api/bolum-paketi',{work}))).artifacts.some(row=>row.slot==='subtitle:'+tag+':'),{work:info.work,tag});
  }
  await openEditor('review');
  // Every saved language artifact is independently reviewed through its own card.
  for(const slot of ['metadata:tr:','metadata:en:','subtitle:tr:','subtitle:en:']){
   await openEditor('review');
   const card=section.locator('details').filter({has:page.locator(':scope > summary',{hasText:slot+' · v1'})});
   await card.locator(':scope > summary').click();
   await card.getByLabel('İnceleyen',{exact:true}).fill('Sentetik insan incelemesi');
   await card.getByLabel('Anlam, şiirsel ton, özel adlar, okunabilirlik ve zamanlama incelemesi',{exact:true}).fill('Sentetik metin ve zamanlar kontrol edildi.');
   await card.getByRole('button',{name:'İnceleme kararını kaydet',exact:true}).click();
   await settled();
   await waitForPageState(page,async({work,slot})=>(await api(queryPath('/api/bolum-paketi',{work}))).artifacts.find(row=>row.slot===slot)?.state==='approved',{work:info.work,slot});
  }
  await openEditor('package');await section.getByRole('button',{name:'Dil paketini sabitle',exact:true}).click();  // M3b-4: tek dokunuş
  await settled();
  await waitForPageState(page,async work=>(await api(queryPath('/api/bolum-paketi',{work}))).packages.length===1,info.work);
  await openEditor('package');const downloadEvent=page.waitForEvent('download');
  await section.getByRole('button',{name:/Yerel paketi indir/}).click();
  const download=await downloadEvent;const bytes=fs.readFileSync(await download.path());assert.equal(bytes.subarray(0,2).toString(),'PK');
  for(const viewport of [{width:390,height:844},{width:1024,height:640}]){
   await page.setViewportSize(viewport);const box=await section.evaluate(node=>({width:node.getBoundingClientRect().width,scroll:node.scrollWidth}));
   assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
  }
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,0);
  await section.getByText('Bölümün kısa durumu ve kaynakları',{exact:true}).click();
  await section.getByText('Eser model bütçesi belirlenmedi.',{exact:true}).waitFor();
  await openEditor('diagnostics');
  const diagnosisEvent=page.waitForEvent('download');
  await section.getByText('Diğer · tanı dosyası',{exact:true}).click();
  await section.getByRole('button',{name:'Tanı dosyasını indir',exact:true}).click();
  const diagnosisDownload=await diagnosisEvent;const diagnosisText=fs.readFileSync(await diagnosisDownload.path(),'utf8');
  const expectedVersion=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../../project-state.json'),'utf8')).current.version;
  assert.equal(JSON.parse(diagnosisText).application.version,expectedVersion);assert.ok(!diagnosisText.includes(info.token));
  await openEditor('release');
  const packageId=(await page.evaluate(work=>api(queryPath('/api/bolum-paketi',{work})),info.work)).packages[0].id;
  await section.getByLabel('Yayınlanacak bölüm paketi',{exact:true}).selectOption(packageId);
  await section.locator('summary').filter({hasText:/^YouTube$/}).click();
  await section.getByLabel('YouTube bu karara dahil',{exact:true}).check();
  await section.getByLabel('YouTube hedef hesap',{exact:true}).fill('sentetik-kanal');
  await section.getByRole('button',{name:'Bölümün yayın hedeflerini birlikte önizle',exact:true}).click();
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).waitFor();
  assert.equal((await page.evaluate(()=>api('/api/yayin'))).entries.length,0);
  await section.getByRole('button',{name:'Listelenen yayın kapsamını tek kararla planla',exact:true}).click();
  await waitForPageState(page,async()=> (await api('/api/yayin')).entries[0]?.status==='Planlandı');
  const publication=(await page.evaluate(()=>api('/api/yayin'))).entries[0];
  assert.equal(publication.mode,'manual');assert.ok(publication.body.includes('[tr]')&&publication.body.includes('[en]'));
  if(process.env.MECZUP_082_ARTIFACT_DIR){fs.mkdirSync(process.env.MECZUP_082_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.MECZUP_082_ARTIFACT_DIR,'episode-package.png'),fullPage:true});}
  await assertCleanScreen(page,'episode_package · page');
  assert.deepEqual(errors,[]);console.log('PASS: real two-language work editor, independent artifact reviews, frozen local package and actual ZIP download, small/tablet layouts and exact bilingual manual release batch; no external provider calls.');
 }finally{await browser?.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
