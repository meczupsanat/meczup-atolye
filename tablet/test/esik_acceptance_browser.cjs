// Full local desktop + paired phone, real generated MP4/audio, no publisher/model.
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_esik_acceptance import EsikAcceptanceTest
import atolye
fx=EsikAcceptanceTest();fx.setUp()
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 fx.prepare(False)
 print(json.dumps({'admin':fx.fx.address,'phone':fx.phone.address,'code':fx.phone.code,'token':atolye.TOKEN,'work':fx.work,'job':fx.job,'audio':fx.audio,'video1':fx.video1,'video2':fx.video2}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let stderr='',browser;fixture.stderr.on('data',b=>{stderr+=b;});
 try{
  const info=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(new Error(stderr)),15000);readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);resolve(JSON.parse(line));});fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture '+code+': '+stderr));});});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox']});
  const desktop=await browser.newPage({viewport:{width:1280,height:900}}),phone=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  const errors=[];for(const page of [desktop,phone]){page.setDefaultTimeout(12000);page.on('pageerror',e=>errors.push(e.message));await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());}
  await desktop.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
  const admin=async(url,data)=>{const r=await desktop.request.fetch(info.admin+url,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+info.token},...(data?{data}:{})});const value=await r.json();assert.equal(r.ok(),true,JSON.stringify(value));return value;};
  const openEdit=async()=>{await desktop.evaluate(async ({work,job})=>{const list=await api('/api/eserler');const project=list.works.find(w=>w.id===work);const data=await api('/api/eser?work='+work);await showCompany(project,data.assets,job);},{work:info.work,job:info.job});};
  await desktop.goto(info.admin);await desktop.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');await openEdit();
  await desktop.getByText('Elle seçenekler · sesin yalnız bir bölümünü kullan',{exact:true}).click();
  await desktop.getByLabel('Kaynak ses giriş (saniye)',{exact:true}).fill('3');await desktop.getByLabel('Kaynak ses çıkış (saniye)',{exact:true}).fill('15');
  await desktop.getByRole('button',{name:'Kaynak ses aralığını sabitle',exact:true}).click();
  await desktop.getByText(/Sabit ses girdisi · esik-ses-v2.wav · v2 · 3–15 saniye/).waitFor();
  const state=()=>admin('/api/ekip?'+new URLSearchParams({work:info.work,job:info.job}));const pinned=(await state()).jobs[0].source_clip;
  assert.equal(pinned.pcm_read.frames_read,192000);
  const deliver=async asset=>{await desktop.getByLabel('Teslim notu',{exact:true}).fill('Deneme kurgu; ses v2 / 03–15 saniye.');await desktop.getByLabel('Teslim dosyası',{exact:true}).selectOption(asset);await desktop.getByLabel('Kurgu çıktısının bu ses sürümü ve aralığıyla üretildiğini doğruluyorum',{exact:true}).check();await desktop.getByRole('button',{name:'Sürümü onaya sun',exact:true}).click();await desktop.getByText(/Eşik kısa video · Onay bekliyor/).waitFor();};
  await deliver(info.video1);await admin('/api/ekip-denetim',{job:info.job,version:1,reviewer:'Bağımsız örnek denetçi',verdict:'Geçti',note:'Video/temel ses sürümü ve aralığı deneme dosyalarıyla doğrulandı.'});
  await phone.goto(info.phone+'/telefon#baglan='+info.code);await phone.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');await phone.locator('[data-phone-tab="approvals"]').click();await phone.locator('.phone-approval',{hasText:'Ekip teslimi · v1'}).locator('summary').click();await phone.getByRole('button',{name:'Teslim v1 incele',exact:true}).click();
  await phone.getByRole('button',{name:'Dosyayı incele · esik-kurgu-v1.mp4',exact:true}).click();await phone.waitForFunction(()=>document.querySelector('.phone-delivery-preview video')?.readyState>=1);
  const old=await phone.evaluate(()=>phoneTeamView.detail);assert.equal(old.source_lineage.source_clip.asset,info.audio);
  await admin('/api/ekip-teslim',{job:info.job,version:1,action:'revise',note:'Yeni sürüm v2.'});await openEdit();await deliver(info.video2);
  await admin('/api/ekip-denetim',{job:info.job,version:2,reviewer:'Bağımsız örnek denetçi',verdict:'Geçti',note:'Güncel video v2 kontrol edildi.'});
  await phone.getByRole('button',{name:'İncelediğim v1 teslimini onayla',exact:true}).waitFor();
  await phone.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='İncelediğim v1 teslimini onayla'&&b.disabled));
  const stale=await phone.request.post(info.phone+'/api/telefon-teslim-karar',{headers:{Authorization:'Bearer '+info.code},data:{job:info.job,version:1,review:old.review,action:'approve',confirmed:true,note:'',request_id:'a'.repeat(32)}});assert.equal(stale.status(),400);
  await phone.getByRole('button',{name:'Güncel teslimi yeniden aç',exact:true}).click();await phone.getByRole('heading',{name:'Ekip teslimi · v2',exact:true}).waitFor();
  await phone.getByRole('button',{name:'Dosyayı incele · esik-kurgu-v2.mp4',exact:true}).click();await phone.waitForFunction(()=>document.querySelector('.phone-delivery-preview video')?.readyState>=1);
  const bodies=[];let lost=false;await phone.route('**/api/telefon-teslim-karar',async route=>{bodies.push(route.request().postDataJSON());if(!lost){lost=true;const r=await route.fetch();assert.equal(r.status(),200);await route.abort('failed');}else await route.continue();});
  await phone.getByRole('checkbox',{name:'Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',exact:true}).check();await phone.getByRole('button',{name:'İncelediğim v2 teslimini onayla',exact:true}).click();await phone.getByRole('button',{name:'Karar sonucunu kontrol et',exact:true}).click();await phone.getByText('Teslim v2 onaylandı.',{exact:true}).waitFor();assert.deepEqual(bodies[0],bodies[1]);
  await openEdit();await desktop.getByRole('button',{name:'Yayın taslağı hazırla',exact:true}).click();
  await desktop.getByLabel('Yayın biçimi',{exact:true}).selectOption('test');await desktop.getByLabel('Platform',{exact:true}).selectOption('YouTube');await desktop.getByLabel('Hesap',{exact:true}).fill('Yerel deneme');await desktop.getByLabel('Yayın tarihi ve saati',{exact:true}).fill('2099-01-01T12:00');
  const drafts=[];let draftLost=false;await desktop.route('**/api/yayin',async route=>{if(route.request().method()!=='POST')return route.continue();drafts.push(route.request().postDataJSON());if(!draftLost){draftLost=true;const r=await route.fetch();assert.equal(r.status(),200);await route.abort('failed');}else await route.continue();});
  const submit=desktop.getByRole('button',{name:'Onaya gönder',exact:true});await submit.click();await submit.click();await desktop.getByText('Kaynak kurgu teslimi · v2',{exact:true}).waitFor();assert.deepEqual(drafts[0],drafts[1]);
  await desktop.getByText('Yayın taslağı kaydedildi; ayrı yayın onayı bekliyor.',{exact:true}).waitFor();
  const published=await admin('/api/yayin');assert.equal(published.entries.length,1);const entry=published.entries[0];assert.equal(entry.status,'Onay bekliyor');assert.equal(entry.asset,info.video2);assert.equal(entry.company_version,2);assert.deepEqual(entry.source_lineage.source_clip,pinned);
  const jobs=(await admin('/api/ekip?'+new URLSearchParams({work:info.work}))).jobs;const children=jobs.filter(j=>j.parent===info.job);assert.equal(children.length,1);assert.equal(children[0].parent_version,2);
  if(process.env.ESIK_ARTIFACT_DIR){const dir=process.env.ESIK_ARTIFACT_DIR;fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(path.join(dir,'esik-kabul-kaniti.json'),JSON.stringify({physical_device:false,source_clip:pinned,stale_decision_http:400,approved_edit_version:2,decision_requests:bodies.length,same_decision:true,downstream_count:1,downstream_source_version:2,draft_requests:drafts.length,same_draft:true,publication:{id:entry.id,asset:entry.asset,company_version:entry.company_version,status:entry.status},real_publication:false,real_credit_spent:false},null,2));await desktop.screenshot({path:path.join(dir,'yayin-hazirligi.png'),fullPage:true});await phone.screenshot({path:path.join(dir,'telefon-v2-onayi.png'),fullPage:true});}
  assert.deepEqual(errors,[]);console.log('PASS: pinned audio v2 / 03–15s via normal UI; true MP4 v1/v2 phone preview; stale decision rejected; lost replies reuse one v2 approval/handoff and one unapproved publication draft; no providers/publication');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
