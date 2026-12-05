// S8 MP4 istasyonu: Ayarlar → Kurallar ve kurulum'da (M3b-5b) durum satırı, bir kez eşleme kodu (adresle), eşli bilgisayar ve kuyrukta
// tek dokunuşla "Geri al". İş kendiliğinden sıraya girer; "şimdi işle" düğmesi yok.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,mp4_station,cinecode_studio
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
atolye.STATION_PORT=8766
mp4_station.tailscale_ip=lambda:'100.101.102.103'
with atolye.database() as db:
    board={'id':'b'*32,'title':'Eşik 2.5D','version':3,'scenes':[],'rendered_mp4_asset':''}
    mp4_station._insert(db,'storyboard',fx.work,'board:'+'b'*32,'2.5D MP4 · Eşik 2.5D · s3',{'board':board,'files':[],'room':'Kurgu','agent':'Video Kurgucusu'},('ffmpeg',))
mp4_station._valid=lambda db,job:''
def pair(*_):
    with atolye.database() as db:
        db.execute('BEGIN IMMEDIATE')
        code=mp4_station.new_code(db,[])['code']
        mp4_station.pair(db,{'code':code,'name':'MacBook','platform':'mac','capabilities':{'ffmpeg':True}})
    print(json.dumps({'paired':True}),flush=True)
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
signal.signal(signal.SIGUSR1,pair)
try:
 print(json.dumps({'url':fx.address,'token':atolye.TOKEN}),flush=True)
 while True:signal.pause()
finally:fx.doCleanups()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',chunk=>stderr+=chunk);
 const lines=readline.createInterface({input:fixture.stdout});
 const nextLine=()=>new Promise((resolve,reject)=>{lines.once('line',line=>resolve(JSON.parse(line)));fixture.once('exit',code=>reject(Error(code+' '+stderr)));});
 try{
  const info=await nextLine();
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  const page=await browser.newPage({viewport:{width:1280,height:800}});page.setDefaultTimeout(15000);
  const pageErrors=[];page.on('pageerror',error=>pageErrors.push(error.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===info.url?route.continue():route.abort());
  await page.addInitScript(token=>sessionStorage.setItem('meczup-code',token),info.token);await page.goto(info.url);
  await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
  await page.locator('#open-settings').click();
  await page.locator('#desk-settings:not([inert]) #open-setup').click();
  const summary=page.locator('summary').filter({hasText:/^MP4 istasyonu/});
  await summary.click();
  await page.getByText(/^Eşli bilgisayar yok · 1 iş bekliyor\./).waitFor();
  await page.locator('summary').filter({hasText:/^MP4 istasyonu · 1 iş$/}).waitFor();
  assert.equal(await page.getByRole('button',{name:/Şimdi işle|Şimdi üret/}).count(),0);
  await page.getByRole('button',{name:'Bilgisayarı eşle'}).click();
  const code=page.locator('[data-station-code]');
  await code.waitFor();
  assert.match(await code.textContent(),/^Eşleştirme kodu: [A-Z2-9]{4}-[A-Z2-9]{4} \(15 dakika geçerli\)$/);
  await page.getByText('Atölye adresi: http://100.101.102.103:8766').waitFor();
  await page.getByText(/istasyon\.command · Windows: istasyon\.cmd/).waitFor();
  // Bilgisayar eşleşti → satır onu gösterir, eşleşme kaldırılabilir.
  fixture.kill('SIGUSR1');assert.equal((await nextLine()).paired,true);
  await summary.click();await summary.click();
  await page.getByText(/^Bilgisayar: MacBook · az önce · 1 iş sırada \(bilgisayar açılınca işlenir\)$/).waitFor();
  await page.getByRole('button',{name:'Eşleşmeyi kaldır'}).waitFor();
  await page.getByRole('button',{name:'Başka bilgisayar ekle'}).waitFor();
  // Kuyruktaki iş tek dokunuşla geri alınır.
  const job=page.locator('[data-station-job="queued"]');
  await job.getByText('2.5D MP4 · Eşik 2.5D · s3').waitFor();
  const undo=job.getByRole('button',{name:'Geri al'});
  const box=await undo.boundingBox();assert.ok(box.height>=44,'dokunma alanı: '+box.height);
  await undo.click();
  await page.locator('[data-station-job="cancelled"]').getByText(/İptal · Sahip geri aldı\./).waitFor();
  await page.getByText(/sıra boş$/).waitFor();
  await page.setViewportSize({width:390,height:844});
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);
  assert.ok(overflow<=1,'yatay taşma: '+overflow);
  assert.deepEqual(pageErrors,[]);
  console.log('mp4 istasyonu browser ok');
 }finally{if(browser)await browser.close();fixture.kill('SIGTERM');}
})().catch(error=>{console.error(error);process.exit(1);});
