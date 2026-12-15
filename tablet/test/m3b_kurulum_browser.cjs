// M3b-5b (sahip, 21:35 ilkesi; karar kuralları 6 ve 7): bir kez kurulanlar Ayarlar'da, aynı işin onayları tek onayda.
// Gerçek sunucu + Chromium; Gemini ve YouTube sahte (dış çağrı yok):
//  - Döküm: paylaşım onayı + önizle + onay kutusu + başlat yerine tek karar; sağlayıcıya tam 1 çağrı.
//  - Performans: "sorgula ve kaydet" + "Günlük takibi aç" yerine tek adım; video takibe girer.
//  - Yönetim: "Son 28 günü sorgula" yok; bölüm açılınca kanal özeti kendiliğinden gelir; kurulum formu yok.
//  - Ayarlar → Kurallar ve kurulum: kurallar, model bütçesi, %99 freni, gündem/takvim, yedek, MP4 istasyonu tek yerde.
const assert = require('node:assert/strict');
const path = require('node:path');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const {chromium} = require('playwright');
const {waitForPageState} = require('./browser_wait.cjs');

(async () => {
  const fixture = spawn('python3', ['-u', '-c', `
import json, signal, sys, threading
sys.path[:0] = ['test', 'sunucu']
from test_workflow_operations import WorkflowOperationsTest
from kurgu23_samples import subtitle_input
import atolye

fx = WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
fx.setUp()
subtitle_input(fx)
calls = []
cues = json.dumps({'cues': [{'start_ms': 0, 'end_ms': 500, 'text': 'Yalnız örnek kayıt.'}]})
def fake_gemini(model, action, payload, key):
    # countTokens ücretsiz bütçe ölçümü (yol haritası 4: bilinen model fiyatı); yalnız asıl çağrı sayılır.
    if action == 'countTokens': return {'totalTokens': 1200}
    calls.append(model)
    return {'candidates': [{'content': {'parts': [{'text': cues}]}}]}
atolye.API_KEY = 'fake-account-key'
atolye.gemini_request = fake_gemini
ACCOUNT = {'id': 'UC' + 'a' * 22, 'title': 'Meczup Deneme'}
class FakeYouTube:
    def account(self):
        return dict(ACCOUNT)
    def analytics(self, account_id, video=None):
        return {'account': dict(ACCOUNT), 'title': 'Deneme videosu' if video else ACCOUNT['title'],
                'start': '2026-11-07', 'end': '2026-12-04',
                'metrics': {'views': 120, 'estimatedMinutesWatched': 300, 'subscribersGained': 4, 'subscribersLost': 1}}
atolye.YOUTUBE = FakeYouTube()
def report(*_):
    print(json.dumps({'calls': len(calls)}), flush=True)
signal.signal(signal.SIGUSR1, report)
signal.signal(signal.SIGTERM, lambda *_: sys.exit())
try:
    print(json.dumps({'url': fx.address, 'token': atolye.TOKEN, 'work': fx.work, 'account': ACCOUNT['id']}), flush=True)
    while True:
        signal.pause()
finally:
    fx.doCleanups()
`], {cwd: path.resolve(__dirname, '..'), stdio: ['ignore', 'pipe', 'pipe']});

  let browser;
  let stderr = '';
  fixture.stderr.on('data', chunk => { stderr += chunk; });
  const lines = readline.createInterface({input: fixture.stdout});
  const next = () => new Promise((resolve, reject) => {
    lines.once('line', line => resolve(JSON.parse(line)));
    fixture.once('exit', code => reject(new Error('fixture ' + code + ' ' + stderr)));
  });
  const providerCalls = async () => { const answer = next(); fixture.kill('SIGUSR1'); return (await answer).calls; };
  try {
    const info = await next();
    browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium', args: ['--no-sandbox']});
    const page = await browser.newPage({viewport: {width: 1280, height: 900}});
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => new URL(route.request().url()).origin === info.url ? route.continue() : route.abort());
    await page.addInitScript(token => sessionStorage.setItem('meczup-code', token), info.token);
    await page.goto(info.url);
    await page.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    const content = page.locator('#desk-content');

    // 1. Döküm: tek karar, tek sağlayıcı çağrısı.
    await page.evaluate(work => showProjectCenter(work), info.work);
    await content.locator('details[data-work-other] > summary').click();
    const dokum = content.locator('details', {hasText: 'İsteğe bağlı Türkçe otomatik döküm'}).last();
    await content.locator('details[data-work-tab="advanced"] > summary').click();
    await dokum.locator('> summary').click();
    for (const old of ['Bu WAV için 1 saatlik Döküm paylaşımını onayla', 'Araç, kapsam ve maliyeti önizle', 'Onaylı döküm çağrısını başlat'])
      assert.equal(await dokum.getByRole('button', {name: old, exact: true}).count(), 0, old);
    assert.equal(await dokum.locator('input[type="checkbox"]').count(), 0, 'ayrı onay kutusu yok');
    await dokum.getByText(/bildiği model fiyatıyla/).first().waitFor();
    assert.equal(await providerCalls(), 0);
    await dokum.getByLabel('Paylaşılacak WAV (en çok 8 MB)', {exact: true}).selectOption({label: 'altyazi-konusma.wav'});
    await dokum.getByRole('button', {name: 'Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı)', exact: true}).click();
    await dokum.locator('p.sub', {hasText: /^Döküm tamamlandı · 1 model çağrısı · /}).waitFor();
    assert.equal(await providerCalls(), 1);
    // Aynı karar ikinci kez dokunulursa aynı istek kimliği: sağlayıcıya yeniden gidilmez (çift ücret yok).
    await dokum.getByRole('button', {name: 'Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı)', exact: true}).click();
    await page.waitForFunction(() => !document.querySelector('#desk-content button[disabled]'));
    assert.equal(await providerCalls(), 1);

    // 2. Performans: tek adımda esere bağla + günlük takip.
    await page.evaluate(work => showWorkAnalysis(work), info.work);
    assert.equal(await content.getByRole('button', {name: /^Son 28 günü sorgula/}).count(), 0);
    // M21: Atölye dışında yüklenmiş videoyu bağlamak yalnız kapalı "Elle seçenekler"de (kendi yayınları kendiliğinden).
    const elle = content.locator('details.elle-secenekler').filter({has: page.getByLabel('YouTube video bağlantısı', {exact: true})});
    assert.equal(await elle.evaluate(d => d.open), false);
    await elle.locator('summary').click();
    await content.getByLabel('YouTube video bağlantısı', {exact: true}).fill('https://www.youtube.com/watch?v=abcdefghijk');
    await content.getByRole('button', {name: 'Bu videoyu esere bağla ve takip et', exact: true}).click();
    await waitForPageState(page, async work => {
      const data = await api(queryPath('/api/eser-olcumleri', {work}));
      return data.reports.length === 1 && data.tracking.length === 1 && data.tracking[0].enabled === 1;
    }, info.work);
    await content.getByText('120 görüntülenme · 300 dakika izlenme · +4 / −1 abone').waitFor();
    await content.getByRole('button', {name: 'Takibi durdur', exact: true}).waitFor();
    assert.equal(await content.getByRole('button', {name: 'Günlük takibi aç', exact: true}).count(), 0);

    // 3. Yönetim: elle sorgu yok, açınca kendiliğinden; kurulum formları yok.
    await page.locator('#desk-close').click();
    await page.locator('#open-settings').click();
    await page.locator('#desk-settings:not([inert]) #open-management').click();
    await page.getByRole('heading', {name: 'Yönetim', exact: true}).waitFor();
    for (const old of ['Son 28 günü sorgula', 'Otomasyon kurallarını kaydet', 'Model bütçesini kaydet', 'Model sınırını kaldır'])
      assert.equal(await content.getByRole('button', {name: old, exact: true}).count(), 0, old);
    await content.locator('details.scorecard-section').waitFor();
    await content.locator('summary', {hasText: 'YouTube performansı · son 28 gün'}).click();
    await content.getByText('120 görüntülenme · 300 dakika izlenme · 4 kazanılan, 1 kaybedilen abone').waitFor();

    // 4. Ayarlar → Kurallar ve kurulum: bir kez kurulanlar tek yerde.
    await page.locator('#desk-close').click();
    if (!(await page.locator('#desk-settings:not([inert])').count())) await page.locator('#open-settings').click();
    await page.locator('#desk-settings:not([inert]) #open-setup').click();
    await page.getByRole('heading', {name: 'Kurallar ve kurulum', exact: true}).waitFor();
    await content.getByRole('heading', {name: /3 Katmanlı Otonomi ve Bütçe Kuralları/}).waitFor();
    await content.getByRole('button', {name: 'Otomasyon kurallarını kaydet', exact: true}).waitFor();
    for (const summary of [/^Model bütçesi ve kullanım/, /^Ücretsiz kaynak %99 freni/, /^Gündem kaynakları ve takvim/, /^Gece yedeği/, /^MP4 istasyonu/])
      await content.locator('summary').filter({hasText: summary}).first().waitFor();
    // Akış (onay bekleyen paylaşımlar, yorumlar) burada değil; Yayın takviminde.
    assert.equal(await content.getByText(/Otomatik Paylaşım Taslakları|Canlı Yorumlar/).count(), 0);
    const freeBox = content.locator('details').filter({has: page.locator('> summary', {hasText: /^Ücretsiz kaynak %99 freni/})});
    await freeBox.locator('> summary').click();
    await freeBox.getByLabel('Kaynak kimliği', {exact: true}).fill('deneme-kaynak');
    await freeBox.getByLabel('Kaynak adı', {exact: true}).fill('Deneme kaynağı');
    await freeBox.getByRole('button', {name: 'Ücretsiz %99 sınırını kaydet', exact: true}).click();
    await freeBox.getByText(/^Deneme kaynağı \(/).waitFor();

    assert.deepEqual(errors, []);
    console.log('m3b kurulum browser ok');
  } finally {
    if (browser) await browser.close();
    fixture.kill('SIGTERM');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
