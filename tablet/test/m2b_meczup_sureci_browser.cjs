// M2b (sahip, 5 Aralık 2026): süreci Meczup belirler, gerçek tarayıcıda.
// Modele ulaşılamıyor → iş tahminle başlatılmaz; satır "Plan bekliyor" + Geri al. Model gelince Meczup planı kendisi
// kurar, iş başlar; açık sohbet kendiliğinden yenilenir (satır çalışıyor + haber). Pro'ya ulaşılamayıp ücretsiz
// modelle kurulan plan sohbette söylenir. Ekranda iç anahtar, model kimliği, ham kimlik yok.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
PLAN=json.dumps({'odalar':[{'oda':'Redaktör','ajan':'Şair','neden':'Bölüm 2 şiir bölümü','bekler':[]},
  {'oda':'Kurgu','ajan':'Görsel Yönetmen','neden':'gece sahneleri','bekler':['Redaktör']}],
  'açılmayanlar':[{'oda':'social','neden':'14 bölüm bitmeden yayın yok'}]},ensure_ascii=False)
answers={}
def ask(model,prompt):
 answer=answers.get(model)
 if answer is None:raise RuntimeError('Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu.')
 if isinstance(answer,Exception):raise answer
 return answer
atolye.meczup_planner_config=lambda chosen='':{'models':['gemini-3.1-pro','gemini-4-hydrogen'],'ask':ask,'env':{}}
atolye.CHAT_PLAN_IN_BACKGROUND=False  # planın kendisi sınanıyor (M13 arka plan yolu test_m13_performans'ta)
print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
try:
 for line in sys.stdin:
  cmd=json.loads(line)
  if cmd['do']=='model_back':
   answers['gemini-3.1-pro']=PLAN
   with atolye.database() as db:db.execute("UPDATE meczup_plan_waits SET next_try='2000-01-01T00:00:00+00:00'")
   atolye.plan_wait_cycle()
   print(json.dumps({'ok':True}),flush=True)
  elif cmd['do']=='free_only':
   answers['gemini-3.1-pro']=RuntimeError('ücretli anahtar yok');answers['gemini-4-hydrogen']=PLAN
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
  // Modele ulaşılamıyor: iş başlamaz, bekler; tek satır ve Geri al.
  await input.fill("Eşik Bölüm 2'yi üret");await input.press('Control+Enter');
  const waiting=chat.locator('.chat-launch.is-waiting');await waiting.waitFor();
  assert.match(await waiting.textContent(),/^Plan bekliyor · Hiçbir modele ulaşılamadı \(Pro, Hydrogen: kota ya da hız sınırı\) · iş tahminle başlatılmadı/);
  assert.equal(await waiting.getByRole('button',{name:'Geri al'}).count(),1);
  // Model geldi: Meczup planı kurar, iş başlar; sahip dokunmadan sohbet yenilenir.
  await send({do:'model_back'});
  await chat.locator('.chat-launch.is-running').waitFor({timeout:20000});
  assert.match(await chat.locator('.chat-launch.is-running .chat-launch-text').textContent(),/^İş başladı · Meczup planı \(Pro\): Yazı Atölyesi \(Bölüm 2 şiir bölümü\), Görsel ve Kurgu \(gece sahneleri\)/);
  // L8 (Ö13): "Modele ulaştım; planı kurdum" ara haberi sohbete düşmez.
  assert.equal(await chat.getByText(/Modele ulaştım/).count(),0);
  // Pro'ya ulaşılamaz, ücretsiz model kurar: iş satırında söylenir (sohbet mesajında değil).
  await send({do:'free_only'});
  await input.fill("Eşik Bölüm 3'ü üret");await input.press('Control+Enter');
  await chat.locator('.chat-launch-text').getByText(/Pro'ya ulaşılamadı \(ücretli anahtar yok\) · plan ücretsiz Hydrogen ile kuruldu/).first().waitFor();
  const text=await chat.textContent();
  assert.doesNotMatch(text,/[0-9a-f]{32}/,'ekranda ham kimlik yok');
  assert.doesNotMatch(text,/gemini-|\bsocial\b|gufte_uctan_uca/,'model kimliği ya da iç anahtar yok');
  assert.deepEqual(pageErrors,[]);
  await assertCleanScreen(page,'m2b_meczup_sureci · page');
  console.log('m2b süreci Meczup kurar: tamam');
 }finally{
  if(browser)await browser.close();
  fixture.stdin.end();fixture.kill('SIGTERM');
 }
})().catch(error=>{console.error(error);process.exit(1)});
