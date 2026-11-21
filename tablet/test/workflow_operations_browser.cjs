// Run with: node test/workflow_operations_browser.cjs
// Requires Playwright and Chromium. Tests the actual cards in a browser with a
// stub API; provider requests and credit spending are impossible here.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {chromium} = require('playwright');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium',
    headless: true, args: ['--no-sandbox'],
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.stack || error.message));
    await page.setContent('<button id="phone-publication" hidden></button><main></main><p id="notice"></p>');
    await page.addScriptTag({content: `
      const rooms = {}, isPhone = true;
      const byId = id => document.getElementById(id);
      function element(tag, text = '', className = '') {
        const node = document.createElement(tag);
        node.textContent = text; node.className = className; return node;
      }
      function button(text, handler) {
        const node = element('button', text); node.type = 'button';
        node.addEventListener('click', handler); return node;
      }
      function notify(message) { byId('notice').textContent = message; }
      let requests = [], refreshed = 0, token = 'local-test';
      async function api(url, body) {
        requests.push({url, body});
        if (url === '/api/muzik-onizle') return {request_id:'music-request', approval:'music-approval',
          tool:'Google Lyria', model:'lyria-3-clip-preview', seconds:30, estimate:40000,
          prompt:body.prompt, source:'https://aistudio.google.com/docs/pricing#lyria-3', checked:'2026-11-14'};
        if (url.endsWith('-onizle')) return {
          id:body.id, attempt:body.attempt, name:'Altyazı', mode:'manual',
          tool:'Deneme altyazı aracı', paid:true, estimate:null, currency:'kredi', approval:'demo-token'
        };
        return {id:body.id};
      }
    `});
    await page.addScriptTag({path: path.resolve(__dirname, '../sunucu/web/calisma.js')});
    assert.equal(await page.evaluate(() => operationCost({paid:true, estimate:12500, currency:'Deneme kredisi'})),
      'Tahmini maliyet · 12,5 Deneme kredisi');
    const mount = async (paid, state = 'Hata') => page.evaluate(({paid, state}) => {
      requests = []; refreshed = 0; byId('notice').textContent = '';
      const operation = {id:'subtitle', attempt:1, name:'Altyazı', state, tool:'Deneme altyazı aracı',
        paid, estimate:paid ? null : 0, currency:'kredi', error:state === 'Hata' ? 'Zaman kodu okunamadı.' : '',
        last_success:{name:'Kurgu', output:'Kurgu tamamlandı.', asset:'edit', asset_name:'esik.mp4'},
        attempts:[], can_run:state === 'Hata'};
      document.querySelector('main').replaceChildren(operationCard(operation, [], async () => { refreshed++; }));
    }, {paid, state});

    await mount(true);
    await page.getByText('Altyazı · Hata', {exact:true}).waitFor();
    await page.getByText('Hata nedeni · Zaman kodu okunamadı.', {exact:true}).waitFor();
    await page.getByText('Son başarılı çıktı · Kurgu · Kurgu tamamlandı.', {exact:true}).waitFor();
    assert.equal(await page.getByRole('button', {name:'esik.mp4', exact:true}).count(), 1);
    await page.getByRole('button', {name:'Yeniden dene', exact:true}).click();
    await page.getByText('Altyazı · Deneme altyazı aracı', {exact:true}).waitFor();
    assert.match(await page.locator('main').innerText(), /Maliyet bilinmiyor/);
    assert.deepEqual(await page.evaluate(() => requests.map(row => row.url)), ['/api/ekip-islem-onizle']);
    await page.getByRole('button', {name:'Bu denemeyi onayla ve başlat', exact:true}).click();
    await page.getByText('Bu deneme için onay kutusunu işaretle.', {exact:true}).waitFor();
    assert.equal(await page.evaluate(() => requests.length), 1);
    await page.getByRole('checkbox').check();
    await page.getByRole('button', {name:'Bu denemeyi onayla ve başlat', exact:true}).click();
    await page.waitForFunction(() => refreshed === 1);
    assert.deepEqual(await page.evaluate(() => requests[1]), {url:'/api/ekip-islem-calistir',
      body:{id:'subtitle', attempt:1, approval:'demo-token', confirmed:true}});

    await mount(true);
    await page.getByRole('button', {name:'Yeniden dene', exact:true}).click();
    await page.getByRole('button', {name:'Vazgeç', exact:true}).click();
    assert.equal(await page.evaluate(() => requests.length), 1);
    assert.equal(await page.getByRole('button', {name:'Yeniden dene', exact:true}).count(), 1);

    await mount(false);
    await page.getByRole('button', {name:'Yeniden dene', exact:true}).click();
    await page.waitForFunction(() => refreshed === 1);
    assert.deepEqual(await page.evaluate(() => requests), [{url:'/api/ekip-islem-calistir', body:{id:'subtitle', attempt:1}}]);
    await mount(false, 'Tamamlandı');
    assert.equal(await page.getByRole('button', {name:'Yeniden dene', exact:true}).count(), 0);

    // Lyria preview never dispatches generation; edits invalidate the approval.
    await page.evaluate(() => {
      requests = []; refreshed = 0;
      showWork = async () => { refreshed++; };
      document.querySelector('main').replaceChildren(musicDraftControls({id:'work', title:'Eşik'}));
      document.querySelector('main details').open = true;
    });
    await page.getByLabel('Üretim briefi', {exact:true}).fill('Yalnız yerel deneme metni.');
    await page.getByRole('button', {name:'Lyria üretimini önizle', exact:true}).click();
    await page.getByText('Google Lyria · lyria-3-clip-preview · 30 saniye', {exact:true}).waitFor();
    assert.match(await page.locator('main').innerText(), /0,04 USD/);
    assert.deepEqual(await page.evaluate(() => requests.map(row => row.url)), ['/api/muzik-onizle']);
    await page.getByRole('button', {name:'Bu müzik üretimini onayla ve başlat', exact:true}).click();
    assert.equal(await page.evaluate(() => requests.length), 1);
    await page.getByLabel('Üretim briefi', {exact:true}).fill('Değişen yerel metin.');
    assert.equal(await page.getByRole('button', {name:'Bu müzik üretimini onayla ve başlat', exact:true}).count(), 0);
    await page.getByRole('button', {name:'Lyria üretimini önizle', exact:true}).click();
    await page.getByRole('checkbox').check();
    await page.getByRole('button', {name:'Bu müzik üretimini onayla ve başlat', exact:true}).click();
    await page.waitForFunction(() => refreshed === 1);
    assert.equal(await page.evaluate(() => requests.at(-1).url), '/api/muzik-uret');
    assert.deepEqual(await page.evaluate(() => requests.at(-1).body), {work:'work', name:'Eşik',
      prompt:'Değişen yerel metin.', request_id:'music-request', approval:'music-approval', consent:true});

    // The real production result form submits the selected operation and attempt,
    // rather than immediately submitting the entire team job for approval.
    await page.evaluate(() => {
      requests = []; refreshed = 0;
      showProduction = async () => { refreshed++; };
      window.fetch = async (url, options) => {
        requests.push({url, name:options.body.name});
        return {ok:true, json:async () => ({id:'video', state:'Tamamlandı'})};
      };
      const quote = {id:'quote', title:'Eşik kurgusu', state:'Elle üretim onaylandı', kind:'Video',
        room:'Kurgu', agent:'Video Kurgucusu', brief:'Deneme', chosen:0,
        options:[{provider:'Google Flow', model:'Veo 3.1 Lite', resolution:'720p', count:1,
          seconds:8,total:10000,currency:'Flow kredisi',certainty:'Tahmini',settings:'9:16',rationale:'Deneme'}]};
      const jobs = [{id:'job', title:'Kurgu ve altyazı', room:'Kurgu', agent:'Video Kurgucusu', state:'Açık',versions:[],
        operations:[{id:'edit', name:'Kurgu', mode:'manual', state:'Sonuç bekleniyor', attempt:2},
          {id:'subtitle', name:'Altyazı', mode:'manual', state:'Bekliyor', attempt:0}]}];
      document.querySelector('main').replaceChildren(productionCard(quote, {id:'work'}, jobs));
    });
    await page.getByLabel('Sonucun bağlanacağı ekip görevi', {exact:true}).selectOption('job');
    const operation = page.getByLabel('Sonucun bağlanacağı işlem', {exact:true});
    assert.deepEqual(await operation.locator('option').allTextContents(), ['İşlem seç', 'Kurgu · deneme 2']);
    await operation.selectOption('edit');
    await page.getByLabel('Harcanan toplam kredi', {exact:true}).fill('10');
    await page.getByLabel('Sonuç dosyası (birden fazla çıktı için ZIP)', {exact:true}).setInputFiles({
      name:'esik.mp4', mimeType:'video/mp4', buffer:Buffer.from('local-video-fixture')});
    await page.getByRole('button', {name:'Üretim sonucunu kaydet', exact:true}).click();
    await page.waitForFunction(() => refreshed === 1);
    const sent = await page.evaluate(() => requests[0]);
    const query = new URL(sent.url, 'http://local.test').searchParams;
    assert.equal(query.get('operation'), 'edit');
    assert.equal(query.get('operation_attempt'), '2');
    assert.equal(query.get('job'), 'job');

    // Execute the real task-form handler: a failed transport must keep the paid
    // request ID for the next submit, rather than queueing a second task.
    const taskSource = fs.readFileSync(path.resolve(__dirname, '../sunucu/web/atolye.js'), 'utf8');
    const helper = taskSource.match(/function newRequestId\(\) \{[\s\S]*?\n\}/)[0];
    const taskHandler = taskSource.slice(taskSource.indexOf('let pendingTaskRequest;'), taskSource.indexOf('const graphWidth'));
    await page.evaluate(() => {
      requests = []; refreshed = 0;
      document.querySelector('main').innerHTML = `<form id="task-form">
        <input id="title" value="Deneme"><textarea id="brief">Yerel deneme</textarea>
        <select id="mode"><option value="gemini">Gemini</option></select>
        <label><input id="consent" type="checkbox" checked>Onay</label>
        <div id="consent-area"></div><select id="task-work"><option value="work">Eşik</option></select>
        <section id="task-skills" hidden><div id="task-skill-items"></div></section>
        <button type="submit">Talimatı gönder</button></form>`;
      api = async (url, body) => {
        requests.push({url, body});
        if (requests.length === 1) throw new Error('Yerel taşıma hatası');
        return {id:'task'};
      };
      window.taskTarget = 'Müzisyen';
      window.taskRoom = '';
      window.taskCompanyJob = '';
      window.setTaskTarget = () => {};
      window.setPhoneTab = () => {};
      window.refresh = async () => { refreshed++; };
    });
    await page.addScriptTag({content:helper + '\n' + taskHandler});
    await page.getByRole('button', {name:'Talimatı gönder', exact:true}).click();
    await page.getByText('Yerel taşıma hatası', {exact:true}).waitFor();
    await page.getByRole('button', {name:'Talimatı gönder', exact:true}).click();
    await page.waitForFunction(() => refreshed === 1);
    const paidSubmits = await page.evaluate(() => requests);
    assert.equal(paidSubmits.length, 2);
    assert.match(paidSubmits[0].body.request_id, /^[a-f0-9]{32}$/);
    assert.deepEqual(paidSubmits[0].body, paidSubmits[1].body);
    assert.deepEqual(errors, []);
    console.log('PASS: operation retry/consent; Lyria cost/preview/consent; production operation/attempt; paid task ID retained after transport failure');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
