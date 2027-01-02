// Real Chromium acceptance test for GEL-025 (0.85-test.1):
// MatePad (1280x800): K4 autonomy & budget caps, K14 remote phone URL, K10+K17 multi-account & remember=true,
// K9 living Meczup character post + 6 Şubat calendar, K4/K13 work poem toggle + K11 global strategy, K5 FFmpeg-free tablet UI.
// Phone (390x844 on /telefon over HTTP): K17 localStorage persistence across reload, K14 unified approvals inbox & remote instruction.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawn} = require('node:child_process');
const readline = require('node:readline');
const {chromium} = require('playwright');const {waitForPageState}=require('./browser_wait.cjs');

(async () => {
  const fixture = spawn('python3', ['-u', '-c', `
import hashlib, json, signal, sys, threading
sys.path[:0] = ['test', 'sunucu']
from test_workflow_operations import WorkflowOperationsTest
import atolye, atelier_hierarchy, character_engine, personal_runtime
import atelier_hierarchy;atelier_hierarchy.TEST_STAND_IN=True  # L4: zincir mekaniği sahte modelle (üretimde kapalı)

fx = WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
fx.setUp()

# Seed 1 pending hierarchy approval, 1 automatic proactive special-day draft,
# 1 specialist agenda post + independent research pitch from live RSS event,
# and 1 pending character post for MatePad Bugün + Phone Unified Inbox
from datetime import datetime, timezone
launched = fx.api('/api/hiyerarsi-islem', {
    'action': 'launch',
    'work': fx.work,
    'route': 'room',
    'room': 'Redaktör',
    'title': 'Eşik Kısa Dize',
    'instruction': 'Eşik eseri için kısa akşam notu hazırla.',
    'request_id': 'req-browser-085-seed',
})
for _ in range(8):
    st = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='browser-085')
    if isinstance(st, dict) and st.get('kind') in ('idle', 'awaiting_owner_approval'):
        break
character_engine.proactive_cycle(atolye.database, now=datetime(2027, 2, 5, 9, 0, tzinfo=timezone.utc), root=atolye.asset_root(),
    model_call=lambda p: '{"X": {"gecer": true}, "Instagram": {"gecer": true}}' if p.startswith('PAYLAŞIM DENETİMİ') else '{"metinler": {"X": {"soz": "sessizligi", "metin": "O gece saatler durdu."}, "Instagram": {"soz": "bekleyen isigi", "metin": "Bir pencerede isik hala yaniyor."}}, "konu_turu": "anma"}')
rss_sample = b"""<rss><channel><item>
  <guid>br-agenda-1</guid>
  <title>Akustik gitar ve bagimsiz beste sahnesinde yeni dalga</title>
  <link>https://example.org/akustik-dalga</link>
  <description>Sade vokal ve akustik beste calismalari one cikiyor.</description>
</item><item>
  <guid>br-agenda-2</guid>
  <title>2027 Edebiyat ve Siir Odulu Basvuru Cagrisi</title>
  <link>https://example.org/siir-odulu-2027</link>
  <description>Yeni donem siir ve edebiyat yarisma cagrisi acildi.</description>
</item></channel></rss>"""
with atolye.database() as db:
    db.execute("UPDATE character_agenda_feeds SET enabled=0")
    db.execute("UPDATE character_agenda_feeds SET enabled=1 WHERE id='gundem-turkiye'")
character_engine.scan_agenda_feeds(atolye.database, force=True, fetcher=lambda _u: rss_sample, now=datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc))
# M5: modelsiz turda taslak/öneri açılmaz; Meczup süzgeci (sahte model) çalışınca açılır.
character_engine.agenda_research_cycle(atolye.database, model_call_by_tier=lambda _t, _p: '{"alaka": 8, "keep": true, "meczup_note": "Akustik dalga Meczup çizgisine uygun.", "commentary": "Akustik dalgadan kısa bir etüt çıkar.", "option_a": "Müzisyen odasında akustik eskiz başlat"}', now=datetime(2026, 12, 2, 9, 5, tzinfo=timezone.utc), root=atolye.asset_root())
post = fx.api('/api/karakter-akisi', {
    'action': 'generate',
    'topic': 'Telefon onay kutusu için örnek şiir notu', 'body': 'Telefon onay kutusu için örnek şiir notu.',
    'platform': 'x',
})['post']

# Start real paired PhoneHandler on loopback HTTP
phone_code = 'Gel025BrowserPhoneCode0123456789_abcdefXYZ1'
with atolye.database() as db:
    db.execute('DELETE FROM phone_session')
    db.execute('INSERT INTO phone_session VALUES(?)', (hashlib.sha256(phone_code.encode()).hexdigest(),))
phone_server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.PhoneHandler)
phone_url = f'http://127.0.0.1:{phone_server.server_address[1]}'
threading.Thread(target=phone_server.serve_forever, daemon=True).start()

signal.signal(signal.SIGTERM, lambda *_: sys.exit())
try:
    print(json.dumps({
        'url': fx.address,
        'phone': phone_url,
        'token': atolye.TOKEN,
        'phone_code': phone_code,
        'work': fx.work,
        'chain': launched['id'],
        'post': post['id'],
    }), flush=True)
    for _ in sys.stdin:
        pass
finally:
    phone_server.shutdown()
    phone_server.server_close()
    fx.doCleanups()
`], {cwd: path.resolve(__dirname, '..'), stdio: ['pipe', 'pipe', 'pipe']});

  let browser;
  let stderr = '';
  fixture.stderr.on('data', chunk => { stderr += chunk; });
  const lines = readline.createInterface({input: fixture.stdout});
  const next = () => new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Fixture timeout: ' + stderr)), 60000);  // S16: ilk soğuk açılış 20 sn'yi aşabiliyordu (5a)
    lines.once('line', line => {
      clearTimeout(timer);
      try { resolve(JSON.parse(line)); } catch (err) { reject(err); }
    });
    fixture.once('exit', code => {
      clearTimeout(timer);
      reject(new Error('Fixture exited ' + code + ': ' + stderr));
    });
  });

  try {
    const info = await next();
    const chrome = process.env.CHROME_PATH || (fs.existsSync('/usr/bin/chromium') ? '/usr/bin/chromium' : '/usr/bin/google-chrome');
    browser = await chromium.launch({executablePath: chrome, headless: true, args: ['--no-sandbox']});

    // =========================================================================
    // PART 1: MatePad (1280x800) — K7 Zero Extra Buttons, Bugün Inbox, Agenda Research, K4/K5/K9/K10/K11/K13/K14/K17
    // =========================================================================
    const pad = await browser.newPage({viewport: {width: 1280, height: 800}});
    pad.setDefaultTimeout(25000);
    const padErrors = [];
    pad.on('pageerror', err => padErrors.push(err.message));
    await pad.route('**/*', route => {
      const u = new URL(route.request().url());
      if (u.origin === info.url) return route.continue();
      return route.abort();
    });
    await pad.addInitScript(token => {
      if (window === window.top) sessionStorage.setItem('meczup-code', token);
    }, info.token);
    await pad.goto(info.url);
    await pad.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');

    // 1.0 Verify ZERO extra manual buttons, live top status bar with oda/ajan/iş/onay, and ZERO external brand names!
    assert.equal(await pad.locator('#open-character').count(), 0, 'Dock must NOT have redundant #open-character button');
    assert.equal(await pad.locator('#open-autonomy').count(), 0, 'Settings must NOT have redundant #open-autonomy button');
    await pad.locator('#top-status-bar').waitFor({state: 'visible'});
    const livePillText = (await pad.locator('#atelier-live-status').textContent()) || '';
    // S12 (c): aktif çalışanlar ya da "Sakin · 10 oda hazır"; model durumu ayrı ve anlaşılır.
    assert.match(livePillText, /^(Sakin · 10 oda hazır|\d+ oda · \d+ ajan · \d+ iş çalışıyor)( · \d+ onay)?$/, 'Top live pill: ' + livePillText);
    assert.ok(!/Yerel Kip/.test(await pad.locator('#model-status').textContent()), 'Model durumu anlaşılır olmalı');
    const liveTiers = await pad.evaluate(() => window.liveModelTiers || {});
    assert.ok(liveTiers.strong && liveTiers.standard && liveTiers.cheap, 'window.liveModelTiers must be populated from /api/atolye');
    // S27: kademeler canlı listeden (en yeni kararlı); kapanan 2.x kuşağı hiç seçilmez.
    assert.ok(!/gemini-2\./.test(String(liveTiers.standard) + String(liveTiers.cheap) + String(liveTiers.strong)), 'No retired 2.x tier names');

    // 1.1 MatePad Bugün -> Onay bekliyor: approve automatic Kurgu 9:16 post AND an independent specialist research pitch!
    await pad.locator('#open-today').click();
    await pad.locator('#today-grid [data-today-lane="approval"] button.today-item').first().waitFor();
    const showAllBtn = pad.locator('#today-grid [data-today-lane="approval"] button', {hasText: 'Tümünü göster'});
    if (await showAllBtn.count()) await showAllBtn.click();
    const feb6TodayItem = pad.locator('#today-grid [data-today-lane="approval"] button.today-item', {hasText: 'Instagram'}).filter({hasText: '6 Şubat Deprem Anması'}).first();
    await feb6TodayItem.waitFor();
    await feb6TodayItem.click();
    await pad.locator('.paylasim-karti').waitFor();
    // ADR-081: metin kutusu metni kadar uzar (içinde kaydırılmaz); karar düğmesi kaydırmadan görünür.
    const uzun = pad.locator('.paylasim-karti textarea').first(), eski = await uzun.inputValue();
    await uzun.fill(Array(14).fill('Uzun bir söz; okumak için kutunun içinde kaydırmak gerekmesin.').join('\n'));
    assert.ok(await uzun.evaluate(t => t.scrollHeight <= t.clientHeight + 2 && t.clientWidth > 500), 'metin kutuda sığmıyor');
    await uzun.fill(eski);
    const karar = await pad.getByRole('button', {name: 'Onayla ve Takvime Al', exact: true}).boundingBox();
    assert.ok(karar && karar.y + karar.height <= pad.viewportSize().height, 'karar düğmesi ekranın dışında');
    await pad.getByRole('button', {name: /Reels MP4 indir|Meczup kartını indir/}).first().waitFor();
    await pad.getByRole('button', {name: 'Onayla ve Takvime Al', exact: true}).click();
    await pad.waitForFunction(() => !document.getElementById('desk-dialog')?.open);

    // Re-open Bugün rail (openDesk closes the rail when opening a dialog) and approve an independent specialist research pitch!
    await pad.locator('#open-today').click();
    await pad.locator('#today-grid [data-today-lane="approval"] button.today-item').first().waitFor();
    const showAllBtn2 = pad.locator('#today-grid [data-today-lane="approval"] button', {hasText: 'Tümünü göster'});
    if (await showAllBtn2.count()) await showAllBtn2.click();
    const pitchBtn = pad.locator('#today-grid [data-today-lane="approval"] button.today-item', {hasText: 'Bağımsız Araştırma Önerisi'}).first();
    await pitchBtn.waitFor();
    await pitchBtn.click();
    await pad.getByRole('heading', {name: /Bağımsız Araştırma ve Çalışma Önerisi/}).waitFor();
    await pad.getByRole('button', {name: 'Onayla ve Odada Başlat', exact: true}).click();
    await pad.waitForFunction(() => !document.getElementById('desk-dialog')?.open);

    // 1A. K4 + K14 kuralları ve uzak telefon adresi Ayarlar → Kurallar ve kurulum'da (M3b-5b)
    await pad.locator('#open-settings').click();
    await pad.locator('#desk-settings:not([inert]) #open-setup').click();
    await pad.getByRole('heading', {name: 'Kurallar ve bütçe', exact: true}).waitFor();
    await pad.getByLabel(/^Aylık model bütçesi/).fill('7.50');
    const [k4Resp] = await Promise.all([
      pad.waitForResponse(r => r.url().includes('/api/otonomi-kurallari') && r.request().method() === 'POST'),
      pad.waitForResponse(r => r.url().includes('/api/otonomi-kurallari') && r.request().method() === 'GET'),
      pad.getByRole('button', {name: 'Kuralları kaydet', exact: true}).click()
    ]);
    assert.equal(k4Resp.status(), 200);
    assert.equal(await pad.getByLabel(/^Aylık model bütçesi/).inputValue(), '7.50');

    await pad.locator('#desk-close').click();
    // L20 (Ö57): ev dışından adres tek yerde, "Telefonu eşleştir" penceresinde.
    await pad.evaluate(() => document.getElementById('pair-phone').click());
    await pad.locator('#phone-remote-url').waitFor();  // adres yokken bu bölüm kendisi açılır (Tur 5, 29)
    await pad.locator('#phone-remote-url').fill('https://matepad.tailnet.ts.net');
    const [remResp] = await Promise.all([
      pad.waitForResponse(r => r.url().includes('/api/telefon-uzak') && r.request().method() === 'POST'),
      pad.locator('#save-phone-remote').click()
    ]);
    assert.equal(remResp.status(), 200);
    await pad.locator('#phone-pairing-status', {hasText: 'https://matepad.tailnet.ts.net/telefon'}).waitFor();
    await pad.locator('#phone-pairing').getByRole('button', {name: 'Kapat', exact: true}).click();

    // 1B. L19: bütün bağlantılar tek pencerede (Bağlantılar). Satır başına ad · durum; tek yol "Bağla";
    // belirteçle oda hesabı ekleme ve K17 (hatırla varsayılan açık) "elle yap"ta.
    await pad.evaluate(() => showConnections());
    const rows = pad.locator('#desk-content details[data-baglanti]');
    await rows.first().waitFor();
    assert.deepEqual(await rows.evaluateAll(list => list.map(d => d.dataset.baglanti)),
      ['model', 'google', 'x', 'instagram', 'tiktok', 'threads', 'suno', 'mcp', 'elevenlabs', 'github', 'evds']);
    assert.equal(await pad.getByText(/Tek Tıkla|Oda Hesabı \/ İkincil|Sağlayıcı durum|Android Keystore|AES-256/).count(), 0);
    const manual = pad.locator('#desk-content details.baglanti-elle');
    await manual.locator('> summary').click();
    const tokens = manual.locator('details', {hasText: 'Hesabı belirteçle bağla'}).first();
    await tokens.locator('> summary').click();
    assert.equal(await tokens.locator('details', {hasText: 'X · belirteçle bağla'}).locator('input[type="checkbox"]').first().isChecked(), true,
      'K17 remember checkbox should default to true');
    const addDetails = tokens.locator('details', {hasText: 'Belirteçle hesap ekle (oda hesabı)'}).last();
    await addDetails.locator('> summary').click();
    await addDetails.getByLabel('İkincil hesap platformu', {exact: true}).selectOption('x');
    await addDetails.getByLabel('Oda', {exact: true}).selectOption('Müzisyen');
    await addDetails.getByLabel('Hesap / Kanal kimliği').fill('x_music_085');
    await addDetails.getByLabel('Görünen ad').fill('Meczup Müzik X');
    await addDetails.getByLabel('Kullanıcı adı (@)').fill('@meczupmuzik');
    await addDetails.getByLabel('Erişim belirteci').fill('x-token-085');
    await addDetails.getByRole('button', {name: 'Hesabı kalıcı olarak ekle', exact: true}).click();
    const xRow = pad.locator('#desk-content details[data-baglanti="x"]');
    await xRow.locator('> summary', {hasText: /X · bağlı · Meczup Müzik X/}).waitFor();
    await xRow.locator('> summary').click();
    assert.match(await xRow.locator('.studio-record').first().innerText(), /Meczup Müzik X[\s\S]*Müzik Atölyesi/);
    await xRow.getByRole('button', {name: 'Ana hesap yap', exact: true}).waitFor();
    await xRow.getByRole('button', {name: 'Odaya başka hesap bağla', exact: true}).waitFor();
    // S30: Google'ın servisleri Google satırında; bağlı değilken yalnız tek "Google’ı bağla" (L3), araçlar bağlanınca.
    const googleRow = pad.locator('#desk-content details[data-baglanti="google"]');
    await googleRow.locator('> summary').click();
    await googleRow.getByRole('button', {name: 'Google’ı bağla', exact: true}).waitFor();
    assert.equal(await googleRow.locator('[data-s30-service], .s30-gmail, .s30-drive, .s30-calendar').count(), 0);
    await pad.locator('#desk-content details[data-baglanti="instagram"] [data-mirror="facebook"]').waitFor({state: 'attached'});
    await pad.locator('#desk-content details[data-baglanti="threads"] [data-mirror="threads"]').waitFor({state: 'attached'});
    await pad.locator('#desk-content details[data-baglanti="evds"] .s30-evds').waitFor({state: 'attached'});
    await manual.locator('.s30-dist').waitFor({state: 'attached'});
    await pad.locator('#desk-close').click();

    // 1C-0. M3b-5b: Yayın takviminde yalnız akış kalır; kurulum (radar, oda araştırması, RSS, özel günler) Ayarlar'da.
    await pad.evaluate(() => showPublication());
    const flowSection = pad.locator('#desk-content details.living-automation-section');
    await flowSection.locator('> summary').click();
    await flowSection.getByText(/Paylaşım taslakları/).first().waitFor();
    assert.equal(await flowSection.getByText(/Araştırmacı’nın taraması|Özel günler/).count(), 0);
    assert.equal(await pad.getByLabel('Platform', {exact: true}).count(), 1);
    await pad.locator('#desk-close').click();

    // 1C. Full Religious/Official/Social Calendar + Araştırmacı'nın tek taraması + tarama izi
    await pad.evaluate(() => showSetup());
    const autoSection = pad.locator('#desk-content details.living-automation-section');
    await autoSection.locator('> summary').click();
    // L20 (Ö57): özel günler takvim sırasıyla.
    await autoSection.locator('summary', {hasText: /^Özel günler/}).click();
    await autoSection.getByText(/Ramazan Bayramı/).first().waitFor();
    // L21 (soru 3): tek tarama Araştırmacı'da; oda başına periyot/konu satırları kalktı.
    await autoSection.getByText(/Araştırmacı’nın taraması/).first().waitFor();
    await autoSection.getByText(/Tarama izi/).first().waitFor();
    // M3: tarama arka planda kendiliğinden; "şimdi tara" düğmeleri ve seçim kutuları kalktı.
    assert.equal(await autoSection.getByRole('button', {name: /şimdi (tara|çalıştır|yenile)|^Bu odayı tara$/}).count(), 0);
    assert.equal(await autoSection.getByLabel(/tarama periyodu$/).count(), 0);
    // M3b-5b: konular ayrı "kaydet" düğmesi olmadan, alan bırakılınca kaydedilir.
    assert.equal(await autoSection.getByRole('button', {name: /^(Konuları kaydet|Radar konularını kaydet)$/}).count(), 0);
    const [topicResp] = await Promise.all([
      pad.waitForResponse(r => r.url().includes('/api/karakter-akisi') && r.request().method() === 'POST'),
      autoSection.getByLabel('Araştırmacı’nın ek konusu').fill('beste ve aranje').then(() =>
        autoSection.getByLabel('Araştırmacı’nın ek konusu').press('Enter'))
    ]);
    assert.equal(topicResp.status(), 200);
    await waitForPageState(pad, async () => JSON.stringify(await api('/api/karakter-akisi')).includes('"queries":"beste ve aranje"'));
    const autoText = await autoSection.innerText();
    assert.ok(!/\bRues\b/i.test(autoText), 'No Rues brand in automation section');
    assert.ok(!/günde 2–3 oda|nöbetleşe/i.test(autoText), 'No misleading rotation text in automation section');
    await pad.locator('#desk-close').click();

    // 1C-2. Direct Room/Agent Model Selector (0-token 'auto', zero external brand labels!) inside Meczup Studio
    await pad.evaluate(w => showPersonalStudio(w), info.work);
    // L20: elle zincir başlatma formu kalktı; iş Meczup'a yazılarak başlar.
    await pad.locator('.studio-panel').first().waitFor();
    assert.equal(await pad.getByLabel('Yönetim ve devir yolu').count(), 0);
    const studioText = await pad.locator('#desk-content').innerText();
    assert.ok(!/\b(Rues|Cinecode|Hermes)\b/i.test(studioText), 'No external inspiration names in Meczup Studio');
    await pad.locator('#desk-close').click();

    // 1D. Eser Merkezi: K4/K13 work poem permission toggle + K11 global strategy + K5 FFmpeg-free tablet UI
    await pad.route('**/api/cinecode*', async route => {
      const resp = await route.fetch();
      const body = await resp.json();
      body.ffmpeg_available = false;
      await route.fulfill({response: resp, json: body});
    });
    // L20 (Ö37): kitap metni kartı videoda görünmez, kitapta görünür.
    const book = await pad.evaluate(async () => (await api('/api/eser', {title: 'Örnek Kitap', kind: 'Kitap', rooms: ['Kurgu', 'Redaktör']})).id);
    await pad.evaluate(w => showProjectCenter(w), info.work);
    await pad.locator('details[data-work-other] > summary').click();
    await pad.getByText('Dil ve dublaj', {exact: true}).waitFor();
    assert.equal(await pad.getByText('Kitap metni · kim okuyabilir, ne kadarı yayımlanır', {exact: true}).isVisible(), false);
    await pad.evaluate(w => showProjectCenter(w), book);
    await pad.locator('details[data-work-other] > summary').click();
    await pad.getByText('Kitap metni · kim okuyabilir, ne kadarı yayımlanır', {exact: true}).waitFor();
    await pad.getByText('Kitap metni · kim okuyabilir, ne kadarı yayımlanır', {exact: true}).click();
    const allowFullBox = pad.getByLabel('Tam metin yapay zekâya gönderilebilir');
    await allowFullBox.check();
    await pad.getByRole('button', {name: 'Eser ayarını elle kaydet', exact: true}).click();
    await pad.getByText('Eser ayarı elle kaydedildi; otomatik kural bu eserde artık uygulanmaz.', {exact: true}).waitFor();
    await pad.evaluate(w => showProjectCenter(w), info.work);
    await pad.locator('.studio-panel:not([hidden]) details[data-work-other] > summary').click();
    await pad.waitForFunction(() => {
      const card = [...document.querySelectorAll('.studio-panel:not([hidden]) details')].find(d => d.querySelector('summary')?.textContent === 'Dil ve dublaj');
      if (card && !card.open) card.open = true;
      return card && /Dublaj (açık|kapalı) · /.test(card.textContent) && card.querySelector('button');
    });
    await pad.locator('.studio-panel:not([hidden])').getByRole('button', {name: /^Dublajı (aç|kapat)$/}).waitFor();

    // Verify K5 FFmpeg-free calm tablet wording & hidden FFmpeg button + zero Cinecode brand text
    // Eser ayarı kaydedilince Eser Merkezi yeniden çizilir; bölüm bölümü kapalı yeni bir düğüm olarak gelebilir.
    // Bölüm açık tutulur, alan 2.5D sahne değilse listeden seçilir (yeniden çizim yarışı, ürün davranışı değil).
    await pad.waitForFunction(() => {
      const section = document.querySelector('.studio-panel:not([hidden]) details[data-episode]');
      if (!section) return false;
      for (let node = section; node; node = node.parentElement && node.parentElement.closest('details')) if (!node.open) node.open = true;
      if (/Tablette Sesli Video kaydı/.test(section.textContent)) return true;
      const editor = [...section.querySelectorAll('select')].find(node => [...node.options].some(option => option.value === 'cinecode'));
      if (editor && editor.value !== 'cinecode') {
        editor.value = 'cinecode'; editor.dispatchEvent(new Event('change'));
      }
      return false;
    }, null, {timeout: 25000, polling: 700});
    await pad.getByText(/Tablette Sesli Video kaydı \(MP4, cihaz desteklemiyorsa WebM\) FFmpeg gerekmeden doğrudan çalışır/).waitFor();
    assert.equal(await pad.getByRole('button', {name: /Atomik MP4/}).count(), 0);
    const epText = await pad.locator('#desk-content').innerText();
    assert.ok(!/\b(Rues|Cinecode|Hermes)\b/i.test(epText), 'No external inspiration names in 2.5D Sahne');
    await pad.locator('#desk-close').click();

    assert.deepEqual(padErrors, [], 'MatePad pageerrors: ' + padErrors.join('; '));

    // =========================================================================
    // PART 2: Phone Companion (390x844 on /telefon over HTTP) — K14 & K17
    // =========================================================================
    const phone = await browser.newPage({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
    phone.setDefaultTimeout(15000);
    const phoneErrors = [];
    phone.on('pageerror', err => phoneErrors.push(err.message));
    await phone.route('**/*', route => {
      const u = new URL(route.request().url());
      if (u.origin === info.phone) return route.continue();
      return route.abort();
    });

    // 2A. Pair via #baglan=<code> on HTTP and verify K17 localStorage persistence!
    await phone.goto(info.phone + '/telefon#baglan=' + info.phone_code);
    await phone.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    const persisted = await phone.evaluate(() => localStorage.getItem('meczup-phone-code'));
    assert.equal(persisted, info.phone_code, 'K17 phone pairing code must persist in localStorage on HTTP');

    // 2B. Reload /telefon WITHOUT #baglan hash — must stay connected automatically!
    await phone.goto(info.phone + '/telefon');
    await phone.waitForFunction(() => document.getElementById('connection').textContent === 'Bağlı');
    assert.equal(await phone.locator('#login').isVisible(), false, 'Login wall must stay hidden after reload');

    // 2C. S9: telefonda Onay listesi (masadaki Bugün kartlarının aynısı) — Bağımsız Araştırma Önerisi dahil.
    await phone.locator('[data-phone-tab="approvals"]').click();
    const pitchPhoneCard = phone.locator('#phone-unified-host .phone-approval', {hasText: 'Araştırma önerisi'}).first();
    await pitchPhoneCard.waitFor();
    await pitchPhoneCard.locator('summary').click();
    await pitchPhoneCard.getByRole('button', {name: 'Onayla ve başlat', exact: true}).click();
    const postId = await phone.evaluate(async () => {
      const r = await fetch('/api/telefon-ozet', {headers: {Authorization: 'Bearer ' + localStorage.getItem('meczup-phone-code')}});
      return (await r.json()).character_posts.find(c => c.posts.some(p => p.body.includes('Telefon onay kutusu için örnek şiir notu'))).id;
    });
    const postCard = phone.locator('#phone-unified-host [data-phone-card="paylasim:' + postId + '"]');
    await postCard.waitFor();
    await postCard.locator('summary').click();
    // ADR-041: metin kutuda durur, sahip orada düzeltebilir.
    await phone.waitForFunction(id => [...document.querySelectorAll('[data-phone-card="paylasim:' + id + '"] textarea')].some(t => t.value.includes('Telefon onay kutusu için örnek şiir notu')), postId);
    await phone.locator('#phone-unified-host').getByText(/Doğrudan oda teslimi/).waitFor();
    await postCard.getByRole('button', {name: 'Onayla', exact: true}).click();
    await phone.waitForFunction(id => !document.querySelector('[data-phone-card="paylasim:' + id + '"]'), postId);

    // 2D. S9: talimat telefonda Meczup sohbetinden (eski Hızlı Talimat formu yok).
    await phone.locator('[data-phone-tab="meczup"]').click();
    assert.equal(await phone.getByText(/Hızlı Talimat/).count(), 0);
    const phoneText = await phone.locator('#phone-chat-host').innerText();
    assert.ok(!/\b(Rues|Cinecode|Hermes)\b/i.test(phoneText), 'No external inspiration names on Phone');
    await phone.locator('#phone-chat-host textarea[data-chat-input]').fill('Akşam şiir özeti için kısa bir metin yaz.');
    await phone.getByRole('button', {name: 'Gönder', exact: true}).click();
    await phone.locator('#phone-chat-host .meczup-dialogue-turn.is-user', {hasText: 'Akşam şiir özeti'}).waitFor();

    // Verify mobile layout has zero horizontal overflow
    assert.equal(await phone.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    assert.deepEqual(phoneErrors, [], 'Phone pageerrors: ' + phoneErrors.join('; '));

    console.log('PASS: GEL-025 MatePad (K4/K5/K9/K10/K11/K13/K14/K17) + Phone HTTP reload persistence & unified approvals/instructions');
  } finally {
    if (browser) await browser.close();
    fixture.kill('SIGTERM');
  }
})().catch(err => {
  console.error(err);
  process.exitCode = 1;
});
