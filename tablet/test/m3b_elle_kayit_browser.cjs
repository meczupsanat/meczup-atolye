// M3b-3 (sahip, 21:35): elle kayıt formları yerine iki dokunuş ya da Atölye'nin kendi kaydı.
// Gerçek sunucu + Chromium: platform cevabı belirsiz yayında dört alanlı form yerine "Buldum / Bulamadım";
// dokunuş sahibin teyidi, not Atölye'nin kaydı. Bağlantısız "Buldum" sunucuya gitmez.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const {chromium} = require('playwright');

(async () => {
  const fixture = spawn('python3', ['-u', '-c', `
import json, signal, sys
sys.path[:0] = ['test', 'sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye, workspace_tools as studio

fx = WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
fx.setUp()
with atolye.database() as db:
    ids = []
    for title in ('Belirsiz bir', 'Belirsiz iki'):
        pid = studio.insert_publication(db, 'YouTube', 'kanal', title, 'İçerik', fx.work, None,
                                        '2026-12-01T10:00:00+00:00', None, 'youtube_private')
        db.execute("UPDATE publication SET status='Teslim durumu belirsiz' WHERE id=?", (pid,))
        ids.append(pid)
signal.signal(signal.SIGTERM, lambda *_: sys.exit())
try:
    print(json.dumps({'url': fx.address, 'token': atolye.TOKEN, 'ids': ids}), flush=True)
    for _ in sys.stdin:
        pass
finally:
    fx.doCleanups()
`], {cwd: path.resolve(__dirname, '..'), stdio: ['pipe', 'pipe', 'pipe']});

  let browser;
  let stderr = '';
  fixture.stderr.on('data', chunk => { stderr += chunk; });
  const lines = readline.createInterface({input: fixture.stdout});
  const info = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Fixture timeout: ' + stderr)), 60000);
    lines.once('line', line => { clearTimeout(timer); resolve(JSON.parse(line)); });
    fixture.once('exit', code => { clearTimeout(timer); reject(new Error('Fixture exited ' + code + ': ' + stderr)); });
  });
  try {
    const chrome = process.env.CHROME_PATH || (fs.existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : '/usr/bin/google-chrome');
    browser = await chromium.launch({executablePath: chrome, headless: true, args: ['--no-sandbox']});
    const page = await browser.newPage({viewport: {width: 1280, height: 800}});
    page.setDefaultTimeout(20000);
    const errors = [];
    page.on('pageerror', err => errors.push(err.message));
    await page.route('**/*', route => new URL(route.request().url()).origin === info.url ? route.continue() : route.abort());
    await page.addInitScript(token => { if (window === window.top) sessionStorage.setItem('meczup-code', token); }, info.token);
    const posts = [];
    page.on('request', request => {
      if (request.url().endsWith('/api/yayin-karar') && request.method() === 'POST') posts.push(request.postDataJSON());
    });
    await page.goto(info.url);
    await page.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    await page.evaluate(() => showPublication());

    const card = title => page.locator('#desk-content article.studio-record', {hasText: title});
    const first = card('Belirsiz bir'), second = card('Belirsiz iki');
    await first.getByRole('button', {name: 'Buldum', exact: true}).waitFor();
    // Eski dört alanlı form yok.
    assert.equal(await page.getByText('Platform kontrolünü kaydet', {exact: true}).count(), 0);
    assert.equal(await page.getByRole('button', {name: 'Kontrolü kaydet', exact: true}).count(), 0);
    assert.equal(await first.locator('input[type=checkbox]').count(), 0);

    // Bağlantısız "Buldum" sunucuya gitmez.
    await first.getByRole('button', {name: 'Buldum', exact: true}).click();
    await page.getByText('Bulduğun gönderinin bağlantısını yapıştır.', {exact: true}).waitFor();
    assert.equal(posts.length, 0);

    // Bağlantıyla "Buldum": tek dokunuş, teyit + Atölye'nin notu.
    await first.getByLabel('Platform bağlantısı', {exact: true}).fill('https://youtu.be/deneme123');
    await first.getByRole('button', {name: 'Buldum', exact: true}).click();
    await card('Belirsiz bir').getByText(/· Elle teyit edildi$/).waitFor();
    assert.deepEqual(posts[0], {id: info.ids[0], action: 'reconcile', outcome: 'found', url: 'https://youtu.be/deneme123',
      confirmed: true, note: 'Sahip gönderiyi platformda buldu.'});

    // "Bulamadım": bağlantı gerekmez.
    await second.getByRole('button', {name: 'Bulamadım', exact: true}).click();
    await card('Belirsiz iki').getByText(/· Platformda bulunamadı$/).waitFor();
    assert.equal(posts[1].outcome, 'not_found');
    assert.equal(posts[1].url, '');
    assert.deepEqual(errors, []);
    console.log('PASS: M3b-3 belirsiz yayında iki dokunuş (Buldum / Bulamadım); bağlantısız Buldum gitmez');
  } finally {
    if (browser) await browser.close();
    fixture.kill('SIGTERM');
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
