const assert = require('node:assert/strict');
const path = require('node:path');
const readline = require('node:readline');
const {spawn} = require('node:child_process');
const {chromium} = require('playwright');
const {assertCleanScreen} = require('./ekran_metni.cjs');

(async () => {
  const fixture = spawn('python', ['-u', '-c', `
import json, signal, sys
from datetime import datetime, timedelta, timezone
sys.path[:0] = ['test', 'sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye
import owner_actions
import studio_automation as auto

fx = WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
fx.setUp()
def stop(*args): raise SystemExit()
signal.signal(signal.SIGTERM, stop)
try:
    fx.api('/api/eser', {'id': fx.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['Müzisyen', 'Kurgu', 'Redaktör', 'analysis']})
    senfoni = fx.api('/api/eser', {'title': 'Senfoni', 'kind': 'Video', 'rooms': ['Müzisyen']})
    old_ts = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(timespec='seconds')
    with atolye.database() as db:
        db.execute('UPDATE works SET created=? WHERE id=?', (old_ts, senfoni['id']))
        owner_actions.sweep(db)
    fx.api('/api/rutin-islem', {
        'action': 'manual_event',
        'title': 'Ödüllü Tasarım Çağrısı',
        'url': 'https://www.example.org/cagri',
        'kind': 'Topluluk sinyali',
        'body': 'Video seçkisi açık.',
    })
    fx.api('/api/rutin-islem', {
        'action': 'manual_event',
        'title': 'Uzak İlgisiz Duyuru',
        'url': 'https://www.example.org/ilgisiz',
        'kind': 'Resmi veri',
        'body': 'İkinci sıradaki kaynak.',
    })
    with atolye.database() as db:
        yararli_id = db.execute("SELECT id FROM source_events WHERE title=?", ('Ödüllü Tasarım Çağrısı',)).fetchone()[0]
        auto.record_read(db, yararli_id, reviewed=True, keep=True, note='Eşik için uygun yarışma; Analiz odası incelesin.')
    print(json.dumps({'url': fx.address, 'token': atolye.TOKEN, 'work': fx.work, 'senfoni': senfoni['id']}), flush=True)
    signal.pause()
finally:
    fx.doCleanups()
`], {cwd: path.resolve(__dirname, '..'), stdio: ['ignore', 'pipe', 'pipe']});

  let errorsLog = '';
  let browser;
  fixture.stderr.on('data', b => { errorsLog += b; });
  try {
    const info = await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(errorsLog || 'fixture timeout')), 15000);
      readline.createInterface({input: fixture.stdout}).once('line', line => {
        clearTimeout(timer);
        resolve(JSON.parse(line));
      });
      fixture.once('exit', code => reject(new Error(`fixture exited ${code}: ${errorsLog}`)));
    });

    browser = await chromium.launch({
      executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium',
      headless: true,
      args: ['--no-sandbox'],
    });
    const page = await browser.newPage({viewport: {width: 1200, height: 800}});
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', r => (new URL(r.request().url()).hostname === '127.0.0.1' ? r.continue() : r.abort()));
    await page.addInitScript(token => sessionStorage.setItem('meczup-code', token), info.token);
    await page.goto(info.url);
    await page.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');

    // M11: Eser -> Eşik ana kartları açık, Diğer kapalı
    await page.locator('#open-works').click();
    await page.getByRole('button', {name: 'Eşik', exact: true}).click();
    await page.getByRole('heading', {name: 'Sıradaki işlem', exact: true}).waitFor();
    await page.getByRole('heading', {name: 'Durum', exact: true}).waitFor();
    await page.getByText('Dosyalar', {exact: true}).waitFor();
    await page.getByLabel('Toplu dosya seç', {exact: true}).waitFor();  // L20: arama kutusu beşinci dosyadan sonra
    const workOther = page.locator('details[data-work-other]');
    assert.equal(await workOther.evaluate(d => d.open), false);
    assert.equal(await page.getByRole('button', {name: 'Ekip akışı', exact: true}).isVisible(), false);

    // L11 (Ö20): kart başlığı yalnız haberin başlığı ("· revizyon 1" yok).
    // M25: Rutinler -> yararlı kaynak üstte, öteki 'Diğer kaynaklar (1)' altında, tek dokunuşla Fırsata bağla
    await page.evaluate(async () => showStudioRoutines((await api('/api/eserler')).works[0].id));  // L20: Rutinler Çalışma araçları'ndan açılır
    await page.getByText('Ödüllü Tasarım Çağrısı', {exact: true}).waitFor();
    const otherSources = page.locator('details').filter({has: page.locator(':scope > summary', {hasText: 'Diğer kaynaklar (1)'})});
    assert.equal(await otherSources.evaluate(d => d.open), false);
    await page.getByText('Ödüllü Tasarım Çağrısı', {exact: true}).click();
    await page.getByRole('button', {name: 'Fırsata bağla', exact: true}).first().click();
    await page.getByText('Kaydedildi.', {exact: true}).waitFor();
    await page.getByText('Ödüllü Tasarım Çağrısı', {exact: true}).click();
    await page.getByText('Fırsata bağlandı.', {exact: true}).waitFor();
    await assertCleanScreen(page, 'M25 Rutinler');

    // M11: Bugün'de 5 günlük boş Senfoni -> Sil -> Eserler'den gider -> Geri al -> Eserler'e döner
    if (await page.locator('#desk-dialog').evaluate(d => d.open)) {
      await page.locator('#desk-close').click();
    }
    if ((await page.locator('#open-today').getAttribute('aria-expanded')) !== 'true') {
      await page.locator('#open-today').click();
    } else {
      await page.evaluate(() => refreshToday(true));
    }
    const senfoniRow = page.locator('#today li').filter({hasText: 'Boş duran “Senfoni” eseri silinsin mi?'});
    await senfoniRow.waitFor();
    await senfoniRow.getByRole('button', {name: 'Sil', exact: true}).click();
    await page.locator('#today').getByText('“Senfoni” eseri kaldırıldı.', {exact: false}).waitFor();

    await page.locator('#open-works').click();
    await page.getByRole('button', {name: 'Eşik', exact: true}).waitFor();
    assert.equal(await page.getByRole('button', {name: 'Senfoni', exact: true}).count(), 0);
    await page.locator('#desk-close').click();

    if ((await page.locator('#open-today').getAttribute('aria-expanded')) !== 'true') {
      await page.locator('#open-today').click();
    }
    await page.locator('#today').getByRole('button', {name: 'Geri al', exact: true}).first().click();
    await page.getByText('Geri alındı:', {exact: false}).waitFor();

    await page.locator('#open-works').click();
    await page.getByRole('button', {name: 'Senfoni', exact: true}).waitFor();
    await assertCleanScreen(page, 'M11 Eserler');

    assert.deepEqual(errors, []);
    console.log('PASS: M11+M25 browser flow verified.');
  } finally {
    await browser?.close();
    fixture.kill('SIGTERM');
  }
})().catch(e => {
  console.error(e);
  process.exitCode = 1;
});
