// Tur 3, 18: Sosyal Medya odasının haritasında paylaşım yapılan her yer görünür (Threads ve Facebook dahil). Yeni ajan ve düğme yoktur:
// Threads'e X'in, Facebook'a Instagram'ın ajanı bakar. Harita ekranın en büyük parçası kalır.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
import workspace_tools,yayin_plani
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/','yerler':list(yayin_plani.LIMITS),'oda':workspace_tools.ROOMS['social'],'ajan':sum(map(len,workspace_tools.ROOMS.values()))}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  assert.equal(info.ajan,30);
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  for(const [ad,width,height] of [['yatay',1280,800],['dikey',800,1280],['dar',600,960]]){
   const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'});page.setDefaultTimeout(15000);
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.locator('button[data-graph-room=social]').click();await page.waitForTimeout(500);
   const harita=await page.evaluate(()=>{
    const k=x=>x.getBoundingClientRect(),g=k(document.getElementById('room-graph')),u=[...document.querySelectorAll('#graph-agents .agent-object')];
    const yazi=u.map(x=>({ad:x.innerText.trim(),r:k(x.querySelector('.graph-label'))})),diger=[...document.querySelectorAll('#graph-nodes .graph-node, #graph-hub')].map(k);
    const orter=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1;
    return {yazi:yazi.map(y=>y.ad),tasan:yazi.filter(y=>y.r.left<g.left||y.r.right>g.right||y.r.bottom>g.bottom).map(y=>y.ad),
     ortusen:yazi.filter((y,i)=>yazi.some((z,j)=>j!==i&&orter(y.r,z.r))||diger.some(d=>orter(y.r,d))).map(y=>y.ad),alan:g.width*g.height/(innerWidth*innerHeight)};});
   console.log(ad,JSON.stringify(harita));
   const soz=harita.yazi.join(' ').split(/\s+/);
   for(const yer of info.yerler)assert.ok(soz.includes(yer),`${ad}: ${yer} haritada yok`);
   assert.equal(harita.yazi.length,info.oda.length);assert.deepEqual(harita.tasan,[]);assert.deepEqual(harita.ortusen,[]);
   assert.ok(harita.alan>=.45,`${ad}: harita ekranın en büyük parçası değil (${harita.alan})`);
   if(process.env.GORUNTU)await page.screenshot({path:`${process.env.GORUNTU}/t3-oda-${ad}.png`});
   for(const [ajan,yer] of [['X','Threads'],['Instagram','Facebook']]){
    await page.locator('#graph-agents .agent-object').filter({hasText:new RegExp('^\\S*\\s*'+ajan)}).last().click();
    await page.locator('#agent-about').filter({hasText:yer}).waitFor();
    if(process.env.GORUNTU&&ajan==='X')await page.screenshot({path:`${process.env.GORUNTU}/t3-ajan-${ad}.png`});
    await page.keyboard.press('Escape');}
   assert.deepEqual(errors,[]);await page.close();
  }
  console.log('Tur 3: Sosyal Medya haritası PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
