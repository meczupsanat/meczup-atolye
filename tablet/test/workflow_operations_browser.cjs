// Run with: node test/workflow_operations_browser.cjs
// Requires Playwright and Chromium. Tests the actual cards in a browser with a
// stub API; provider requests and credit spending are impossible here.
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium',
    headless: true, args: ['--no-sandbox'],
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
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
      let requests = [], refreshed = 0;
      async function api(url, body) {
        requests.push({url, body});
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
    assert.deepEqual(errors, []);
    console.log('PASS: failure details, saved output, unknown cost, explicit consent, cancel, free retry, completed operation');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
