// S30 — dış servis bağlantıları (Ayarlar → Bağlantılar). Bir kez bağla, kalıcı; gönderim/yayın sahibin onayıyla.
const S30_STATE_TEXT = {hazir: 'Hazır', izin: 'İzin bekliyor (bir kez genişlet)', bagli_degil: 'Google hesabı bağlı değil'};

// L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede. Her satır: ad · durum · son çağrı (Atölye kendisi bilir).
// Tek yol "Bağla"; ham belirteç, istemci kimliği, MCP adresi ve JSON gibi teknik yollar en altta "elle yap"ta.
const BAGLANTI_DURUM = {bagli: 'bağlı', bagli_degil: 'bağlı değil', izin: 'izin eksik', hata: 'sorun var'};

function baglantiSonCagri(last) {
  if (!last || !last.at) return '';
  return ' · son çağrı ' + ekranSaat(last.at) + (last.note && last.note !== 'tamam' ? ' (' + last.note + ')' : '');
}

// Google dışındaki platformların "Bağla"sı L3'teki kalıpla: istemci kimliği hiç girilmediyse bir kez sorulur.
function baglaDugmesi(label, provider, roomSelect, reload) {
  const ask = element('div', '', 'studio-list');
  let fields = null;
  const go = studioButton(label, async () => {
    const extra = fields?.token ? {token: fields.token.value} : fields ? {client_id: fields.cid.value, client_secret: fields.secret.value} : {};
    const started = await api('/api/baglantilar', {action: 'connect', provider, room: roomSelect ? roomSelect.value : '', ...extra});
    if (started.need_client) {
      fields = {cid: studioControl('input', {maxLength: 200}), secret: studioControl('input', {type: 'password', maxLength: 300})};
      ask.replaceChildren(element('p', started.line, 'sub'), studioField('İstemci kimliği', fields.cid),
        studioField('İstemci sırrı (varsa)', fields.secret));
      return;
    }
    if (started.need_token) {  // Threads: izin sayfası buraya dönemiyor
      fields = {token: studioControl('input', {type: 'password', maxLength: 2000, autocomplete: 'off'})};
      ask.replaceChildren(element('p', started.line, 'sub'), studioField('Belirteç', fields.token));
      return;
    }
    fields = null;
    ask.replaceChildren();
    if (started.connected) {
      notify(started.account.label + ' bağlandı.');
      await reload?.();
      return;
    }
    window.open(started.authorize_url, '_blank', 'noopener');
    notify(provider === 'youtube' && !roomSelect ? 'Google izin ekranı açıldı; onaylayınca Drive yedeği, Gmail ve takvim birlikte bağlanır.'
      : (started.platform || 'Hesap') + ' izin ekranı açıldı; onaylayınca bağlantı kendiliğinden kurulur.');
  });
  return [go, ask];
}

function baglantiOdaHesabi(row, rooms, reload) {
  const box = element('div', '', 'studio-actions-row');
  const room = studioSelect(rooms.map(r => [r, roomNames[r] || r]));
  room.setAttribute('aria-label', row.name + ' · oda hesabı için oda');
  box.append(room, ...baglaDugmesi('Odaya başka hesap bağla', row.provider, room, reload));
  return box;
}

