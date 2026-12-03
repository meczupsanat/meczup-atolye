// Real owner UI from stored chat through a reviewed, downloaded goal delivery.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const path = require('node:path');
const {chromium} = require('playwright');

(async () => {
  const server = spawn('python3', ['-u', '-c', `
import json,signal,sys
sys.path[:0]=['test','sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye
fixture=WorkflowOperationsTest()
fixture.setUp()
signal.signal(signal.SIGTERM,lambda *_:sys.exit())
try:
    print(json.dumps({'url':fixture.address,'token':atolye.TOKEN,'work':fixture.work}),flush=True)
    signal.pause()
finally:
    fixture.doCleanups()
`], {cwd:path.resolve(__dirname, '..'),stdio:['ignore','pipe','inherit']});
  let browser;
  try {
    const info = await new Promise((resolve, reject) => {
      readline.createInterface({input:server.stdout}).once('line', line => resolve(JSON.parse(line)));
      server.once('exit', code => reject(new Error('Fixture exited ' + code)));
    });
    browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
    const page = await browser.newPage({viewport:{width:1280,height:900},acceptDownloads:true});
    const errors = [];
    page.on('pageerror', error => errors.push(error.stack));
    page.setDefaultTimeout(12000);
    await page.route('**/*', route => new URL(route.request().url()).origin === info.url ? route.continue() : route.abort());
    await page.addInitScript(token => sessionStorage.setItem('meczup-code', token), info.token);
    await page.goto(info.url);
    await page.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    const button = name => page.getByRole('button', {name, exact:true});
    await page.evaluate(() => showMeczupChat());
    const msg = page.locator('#chat-dock-slot').getByLabel('Meczup’a sohbet mesajı');
    // S12 (b): açık iş talimatı ("… yazsın") artık Meczup tarafından başlatılır; bu senaryo
    // sohbetten parça seçip plan kurmayı sınadığı için mesajlar sohbet biçiminde.
    for (const text of ['Örnek ses seçimini kaydet.', 'Görsel ekip sonraki sahne planını sonra konuşalım.']) {
      await msg.fill(text);
      await page.locator('#chat-dock-slot').getByRole('button',{name:'Gönder',exact:true}).click();
      await page.getByText(text, {exact:true}).waitFor();
    }
    const status = () => page.evaluate(work => api('/api/ekip?work='+work),info.work);
    assert.equal((await status()).jobs.length,0);
    // Mesajdan talimata: Ctrl+tık ile iki mesaj seçilir, şerit "2 mesaj · Derle · Talimata çevir";
    // Derle (model yok → parçalar sırayla) taslağı açar; geçici taslaktan "Plan olarak aç" çok odalı plana aktarır.
    for (const text of ['Örnek ses seçimini kaydet.', 'Görsel ekip sonraki sahne planını sonra konuşalım.']) {
      await page.locator('.meczup-dialogue-turn').getByText(text,{exact:true}).click({modifiers:['Control']});
    }
    const strip = page.getByRole('region',{name:'Seçili mesajlar'});
    await strip.getByText('2 mesaj',{exact:true}).waitFor();
    await strip.getByRole('button',{name:'Derle',exact:true}).click();
    const draft = page.locator('.chat-compile textarea');
    await draft.waitFor();
    assert.equal(await draft.inputValue(),'Örnek ses seçimini kaydet.\n\nGörsel ekip sonraki sahne planını sonra konuşalım.');
    assert.equal((await status()).jobs.length,0);
    await button('Plan olarak aç').click();
    assert.match(await page.getByLabel('Amaç / konuşmadan seçilen talimat').inputValue(), /Örnek ses[\s\S]+sahne planını/);
    const rows = page.locator('.meczup-plan-stage');
    for (const [i, room] of ['Müzisyen','Kurgu'].entries()) {
      const row = rows.nth(i);
      await row.getByLabel('İlgili oda').selectOption(room);
      await row.getByLabel('Bu adımın adı').fill('Örnek adım '+(i+1));
      await row.getByLabel('Ajana verilecek iş').fill('Örnek çalışma için gerekçeli bir taslak hazırla.');
      await row.getByLabel('Teslim için kabul ölçütü').fill('Çıktı açık bir gerekçe içermeli.');
    }
    await button('Planı önizle · henüz görev açılmaz').click();
    assert.equal((await status()).jobs.length,0);
    await button('Bu planı onayla ve ilk oda işini aç').click();
    await page.getByText('Bu eserde onaylanmış Meczup planları · 1',{exact:true}).click();
    await button('Onaylı planı üretim takibine bağla').click();
    const goals = page.locator('summary').filter({hasText:'Sınırlı otonom hedefler · 1'});
    await goals.click();
    // Plan amacı artık derlenen (düzeltilebilir) taslaktır; konuşmacı etiketleri yok.
    const goalSummary = page.locator('summary').filter({hasText:/^Örnek ses seçimini kaydet\.\s+Görsel ekip/});
    await goalSummary.click();
    await button('Plan ve görev bağlantıları').click();
    await page.getByText('Ajan → Oda → Meczup · taslak ve denetim',{exact:true}).click();
    const content = 'Örnek somut teslim.\nAçılışta ses seçiminin gerekçesi kaydedildi.';
    await page.getByLabel('Somut çalışma metni').fill(content);
    const clickAndWaitForPanel = async name => {
      const current = await page.locator('#desk-content > .studio-panel').elementHandle();
      await button(name).click();
      await current.waitForElementState('hidden');
    };
    await clickAndWaitForPanel('Yerel çalışma metnini taslak olarak kaydet');
    assert.equal((await status()).jobs.length,1);
    const openGoal = async () => {
      await goals.click();
      await goalSummary.click();
      await button('Plan ve görev bağlantıları').click();
      await page.getByText('Ajan → Oda → Meczup · taslak ve denetim',{exact:true}).click();
    };
    await openGoal();
    await clickAndWaitForPanel('Taslağı ücretsiz metin kontrolünden geçir');
    await openGoal();
    await button('Teslim metnini önizle').click();
    const lost = [];
    await page.route('**/api/otonom-hedef', async route => {
      if (route.request().method() === 'POST' && route.request().postDataJSON().action === 'submit_draft_delivery') {
        lost.push(route.request().postDataJSON());
        if (lost.length === 1) {
          assert.equal((await route.fetch()).status(), 200);
          return route.abort('failed');
        }
      }
      await route.continue();
    });
    await button('Ekip denetimine gönder (açık onay)').click();
    await button('Ekip denetimine gönder (açık onay)').click();
    await page.waitForFunction(() => document.body.textContent.includes('1 teslim onay bekliyor'));
    assert.equal(lost.length,2);
    assert.deepEqual(lost[0],lost[1]);
    const state = await status();
    assert.equal(state.jobs[0].versions.length,1);
    assert.equal(state.jobs[0].state,'Onay bekliyor');
    const delivery = state.jobs[0].versions[0];
    await page.evaluate(async ({work,job}) => {
      const {works} = await api('/api/eserler');
      const {assets} = await api('/api/eser?work='+work);
      await showCompany(works.find(item => item.id === work), assets, job);
    }, {work:info.work,job:state.jobs[0].id});
    const downloaded = page.waitForEvent('download');
    await button(delivery.asset_name).click();
    assert.equal(fs.readFileSync(await (await downloaded).path(),'utf8'),content);
    assert.deepEqual(errors,[]);
    console.log('PASS: real chat selections, explicit plan, same goal job, local review and byte-identical TXT download after lost response');
  } finally {
    await browser?.close();
    server.kill('SIGTERM');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
