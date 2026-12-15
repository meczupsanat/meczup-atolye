// 6v: Bugün'de Suno kartları — %80 freninde "Bu ay devam et", Suno'da elle görevinde sözler birebir ve kopyalanır,
// tamamlanan işte dosyalar + "Geri al". Müzik panelinde bağlantı, yetenek haritası ve kredi satırı.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,mcp_tools,suno_music
import workspace_tools as studio
from test_s26_suno_uretim import TOOLS
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.API_KEY=''
atolye.kick_suno=lambda:None
LYRICS='Zamanın sonsuzluğunu ararken\\n  bir eşikte durdum.'
with atolye.database() as db:
    db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(list(studio.ROOMS)),fx.work))
    tools,skipped=mcp_tools.sort_tools(TOOLS,True)
    mcp_tools.save_tools(db,'suno_official','https://api.suno.com/mcp',tools,skipped,'suno_official')
    suno_music.refresh_map(db)
    a=suno_music.create(db,work=fx.work,title='Eşik',style='akustik gitar',lyrics=LYRICS,lyrics_source='talimat')
    db.execute("UPDATE suno_jobs SET state='onay',reason='fren',note='Bu ay Suno kredisinin %82’i kullanıldı.' WHERE id=?",(a['id'],))
    b=suno_music.create(db,work=fx.work,kind='uret',title='Tecrit',style='piyano',lyrics=LYRICS,lyrics_source='talimat')
    db.execute("UPDATE suno_jobs SET state='elle',reason='elle',note='Suno aracında söz alanı yok' WHERE id=?",(b['id'],))
    c=suno_music.create(db,work=fx.work,title='İç Çöküş',style='piyano',lyrics=LYRICS,lyrics_source='talimat')
    db.execute("UPDATE suno_jobs SET state='secim',note='Suno 2 sürüm üretti.',remote=? WHERE id=?",
               (json.dumps({'clips':[{'id':'c1','url':'https://cdn1.suno.ai/c1.mp3'},{'id':'c2','url':'https://cdn1.suno.ai/c2.mp3'}]}),c['id']))
mcp_tools.KEYS['suno_official']='tok'
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work,'lyrics':LYRICS}),flush=True)
 signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const context=await browser.newContext({viewport:{width:1280,height:800}});
  await context.grantPermissions(['clipboard-read','clipboard-write'],{origin:info.url});
  const page=await context.newPage();page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-today').click();
  await page.locator('.today-brief .suno-card').first().waitFor();
  const briefLines=(await page.locator('.today-brief li').allTextContents()).join(' | ');
  assert.match(briefLines,/Suno’da senden yanıt bekleyen 1 müzik işi/);
  const byTitle=title=>page.locator('.today-brief .suno-card').filter({has:page.locator('.flow-card-head',{hasText:new RegExp('· '+title+'$')})});
  const brake=byTitle('Eşik');
  assert.match(await brake.textContent(),/Onayını bekliyor · Bu ay Suno kredisinin %82/);
  const manual=byTitle('Tecrit');
  assert.equal(await manual.locator('pre.suno-lyrics').textContent(),info.lyrics);
  await manual.getByRole('button',{name:'Sözleri kopyala',exact:true}).click();
  assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),info.lyrics);
  // Dinle ve seç: denemeler indirilmez; her sürüm için Suno'da dinle + yalnız seçileni indir.
  assert.match(briefLines,/Suno’da dinleyip seçmeni bekleyen 1 şarkı/);
  const pick=byTitle('İç Çöküş');
  assert.equal(await pick.getByRole('link',{name:'Sürüm 2’i Suno’da dinle'}).getAttribute('href'),'https://suno.com/song/c2');
  assert.deepEqual(await pick.locator('button').allTextContents(),['Sürüm 1’i indir','Sürüm 2’i indir','Şimdilik değil']);
  // Silsileyle haber: kart hangi odadan Meczup üzerinden geldiğini söyler; aynı haber Meczup sohbetinde bir kez.
  assert.equal(await brake.locator('.flow-card-from').textContent(),'Müzik Atölyesi → Meczup');
  const chat=await page.evaluate(async()=>{
   const r=await fetch('/api/meczup-sohbet',{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
   return (await r.json()).turns.filter(t=>t.mode==='bildirim').map(t=>t.answer);
  });
  assert.equal(chat.length,3,JSON.stringify(chat));
  assert.ok(chat.every(t=>t.startsWith('Müzik Atölyesi bildirdi · ')));
  assert.ok(chat.some(t=>/dinleyip beğendiğini seçmeni bekliyorum/.test(t)));
  const heights=await page.locator('.suno-card button').evaluateAll(els=>els.map(e=>Math.round(e.getBoundingClientRect().height)));
  assert.ok(heights.every(h=>h>=48),'48 px: '+heights);
  await brake.getByRole('button',{name:'Bu ay devam et',exact:true}).click();
  await page.waitForFunction(()=>![...document.querySelectorAll('.today-brief .suno-card')].some(c=>c.querySelector('.flow-card-head').textContent.endsWith('· Eşik')));
  const state=await page.evaluate(async work=>{
   const r=await fetch('/api/suno?work='+work,{headers:{Authorization:'Bearer '+sessionStorage.getItem('meczup-code')}});
   return r.json();
  },info.work);
  assert.equal(state.jobs.find(j=>j.title==='Eşik').state,'bekliyor');
  assert.equal(state.credits.continued,true);
  assert.match(state.capabilities,/üret ✓ · ses kaydından başla \(eşleşmedi\) · uzat ✓/);
  assert.deepEqual(pageErrors,[]);
  console.log('PASS: Suno kartları (fren → bu ay devam, elle görevde söz birebir + kopyala, 48 px) ve yetenek haritası');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