async function showConnections(focus = '') {
  const panel = studioSection('Bağlantılar');
  panel.classList.add('baglantilar');
  panel.append(element('p', 'Her bağlantı bir kez kurulur ve kalıcıdır; durumunu Atölye kendisi izler. Gönderim ve yayın her zaman senin onayınla.', 'sub'));
  const host = element('div', '', 'studio-list baglanti-list');
  const manual = companyDetails('Elle seçenekler');
  manual.classList.add('baglanti-elle');
  panel.append(host, manual);
  const open = new Set(focus ? [focus] : []);
  const load = async () => {
    const [data, s30, pub] = await Promise.all([api('/api/baglantilar'), api('/api/dis-servisler'), api('/api/yayin')]);
    if (!panel.isConnected) return;
    host.querySelectorAll('details[data-baglanti]').forEach(d => { if (d.open) open.add(d.dataset.baglanti); else open.delete(d.dataset.baglanti); });
    host.replaceChildren();
    for (const row of data.items) {
      const item = element('details', '', 'studio-record baglanti');
      item.dataset.baglanti = row.key;
      item.dataset.state = row.state;
      item.open = open.has(row.key);
      const summary = element('summary');
      summary.append(element('strong', row.name), element('span', ' · ' + (BAGLANTI_DURUM[row.state] || row.state)
        + (row.line ? ' · ' + row.line : '') + baglantiSonCagri(row.last), 'baglanti-durum'));
      item.append(summary, ...baglantiIcerik(row, data, s30, load));
      host.append(item);
    }
    manual.replaceChildren(manual.firstElementChild, ...baglantiElle(data, s30, pub, load));
  };
  await load();
}

function baglantiIcerik(row, data, s30, reload) {
  const rooms = data.rooms || [];
  const accounts = (row.accounts || []).map(acc => socialAccountCard(acc, rooms, reload));
  switch (row.key) {
    case 'model': {
      const options = geminiKeyOptions();
      // Claude, OpenAI, yerel model ve ses dökümü tarifesi aynı pencerede; "elle yap" açılınca yüklenir.
      const alternate = element('div', '', 'studio-list'), tariff = element('div', '', 'studio-list');
      const others = elleSecenekler(...options.fields, element('h3', 'Başka model (Claude, OpenAI, yerel)'), alternate,
        element('h3', 'Ses dökümü tarifesi'), tariff);
      others.addEventListener('toggle', () => {
        if (!others.open || alternate.childElementCount) return;
        alternateModelsInto(alternate, reload).catch(err => alternate.replaceChildren(element('p', err.message, 'studio-error')));
        audioTariffInto(tariff).catch(err => tariff.replaceChildren(element('p', err.message, 'studio-error')));
      });
      return [...geminiKeyForms(row, reload, options), others];
    }
    case 'google':
      // Bağlı değilken yalnız "Bağla"; Gmail, Drive ve Takvim araçları bağlantıdan sonra görünür.
      if (!s30.google) return [renderS30Google(s30, reload)];
      return [...accounts, renderS30Google(s30, reload), renderS30Gmail(s30, reload), renderS30Drive(s30), renderS30Calendar(s30, reload),
        baglantiOdaHesabi(row, rooms)];
    case 'x': case 'instagram': case 'tiktok': case 'threads': {
      const out = [...accounts];
      if (!row.accounts?.length) out.push(...baglaDugmesi('Bağla', row.provider, null, reload));
      else out.push(baglantiOdaHesabi(row, rooms, reload));
      if (row.key === 'instagram' || row.key === 'threads') out.push(renderS30Mirrors(s30, reload, row.key === 'instagram' ? 'facebook' : 'threads'));
      return out;
    }
    case 'suno': {
      const line = element('div', '', 'suno-connection');
      sunoConnectionLine(line, reload);
      return [line];
    }
    case 'mcp': {
      const out = [];
      for (const server of row.servers || []) {
        const r = element('div', '', 'studio-actions-row');
        r.dataset.mcpServer = server.id;
        r.append(element('span', server.name + ' · ' + (server.ready ? server.tools + ' araç' : 'yeniden bağlanmalı')
          + (server.room ? ' · ' + (roomNames[server.room] || server.room) : '')),
          studioButton('Bağlantıyı kaldır', async () => { await api('/api/mcp-araclari', {action: 'forget', server: server.id}); await reload(); }));
        out.push(r);
      }
      for (const preset of (row.presets || []).filter(p => p.id !== 'suno_official')) {
        if (preset.endpoint) out.push(studioButton('Bağla · ' + preset.name, () => connectMcpPreset(preset.id, reload)));
      }
      if (!out.length) out.push(element('p', 'Görsel ve video üretim araçları (ör. Higgsfield) bir MCP adresiyle bağlanır; adresi “elle yap”tan ekle.', 'sub'));
      return out;
    }
    case 'elevenlabs': {
      if (row.state === 'bagli') return [element('p', 'Bekleyen Flow efektleri kendiliğinden üretilir; aylık kredinin %80’inde Meczup sorar.', 'sub')];
      const key = studioControl('input', {type: 'password', autocomplete: 'off', maxLength: 200});
      const f = studioForm('Bağla', async () => {
        const result = await api('/api/flow-ses', {action: 'eleven_connect', api_key: key.value.trim()});
        key.value = '';
        notify(result.notice);
        await reload();
      });
      f.form.append(studioField('ElevenLabs anahtarı', key), f.action);
      return [f.form];
    }
    case 'github': return [githubConnection({connected: row.state === 'bagli', repo: row.repo}, reload)];
    case 'evds': return [renderS30Evds(s30, reload)];
  }
  return [];
}

