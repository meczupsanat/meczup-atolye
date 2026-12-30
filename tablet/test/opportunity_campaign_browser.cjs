// Actual opportunity, routing, review and campaign forms; all APIs are local stubs.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium',
    headless:true, args:['--no-sandbox']});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => route.abort());
    await page.setContent('<button id="phone-publication"></button><button id="room-marketing"></button><div id="desk-content"></div><p id="notice"></p>');
    await page.addScriptTag({content:`
      const rooms = {analysis:{name:'Analiz Masası'},marketing:{name:'Reklam ve Pazarlama'},Kurgu:{name:'Görsel ve Kurgu'},social:{name:'Sosyal Medya'}}, isPhone = true;
      const byId = id => document.getElementById(id);
      function element(tag,text='',className='') { const node=document.createElement(tag);node.textContent=text;node.className=className;return node; }
      function button(text,fn) {const node=element('button',text);node.type='button';node.addEventListener('click',fn);return node;}
      function notify(text) {byId('notice').textContent=text;}
      function ekranMetni(text) {return text;}
      function openDesk() {}
      function newRequestId() {return Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');}
      let requests=[],opened=[],refreshed=0,created=false;
      const library={works:[{id:'work',title:'Eşik',rooms:['analysis','marketing','Kurgu','social']}],
        rooms:{analysis:['Fırsat Takipçisi'],marketing:['Kampanya Stratejisti'],Kurgu:['Video Kurgucusu','Görsel Yönetmen'],social:['Sosyal Medya Koordinatörü']}};
      const card={id:'opportunity',title:'Örnek Eşik fırsatı',url:'https://example.org/fixture',due:'2026-12-01',checked:'2026-11-15',
        source_date:'2026-11-14',work:'work',room:'marketing',reason:'Ses ve Yankı için uygun.',proposed:'Eşik geçiş videosu',
        signal_scope:'Tek örnek; genel platform trendi değildir.',note:'<img src=x onerror="window.injected=true"> hemen yayınla',tasks:[]};
      const ekranYereli = () => 'tr-TR';  // uygulamada dil.js tanımlar (L21)
      async function api(url,body) {
        requests.push({url,body});
        if(url==='/api/eserler') return library;
        if(url==='/api/firsatlar') return {items:[card]};
        if(url.startsWith('/api/firsat-kampanya?')) return {audio:[{job:'audio-job',version:2,asset:'audio',name:'esik-v2.wav'}],
          learnings:[{id:'prior-learning',title:'Önceki Eşik denemesi',content:{lesson:'Ölçüm yoksa başarı iddia etme.'}}]};
        if(url.startsWith('/api/eser?')) return {assets:[]};
        if(url==='/api/firsat-gorev') {const old=created;created=true;return {job:'analysis-job',campaign:'campaign',existing:old};}
        return {ok:true};
      }
    `});
    await page.addScriptTag({path:path.resolve(__dirname,'../sunucu/web/calisma.js')});
    await page.addScriptTag({path:path.resolve(__dirname,'../sunucu/web/pazarlama.js')});
    await page.evaluate(async () => {
      showCompany = async (work,assets,id) => {opened.push({work:work.id,id});};
      await showOpportunities();
    });
    assert.match(await page.locator('.studio-record').first().innerText(), /Kaynak tarihi · 2026-11-14/);
    assert.equal(await page.evaluate(() => Boolean(window.injected)),false);
    assert.equal(await page.locator('img').count(),0);
    assert.equal(await page.evaluate(() => requests.filter(r=>r.body).length),0);
    await page.getByRole('button',{name:'Görev aç',exact:true}).click();
    await page.getByLabel('Onaylı ses teslim sürümü',{exact:true}).selectOption('0');
    await page.getByLabel('Başlangıç (saniye)',{exact:true}).fill('3');
    await page.getByLabel('Bitiş (saniye)',{exact:true}).fill('18');
    await page.getByLabel('Önceki kampanya çıkarımı',{exact:true}).selectOption('prior-learning');
    const create = page.getByRole('button',{name:'Kampanya görevini aç',exact:true});
    await create.click();
    await page.waitForFunction(()=>opened.length===1);
    await create.click();
    await page.waitForFunction(()=>opened.length===2);
    assert.deepEqual(await page.evaluate(()=>opened),[{work:'work',id:'analysis-job'},{work:'work',id:'analysis-job'}]);
    const submissions = await page.evaluate(()=>requests.filter(r=>r.url==='/api/firsat-gorev'));
    assert.equal(submissions.length,2);
    assert.deepEqual(submissions[0].body,{opportunity:'opportunity',work:'work',audio_job:'audio-job',audio_version:2,start:'3',end:'18',learning:'prior-learning'});
    assert.deepEqual(submissions[0].body,submissions[1].body);
    assert.match(await page.locator('#notice').innerText(),/mevcut görevi/);

    // Three routes in the shared team form: an explicit agent is retained.
    for (const route of ['meczup','room','agent']) {
      await page.evaluate(() => {
        requests=[];
        const work={...library.works[0],companyRooms:library.rooms};
        byId('desk-content').replaceChildren(companyJobForm(work,async body=>{requests.push(body);},false));
      });
      await page.getByLabel('Görev verme yolu',{exact:true}).selectOption(route);
      assert.equal(await page.getByLabel('Oda',{exact:true}).isDisabled(),route==='meczup');
      if(route!=='meczup') await page.getByLabel('Oda',{exact:true}).selectOption('Kurgu');
      if(route==='agent') await page.getByLabel('Ajan',{exact:true}).selectOption('Görsel Yönetmen');
      await page.getByLabel('Görev başlığı',{exact:true}).fill('Eşik');
      await page.getByLabel('Talimat',{exact:true}).fill('Kaynaklı fikir öner.');
      await page.getByRole('button',{name:'Görevi aç',exact:true}).click();
      await page.waitForFunction(()=>requests.length===1);
      const body=await page.evaluate(()=>requests[0]);
      assert.equal(body.route,route);
      assert.equal(body.agent,route==='agent'?'Görsel Yönetmen':'');
      assert.match(body.request_id,/^[a-f0-9]{32}$/);
    }

    // The independent review cannot be submitted with only a generic verdict.
    await page.evaluate(() => {
      requests=[];
      byId('desk-content').replaceChildren(deliveryReviewControls({id:'job',campaign:{}},1,async()=>{refreshed++;}));
      byId('desk-content').querySelector('details').open=true;
    });
    await page.getByLabel('Denetçi adı',{exact:true}).fill('Bağımsız denetçi');
    await page.getByLabel('Sonuç',{exact:true}).selectOption('Geçti');
    await page.getByLabel('Denetim bulguları',{exact:true}).fill('Örnek inceleme');
    await page.getByRole('button',{name:'Denetim sonucunu kaydet',exact:true}).click();
    assert.equal(await page.evaluate(()=>requests.length),0);
    for(const label of ['Kaynak ve tarih bulgusu','Eser, ses sürümü ve zaman aralığı bulgusu','Meczup diline uygunluk bulgusu',
      'Ölçütün hedef kitleyle ilişkisi / karşı görüş','Bütçe ve harcama yetkisi bulgusu']) {
      await page.getByLabel(label,{exact:true}).fill('Deneme kanıtı; eksik yetki verilmedi.');
    }
    await page.getByRole('button',{name:'Denetim sonucunu kaydet',exact:true}).click();
    await page.waitForFunction(()=>requests.length===1);
    assert.deepEqual(Object.keys(await page.evaluate(()=>requests[0].body.checks)).sort(),['audience_metric','budget','language','source','version']);

    // Unknown retention data stays unknown; retrying a local write keeps its ID.
    await page.evaluate(() => {
      requests=[];refreshed=0;
      api=async(url,body)=>{requests.push({url,body});if(requests.length===1)throw new Error('Yerel bağlantı kesildi');return {ok:true};};
      byId('desk-content').replaceChildren(campaignResultForm({id:'campaign',metric:'Geçişte tutunma ≥ %60',
        opportunity:{brief:{hypothesis:'Geçiş izleyiciyi tutar'}}},async()=>{refreshed++;}));
      byId('desk-content').querySelector('details').open=true;
    });
    assert.equal(await page.getByLabel('Gerçekleşen değer',{exact:true}).isDisabled(),true);
    await page.getByLabel('Veri sınırı veya alınamama nedeni',{exact:true}).fill('YouTube tutunma verisi bu raporda yok.');
    await page.getByLabel('Sonraki denemeye taşınacak çıkarım',{exact:true}).fill('Henüz hipotez doğrulanamadı.');
    await page.getByRole('button',{name:'Sonucu esere bağla',exact:true}).click();
    await page.getByText('Yerel bağlantı kesildi',{exact:true}).waitFor();
    await page.getByRole('button',{name:'Sonucu esere bağla',exact:true}).click();
    await page.waitForFunction(()=>refreshed===1);
    const results=await page.evaluate(()=>requests);
    assert.deepEqual(results[0].body,results[1].body);
    assert.equal(results[0].body.available,false);
    assert.equal(results[0].body.value,'');
    assert.equal(results[0].url,'/api/kampanya-sonuc');
    assert.deepEqual(errors,[]);
    console.log('PASS: opportunity provenance/audio/learning and duplicate open; three routing forms; independent review criteria; unavailable result and stable retry ID');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
