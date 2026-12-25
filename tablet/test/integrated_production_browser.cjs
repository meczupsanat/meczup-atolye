// Gerçek sahip arayüzü: kayıtlı sohbetten seçilen mesajlar → Derle → Çalıştır → Meczup zinciri kendisi
// yürür → son paket → teslim dosyası indirilir (diskteki kayıtla aynı boyutta, boş değil).
// M3-soru (1), sahip 5 Aralık 2026 21:35: eski elle plan ekranı ("Meczup Planı", "Plan olarak aç") kalktı;
// süreci Meczup kurar (M2b), özel yol Meczup'a söylenir (M3-soru (3)). Zincirin hedefini Meczup'un süreli
// yürütücüsü yürütür; sahip elle taslak yazmaz.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const path = require('node:path');
const {chromium} = require('playwright');
const {waitForPageState} = require('./browser_wait.cjs');

(async () => {
  const fixture = spawn('python3', ['-u', '-c', `
import json,sys
sys.path[:0]=['test','sunucu']
import test_workflow_operations as fixtures
import atolye,personal_runtime
import atelier_hierarchy;atelier_hierarchy.TEST_STAND_IN=True  # L4: zincir mekaniği sahte modelle (üretimde kapalı)
fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');fx.setUp()
print(json.dumps({'url':fx.address,'token':atolye.TOKEN,'work':fx.work}),flush=True)
try:
 for line in sys.stdin:
  cmd=json.loads(line)
  if cmd['do']=='drive':
   last=None
   for _ in range(30):
    last=personal_runtime.cycle(atolye.database,atolye.asset_root(),worker='integrated-browser')
    if isinstance(last,dict) and last.get('kind') in ('idle','awaiting_owner_approval','blocked'):break
   print(json.dumps({'kind':(last or {}).get('kind')}),flush=True)
  elif cmd['do']=='size':
   with atolye.database() as db:
    row=db.execute('SELECT size FROM assets WHERE work=? AND name=?',(fx.work,cmd['name'])).fetchone()
   print(json.dumps({'size':row[0] if row else -1}),flush=True)
finally:fx.doCleanups()
`], {cwd:path.resolve(__dirname, '..'), stdio:['pipe','pipe','pipe']});
  let browser, stderr = '';
  fixture.stderr.on('data', chunk => stderr += chunk);
  const lines = readline.createInterface({input:fixture.stdout});
  const queue = [], waiters = [];
  lines.on('line', line => { const v = JSON.parse(line); waiters.length ? waiters.shift()(v) : queue.push(v); });
  const next = () => queue.length ? Promise.resolve(queue.shift()) : new Promise((resolve, reject) => {
    waiters.push(resolve); fixture.once('exit', code => reject(Error(code + ' ' + stderr)));
  });
  const send = async cmd => { fixture.stdin.write(JSON.stringify(cmd) + '\n'); return next(); };
  try {
    const info = await next();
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
    // Eski elle plan ekranının girişi masada yok.
    assert.equal(await page.locator('#open-meczup-plan').count(), 0);
    await page.evaluate(() => showMeczupChat());
    const msg = page.locator('#chat-dock-slot').getByLabel('Meczup’a sohbet mesajı');
    // Sohbet biçimindeki mesajlar iş başlatmaz (S12 b); sahip sonra seçip talimata çevirir.
    for (const text of ['Örnek ses seçimini kaydet.', 'Görsel ekip sonraki sahne planını sonra konuşalım.']) {
      await msg.fill(text);
      await page.locator('#chat-dock-slot').getByRole('button',{name:'Gönder',exact:true}).click();
      await page.getByText(text, {exact:true}).waitFor();
    }
    const status = () => page.evaluate(work => api('/api/ekip?work='+work), info.work);
    assert.equal((await status()).jobs.length, 0);
    // Ctrl+tık ile iki mesaj → "2 mesaj · Derle" → düzeltilebilir taslak.
    // Cevap gelene kadar mesajın yerinde seçilemeyen geçici kopyası durur; seçim asıl mesajda yapılır.
    await page.waitForFunction(() => !document.querySelector('.meczup-dialogue-turn.is-pending'));
    for (const text of ['Örnek ses seçimini kaydet.', 'Görsel ekip sonraki sahne planını sonra konuşalım.']) {
      await page.locator('.meczup-dialogue-turn').getByText(text,{exact:true}).click({modifiers:['Control']});
    }
    const strip = page.getByRole('region',{name:'Seçili mesajlar'});
    await strip.getByText('2 mesaj',{exact:true}).waitFor();
    // Sohbet yeniden çizilse de (yeni haber, gönderim sonu) seçim durur.
    await page.evaluate(() => showMeczupChat('', true, false));
    await strip.getByText('2 mesaj',{exact:true}).waitFor();
    await strip.getByRole('button',{name:'Derle',exact:true}).click();
    const draft = page.locator('.chat-compile textarea');
    await draft.waitFor();
    assert.equal(await draft.inputValue(),'Örnek ses seçimini kaydet.\n\nGörsel ekip sonraki sahne planını sonra konuşalım.');
    assert.equal((await status()).jobs.length, 0);
    const actions = page.locator('.chat-compile-actions');
    assert.equal(await actions.getByRole('button',{name:'Plan olarak aç',exact:true}).count(), 0);
    // Sahip taslağı düzeltip çalıştırır; süreci Meczup kurar (burada model yok → kural planı).
    await draft.fill('Örnek ses seçimini kaydet ve görsel ekip için sonraki sahne planını hazırla.');
    await actions.getByRole('button',{name:'Çalıştır',exact:true}).click();
    // M3-T: waitForFunction bir async koşulun Promise'ini "doğru" sayar ve beklemeden geçer; "Çalıştır"ın
    // isteği bitmeden iş sayısı 0 okunuyordu. Koşul gerçekten doğru olana kadar yoklanır.
    await waitForPageState(page, async work => (await api('/api/ekip?work='+work)).jobs.length > 0, info.work);
    const opened = await status();
    assert.equal(opened.jobs.length, 1);
    assert.equal(opened.jobs[0].room, 'Kurgu');
    // Hedef aynı: sohbetten derlenen talimat, konuşmacı etiketi yok; yürütücüsü Meczup.
    const goals = await page.evaluate(work => api('/api/otonom-hedef?work='+work), info.work);
    assert.equal(goals.goals.length, 1);
    assert.match(JSON.stringify(goals.goals[0]), /Örnek ses seçimini kaydet ve görsel ekip/);
    // Oda çalışır, oda denetimi ve Meczup'un son paketi sahibe gelir; sahip arada hiçbir form doldurmaz.
    assert.equal((await send({do:'drive'})).kind, 'awaiting_owner_approval');
    const state = await status();
    assert.equal(state.jobs.length, 1);
    assert.ok(state.jobs[0].versions.length >= 1, JSON.stringify(state.jobs[0]));
    const delivery = state.jobs[0].versions[state.jobs[0].versions.length - 1];
    await page.evaluate(async ({work,job}) => {
      const {works} = await api('/api/eserler');
      const {assets} = await api('/api/eser?work='+work);
      await showCompany(works.find(item => item.id === work), assets, job);
    }, {work:info.work, job:state.jobs[0].id});
    const downloaded = page.waitForEvent('download');
    await button(delivery.asset_name).click();
    const bytes = fs.readFileSync(await (await downloaded).path());
    assert.ok(bytes.length > 0);
    assert.equal(bytes.length, (await send({do:'size', name:delivery.asset_name})).size);
    assert.deepEqual(errors, []);
    console.log('PASS: real chat selections, compiled draft to Meczup chain (no manual plan screen), same goal, automatic room run to final package and identical delivery download');
  } finally {
    await browser?.close();
    fixture.stdin.end(); fixture.kill('SIGTERM');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
