// Real daily UI -> frozen run -> worker files -> one pending delivery, no providers.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');const {waitForPageState}=require('./browser_wait.cjs');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const server=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye,personal_runtime,model_gateway,model_usage,workspace_tools
fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
stop=threading.Event()
def worker():
 while not stop.wait(.1):personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='browser-fixture',stop=stop)
thread=threading.Thread(target=worker,daemon=True);thread.start()
def close(*args):raise SystemExit()
signal.signal(signal.SIGTERM,close)
def notice(*args):
 import chain_voice
 with atolye.database() as db:chain_voice.post(db,'m3b-t','Müzik Atölyesi bildirdi · deneme teslimi geldi.')
signal.signal(signal.SIGUSR1,notice)
try:
 fx.asset('ornek.txt',b'Fixture source. No original artwork.')
 fx.api('/api/proje-islem',{'work':fx.work,'action':'profile','request_id':'b'*32,'preferences':'Sakin ve anlaşılır vokal; kaynak master korunacak.','kind':'Video','series':'Sentetik bölüm'})
 with atolye.database() as db:
  model_gateway.configure(db,{'provider':'openai','model':'fixture-chat','api_key':'fixture-only','input_rate':1000000,'output_rate':2000000,'max_tokens':100,'price_source':'https://example.org/pricing','checked':workspace_tools.stamp(),'confirmed':True})
  model_usage.save_budget(db,{'work':'','micros':1000000})
 model_gateway.request=lambda *args:{'output':[{'type':'message','content':[{'type':'output_text','text':'Ücretsiz taklit sağlayıcıyla Meczup sohbet yanıtı.'}]}],'usage':{'input_tokens':10,'output_tokens':10}}
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 while True:signal.pause()
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';server.stderr.on('data',s=>stderr+=s);
 try{
 const info=await new Promise((resolve,reject)=>{readline.createInterface({input:server.stdout}).once('line',s=>resolve(JSON.parse(s)));server.once('exit',c=>reject(Error(c+' '+stderr)));});
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});page.setDefaultTimeout(15000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===info.url?r.continue():r.abort());
 await page.addInitScript(t=>sessionStorage.setItem('meczup-code',t),info.token);await page.goto(info.url);
 await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
 assert.equal(await page.locator('#open-atlas').isVisible(),false);
 await page.getByText('Çalışma araçları',{exact:true}).click();assert.equal(await page.locator('#open-atlas').isVisible(),true);
 await page.getByText('Çalışma araçları',{exact:true}).click();
 if(process.env.MECZUP_082_ARTIFACT_DIR){fs.mkdirSync(process.env.MECZUP_082_ARTIFACT_DIR,{recursive:true});await page.screenshot({path:path.join(process.env.MECZUP_082_ARTIFACT_DIR,'personal-home.png'),fullPage:true});}
 await page.evaluate(()=>showPersonalStudio());
 // M17-e: başlatma formları ekranın ortasında açık durmaz; tek kapalı "Elle seçenekler" altında.
 await page.getByRole('heading',{name:'Meczup’un yürüttükleri',exact:true}).waitFor();
 assert.equal(await page.getByLabel('Hedef',{exact:true}).isVisible(),false);
 assert.equal(await page.getByRole('button',{name:/Başla, Meczup Yönetsin/}).isVisible(),false);
 await page.locator('.studio-panel .elle-secenekler > summary').click();
 await page.getByLabel('Hedef',{exact:true}).fill('Örnek dosyaları denetle ve tek iş devri hazırla.');
 await page.getByLabel('Çalışma',{exact:true}).selectOption('inventory');
 await page.getByRole('button',{name:'Çalışma kapsamını gör',exact:true}).click();
 await page.getByText('Eser tercihleri · sürüm 1',{exact:true}).click();
 await page.getByText('Sakin ve anlaşılır vokal; kaynak master korunacak.',{exact:true}).waitFor();
 await page.getByText('İş öncesi kontrol · bilinen eksik yok',{exact:true}).click();
 await page.getByText('Dosya ve kaynak denetimi · Uygulama içi araç. Gerçek çıktı çalışma sırasında denetlenir.',{exact:true}).waitFor();
 let jobs=await page.evaluate(w=>api('/api/ekip?work='+w),info.work);assert.equal(jobs.jobs.length,0);
 await page.getByRole('button',{name:'Bu kapsamla çalışmaya başla',exact:true}).click();
 await page.getByRole('button',{name:'Sonucu incele · teslim v1',exact:true}).waitFor();
 jobs=await page.evaluate(w=>api('/api/ekip?work='+w),info.work);assert.equal(jobs.jobs.length,1);assert.equal(jobs.jobs[0].state,'Onay bekliyor');
 if(process.env.MECZUP_082_ARTIFACT_DIR)await page.screenshot({path:path.join(process.env.MECZUP_082_ARTIFACT_DIR,'personal-run.png'),fullPage:true});
 const downloaded=page.waitForEvent('download');await page.getByRole('button',{name:'dosya-denetimi.json',exact:true}).click();
 const data=JSON.parse(fs.readFileSync(await(await downloaded).path(),'utf8'));assert.equal(data.files[0].name,'ornek.txt');assert.equal(data.files[0].status,'verified');
 await page.getByRole('button',{name:'Sonucu incele · teslim v1',exact:true}).click();
 await page.getByRole('heading',{name:/Ekip akışı/}).waitFor();
 for(const viewport of [{width:390,height:844},{width:1024,height:640}]){
   await page.setViewportSize(viewport);await page.evaluate(()=>document.documentElement.style.fontSize='150%');
   const box=await page.locator('.studio-panel').evaluate(n=>({width:n.getBoundingClientRect().width,scroll:n.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
 }
 await page.evaluate(async()=>{deskDialog.close();await showMeczupChat();});
 await page.locator('.chat-settings > summary[aria-label="Sohbet ayarları"]').click();
 assert.equal(await page.locator('#chat-dock-slot').getByLabel('Model',{exact:true}).isEnabled(),true);
 await page.locator('#chat-dock-slot').getByLabel('Meczup’a sohbet mesajı',{exact:true}).fill('Merhaba Meczup, sohbet edelim.');
 await page.getByRole('button',{name:'Gönder',exact:true}).click();
 // M3b-T: önizleme açıkken sohbet başka yerden değişirse (telefon mesajı, bildirim) açık sohbet yeniden çizilip
 // önizlemeyi silmemeli. Bildirim modele giden geçmişe girmez, onay geçerli kalır. Bildirimi burada kesin yazıp bir yoklama turu (4 sn) bekliyoruz; eskiden düğme DOM'dan düşüyordu.
 await page.getByRole('button',{name:'Bu içeriği modele gönder',exact:true}).waitFor();
 server.kill('SIGUSR1');
 await waitForPageState(page,async()=>(await api('/api/meczup-sohbet')).turns.some(t=>t.answer.includes('deneme teslimi geldi')));
 await page.waitForTimeout(4500);
 assert.equal(await page.getByRole('button',{name:'Bu içeriği modele gönder',exact:true}).count(),1);
 await page.getByRole('button',{name:'Bu içeriği modele gönder',exact:true}).click();
 await page.locator('#chat-dock-slot').getByText('Ücretsiz taklit sağlayıcıyla Meczup sohbet yanıtı.',{exact:true}).waitFor();
 assert.equal((await page.evaluate(w=>api('/api/ekip?work='+w),info.work)).jobs.length,1);
 await page.evaluate(async work=>{
   await api('/api/proje-islem',{work,action:'profile',request_id:newRequestId(),preferences:'Güncel görsel tercihi.',kind:'Video',series:'Sentetik bölüm'});
   const runs=await api(queryPath('/api/kisisel-calisma',{work}));
   await showPersonalRun(runs.items[0].id,{id:work});
 },info.work);
 await page.getByText('Eser tercihleri değişti. Bu çalışma önceki tercihlere bağlı; güncel tercihlerle düzeltme veya yeni çalışma hazırlanmalı.',{exact:true}).waitFor();
 await assertCleanScreen(page,'personal_studio · page');
 assert.deepEqual(errors,[]);console.log('PASS: simplified daily entry, no work before consent, real bounded worker, single existing job, actual JSON download, pending human review, small/MatePad layouts; no external calls.');
 }finally{await browser?.close();server.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
