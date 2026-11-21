// Full application UI + real local HTTP. Fixture blocks every external provider.
const assert = require('node:assert/strict');
const path = require('node:path');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const {chromium} = require('playwright');

(async () => {
  const fixture = spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_agent_specialization import AgentSpecializationTest
import atolye
fixture=AgentSpecializationTest()
fixture.setUp()
def stop(*args): raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 fixture.defaults()
 print(json.dumps({'url':fixture.fx.address,'token':atolye.TOKEN,'work':fixture.work,'other':fixture.other}),flush=True)
 signal.pause()
finally: fixture.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
  let stderr='';fixture.stderr.on('data',chunk=>{stderr+=chunk;});
  let browser;
  try {
    const info=await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('Fixture startup timed out: '+stderr)),15000);
      readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);try{resolve(JSON.parse(line));}catch(e){reject(e);}});
      fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture stopped '+code+': '+stderr));});
    });
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium',headless:true,args:['--no-sandbox']});
    const page=await browser.newPage({viewport:{width:1280,height:900}});
    page.setDefaultTimeout(10000);
    const errors=[];page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
    await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);
    const api=async(url,body)=>{
      const response=await page.request.fetch(info.url+url,{method:body?'POST':'GET',headers:{Authorization:'Bearer '+info.token},...(body?{data:body}:{})});
      const data=await response.json();assert.equal(response.ok(),true,JSON.stringify(data));return data;
    };
    const state=()=>api('/api/ajan-uzmanlasma?'+new URLSearchParams({work:info.work,room:'Kurgu',agent:'Video Kurgucusu'}));
    await page.goto(info.url);
    await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı',null,{timeout:10000});
    await page.evaluate(work=>showConversation('Kurgu','Video Kurgucusu',work),info.work);
    await page.getByLabel('Sohbet ayarları ve araçları',{exact:true}).click();
    await page.getByRole('button',{name:'Ajan iş tanımı ve kurallar',exact:true}).click();
    await page.getByText('İş tanımını hazırla veya düzenle',{exact:true}).click();
    await page.getByLabel('Ne teslim edecek?',{exact:true}).fill('Tarayıcı örneği: sahne planı ve okunaklı altyazı.');
    await page.getByRole('button',{name:'İş tanımını onaya sun',exact:true}).click();
    await page.getByText('İş tanımı değişikliği · onay bekliyor',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Değişikliği onayla',exact:true}).click();
    assert.equal((await state()).method.version,1); // Native consent remains required.
    await page.getByRole('checkbox',{name:'Mevcut ve önerilen metni gördüm; bu kapsamda geçerli olmasını onaylıyorum',exact:true}).check();
    await page.getByRole('button',{name:'Değişikliği onayla',exact:true}).click();
    await page.waitForFunction(()=>!document.body.textContent.includes('İş tanımı değişikliği · onay bekliyor'));
    assert.equal((await state()).method.version,2);

    await page.getByText('Düzeltmeden kural öner',{exact:true}).click();
    await page.getByLabel('Kullanıcının düzeltmesi / gerekçesi',{exact:true}).fill('Açılış biraz daha sade olsun.');
    await page.getByLabel('Kural konusu',{exact:true}).selectOption('opening');
    await page.getByLabel('Geçerli olacağı kapsam',{exact:true}).selectOption('work');
    await page.getByLabel('Yeniden kullanılacak önerilen kural',{exact:true}).fill('İlk üç saniye sade bir eşik görüntüsüyle açılsın.');
    await page.getByRole('button',{name:'Kural önerisini hazırla',exact:true}).click();
    await page.getByText('Kural değişikliği · onay bekliyor',{exact:true}).waitFor();
    const pending=await state();assert.equal(pending.rule_proposals[0].current,'İlk üç saniye karanlık bir eşik görüntüsüyle açılsın.');
    assert.equal(pending.rules.find(r=>r.topic==='opening').note,pending.rule_proposals[0].current);
    await page.getByRole('checkbox',{name:'Mevcut ve önerilen metni gördüm; bu kapsamda geçerli olmasını onaylıyorum',exact:true}).check();
    await page.getByRole('button',{name:'Değişikliği onayla',exact:true}).click();
    await page.waitForFunction(()=>!document.body.textContent.includes('Kural değişikliği · onay bekliyor'));

    const compose=async(work,route='agent')=>{
      await page.evaluate(({work,route})=>{
        setTaskTarget(route==='agent'?'Kurgu':'','Video Kurgucusu');
        byId('task-work').value=work;showComposer(true);
      },{work,route});
      await page.locator('#title').fill('Kısa video');
      await page.locator('#brief').fill('Video için sahne planı hazırla.');
      await page.locator('#mode').selectOption('demo');
      await page.locator('#task-context').check();
      await page.getByRole('button',{name:'Meczup’a gönder',exact:true}).click();
      await page.getByRole('button',{name:'Bu bağlamla görevi aç',exact:true}).waitFor();
    };
    await compose(info.work);
    assert.equal((await api('/api/atolye')).tasks.length,0);
    // A changed record after preview must reject the old confirmation and
    // return the ordinary form to preview mode, rather than silently sending it.
    const change=await api('/api/ajan-uzmanlasma-oner',{work:info.work,room:'Kurgu',agent:'Video Kurgucusu',kind:'rule',scope:'work',
      topic:'opening',feedback:'Önizleme sonrası yerel düzeltme.',note:'Yeni onaylanan Eşik açılışı.'});
    await api('/api/ajan-uzmanlasma-onay',{id:change.id,kind:'rule',confirmed:true});
    await page.getByRole('button',{name:'Bu bağlamla görevi aç',exact:true}).click();
    await page.getByText('Ajan bağlamı değişti. Yeniden önizle ve onayla.',{exact:true}).waitFor();
    assert.equal((await api('/api/atolye')).tasks.length,0);
    await page.getByRole('button',{name:'Meczup’a gönder',exact:true}).click();
    await page.getByRole('button',{name:'Bu bağlamla görevi aç',exact:true}).click();
    await page.getByText('Görev doğrudan ajana iletildi.',{exact:true}).waitFor();
    const direct=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.equal(direct.method.version,2);
    assert.equal(direct.effective_rules.find(r=>r.topic==='opening').note,'Yeni onaylanan Eşik açılışı.');
    await compose(info.work,'meczup');
    await page.getByRole('button',{name:'Bu bağlamla görevi aç',exact:true}).click();
    await page.getByText('Meczup görevi aldı.',{exact:true}).waitFor();
    const general=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.deepEqual(general.effective_rules,direct.effective_rules);
    await compose(info.other);
    await page.getByRole('button',{name:'Bu bağlamla görevi aç',exact:true}).click();
    await page.getByText('Görev doğrudan ajana iletildi.',{exact:true}).waitFor();
    const other=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.deepEqual(other.effective_rules.map(r=>r.topic),['subtitles']);
    assert.deepEqual(errors,[]);
    console.log('PASS: full UI interview/diff/approval; scoped correction; stale context re-preview; direct and Meczup tasks; Eşik/İz ve Gölge isolation; no provider calls');
  } finally {
    if(browser)await browser.close();
    fixture.kill('SIGTERM');
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
