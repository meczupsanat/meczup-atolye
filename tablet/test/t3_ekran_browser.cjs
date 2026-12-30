// Tur 3 (11–14, 18b): alttaki Meczup kutusunda yazı taşmaz, yazma ipucu kesilmez; ilgisiz geri düğmesi çıkmaz; uyarı Gönder'in,
// pencere üst çubuğun, Bugün/Ayarlar simgesi yazının üstüne binmez; "Kaldığımız yer" listesi yazma alanını örtmez.
// Tablet yatay, tablet dikey ve dar ekran; ayrıca tabletin yazı boyutu büyütülmüşken.
const assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process'),readline=require('node:readline');const {chromium}=require('playwright');
const HABER='Bugünkü 08:00 piyasa özeti yazılmadı · tablet uykudaydı ya da Atölye kapalıydı. İstersen şimdi yazayım.';
(async()=>{
 const fixture=spawn('python3',['-u','-W','ignore','-c',`
import json,signal,sys
sys.path[:0]=['test','sunucu']
from deneme_duzeni import Atolye
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
with Atolye() as a:
    a.eser('Fener Bekçisi')
    a.soyle('Merhaba Meczup')
    print(json.dumps({'url':f'http://127.0.0.1:{a.port}/'}),flush=True)
    signal.pause()
`],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','pipe']});
 let browser,stderr='';fixture.stderr.on('data',c=>stderr+=c);
 const sorun=[],bak=(tamam,ne)=>{if(!tamam)sorun.push(ne);};
 try{
  const info=JSON.parse(await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('fixture '+stderr)),60000);
   readline.createInterface({input:fixture.stdout}).once('line',l=>{clearTimeout(t);resolve(l);});}));
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  for(const [ad,width,height,yazi] of [['yatay',1280,800,1],['dikey',800,1280,1],['dar',600,960,1],['yatay, büyük yazı',1280,800,1.3],['dikey, büyük yazı',800,1280,1.3]]){
   const context=await browser.newContext({viewport:{width,height},reducedMotion:'reduce'});const page=await context.newPage();page.setDefaultTimeout(15000);
   const errors=[];page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
   await page.addInitScript(()=>sessionStorage.setItem('meczup-code','deneme-kodu'));
   await page.goto(info.url);await page.waitForFunction(()=>document.getElementById('connection').textContent==='Bağlı');
   await page.locator('#chat-dock-slot textarea[data-chat-input]').waitFor();
   await page.evaluate(y=>{if(y!==1)document.documentElement.style.setProperty('font-size',y*100+'%','important');},yazi);
   await page.evaluate(()=>{
    window.kutu=x=>(typeof x==='string'?document.querySelector(x):x).getBoundingClientRect();
    window.ortusur=(a,b)=>{const p=kutu(a),q=kutu(b);return p.width>0&&q.width>0&&p.left<q.right-1&&q.left<p.right-1&&p.top<q.bottom-1&&q.top<p.bottom-1;};
    window.icinde=(a,b)=>{const p=kutu(a),q=kutu(b);return p.left>=q.left-1&&p.right<=q.right+1&&p.top>=q.top-1&&p.bottom<=q.bottom+1;};
    window.ipucu=()=>{const t=document.querySelector('#chat-dock-slot textarea[data-chat-input]'),s=getComputedStyle(t),c=document.createElement('canvas').getContext('2d');
     c.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const yer=t.clientWidth-parseFloat(s.paddingLeft)-parseFloat(s.paddingRight);
     return {sigar:c.measureText(t.placeholder).width<=yer+.5,yer:Math.round(yer),yazi:t.placeholder};};});
   // 11 ve 18b
   await page.evaluate(h=>chatWorkspace.meczupPeek('x','Meczup · 3 saat önce',h),HABER);await page.waitForTimeout(200);
   const alt=await page.evaluate(()=>({baslik:icinde('#meczup-peek > strong','#meczup-peek'),yazi:icinde('#meczup-peek-text','#meczup-peek'),
    satir:kutu('#meczup-peek > strong').height<2*parseFloat(getComputedStyle(document.querySelector('#meczup-peek > strong')).fontSize),
    gonder:kutu('#chat-dock-slot .chat-send').right<=kutu('#desk-stage').right+1,harita:kutu('#desk-stage').height>=innerHeight*.6,ipucu:ipucu()}));
   bak(alt.baslik&&alt.yazi&&alt.satir,`${ad}: Meczup kutusunda yazı taşıyor`);
   bak(alt.gonder,`${ad}: Gönder ekranın dışına çıkıyor`);bak(alt.harita,`${ad}: harita ekranın en büyük parçası değil`);
   bak(alt.ipucu.sigar,`${ad}: ipucu kesik (${alt.ipucu.yer} px): ${alt.ipucu.yazi}`);
   for(const [dugme,panel,baslik] of [['#open-today','#today','#today-title'],['#open-settings','#desk-settings','#desk-settings > h2']]){
    await page.locator(dugme).click();await page.waitForTimeout(250);
    const acik=await page.evaluate(([d,p])=>{const g=kutu('#chat-dock-slot textarea'),q=kutu(p),t=document.querySelector('#chat-dock-slot textarea');
     const ustunde=document.elementFromPoint(g.left+4,g.top+g.height/2);
     return {gorunur:g.right>q.left&&g.left<q.right?g.left>=q.left&&g.right<=q.right?'örtük':'yarım':'açık',ustunde:ustunde===t,...ipucu()};},[dugme,panel]);
    bak(acik.gorunur!=='yarım',`${ad}: ${dugme} açıkken yazma alanı yarım örtülü`);
    bak(acik.gorunur==='örtük'||acik.sigar,`${ad}: ${dugme} açıkken ipucu kesik (${acik.yer} px): ${acik.yazi}`);
    // 13: panel kaydırılınca simge yazının üstüne binmez
    await page.evaluate(p=>{const n=document.querySelector(p);n.append(Object.assign(document.createElement('div'),{className:'dolgu'}));n.lastElementChild.style.height='2000px';},panel);
    for(const kay of [0,60,110,170]){
     const alti=await page.evaluate(([d,p,b,k])=>{const n=document.querySelector(p);n.scrollTop=k;const q=kutu(d),h=document.querySelector(b);
      const kalan=[...n.querySelectorAll('h2,h3,strong,p,a,li,button,summary,label,select')]
       .filter(x=>x!==h&&!x.closest('.today-header > div:first-child')&&x.offsetParent&&ortusur(x,document.querySelector(d)));
      return kalan.filter(x=>{const r=kutu(x);const x1=Math.max(r.left,q.left)+2,y1=Math.max(r.top,q.top)+2;
       const s=document.elementsFromPoint(x1,y1).filter(e=>!e.closest(d));return s[0]&&(s[0]===x||x.contains(s[0]));}).map(x=>x.textContent.trim().slice(0,30));},[dugme,panel,baslik,kay]);
     bak(!alti.length,`${ad}: ${dugme} simgesi yazının üstünde (${kay} px kayınca): ${alti.join(' | ')}`);
    }
    await page.evaluate(p=>{document.querySelector(p+' > .dolgu').remove();document.querySelector(p).scrollTop=0;},panel);
    await page.locator(dugme).click();await page.waitForTimeout(100);
   }
   // 12: kapatılan pencere sonraki pencereye "geri" düğmesi bırakmaz; pencere içinden gidilen yerde düğme durur
   await page.locator('#open-works').click();await page.getByRole('heading',{name:'Eserler',exact:true}).waitFor();
   const ust=await page.evaluate(()=>kutu('#desk-dialog').top>=kutu('header.top').bottom);bak(ust,`${ad}: pencere üst çubuğun üstünde`);
   await page.locator('#desk-close').click();
   await page.evaluate(()=>studioSection('Bağlantılar'));
   bak(await page.locator('.studio-back-btn').count()===0,`${ad}: kapatılmış pencereye geri düğmesi`);
   await page.evaluate(()=>studioSection('Google raporları'));
   assert.equal(await page.locator('.studio-back-btn').textContent(),'← Bağlantılar');
   await page.evaluate(()=>openDesk(byId('queue'),'Görevler'));await page.evaluate(()=>studioSection('Kurallar'));
   bak(await page.locator('.studio-back-btn').count()===0,`${ad}: Görevler'den açılan pencerede ilgisiz geri düğmesi`);
   // 13: uzun pencere ve elle taşınan pencere üst çubuğu örtmez
   await page.evaluate(()=>{document.querySelector('#desk-content .studio-panel:not([hidden])').append(Object.assign(document.createElement('div'),{className:'uzun'}));document.querySelector('.uzun').style.height='3000px';});
   bak(await page.evaluate(()=>kutu('#desk-dialog').top>=kutu('header.top').bottom),`${ad}: uzun pencere üst çubuğu örtüyor`);
   const tut=await page.locator('#desk-titlebar').boundingBox();
   await page.mouse.move(tut.x+tut.width/2+40,tut.y+tut.height/2);await page.mouse.down();await page.mouse.move(tut.x+tut.width/2+40,2,{steps:4});await page.mouse.up();
   bak(await page.evaluate(()=>kutu('#desk-dialog').top>=kutu('header.top').bottom),`${ad}: taşınan pencere üst çubuğu örtüyor`);
   await page.locator('#desk-dialog .window-reset').click();await page.locator('#desk-close').click();
   // 13: uyarı hangi pencerede çalışılıyorsa orada, yazma alanını örtmeden
   const uyari=async(gonder,ne)=>{await page.evaluate(()=>notify('Kaydedildi. Yarın sabah yeniden bakacağım, bir değişiklik olursa sana söylerim.'));
    const o=await page.evaluate(g=>{const f=[...document.querySelectorAll(g)].find(x=>x.offsetParent);const n=document.getElementById('notice');
     return {gonder:ortusur(n,f),yazma:ortusur(n,f.closest('form').querySelector('textarea')),gorunur:kutu(n).height>0};},gonder);
    bak(o.gorunur&&!o.gonder&&!o.yazma,`${ad}: uyarı ${ne} Gönder'in ya da yazının üstünde`);};
   await uyari('#chat-dock-slot .chat-send','alt satırda');
   await page.locator('#meczup-peek').click();await page.locator('#desk-bottom.is-open .chat-send').waitFor();
   bak(await page.evaluate(()=>kutu('#desk-bottom').top>=kutu('header.top').bottom),`${ad}: Meczup penceresi üst çubuğun üstünde`);
   await uyari('#desk-bottom .chat-send','Meczup penceresinde');
   // 14: "Kaldığımız yer" listesi yazma alanını ve kendi düğmesini örtmez
   await page.locator('#desk-bottom .chat-context-chip').click();
   const liste=page.locator('#desk-bottom [aria-label="Kaldığımız yeri değiştir"]');await liste.waitFor();
   const cipe=()=>page.evaluate(()=>document.querySelector('#desk-bottom .chat-context-chip').click());
   const cip=async()=>page.evaluate(()=>{const m=document.querySelector('#desk-bottom [aria-label="Kaldığımız yeri değiştir"]');
    return ['.chat-context-chip','.chat-send','textarea'].filter(s=>ortusur(m,document.querySelector('#desk-bottom '+s))).join(', ')+(kutu(m).top<0||kutu(m).left<0||kutu(m).right>innerWidth?' ekran dışı':'');});
   bak(!await cip(),`${ad}: liste şunları örtüyor: ${await cip()}`);
   if(process.env.GORUNTU&&yazi===1)await page.screenshot({path:`${process.env.GORUNTU}/t3-sohbet-${ad}.png`});
   await cipe();await page.locator('#meczup-close').click();
   await cipe();await liste.waitFor();
   bak(!await cip(),`${ad}: küçük satırda liste şunları örtüyor: ${await cip()}`);await cipe();
   await page.evaluate(()=>showConversation('Redaktör','Redaktör'));await page.locator('.chat-frame:not(.is-docked) form.chat-composer button[type=submit]').waitFor();
   bak(await page.evaluate(()=>kutu('.chat-frame:not(.is-docked)').top>=kutu('header.top').bottom&&kutu('.chat-frame:not(.is-docked)').bottom<=innerHeight),`${ad}: oda sohbeti üst çubuğun üstünde`);
   await uyari('.chat-frame:not(.is-docked) form.chat-composer button[type=submit]','oda sohbetinde');
   await page.locator('.chat-frame:not(.is-docked) [aria-label$="sohbetini kapat"]').click();
   await page.evaluate(()=>notify('Pencere kapandıktan sonra da görünür.'));assert.equal(await page.locator('main > #notice').isVisible(),true);
   assert.equal(await page.locator('.chat-context-menu').count(),1);  // sağ tık menüsü tek; liste onun biçimini almaz
   assert.deepEqual(errors,[]);await context.close();
  }
  assert.deepEqual(sorun,[]);
  console.log('Tur 3: taşma, geri düğmesi, örtüşme, menü adı ve yazma ipucu PASS');
 }finally{await browser?.close();fixture.kill();}
})().catch(e=>{console.error(e);process.exit(1);});
