// Real paired PhoneHandler + mobile UI; all providers and publishers blocked.
const assert=require('node:assert/strict');
const path=require('node:path');
const {spawn}=require('node:child_process');
const readline=require('node:readline');
const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');

(async()=>{
  const fixture=spawn('python',['-u','-c',`
import sys,json,signal
sys.path[:0]=['test','sunucu']
from test_phone_deliveries import PhoneDeliveriesTest
import atolye
fixture=PhoneDeliveriesTest();fixture.setUp()
def stop(*args):raise SystemExit()
signal.signal(signal.SIGTERM,stop)
try:
 job,asset=fixture.pending(workflow=True)
 print(json.dumps({'phone':fixture.address,'admin':fixture.fx.address,'code':fixture.code,'token':atolye.TOKEN,'work':fixture.work,'job':job}),flush=True)
 signal.pause()
finally:fixture.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
  let stderr='';fixture.stderr.on('data',data=>{stderr+=data;});let browser;
  try{
    const info=await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(new Error('Fixture timeout: '+stderr)),15000);
      readline.createInterface({input:fixture.stdout}).once('line',line=>{clearTimeout(timer);try{resolve(JSON.parse(line));}catch(e){reject(e);}});
      fixture.once('exit',code=>{clearTimeout(timer);reject(new Error('Fixture exited '+code+': '+stderr));});
    });
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium',headless:true,args:['--no-sandbox']});
    const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
    page.setDefaultTimeout(10000);const errors=[];page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
    const admin=async(url,data)=>{
      const result=await page.request.fetch(info.admin+url,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+info.token},...(data?{data}:{})});
      const value=await result.json();assert.equal(result.ok(),true,JSON.stringify(value));return value;
    };
    await page.goto(info.phone+'/telefon#baglan='+info.code);
    await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı',null,{timeout:10000});
    // S9: ekip teslimi Onay listesinde bir kart; dokununca "Teslim v1 incele".
    await page.locator('[data-phone-tab="approvals"]').click();
    await page.locator('.phone-approval',{hasText:'Ekip teslimi · v1'}).locator('summary').click();
    await page.getByRole('button',{name:'Teslim v1 incele',exact:true}).click();
    await page.getByRole('heading',{name:'Ekip teslimi · v1',exact:true}).waitFor();
    await page.getByRole('button',{name:'Dosyayı incele · esik-v1.txt',exact:true}).click();
    await page.getByText('fixture delivery version one',{exact:true}).waitFor();
    assert.equal(await page.getByRole('button',{name:'İndir · esik-v1.txt',exact:true}).count(),1);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    const old=await page.evaluate(()=>phoneTeamView.detail);
    await page.getByRole('checkbox',{name:'Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',exact:true}).check();
    await admin('/api/ekip-teslim',{job:info.job,version:1,action:'revise',note:'Masaüstünde yeni sürüm hazırlanıyor.'});
    const upload=await page.request.post(info.admin+'/api/eser-dosya?'+new URLSearchParams({work:info.work,name:'esik-v2.txt'}),{
      headers:{Authorization:'Bearer '+info.token,'Content-Type':'application/octet-stream'},data:Buffer.from('fixture delivery version two')});
    assert.equal(upload.ok(),true);const asset=(await upload.json()).id;
    await admin('/api/ekip-teslim',{job:info.job,version:1,action:'deliver',asset,note:'Yeni örnek sürüm v2.'});
    await admin('/api/ekip-denetim',{job:info.job,version:2,reviewer:'Bağımsız örnek denetçi',verdict:'Geçti',note:'v2 örnek dosya kontrol edildi.'});
    await page.getByText(/Bu ekran v1 içindir/).waitFor();
    assert.equal(await page.getByRole('button',{name:'İncelediğim v1 teslimini onayla',exact:true}).isDisabled(),true);
    assert.equal(await page.getByRole('checkbox',{name:'Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',exact:true}).isChecked(),false);
    const stale=await page.request.post(info.phone+'/api/telefon-teslim-karar',{headers:{Authorization:'Bearer '+info.code},data:{
      job:info.job,version:old.version,review:old.review,action:'approve',note:'',confirmed:true,request_id:'a'.repeat(32)}});
    assert.equal(stale.status(),400);
    await page.getByRole('button',{name:'Güncel teslimi yeniden aç',exact:true}).click();
    await page.getByRole('heading',{name:'Ekip teslimi · v2',exact:true}).waitFor();
    await page.getByRole('button',{name:'Dosyayı incele · esik-v2.txt',exact:true}).click();
    await page.getByText('fixture delivery version two',{exact:true}).waitFor();
    assert.equal(await page.getByRole('checkbox',{name:'Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',exact:true}).isChecked(),false);
    const bodies=[];let lost=false;
    await page.route('**/api/telefon-teslim-karar',async route=>{
      bodies.push(route.request().postDataJSON());
      if(!lost){lost=true;const response=await route.fetch();assert.equal(response.status(),200);await route.abort('failed');}
      else await route.continue();
    });
    await page.getByRole('checkbox',{name:'Bu teslim sürümünü, dosyalarını ve denetim bulgularını inceledim',exact:true}).check();
    await page.getByRole('button',{name:'İncelediğim v2 teslimini onayla',exact:true}).click();
    await page.getByRole('button',{name:'Karar sonucunu kontrol et',exact:true}).waitFor();
    await page.getByRole('button',{name:'Karar sonucunu kontrol et',exact:true}).click();
    await page.getByText('Teslim v2 onaylandı.',{exact:true}).waitFor();
    assert.equal(bodies.length,2);assert.deepEqual(bodies[0],bodies[1]);
    const result=await admin('/api/ekip?'+new URLSearchParams({work:info.work}));
    assert.equal(result.jobs.filter(job=>job.parent===info.job).length,1);
    assert.equal(result.jobs.find(job=>job.parent===info.job).parent_version,2);
    const child=result.jobs.find(job=>job.parent===info.job);
    await admin('/api/ekip-teslim',{job:child.id,version:0,action:'deliver',asset,note:'Sosyal Medya deneme taslağı; yayın yapılmaz.'});
    // M13: "Listeyi yenile" yok; liste açıkken yeni teslim olayla kendiliğinden gelir.
    await page.locator('#desk-dialog').getByRole('button',{name:'Teslim v1 incele',exact:true}).click();
    // Revoke during list navigation, after the old view reference was cleared:
    // the still-visible dialog must be hidden even in this narrow async gap.
    let revoked=false;
    await page.route('**/api/telefon-teslimler',async route=>{
      if(!revoked){revoked=true;await admin('/api/telefon-eslestir',{action:'revoke'});}
      await route.continue();
    });
    await page.getByRole('button',{name:'Teslim listesine dön',exact:true}).click();
    await page.waitForFunction(()=>document.getElementById('login').hidden===false,null,{timeout:10000});
    assert.equal(await page.locator('#desk-dialog').evaluate(node=>node.open),false);
    const publications=await admin('/api/yayin');assert.equal(publications.entries.length,0);
    assert.deepEqual(errors,[]);
    await assertCleanScreen(page,'phone_deliveries · page');
    console.log('PASS: paired mobile list/file preview; live v1→v2 invalidation; lost response reuses one decision ID; one v2 handoff; revoked session hides review; no publication');
  }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
