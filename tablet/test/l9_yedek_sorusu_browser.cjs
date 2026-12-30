// L9 (Ö3, Ö54): gece yedeği parolası yokken Meczup sohbette sorar; parola sorunun altındaki gizli kutuya iki kez
// yazılır ve kasaya gider (sohbete yazılmaz). Kaydedilince soru kapanır, sıradaki eksik (Drive için Google) sorulur.
// Bugün'de de aynı soru "Onay bekliyor"da; hiçbir yerde "Ayarlar → …" yönlendirmesi yok.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,nightly_backup
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
nightly_backup.cycle(atolye.database,atolye.DB.parent)
atolye.backup_questions()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'data':str(atolye.DB.parent)}),flush=True)
 for line in sys.stdin:
  print(json.dumps({'password':nightly_backup.password(atolye.DB.parent)}),flush=True)
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['pipe','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=readline.createInterface({input:fixture.stdout});const next=()=>new Promise(resolve=>lines.once('line',l=>resolve(JSON.parse(l))));
 try{
  const info=await Promise.race([next(),new Promise((_,reject)=>fixture.once('exit',code=>reject(Error(code+' '+stderr))))]);
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const chat=page.getByRole('dialog',{name:'Meczup sohbeti',exact:true});
  await page.evaluate(()=>chatWorkspace.meczupWindow(true));  // L20: sohbet haritanın üstünde açılan pencere
  const ask=chat.locator('.meczup-dialogue-turn.is-notice',{hasText:'Gece yedeği için bir parola'});
  await ask.waitFor();
  const boxes=ask.locator('input[type="password"]');
  assert.equal(await boxes.count(),2);
  assert.deepEqual(await ask.locator('.flow-card-actions button').evaluateAll(b=>b.map(x=>x.textContent.trim())),['Parolayı kaydet','Sonra']);
  // Bugün: aynı soru onay bekleyenlerde; özet Ayarlar'a yönlendirmez.
  await page.locator('#open-today').click();
  const today=page.locator('#today-grid');
  await today.getByText('Gece yedeği için bir parola',{exact:false}).first().waitFor();
  assert.doesNotMatch(await today.textContent(),/Ayarlar →/);
  // Gizli kutu: iki kez yaz → kasaya; sohbete parola düşmez.
  const secret='Uzun-Yedek-Parolasi-2026';
  await boxes.nth(0).fill(secret);await boxes.nth(1).fill(secret);
  await ask.getByRole('button',{name:'Parolayı kaydet',exact:true}).click();
  await chat.locator('.meczup-dialogue-turn.is-notice',{hasText:'Drive’a gitmesi için Google'}).waitFor();
  await page.waitForFunction(()=>!document.querySelector('.meczup-dialogue-turn.is-notice input[type="password"]'));
  const google=chat.locator('.meczup-dialogue-turn.is-notice',{hasText:'Drive’a gitmesi için Google'});
  assert.equal(await google.getByRole('button',{name:'Google’ı bağla',exact:true}).count(),1);
  assert.doesNotMatch(await chat.textContent(),new RegExp(secret));
  fixture.stdin.write('?\n');
  assert.equal((await next()).password,secret);
  assert.deepEqual(pageErrors,[]);
  console.log('L9 yedek sorusu browser: PASS');
 }finally{if(browser)await browser.close();fixture.stdin.end();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
