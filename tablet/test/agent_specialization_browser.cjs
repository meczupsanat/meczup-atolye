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
    // GEL-026-B1: kural benzer düzeltmelerden kendiliğinden önerilir; elle yazmak kapalı "Elle seçenekler"de.
    await page.locator('details:has(> summary:text-is("Düzeltmeden kural öner")) .elle-secenekler > summary').click();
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

    // M17 (GEL-026-A2): görev formu yok; aynı sunucu kapısı (önizle → bağlam imzası → görev) doğrudan sınanır.
    const payload=(work,route='agent')=>({title:'Kısa video',brief:'Video için sahne planı hazırla.',mode:'demo',
      assigned_role:route==='agent'?'Kurgu':'',route,room:'',work,include_context:true,skill_ids:[],
      include_personal_context:false,room_review:false,request_id:Math.random().toString(16).slice(2).padEnd(32,'0')});
    const compose=async(work,route='agent')=>{
      const body=payload(work,route);
      const review=await api('/api/gorev-onizle',body);
      return {body,approval:review.approval};
    };
    const send=async({body,approval})=>{
      const response=await page.request.fetch(info.url+'/api/gorev',{method:'POST',
        headers:{Authorization:'Bearer '+info.token},data:{...body,context_approval:approval}});
      return {status:response.status(),data:await response.json()};
    };
    const first=await compose(info.work);
    assert.equal((await api('/api/atolye')).tasks.length,0);
    // Önizlemeden sonra değişen kayıt eski onayı reddeder; sessizce gönderilmez.
    const change=await api('/api/ajan-uzmanlasma-oner',{work:info.work,room:'Kurgu',agent:'Video Kurgucusu',kind:'rule',scope:'work',
      topic:'opening',feedback:'Önizleme sonrası yerel düzeltme.',note:'Yeni onaylanan Eşik açılışı.'});
    await api('/api/ajan-uzmanlasma-onay',{id:change.id,kind:'rule',confirmed:true});
    const stale=await send(first);
    assert.equal(stale.data.error,'Ajan bağlamı değişti. Yeniden önizle ve onayla.');
    assert.equal((await api('/api/atolye')).tasks.length,0);
    assert.equal((await send(await compose(info.work))).status,200);
    const direct=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.equal(direct.method.version,2);
    assert.equal(direct.effective_rules.find(r=>r.topic==='opening').note,'Yeni onaylanan Eşik açılışı.');
    assert.equal((await send(await compose(info.work,'meczup'))).status,200);
    const general=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.deepEqual(general.effective_rules,direct.effective_rules);
    assert.equal((await send(await compose(info.other))).status,200);
    const other=(await api('/api/atolye')).tasks[0].contexts[0];
    assert.deepEqual(other.effective_rules.map(r=>r.topic),['subtitles']);
    assert.deepEqual(errors,[]);
    console.log('PASS: full UI interview/diff/approval; scoped correction; stale context re-preview; direct and Meczup tasks; Eşik/İz ve Gölge isolation; no provider calls');
  } finally {
    if(browser)await browser.close();
    fixture.kill('SIGTERM');
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