function baglantiElle(data, s30, pub, reload) {
  const tokens = element('details');
  tokens.append(element('summary', 'Hesabı belirteçle bağla'),
    ...socialManualForms(data.rooms || [], reload),
    ...platformTokenForms(pub, s30.works || [], reload));
  const mcp = element('details');
  const mcpRow = data.items.find(r => r.key === 'mcp') || {};
  mcp.append(element('summary', 'Dış araç sunucusu ekle (MCP adresiyle)'), ...mcpManualForms({items: mcpRow.servers || [], presets: mcpRow.presets || []}, reload));
  return [tokens, mcp, renderS30Distribution(s30)];
}

// L3 (Ö40): Google tek düğmeyle bağlanır (bağlıysa izinler genişler). İstemci kimliği hiç girilmediyse
// yalnız bir kez sorulur: alanlar düğmenin altında açılır, aynı düğme kaydedip izin ekranını açar.
function renderS30Google(data) {
  const google = element('div', '', 'studio-record s30-panel');
  google.dataset.s30 = '1';
  for (const row of data.google ? data.services || [] : []) {
    const line = element('p', row.label + ' · ' + (S30_STATE_TEXT[row.state] || row.state), 'sub');
    line.dataset.s30Service = row.key;
    google.append(line);
  }
  // Tek "Bağla" Bağlantılar'ın ortak düğmesiyle: sunucuda L3'ün google_connect'ine gider (bağlıysa izinleri genişletir).
  if (data.google_connect || data.google_extend)
    google.append(...baglaDugmesi(data.google_connect ? 'Google’ı bağla' : 'Google izinlerini genişlet (bir kez)', 'youtube'));
  return google;
}

function renderS30Gmail(data, reload) {
  const box = element('div', '', 'studio-record s30-gmail');
  box.append(element('strong', 'Gmail taslakları (İş Birlikleri)'));
  const drafts = data.gmail_drafts || [];
  if (!drafts.length) box.append(element('p', 'Bekleyen taslak yok.', 'sub'));
  for (const d of drafts) {
    const card = element('details', '', 'studio-record');
    card.dataset.gmailDraft = d.id;
    card.append(element('summary', (d.state === 'hata' ? '⚠ ' : '') + d.subject + ' → ' + d.to_addr),
      element('p', d.body.slice(0, 1200), 'sub'));
    if (d.note) card.append(element('p', d.note, 'studio-error'));
    const row = element('div', '', 'studio-actions-row');
    if (d.state === 'taslak') row.append(studioButton('Gönder', async () => {
      await api('/api/dis-servisler', {action: 'gmail_send', id: d.id, confirmed: true});
      notify('E-posta gönderildi.');
      await reload();
    }));
    row.append(studioButton('Sil', async () => {
      await api('/api/dis-servisler', {action: 'gmail_discard', id: d.id});
      await reload();
    }));
    card.append(row);
    box.append(card);
  }
  const form = element('details');
  form.append(element('summary', elleLabel(form, 'Elle seçenekler · yeni yanıt taslağı')));
  const to = studioControl('input', {type: 'email', required: true, maxLength: 250, placeholder: 'alici@ornek.com'});
  const subject = studioControl('input', {required: true, maxLength: 300, placeholder: 'Konu'});
  const body = studioControl('textarea', {required: true, maxLength: 20000, rows: 6});
  const f = studioForm("Gmail'e taslak olarak koy", async () => {
    const res = await api('/api/dis-servisler', {action: 'gmail_draft', to: to.value.trim(), subject: subject.value.trim(), body: body.value});
    notify(res.state === 'taslak' ? "Taslak Gmail'de hazır; göndermeden önce buradan onay ver." : res.note);
    await reload();
  });
  f.form.append(studioField('Alıcı', to), studioField('Konu', subject), studioField('Metin', body), f.action);
  form.append(f.form);
  box.append(form);
  return box;
}

