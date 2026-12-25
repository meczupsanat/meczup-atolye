// M2 (devir notu 5 Aralık 2026): sohbetten iş başlatma uçtan uca, gerçek tarayıcıda.
// "Eşik Bölüm 2'yi üret" → Meczup işi başlatır (tek satır) → odalar/ajanlar çalışır → açık sohbet kendiliğinden
// yenilenir: M26 — sonucun kendisi sohbete gelir, satırda "Sonuç sohbette" → sahip "Teşekkürler" yazar → iş kapanır.
// Sahip sohbete hiç dokunmadan haberler gelir (yeniden yükleme yok).
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,personal_runtime
import atelier_hierarchy;atelier_hierarchy.TEST_STAND_IN=True  # L4: zincir mekaniği sahte modelle (üretimde kapalı)
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
# Cihazda Eşik seri kararı #6'da adıyla geçtiği için Ses ve Yankı'ya bağlı (S24); burada da öyle.
with atolye.database() as db:
 atolye.project_center.profile(db,{'work':fx.work,'series':'Ses ve Yankı'})
print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
try:
 for line in sys.stdin:
  cmd=json.loads(line)
  if cmd['do']=='drive':
   last=None
   for _ in range(30):
    last=personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='m2-browser')
    if isinstance(last,dict) and last.get('kind') in ('idle','awaiting_owner_approval','blocked'):break
   print(json.dumps({'kind':(last or {}).get('kind')}),flush=True)
  elif cmd['do']=='approve':
   with atolye.database() as db:
    run=db.execute("SELECT run FROM hierarchy_chains WHERE state='awaiting_owner_approval'").fetchone()[0]
   fx.api('/api/hiyerarsi-islem',{'action':'decide','work':fx.work,'chain':run,'decision':'approve','confirmed':True})
   print(json.dumps({'ok':True}),flush=True)
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=readline.createInterface({input:fixture.stdout});const queue=[];const waiters=[];
 lines.on('line',line=>{const v=JSON.parse(line);waiters.length?waiters.shift()(v):queue.push(v)});
 const next=()=>queue.length?Promise.resolve(queue.shift()):new Promise((resolve,reject)=>{waiters.push(resolve);fixture.once('exit',code=>reject(Error(code+' '+stderr)))});
 const send=async cmd=>{fixture.stdin.write(JSON.stringify(cmd)+'\n');return next()};
 try{
  const info=await next();
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const chat=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  const input=chat.locator('textarea[data-chat-input]');
  await input.fill("Eşik Bölüm 2'yi üret");await input.press('Control+Enter');
  // Meczup tek satırla başlatır; iş satırı canlı durumu gösterir.
  const launch=chat.locator('.chat-launch.is-launched');await launch.waitFor();
  assert.match(await launch.textContent(),/İş başladı · Tam süreç/);
  await chat.locator('.chat-launch.is-running .chat-launch-now').waitFor();
  assert.match(await chat.locator('.chat-launch-now').textContent(),/^Çalışıyor · .+ · 0\/\d+ aşama$/);
  const reply=await chat.locator('.studio-turn, .chat-turn, [data-turn]').last().textContent().catch(()=>'');
  assert.doesNotMatch(reply,/teslimini bekler/,'sohbet cevabı tek satır');
  // Odalar/ajanlar çalışır; sahip sohbete dokunmaz — açık sohbet kendiliğinden yenilenir.
  assert.equal((await send({do:'drive'})).kind,'awaiting_owner_approval');
  await chat.locator('.chat-launch.is-awaiting').waitFor({timeout:20000});
  assert.match(await chat.locator('.chat-launch.is-awaiting').textContent(),/Sonuç sohbette/);
  assert.equal(await chat.locator('.chat-launch.is-awaiting button').count(),0,'paket hazırken Geri al yok');
  // M26: kayıt satırı değil sonucun kendisi (odaların teslim metinleri) sohbette.
  await chat.getByText(/Oda İçi Uzman Teslimi/).first().waitFor();
  assert.equal(await chat.getByText(/son paketini topladım|Kararın kartta/).count(),0,'kayıt satırı yok');
  assert.equal(await chat.getByText(/teslimi geldi/).count(),0,'ara teslimler ayrı haber olmaz');
  // Sahip doğal dille cevap verir: "Teşekkürler" → iş kapanır (onaylı, öğrenmeye girer).
  await input.fill('Teşekkürler');await input.press('Control+Enter');
  await chat.getByText(/^Rica ederim\. “Eşik[^”]*” işini kapattım\./).waitFor();
  await chat.locator('.chat-launch.is-approved').waitFor({timeout:20000});
  assert.equal(await chat.getByText(/onaylandı; teslimler esere işlendi/).count(),0,'cevap o turda; ayrıca haber yok');
  const text=await chat.textContent();
  assert.doesNotMatch(text,/[0-9a-f]{32}/,'ekranda ham kimlik yok');
  assert.deepEqual(pageErrors,[]);
  await assertCleanScreen(page,'m2_sohbetten_is · page');
  console.log('m2 sohbetten iş: tamam');
 }finally{
  if(browser)await browser.close();
  fixture.stdin.end();fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1)});
