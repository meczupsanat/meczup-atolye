// S9 (6h + 6k + 6w): telefonun tek yüzeyi Meczup sohbeti — altta yalnız "Meczup" ve "Onay N"; üstte canlı durum + model.
// Sohbet masadaki bileşen (Bugün özeti ilk mesaj, bildirimler, çip, niyet + Geri al); Onay masadaki kartların aynısı
// (ekip teslimi, yayın, Suno, Flow) tek listede; Flow klibi telefondan yüklenir; her hedef ≥ 48 px.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const {assertCleanScreen}=require('./ekran_metni.cjs');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys,os,subprocess,tempfile
sys.path[:0]=['test','sunucu']
from test_phone_deliveries import PhoneDeliveriesTest
import atolye,mcp_tools,suno_music
import workspace_tools as studio
from test_s26_suno_uretim import TOOLS
from test_cinecode_and_mcp_production import synthetic_png
atolye.kick_suno=lambda:None
f=PhoneDeliveriesTest();f.setUp()
fx=f.fx
atolye.API_KEY=''
job,asset=f.pending(workflow=True)
frame=fx.asset('oda.png',synthetic_png())
fx.api('/api/cinecode-islem',{'action':'create','work':fx.work,'title':'Eşik Flow','aspect':'9:16','scenes':[
 {'asset':frame,'duration_ms':2000},
 {'source_kind':'flow_pending','duration_ms':4000,'description':'Yüzü görünmeyen siluet kapıyı açar','audio':True,'audio_note':'kapı gıcırtısı'}]})
LYRICS='Zamanın sonsuzluğunu ararken\\nbir eşikte durdum.'
with atolye.database() as db:
    db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(list(studio.ROOMS)),fx.work))
    tools,skipped=mcp_tools.sort_tools(TOOLS,True)
    mcp_tools.save_tools(db,'suno_official','https://api.suno.com/mcp',tools,skipped,'suno_official')
    suno_music.refresh_map(db)
    c=suno_music.create(db,work=fx.work,title='İç Çöküş',style='piyano',lyrics=LYRICS,lyrics_source='talimat')
    db.execute("UPDATE suno_jobs SET state='secim',note='Suno 2 sürüm üretti.',remote=? WHERE id=?",
               (json.dumps({'clips':[{'id':'c1','url':'https://cdn1.suno.ai/c1.mp3'},{'id':'c2','url':'https://cdn1.suno.ai/c2.mp3'}]}),c['id']))
    pub=studio.identifier()
    db.execute("INSERT INTO publication(id,platform,account,title,body,work,due,status,created,mode) VALUES(?,?,?,?,?,?,?,?,?,?)",
               (pub,'X','meczup','Eşik · tanıtım','Zamanın sonsuzluğunu ararken… yakında.',fx.work,'2030-01-05T17:00:00+00:00','Onay bekliyor',studio.stamp(),'test'))
mcp_tools.KEYS['suno_official']='tok'
clip=os.path.join(tempfile.mkdtemp(),'flow-klip.mp4')
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','lavfi','-i','color=c=navy:s=720x1280:d=4:r=24','-f','lavfi','-i','sine=duration=4',
 '-c:a','aac','-shortest','-c:v','libx264','-pix_fmt','yuv420p',clip],check=True)
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
 print(json.dumps({'phone':f.address,'admin':fx.address,'code':f.code,'token':atolye.TOKEN,'work':fx.work,'job':job,'suno':c['id'],'pub':pub,'clip':clip}),flush=True)
 signal.pause()
