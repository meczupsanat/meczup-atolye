// S1 + S2 + S18 (+ M4): güven önerisi Bugün'de, tek dokunuşla güven (pencere yok, Geri al satırı), Meczup onayıyla giden işi geri alma,
// her zaman onay gerekçesinin tek satırı ve oda karnesi.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,trust_system
trust_system.dini_sor=lambda call,texts:'yok'  # A8: güvenle gidecek yazıya bakan model (test_a8_dini_hukum)
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
def post(body,topic='21 Mart Dünya Şiir Günü'):
 return fx.api('/api/karakter-akisi',{'action':'generate','topic':topic,'platform':'x','source_kind':'ozel_gun','body':body})['post']
for i in range(5):
 p=post('Dünya Şiir Günü kutlu olsun '+str(i))
 fx.api('/api/karakter-akisi',{'action':'decide','id':p['id'],'decision':'approve'})
post('6 Şubat depremini unutmadık.',topic='6 Şubat anması')
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const shots=process.env.TRUST_SHOTS;
  // 0. The top status pill counts the trust suggestion with the other approvals.
  await page.waitForFunction(()=>/2 onay/.test(document.getElementById('atelier-live-status').textContent));
  // 1. Bugün: the suggestion and the S2 reason line are both in the approval lane.
  await page.locator('#open-today').click();
  const lane=page.locator('#today-grid [data-today-lane="approval"]');
  await lane.locator('button.today-item').first().waitFor();
  const grief=lane.locator('button.today-item').filter({hasText:'6 Şubat anması'});
  assert.match(await grief.textContent(),/Her zaman onay: Acı gündem/);
  // M4: güven önerisi tek dokunuşlu otomasyon önerisi (açılır pencere yok); uygulanınca özette Geri al satırı.
  const row=lane.locator('li').filter({hasText:'Otomasyon önerisi'});
  const suggestion=row.locator('button.today-item');
  assert.match(await suggestion.textContent(),/X · Özel gün · güvenmek ister misin\?/);
  assert.match(await suggestion.textContent(),/5 taslak düzeltmeden onaylandı/);
  assert.match(await suggestion.textContent(),/Her zaman onay gerekenler yine sana gelir/);
  if(shots)await page.screenshot({path:shots+'/1-bugun-guven-onerisi.png'});
  await suggestion.click();
  assert.equal(await page.locator('#desk-dialog[open]').count(),0);
  await row.getByRole('button',{name:'Güven ver',exact:true}).click();
  const applied=page.locator('.today-brief li').filter({hasText:'Güven verdin: X · Özel gün'});
  await applied.waitFor();
  assert.equal(await applied.getByRole('button',{name:'Geri al',exact:true}).count(),1);
  assert.equal(await applied.getByRole('button',{name:'Tamam',exact:true}).count(),1);
  assert.equal(await lane.locator('li').filter({hasText:'Otomasyon önerisi'}).count(),0);
  if(shots)await page.screenshot({path:shots+'/2-guven-verildi.png'});
  // 2. The next special-day post goes by itself; the management card lists it with one-tap undo.
  const auto=await page.evaluate(()=>api('/api/karakter-akisi',{action:'generate',topic:'21 Mart Dünya Şiir Günü',platform:'x',source_kind:'ozel_gun',body:'Şiir hep yanımızda.'}));
  assert.equal(auto.post.state,'meczup_approved');assert.equal(auto.post.auto_by_trust,1);
  await page.evaluate(()=>showAutonomySettings());
  const trust=page.locator('details.trust-section');await trust.waitFor();
  await trust.locator('summary').first().click();
  const unit=trust.locator('li.trust-unit[data-unit="ozel_gun|X"]');
  assert.match(await unit.textContent(),/Güveniyorsun · Sen · 1 otomatik iş/);
  const recent=trust.locator('details.trust-recent');await recent.locator('summary').click();
  if(shots)await page.screenshot({path:shots+'/3-guven-paneli.png'});
  await recent.getByRole('button',{name:'Geri al',exact:true}).first().click();
  await page.waitForFunction(()=>/takvimden düştü/.test(document.getElementById('notice').textContent));
  assert.match(await page.locator('#notice').textContent(),/“X · Özel gün” için onay yeniden sende/);
  const data=await page.evaluate(()=>api('/api/guven'));
  assert.equal(data.units.find(u=>u.unit==='ozel_gun|X').state,'ask');
  // 3. S18 scorecard: the special-day agent shows its decisions (M3b-5b: rapor, Gelişim'de).
  await page.evaluate(()=>showDevelopmentAudit());
  const card=page.locator('details.scorecard-section');
  await card.locator('summary').first().click();
  const table=card.locator('table.scorecard-table');await table.waitFor();
  assert.ok(await table.locator('tr.scorecard-agent').count()>=1);
  assert.match(await table.textContent(),/%100/);
  if(shots)await page.screenshot({path:shots+'/4-oda-karnesi.png'});
  assert.deepEqual(errors,[]);
  console.log('trust system browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
