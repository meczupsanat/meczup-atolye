// S30 — dış servis bağlantıları (Yönetim → Bağlantılar). Bir kez bağla, kalıcı; gönderim/yayın sahibin onayıyla.
const S30_STATE_TEXT = {hazir: 'Hazır', izin: 'İzin bekliyor (bir kez genişlet)', bagli_degil: 'Google hesabı bağlı değil'};

function renderS30Section() {
  const wrap = element('section', '', 'studio-record s30-panel');
  wrap.dataset.s30 = '1';
  wrap.append(element('h3', 'Dış servisler'),
    element('p', 'Her servis bir kez bağlanır ve kalıcı kalır. Gönderim ve yayın her zaman senin onayınla.', 'sub'));
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const load = async () => {
    const data = await api('/api/dis-servisler');
    host.replaceChildren();
    const google = element('div', '', 'studio-record');
    google.append(element('strong', 'Google · ' + (data.google || 'bağlı değil')));
    for (const row of data.services || []) {
      const line = element('p', row.label + ' · ' + (S30_STATE_TEXT[row.state] || row.state), 'sub');
      line.dataset.s30Service = row.key;
      google.append(line);
    }
    if (data.google_connect || data.google_extend) {
      // L3 (Ö40): Google tek düğmeyle bağlanır (bağlıysa izinler genişler). İstemci kimliği hiç girilmediyse
      // yalnız bir kez sorulur: alanlar düğmenin altında açılır, aynı düğme kaydedip izin ekranını açar.
      const ask = element('div', '', 'studio-list');
      let fields = null;
      google.append(studioButton(data.google_connect ? 'Google’ı bağla' : 'Google izinlerini genişlet (bir kez)', async () => {
        const extra = fields ? {client_id: fields.cid.value, client_secret: fields.secret.value} : {};
        const started = await api('/api/dis-servisler', {action: 'google_connect', ...extra});
        if (started.need_client) {
          fields = {cid: studioControl('input', {maxLength: 200}), secret: studioControl('input', {type: 'password', maxLength: 300})};
          ask.replaceChildren(element('p', started.line, 'sub'), studioField('OAuth istemci kimliği', fields.cid),
            studioField('İstemci sırrı (varsa)', fields.secret));
          return;
        }
        fields = null;
        ask.replaceChildren();
        window.open(started.authorize_url, '_blank', 'noopener');
        notify('Google izin ekranı açıldı; onaylayınca Drive yedeği, Gmail ve takvim birlikte bağlanır.');
      }), ask);
    }
    host.append(google);
    host.append(renderS30Gmail(data, load));
    host.append(renderS30Drive(data));
    host.append(renderS30Calendar(data, load));
    host.append(renderS30Mirrors(data, load));
    host.append(renderS30Evds(data, load));
    host.append(renderS30Distribution(data));
  };
  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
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

function renderS30Mirrors(data, reload) {
  const box = element('div', '', 'studio-record s30-mirrors');
  box.append(element('strong', 'Aynı kararla ikinci yer'),
    element('p', 'Onayladığın paylaşım yayımlanınca bağlı ikinci yere de gider; ayrıca onay istemez. Kapatabilirsin.', 'sub'));
  const sources = {facebook: 'Instagram', threads: 'X'};
  for (const [target, m] of Object.entries(data.mirrors || {})) {
    const row = element('div', '', 'studio-actions-row');
    row.dataset.mirror = target;
    row.append(element('span', sources[target] + ' → ' + m.label + ' · ' + (m.ready ? (m.on ? 'açık' : 'kapalı') : 'bağlı değil')));
    if (m.ready) row.append(studioButton(m.on ? 'Kapat' : 'Aç', async () => {
      await api('/api/dis-servisler', {action: 'mirror', target, on: !m.on});
      await reload();
    }));
    box.append(row);
  }
  if (!data.mirrors?.threads?.ready) box.append(element('p', 'Threads: yukarıdaki "Tek tıkla OAuth" formundan Threads\'i seç; Threads uygulama kimliği ve sırrı bir kez girilir.', 'sub'));
  if (data.meta_extend) box.append(studioButton('Meta izinlerini genişlet (Facebook Sayfası, bir kez)', async () => {
    const started = await api('/api/dis-servisler', {action: 'extend', provider: 'instagram'});
    window.open(started.authorize_url, '_blank', 'noopener');
  }));
  for (const r of data.mirror_recent || []) {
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
