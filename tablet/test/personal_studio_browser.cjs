// Real daily UI -> frozen run -> worker files -> one pending delivery, no providers.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const server=spawn('python3',['-u','-c',`
import json,signal,sys,threading
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye,personal_runtime
fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
stop=threading.Event()
def worker():
 while not stop.wait(.1):personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='browser-fixture',stop=stop)
thread=threading.Thread(target=worker,daemon=True);thread.start()
def close(*args):raise SystemExit()
signal.signal(signal.SIGTERM,close)
try:
 fx.asset('ornek.txt',b'Fixture source. No original artwork.')
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
 signal.pause()
finally:stop.set();thread.join(2);fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';server.stderr.on('data',s=>stderr+=s);
 try{
 const info=await new Promise((resolve,reject)=>{readline.createInterface({input:server.stdout}).once('line',s=>resolve(JSON.parse(s)));server.once('exit',c=>reject(Error(c+' '+stderr)));});
 browser=await chromium.launch({executablePath:'/usr/bin/chromium',args:['--no-sandbox']});
 const page=await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});page.setDefaultTimeout(15000);const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.route('**/*',r=>new URL(r.request().url()).origin===info.url?r.continue():r.abort());
 await page.addInitScript(t=>sessionStorage.setItem('meczup-code',t),info.token);await page.goto(info.url);
 await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
 assert.equal(await page.locator('#open-atlas').isVisible(),false);
 await page.getByText('Çalışma araçları',{exact:true}).click();assert.equal(await page.locator('#open-atlas').isVisible(),true);
 await page.getByText('Çalışma araçları',{exact:true}).click();
 await page.locator('#start-personal-work').click();
 await page.getByLabel('Hedef',{exact:true}).fill('Örnek dosyaları denetle ve tek iş devri hazırla.');
 await page.getByLabel('Çalışma',{exact:true}).selectOption('inventory');
 await page.getByRole('button',{name:'Çalışma kapsamını gör',exact:true}).click();
 let jobs=await page.evaluate(w=>api('/api/ekip?work='+w),info.work);assert.equal(jobs.jobs.length,0);
 await page.getByRole('button',{name:'Bu kapsamla çalışmaya başla',exact:true}).click();
 await page.getByRole('button',{name:'Sonucu incele · teslim v1',exact:true}).waitFor();
 jobs=await page.evaluate(w=>api('/api/ekip?work='+w),info.work);assert.equal(jobs.jobs.length,1);assert.equal(jobs.jobs[0].state,'Onay bekliyor');
 const downloaded=page.waitForEvent('download');await page.getByRole('button',{name:'dosya-denetimi.json',exact:true}).click();
 const data=JSON.parse(fs.readFileSync(await(await downloaded).path(),'utf8'));assert.equal(data.files[0].name,'ornek.txt');assert.equal(data.files[0].status,'verified');
 await page.getByRole('button',{name:'Sonucu incele · teslim v1',exact:true}).click();
 await page.getByRole('heading',{name:/Ekip akışı/}).waitFor();
 for(const viewport of [{width:390,height:844},{width:1024,height:640}]){
   await page.setViewportSize(viewport);await page.evaluate(()=>document.documentElement.style.fontSize='150%');
   const box=await page.locator('.studio-panel').evaluate(n=>({width:n.getBoundingClientRect().width,scroll:n.scrollWidth}));assert.ok(box.scroll<=box.width+3,JSON.stringify(box));
 }
 assert.deepEqual(errors,[]);console.log('PASS: simplified daily entry, no work before consent, real bounded worker, single existing job, actual JSON download, pending human review, small/MatePad layouts; no external calls.');
 }finally{await browser?.close();server.kill('SIGTERM');}
})().catch(e=>{console.error(e);process.exitCode=1;});