function renderS30Drive(data) {
  const box = element('div', '', 'studio-record s30-drive');
  box.append(element('strong', "Drive/Docs'tan içe al (Yazı Atölyesi)"),
    element('p', 'Docs, DOCX, PDF ve metin dosyaları esere eklenir; eserin henüz metni yoksa ilk metin sürümü olur.', 'sub'));
  const text = studioControl('input', {maxLength: 120, placeholder: 'Dosya adında ara (boş: son değişenler)'});
  const work = studioSelect((data.works || []).map(w => [w.id, w.title]));
  const list = element('div', '', 'studio-list');
  const f = studioForm("Drive'da ara", async () => {
    const res = await api('/api/dis-servisler', {action: 'drive_search', text: text.value.trim()});
    list.replaceChildren();
    if (!res.files.length) list.append(element('p', 'Uygun dosya bulunamadı.', 'sub'));
    for (const file of res.files) {
      const row = element('div', '', 'studio-actions-row');
      row.dataset.driveFile = file.id;
      row.append(element('span', file.name + ' · ' + file.type), studioButton('Esere al', async () => {
        if (!work.value) throw new Error('Önce bir eser seç.');
        const saved = await api('/api/dis-servisler', {action: 'drive_import', work: work.value, file: file.id});
        notify(saved.imported ? saved.name + ' esere alındı ve ilk metin sürümü oldu.' : (saved.note || saved.name + ' esere eklendi.'));
      }));
      list.append(row);
    }
  });
  f.form.append(studioField('Eser', work), studioField('Ara', text), f.action);
  box.append(f.form, list);
  return box;
}

function renderS30Calendar(data, reload) {
  const box = element('div', '', 'studio-record s30-calendar');
  const cal = data.calendar || {};
  box.append(element('strong', 'Google Takvim · "Meczup" takvimi'),
    element('p', 'Planlı yayınlar Atölye\'nin kendi takvimine yazılır; takvimlerindeki etkinlikler Meczup\'un günlük özetine girer. Saatte bir kendiliğinden.', 'sub'),
    element('p', cal.brief || 'Önümüzdeki 14 günde etkinlik yok ya da henüz eşitlenmedi.', 'sub'));
  if (cal.last) box.append(element('p', 'Son eşitleme: ' + ekranSaat(cal.last), 'sub'));
  if (cal.error) box.append(element('p', cal.error, 'studio-error'));
  return box;
}