finally:f.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 try{
  const info=await new Promise((resolve,reject)=>{readline.createInterface({input:fixture.stdout}).once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).hostname==='127.0.0.1'?route.continue():route.abort());
  await page.goto(info.phone+'/telefon#baglan='+info.code);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  const small=()=>page.evaluate(()=>[...document.querySelectorAll('button,select,summary,a[href],textarea')]
   .filter(n=>n.offsetParent&&n.getBoundingClientRect().width>0&&n.getBoundingClientRect().height<47.5)
   .map(n=>(n.textContent||n.getAttribute('aria-label')||n.tagName).trim().slice(0,30)+':'+Math.round(n.getBoundingClientRect().height)));
  // Altta yalnız iki sekme; eski Hızlı Talimat / yönlendirme / Yeni talimat formu yok.
  // Yük altında "Bağlı" yazısı özetten önce gelebilir: Onay sayısı boyanana kadar bekle.
  await page.waitForFunction(()=>document.getElementById('phone-count')?.textContent==='4');
  assert.deepEqual((await page.locator('.phone-tabs button').allTextContents()).map(t=>t.replace(/\s+/g,' ').trim()),['Meczup','Onay 4']);
  for(const gone of [/Hızlı Talimat/,/Yönlendirme/,/Eşik örneği/,/Yerel demo/,/Yeni talimat/]) assert.equal(await page.getByText(gone).filter({visible:true}).count(),0,String(gone));
  // Üstte tek satır: canlı durum + model durumu.
  await page.waitForFunction(()=>document.getElementById('phone-live').textContent.startsWith('Sakin'));
  assert.equal(await page.locator('#phone-model').textContent(),'Model bağlı değil · yerel çalışma');
  // Meczup sohbeti: Bugün özeti ilk mesaj; odalardan haber Meczup'un ağzından; çip ve model seçicisi.
  const brief=page.locator('#phone-chat-host .meczup-dialogue-turn.is-brief');await brief.waitFor();
  assert.match(await brief.innerText(),/Flow’da üretilecek 1 sahne var/);
  assert.equal(await page.locator('#phone-chat-host .chat-transcript > article').first().evaluate(n=>n.classList.contains('is-brief')),true);
  const notices=await page.locator('#phone-chat-host .meczup-dialogue-turn.is-notice').allInnerTexts();
  assert.ok(notices.some(t=>/Müzik Atölyesi bildirdi · Eşik:/.test(t)),notices.join('\n'));
  assert.ok(notices.some(t=>/Görsel ve Kurgu \(Video Kurgucusu\) bildirdi · Eşik: “Kısa video” teslimi geldi \(v1\)/.test(t)),notices.join('\n'));
  assert.ok(notices.some(t=>/Sosyal Medya bildirdi · Eşik: “Eşik · tanıtım” X için hazır/.test(t)),notices.join('\n'));
  assert.ok(notices.every(t=>!/Bugün’deki/.test(t)));
  await page.locator('#phone-chat-host .chat-context-chip').waitFor();
  // M12 (sahip, 5 Aralık): telefonda da sohbete dosya eklenir (📎; sohbetin eserine girer).
  assert.equal(await page.locator('#phone-chat-host').getByRole('button',{name:'Dosya ekle'}).count(),1);
  await page.locator('#phone-chat-host .chat-settings summary').click();
  assert.equal(await page.locator('#phone-chat-host .chat-settings').getByText('Model',{exact:true}).count(),1);
  await page.locator('#phone-chat-host .chat-settings summary').click();
  // Niyet kuralı + tek dokunuş Geri al (masadaki bileşen).
  // L14 (Ö11): Gönder yazma kutusunun yanında (aynı satır, sağda).
  const sameRow=await page.evaluate(()=>{const t=document.querySelector('#phone-chat-host textarea[data-chat-input]').getBoundingClientRect();
   const g=document.querySelector('#phone-chat-host .chat-send').getBoundingClientRect();return g.left>=t.right-1&&g.top<t.bottom&&g.bottom>t.top;});
  assert.ok(sameRow,'Gönder yazma kutusunun yanında değil');
  await page.locator('#phone-chat-host textarea[data-chat-input]').fill('Eşik için klip girişi hazırla');
  await page.getByRole('button',{name:'Gönder',exact:true}).click();
  const launch=page.locator('#phone-chat-host .chat-launch').last();
  await launch.getByText(/İş başladı · Seçilen odalar: Görsel ve Kurgu/).waitFor();
  await launch.getByRole('button',{name:'Geri al',exact:true}).click();
  await page.locator('#phone-chat-host .chat-launch').last().getByText('Geri alındı').waitFor();
  assert.deepEqual(await small(),[],'Meczup sekmesi 48 px');
  // Onay: tek liste, her kart kimden geldiğini söyler.
  await page.locator('[data-phone-tab="approvals"]').click();
  await page.locator('#phone-unified-host .suno-card').waitFor();
  const from=await page.locator('#phone-unified-host .flow-card-from').allTextContents();
  for(const who of ['Müzik Atölyesi → Meczup','Görsel ve Kurgu → Meczup','Sosyal Medya → Meczup','Görsel ve Kurgu (Video Kurgucusu) → Meczup'])
   assert.ok(from.includes(who),who+' · '+from);
  const suno=page.locator('#phone-unified-host .suno-card');
  assert.deepEqual(await suno.locator('button').allTextContents(),['Sürüm 1’i indir','Sürüm 2’i indir','Şimdilik değil']);
  assert.equal(await suno.getByRole('link',{name:'Sürüm 1’i Suno’da dinle'}).getAttribute('href'),'https://suno.com/song/c1');
  // Yayın: dokununca içerik + kontrol kutusu + Onayla; onaylanınca liste ve sayı düşer.
  const pub=page.locator('[data-phone-card="yayin:'+info.pub+'"]');
  assert.match(await pub.locator('summary').innerText(),/Yayın onayı · X · /);
  await pub.locator('summary').click();
  const approve=pub.getByRole('button',{name:'Onayla',exact:true});
  // L14 (Ö17): açılınca karar düğmeleri ekranda (alttaki sekme çubuğunun üstünde).
  await page.waitForTimeout(300);
  const seen=await approve.evaluate(n=>{const r=n.getBoundingClientRect(),bar=document.querySelector('.phone-tabs').getBoundingClientRect();return r.top>=0&&r.bottom<=bar.top+1;});
  assert.ok(seen,'Onayla düğmesi ekranda değil');
  assert.equal(await approve.isDisabled(),true);
  await pub.getByLabel('Hesabı, içeriği ve saati kontrol ettim.').check();
  assert.deepEqual(await small(),[],'Onay sekmesi 48 px');
  await approve.click();
  await page.waitForFunction(id=>!document.querySelector('[data-phone-card="yayin:'+id+'"]'),info.pub);
  await page.waitForFunction(()=>document.getElementById('phone-count').textContent==='3');
  // Flow klibi telefondan: doğrudan tablete yüklenir ve sahnesine yerleşir (kart listeden düşer).
  const flow=page.locator('#phone-unified-host .flow-card',{hasText:'Flow’da üret'});
  await flow.locator('input[type=file]').setInputFiles(info.clip);
  await page.waitForFunction(()=>document.getElementById('phone-count').textContent==='2',null,{timeout:20000});
  assert.equal(await page.locator('#phone-unified-host .flow-card',{hasText:'Flow’da üret'}).count(),0);
  // Ekip teslimi: kart → mevcut güvenli inceleme ekranı.
  await page.locator('.phone-approval',{hasText:'Ekip teslimi · v1'}).locator('summary').click();
  await page.getByRole('button',{name:'Teslim v1 incele',exact:true}).click();
  await page.getByRole('heading',{name:'Ekip teslimi · v1',exact:true}).waitFor();
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  assert.deepEqual(pageErrors,[]);
  await assertCleanScreen(page,'s9_telefon · page');
  console.log('PASS: S9 telefon — iki sekme, tek satır durum, sohbet (özet, bildirim, çip, Geri al), tek Onay listesi (yayın, Suno, Flow klibi, ekip teslimi), 48 px');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exitCode=1;});
