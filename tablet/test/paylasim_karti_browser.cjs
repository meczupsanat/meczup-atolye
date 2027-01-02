// ADR-041: haber başına tek paylaşım kartı. Masada ve telefonda: her platformun metni kutusunda, işareti kalkan yer çıkar, metin
// düzeltilir, tek onay; yayına yalnız sahibin gördüğü metinler gider.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {waitForPageState}=require('./browser_wait.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import hashlib,json,signal,sys,threading
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,character_engine
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
code='PaylasimKartiTarayici0123456789_abcdefXYZ12'
with atolye.database() as db:
 db.execute('DELETE FROM phone_session');db.execute('INSERT INTO phone_session VALUES(?)',(hashlib.sha256(code.encode()).hexdigest(),))
 for no,title in enumerate(('Kütüphaneler gece de açık kalsın','Göç yolları değişiyor')):
  character_engine.generate_post(db,{'topic':title,'title':title,'platforms':['X','Threads','Instagram'],'source_kind':'gundem_otomatik','sensitivity':'normal' if no else 'sensitive',
   'source_evidence':f'agenda_event:ev:{no} · https://example.org/{no}','secilen':{'neden':'X’te soru, Threads’te anı, Instagram’da görüntü.','tur':'kültür','susan':{},'metinler':{
    'X':f'Gece açık olan tek yer neden hep çay ocağı? {no}','Threads':f'Sınav gecesi kalorifer dibinde çalışmıştım. {no}','Instagram':f'Sokakta tek pencere yanıyor. {no}'}}})
phone=atolye.ThreadingHTTPServer(('127.0.0.1',0),atolye.PhoneHandler)
threading.Thread(target=phone.serve_forever,daemon=True).start()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'phone':f'http://127.0.0.1:{phone.server_address[1]}','code':code}),flush=True)
 for _ in sys.stdin:  # her satırda yayına verilenler
  with atolye.database() as db:print(json.dumps([list(r) for r in db.execute('SELECT platform,body FROM publication ORDER BY rowid')]),flush=True)
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=[],waiters=[];readline.createInterface({input:fixture.stdout}).on('line',line=>{const w=waiters.shift();w?w(line):lines.push(line);});
 const next=()=>new Promise((resolve,reject)=>{if(lines.length)return resolve(JSON.parse(lines.shift()));waiters.push(l=>resolve(JSON.parse(l)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 const published=()=>{const n=next();fixture.stdin.write('\n');return n;};
 const shot=async(page,name)=>{if(process.env.SHOTS)await page.screenshot({path:path.join(process.env.SHOTS,name)});};
 try{
  const info=await next();
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const errors=[];
  const pad=await browser.newPage({viewport:{width:1280,height:800}}),phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});pad.setDefaultTimeout(15000);pad.on('pageerror',e=>errors.push(e.message));
  await pad.route('**/*',r=>new URL(r.request().url()).origin===info.url?r.continue():r.abort());
  await pad.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await pad.goto(info.url);
  await pad.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const rows=(await pad.evaluate(()=>api('/api/bugun'))).items.filter(i=>i.kind==='character_post');
  assert.equal(rows.length,2);assert.match(rows[0].detail,/^X, Threads, Instagram · /);
  await pad.evaluate(id=>openTodayCharacterPost(id),rows.find(r=>r.title.startsWith('Kütüphaneler')).id);
  const card=pad.locator('.studio-panel:not([hidden]) [data-card="paylasim-onayi"]');await card.waitFor();
  await card.getByText('X’te soru, Threads’te anı, Instagram’da görüntü.').waitFor();
  assert.match(await card.innerText(),/Hassas konu/);assert.doesNotMatch(await card.innerText(),/sensitive/);  // Tur 2, 7. madde
  assert.equal(await card.locator('textarea').count(),3);
  await card.getByRole('checkbox',{name:'Threads'}).uncheck();
  assert.equal(await card.getByLabel('Threads metni').isDisabled(),true);
  await card.getByLabel('X metni').fill('Gece açık tek yer çay ocağı olmasın.');
  await shot(pad,'masa.png');
  await card.getByRole('button',{name:'Onayla ve Takvime Al'}).click();
  await waitForPageState(pad,async()=>(await api('/api/bugun')).items.filter(i=>i.kind==='character_post').length===1);
  assert.deepEqual(await published(),[['X','Gece açık tek yer çay ocağı olmasın.'],['Instagram','Sokakta tek pencere yanıyor. 0']]);

  phone.setDefaultTimeout(15000);phone.on('pageerror',e=>errors.push(e.message));
  await phone.route('**/*',r=>new URL(r.request().url()).origin===info.phone?r.continue():r.abort());
  await phone.goto(info.phone+'/telefon#baglan='+info.code);
  await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await phone.locator('[data-phone-tab="approvals"]').click();
  const small=phone.locator('#phone-unified-host .phone-approval',{hasText:'Göç yolları'});await small.waitFor();
  assert.equal(await small.count(),1);await small.locator('summary').click();
  await small.getByRole('checkbox',{name:'Instagram'}).uncheck();
  await small.getByLabel('Threads metni').fill('Leylekler bu yıl bizim bacayı unuttu.');
  await shot(phone,'telefon.png');
  assert.equal(await phone.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
  await small.getByRole('button',{name:'Onayla',exact:true}).click();
  await small.waitFor({state:'detached'});
  assert.deepEqual((await published()).slice(2),[['X','Gece açık olan tek yer neden hep çay ocağı? 1'],['Threads','Leylekler bu yıl bizim bacayı unuttu.']]);
  assert.deepEqual(errors,[]);
  console.log('PASS: ADR-041 haber başına tek kart; masada ve telefonda çıkarma, düzeltme, tek onay');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(err=>{console.error(err);process.exitCode=1;});