function renderS30Mirrors(data, reload, only = '') {
  const box = element('div', '', 'studio-record s30-mirrors');
  box.append(element('strong', 'Kendi metniyle paylaşır'),
    element('p', 'Threads ve Facebook ayrı yerdir: X’in ya da Instagram’ın kopyası gitmez, kendi metni yazılır. Kapatabilirsin.', 'sub'));
  for (const [target, m] of Object.entries(data.mirrors || {})) {
    if (only && target !== only) continue;
    const row = element('div', '', 'studio-actions-row');
    row.dataset.mirror = target;
    row.append(element('span', m.label + ' · ' + (m.ready ? (m.on ? 'açık' : 'kapalı') : 'bağlı değil')));
    if (m.ready) row.append(studioButton(m.on ? 'Kapat' : 'Aç', async () => {
      await api('/api/dis-servisler', {action: 'mirror', target, on: !m.on});
      await reload();
    }));
    box.append(row);
  }
  if (data.meta_extend && only !== 'threads') box.append(studioButton('Meta izinlerini genişlet (Facebook Sayfası, bir kez)', async () => {
    const started = await api('/api/dis-servisler', {action: 'extend', provider: 'instagram'});
    window.open(started.authorize_url, '_blank', 'noopener');
  }));
  for (const r of data.mirror_recent || []) {
    if (only && r.target !== only) continue;
    box.append(element('p', (r.state === 'tamam' ? '✓ ' : r.state === 'hata' ? '⚠ ' : '… ') + (data.mirrors?.[r.target]?.label || r.target) + ' · ' + r.title + (r.result ? ' · ' + r.result : ''), r.state === 'hata' ? 'studio-error' : 'sub'));
  }
  return box;
}

function renderS30Evds(data, reload) {
  const box = element('div', '', 'studio-record s30-evds');
  const e = data.evds || {};
  box.append(element('strong', 'TCMB EVDS · BIST 100 (Finans)'),
    element('p', e.connected ? 'Bağlı · seri ' + e.series + ' · her sabah finans özetiyle çekilir.' : 'EVDS\'de ücretsiz hesap aç (evds3.tcmb.gov.tr → Benim Sayfam), Profilim\'den API anahtarını kopyala.', 'sub'));
  if (e.error) box.append(element('p', 'Son çekim: ' + e.error, 'studio-error'));
  const key = studioControl('input', {type: 'password', maxLength: 80, placeholder: 'EVDS API anahtarı'});
  const series = studioControl('input', {maxLength: 40, placeholder: e.series || 'TP.MK.F.BILESIK'});
  const f = studioForm(e.connected ? 'Anahtarı değiştir ve dene' : 'Kaydet ve dene', async () => {
    const res = await api('/api/dis-servisler', {action: 'evds_save', key: key.value.trim(), series: series.value.trim()});
    key.value = '';
    notify('EVDS bağlandı: ' + res.series + ' · son gün ' + res.last_day + ' · ' + res.last);
    await reload();
  });
  f.form.append(studioField('API anahtarı', key), studioField('Seri kodu (boş: BIST 100 kapanış)', series), f.action);
  box.append(f.form);
  if (e.connected) box.append(studioButton('EVDS bağlantısını kaldır', async () => {
    await api('/api/dis-servisler', {action: 'evds_forget'});
    await reload();
  }));
  return box;
}

function renderS30Distribution(data) {
  const box = element('div', '', 'studio-record s30-dist');
  box.append(element('strong', 'Müzik dağıtım paketi (Spotify, Apple Music…)'),
    element('p', 'Herkese açık yükleme API\'si yok; Atölye ses (WAV), kapak, künye ve sözü tek pakette hazırlar, yükleme dağıtımcıda sende. Google Flow da elle kalır.', 'sub'));
  const work = studioSelect((data.works || []).map(w => [w.id, w.title]));
  const out = element('div', '', 'studio-message');
  const f = studioForm('Dağıtım paketini hazırla', async () => {
    const res = await api('/api/dis-servisler', {action: 'dist_package', work: work.value});
    out.replaceChildren(element('p', res.name + ' esere eklendi · ' + res.files.length + ' dosya'),
      ...res.missing.map(n => element('p', '• ' + n, 'sub')));
  });
  f.form.append(studioField('Eser', work), f.action, out);
  // M17-e: yedek form ekranın ortasında durmaz; tek kapalı "Elle seçenekler" altında.
  box.append(elleSecenekler(f.form));
  return box;
}
