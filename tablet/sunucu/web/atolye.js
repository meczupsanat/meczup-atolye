'use strict';
const byId = id => document.getElementById(id);
const rooms = {
  "Meczup": {
    "name": "Meczup",
    "description": "Atölyenin ortak çalışma masası. Bu oturumun görevlerini gör veya örnek bir projeden doğrudan ilgili role geç.",
    "working": true
  },
  "Redaktör": {
    "name": "Yazı Atölyesi",
    "description": "Şiir ve kitap taslağından baskı provasına kadar metinle çalışır. Pilot ajanı: Redaktör. Roller: Şair, Yazar, Editör, Redaktör, Mizanpajcı, Kitap Yayıncısı.",
    "working": true
  },
  "Müzisyen": {
    "name": "Müzik Atölyesi",
    "description": "Güftenin besteye, düzenlemeye ve tamamlanmış kayda dönüşmesini sağlar. Pilot ajanı: Müzisyen. Roller: Müzisyen, Aranjör, Ses Prodüktörü, Müzik Yayıncısı.",
    "working": true
  },
  "Kurgu": {
    "name": "Görsel ve Kurgu",
    "description": "Kapak, illüstrasyon, animasyon ve kurgu çalışmalarını toplar. Pilot ajanı: Kurgu. Roller: Ressam, Görsel Yönetmen, Video Kurgucusu.",
    "working": true
  },
  "Tasarı": {
    "name": "Tasarı Odası",
    "description": "Fikirleri, öncelikleri ve bütün odaların haftalık iş planını toplar. Pilot ajanı: Tasarı. Roller: Proje Yürütücüsü, Araştırmacı.",
    "working": true
  },
  "social": {
    "name": "Sosyal Medya Odası",
    "description": "Sosyal medya duyurularını ve mecra bazında paylaşım hazırlığını yürütür. Roller: Sosyal Medya Yayıncısı, Sosyal Medya Koordinatörü, YouTube, Instagram, TikTok, X.",
    "working": true
  },
  "marketing": {
    "name": "Reklam ve Pazarlama Odası",
    "description": "Projelerin kampanya planı, bütçesi, görünürlüğü ve tanıtım iş birlikleri. Roller: Kampanya Stratejisti, SEO ve GEO Uzmanı, ASO ve Mobil Reklam Uzmanı, Reklam ve Bütçe Uzmanı, AdSense ve Gelir Uzmanı, Tanıtım İş Birlikleri Uzmanı.",
    "working": true
  },
  "mail": {
    "name": "İş Birlikleri ve Yazışma",
    "description": "Teklifleri ve e-postaları takibe alır, cevapları ve görüşmeleri hazırlar. Roller: Gelen Kutusu Sorumlusu, İş Birliği Sorumlusu, Sponsorluk Sorumlusu.",
    "working": true
  },
  "ledger": {
    "name": "Muhasebe",
    "description": "Meczup Sanat’ın gelirlerini, giderlerini ve bekleyen ödemelerini takip eder. Roller: Bütçe Takipçisi.",
    "working": true
  },
  "finance": {
    "name": "Finans",
    "description": "Borsa takibi ve ileride geliştirilecek al-sat botu için ayrılan oda. Roller: Makro Analist, Strateji Araştırmacısı.",
    "working": true
  },
  "analysis": {
    "name": "Analiz Masası",
    "description": "Kendi içeriklerimizin performansını izler ve dışarıdaki gelişmeleri içerik fırsatı açısından inceler. Roller: Performans Analisti, Gündem Editörü, Fırsat Takipçisi.",
    "working": true
  }
};
function roomAgents(room) {
  const list = rooms[room].description.split(' Roller: ')[1];
  return list ? list.replace(/\.$/, '').split(', ') : [];
}
const legacyTaskRoles = {'Video Kurgucusu':'Kurgu', 'Proje Yürütücüsü':'Tasarı'};
const activeAgents = new Set(Object.keys(rooms).flatMap(roomAgents));
const agentTaskRole = agent => legacyTaskRoles[agent] || agent;
const taskBelongsToRoom = (task, room) => task.roles.includes(room) ||
  roomAgents(room).some(agent => activeAgents.has(agent) && task.roles.includes(agentTaskRole(agent)));
const roomSymbols = {Redaktör:'¶', Müzisyen:'♫', Kurgu:'▷', Tasarı:'◇', social:'⇗', marketing:'✷', mail:'✉︎', ledger:'≡', finance:'⌁', analysis:'◎'};

let token = '';
try { token = sessionStorage.getItem('meczup-code') || ''; } catch {}
const isPhone = location.pathname === '/telefon';
const rememberPhone = isPhone;
if (!token && rememberPhone) {
  try { token = localStorage.getItem('meczup-phone-code') || ''; } catch {}
}
const pairing = /^#baglan=([A-Za-z0-9_-]{16}|[A-Za-z0-9_-]{43})$/.exec(location.hash);
if (pairing) {
  token = pairing[1];
  history.replaceState(null, '', location.pathname);
}
let taskWorksSignature = '';
let tasks = [], filter = 'all', signature = '', connected = false, refreshing = false;
let activeRoomJobs = 0, activeRuns = 0;
let selectedRoom = 'Meczup';
let taskTarget = '';
let taskRoom = '';
let taskCompanyJob = '';
let taskRevisionOf = '';
let phoneTab = 'meczup';
let refreshAgain = false;
let visibleNotice;
if (isPhone) {
  // S9 (6h + 6k): telefonun tek yüzeyi Meczup sohbeti; altta yalnız "Meczup" ve "Onay N".
  // Üstte canlı durum + model durumu tek satır. Eski Hızlı Talimat / yönlendirme / Yeni talimat formu yok.
  byId('task-context').checked = false;
  byId('task-context-label').hidden = true;
  document.body.classList.add('phone');
  filter = 'pending';
  byId('heading').textContent = 'Meczup';
  document.querySelector('.phone-tabs').hidden = false;
  document.querySelector('.brand').removeAttribute('href');
  byId('queue').hidden = true;
  byId('overview').hidden = true;
  byId('phone-status-line').hidden = false;
  byId('phone-chat-host').hidden = false;
} else {
  byId('desk-dock').hidden = false;
  byId('desk-bottom').hidden = false;
  for (const panel of document.querySelectorAll('.compose, #room-resource, #queue')) {
    panel.hidden = true;
    byId('desk-content').append(panel);
  }
}

function notify(message, error = false) {
  clearTimeout(visibleNotice);
  const node = byId('notice');
  const dialog = byId('desk-dialog');
  if (dialog.open) dialog.prepend(node);
  else document.querySelector('main').prepend(node);
  node.textContent = message;
  node.classList.toggle('error', error);
  node.hidden = false;
  visibleNotice = setTimeout(() => { node.hidden = true; }, 7000);
}

function newRequestId() {
  return [...crypto.getRandomValues(new Uint8Array(16))].map(value => value.toString(16).padStart(2, '0')).join('');
}

async function api(path, body) {
  const options = {headers: {Authorization: 'Bearer ' + token}};
  if (isPhone) options.headers['X-Meczup-Device'] = 'phone';
  if (body) {
    options.method = 'POST';
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (response.status === 401) {
    if (typeof clearPhoneTeamView === 'function') clearPhoneTeamView(true);
    token = '';
    try { sessionStorage.removeItem('meczup-code'); } catch {}
    if (rememberPhone) {
      try { localStorage.removeItem('meczup-phone-code'); } catch {}
    }
    byId('login').hidden = false;
    byId('workspace').hidden = true;
    document.body.classList.remove('desk-ready');
    connected = false;
  }
  if (!response.ok && body && body.memory_ack !== true && String(data.error || '').startsWith('Hafıza uyarısı')) {
    // S5: a job conflicts with an approved decision; the owner may continue knowingly.
    // M8: sayfa içi onay satırı (window.confirm Android kabuğunda görünmüyordu).
    if (await askInline(data.error + '\nBilerek devam edilsin mi?', null, 'Bilerek devam et', 'Vazgeç'))
      return api(path, {...body, memory_ack: true});
  }
  if (!response.ok) {
    const error = new Error(data.error || 'İstek tamamlanamadı.');
    error.status = response.status;
    error.data = data;  // ör. S25-a eser sorusu: data.work_choice
    throw error;
  }
  return data;
}

// M9 (İ2): ekrana giden her metin tek süzgeçten geçer. Türkçe seçiliyken ISO saat ("2026-12-06T10:15…"),
// model kimliği ("gemini-3.1-pro-preview"), iç tür/durum anahtarı ("daily_summary", "deadline") ve iç kod
// başlığı ("K4 · …", "(K10 · K17)") görünmez. Ekran metni taraması (m9_ekran_metni_browser.cjs) kalanı yakalar.
const EKRAN_AY = ['Oca','Şub','Mar','Nis','May','Haz','Tem','Ağu','Eyl','Eki','Kas','Ara'];
const EKRAN_AY_EN = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const ekranAy = i => (window.MeczupDil && MeczupDil.dil() === 'en' ? EKRAN_AY_EN : EKRAN_AY)[i];
const EKRAN_TR_SAAT = new Intl.DateTimeFormat('tr-TR', {timeZone:'Europe/Istanbul', year:'numeric', month:'numeric',
  day:'numeric', hour:'2-digit', minute:'2-digit', hourCycle:'h23'});
// Tek başına (ya da " · " ile ayrılmış parça olarak) gelen iç anahtarların ekrandaki adı.
const EKRAN_ANAHTAR = {
  daily_summary:'Günlük özet', weekly_plan:'Haftalık plan', deadline:'Son başvuru hatırlatması',
  file_check:'Dosya denetimi', delivery_notice:'Teslim haberi', reminder:'Hatırlatma',
  pending:'Bekliyor', queued:'Kuyrukta', running:'Çalışıyor', paused:'Duraklatıldı', failed:'Başarısız',
  done:'Tamam', completed:'Tamamlandı', cancelled:'İptal edildi', canceled:'İptal edildi', approved:'Onaylandı',
  rejected:'Reddedildi', draft:'Taslak', ready:'Hazır', uncertain:'Sonucu belirsiz', succeeded:'Başarılı',
  awaiting_owner:'Kararını bekliyor', awaiting_review:'Denetim bekliyor', awaiting_revision:'Düzeltme bekliyor',
  blocked:'Durdu', planned:'Planlandı', active:'Etkin', error:'Hata',
  delivered:'Teslim edildi', public:'Herkese açık', private:'Özel', unlisted:'Liste dışı', published:'Yayımlandı',
};
function ekranSaat(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const parts = Object.fromEntries(EKRAN_TR_SAAT.formatToParts(date).map(p => [p.type, p.value]));
  const thisYear = EKRAN_TR_SAAT.formatToParts(new Date()).find(p => p.type === 'year').value;
  return parts.day + ' ' + ekranAy(Number(parts.month) - 1) + (parts.year === thisYear ? '' : ' ' + parts.year)
    + ' ' + parts.hour + ':' + parts.minute;
}
function ekranGun(value) {
  const [year, month, day] = value.split('-').map(Number);
  const thisYear = Number(EKRAN_TR_SAAT.formatToParts(new Date()).find(p => p.type === 'year').value);
  return day + ' ' + ekranAy(month - 1) + (year === thisYear ? '' : ' ' + year);
}
function ekranModel(id) {
  // "gemini-3.1-pro-preview" → "Gemini 3.1 Pro"; "gemini-4-hydrogen" → "Gemini 4 Hydrogen" (ürün adı; kimlik değil).
  const match = /^gemini-([\d.]+)-?(.*)$/i.exec(id);
  if (!match) return 'Gemini';
  const words = match[2].toLowerCase().split('-').filter(t => t && !/^(preview|exp|latest|\d{2,4})$/.test(t));
  const name = words.join('-').replace('flash-lite', 'Flash-Lite').split('-')
    .map(w => w === 'tts' ? 'TTS' : w[0].toUpperCase() + w.slice(1)).join(' ');
  return ('Gemini ' + match[1] + ' ' + name).trim();
}
const EKRAN_ETIKET = new RegExp('[ \\t]?\\[(?:kural|kurallar|karar|kararlar|ders|dersler|gündem|gundem|çelişkiler|celiskiler|eksik|'
  + 'hafıza|hafiza|ajanlar|uzmanlaşma|karakter|policy|kapsam|[a-zçğıöşü]+(?:_[a-zçğıöşü0-9]+)+)'
  + '(?:\\s*[,;]\\s*(?:\\d+|[a-zçğıöşü_]+))*\\]', 'g');

function ekranMetni(value) {
  if (typeof value !== 'string' || !value) return value;
  let text = value
    .replace(/\b(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?\b/g,
      (all, day, time, zone) => ekranSaat(day + 'T' + time + (zone || (all.includes('T') ? 'Z' : '+03:00'))))
    .replace(/(?<![\w/.-])(\d{4}-\d{2}-\d{2})(?![\w/.-])/g, (all, day) => ekranGun(day))
    .replace(/\bgemini-[\w.-]*\d[\w.-]*/gi, id => ekranModel(id))
    .replace(/^(?:[SKDM]\d{1,2}(?:-[a-z0-9]+)?)\s+·\s+/, '')
    .replace(/\s*\((?:[SKDM]\d{1,2}(?:\s*·\s*[SKDM]\d{1,2})*)\)/g, '');
  // Ham kimlik ve özet değeri (SHA-256) ekranda değil: " · " parçası olarak gelen kimlik düşer.
  text = text.replace(/\s*(?:(?:Paket|Kaynak|SRT|Altyazı SRT kaynağı)\s+)?SHA-256\s+[0-9a-f]{8,64}/g, '');
  // M27: model cevabına kaçan istem bölüm etiketi ("… paylaşın [kural]") ekranda değil; [1] ve [Nakarat] kalır.
  if (text.includes('[')) text = text.replace(EKRAN_ETIKET, '');
  if (/(^|\s·\s)[a-z][a-z_]*(\s·\s|$)|[0-9a-f]{8}/.test(text))
    text = text.split(' · ').map(part => EKRAN_ANAHTAR[part] || part)
      .filter(part => !/^(?:[\p{L} ]+ )?(?=[0-9a-f]*\d)[0-9a-f]{8,64}$/u.test(part.trim()))
      .join(' · ');
  return text;
}

// M13: cevap akışı. Sunucu satır satır JSON gönderir ({delta} parçaları, sonda {done} ya da {error}); her parça
// geldikçe onDelta çağrılır, sonuç döner. Eski sunucu düz JSON dönerse o kullanılır.
async function apiAkis(path, body, onDelta) {
  const headers = {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'};
  if (isPhone) headers['X-Meczup-Device'] = 'phone';
  const response = await fetch(path, {method: 'POST', headers, body: JSON.stringify({...body, stream: true})});
  if (!/ndjson/.test(response.headers.get('Content-Type') || '') || !response.body) {
    const data = await response.json();
    if (!response.ok) { const error = new Error(data.error || 'İstek tamamlanamadı.'); error.data = data; throw error; }
    return data;
  }
  const reader = response.body.getReader(), decoder = new TextDecoder();
  let buffer = '', result = null;
  const line = text => {
    if (!text.trim()) return;
    const item = JSON.parse(text);
    if (item.delta) onDelta(item.delta);
    else if (item.done) result = item.done;
    else if (item.error) { const error = new Error(item.error); error.data = item; throw error; }
  };
  for (;;) {
    const {value, done} = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, {stream: true});
    let at;
    while ((at = buffer.indexOf('\n')) >= 0) { line(buffer.slice(0, at)); buffer = buffer.slice(at + 1); }
  }
  line(buffer);
  if (!result) throw new Error('Cevap yarıda kesildi; “Yarım kalan” satırından yeniden dene.');
  return result;
}

// M13: yoklama yerine olay. Sunucu bir şey değişene kadar bekler (/api/olaylar, uzun yoklama); değişince kayıtlı
// yenileyiciler çalışır (en sık 1,5 sn'de bir; sekme gizliyken bekler, görünür olunca bir kez). Boşta istek yok;
// olay hattı koparsa yedek aralık (varsayılan 30 sn) sürer.
const degisimDinleyicileri = new Set();
let olaySurumu = -1, olayHatti = false;
async function olayDongusu() {
  if (olayHatti) return;
  olayHatti = true;
  let hata = 0;
  while (true) {
    if (!token) { await new Promise(r => setTimeout(r, 1000)); continue; }
    try {
      const sonuc = await api('/api/olaylar?since=' + olaySurumu + '&wait=25');
      const yeni = Number(sonuc.version);
      if (olaySurumu >= 0 && yeni !== olaySurumu) degisimDinleyicileri.forEach(dinle => dinle());
      olaySurumu = yeni;
      hata = 0;
    } catch {
      hata = Math.min(hata + 1, 5);
      await new Promise(r => setTimeout(r, 1000 * 2 ** hata));
    }
  }
}
function degisinceCalistir(yenile, {yedek = 30000, enAz = 1500, canli = null, dugum = null} = {}) {
  let son = 0, zamanlayici = null, gizliKaldi = false, durdu = false, goruldu = false;
  // dugum: bu öğe bir kez sayfaya girip sonra çıkınca durur (henüz eklenmemişken durmaz).
  if (!canli) canli = dugum ? () => (dugum.isConnected ? (goruldu = true) : !goruldu) : () => true;
  const durdur = () => {
    durdu = true;
    degisimDinleyicileri.delete(calistir);
    clearInterval(yedekAralik);
    clearTimeout(zamanlayici);
    document.removeEventListener('visibilitychange', gorununce);
  };
  function calistir() {
    if (durdu) return;
    if (!canli()) { durdur(); return; }
    if (document.hidden) { gizliKaldi = true; return; }
    const kalan = son + enAz - Date.now();
    if (kalan > 0) {
      if (!zamanlayici) zamanlayici = setTimeout(() => { zamanlayici = null; calistir(); }, kalan);
      return;
    }
    son = Date.now();
    Promise.resolve().then(yenile).catch(() => {});
  }
  function gorununce() { if (!document.hidden && gizliKaldi) { gizliKaldi = false; calistir(); } }
  degisimDinleyicileri.add(calistir);
  document.addEventListener('visibilitychange', gorununce);
  const yedekAralik = setInterval(calistir, yedek);
  void olayDongusu();
  return {durdur, simdi: calistir};
}

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value) node.textContent = ekranMetni(value);
  if (className) node.className = className;
  return node;
}

function button(label, action) {
  const node = element('button', label);
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
}

// M8: window.confirm yerine sayfa içi onay satırı. Android kabuğu (WebView) tarayıcı onay penceresini
// göstermiyordu; soru sorulmadan "hayır" sayılıyordu (ör. kabulde "Baştan başla" hiç çalışmadı). Satır,
// soran düğmenin hemen altında (bağlamsızsa ekranın altında) açılır; aynı anda tek satır olur, Esc vazgeçer.
// Döner: Promise<boolean>.
function askInline(question, anchor, yesLabel = 'Evet', noLabel = 'Vazgeç') {
  document.querySelectorAll('.inline-confirm').forEach(old => old.dispatchEvent(new Event('inline-cancel')));
  return new Promise(resolve => {
    const row = element('div', '', 'inline-confirm');
    row.setAttribute('role', 'alertdialog');
    row.setAttribute('aria-label', question.split('\n').pop());
    let settled = false;
    const done = value => {
      if (settled) return;
      settled = true;
      row.remove();
      resolve(value);
    };
    const yes = button(yesLabel, () => done(true));
    yes.className = 'inline-confirm-yes';
    const no = button(noLabel, () => done(false));
    no.className = 'quiet';
    row.addEventListener('inline-cancel', () => done(false));
    row.addEventListener('keydown', event => { if (event.key === 'Escape') done(false); });
    const actions = element('div', '', 'inline-confirm-actions');
    actions.append(yes, no);
    row.append(element('p', question), actions);
    const host = anchor && anchor.isConnected ? (anchor.closest('li, .studio-actions, .flow-card-actions') || anchor) : null;
    if (host && host.tagName === 'LI') host.append(row);  // liste satırının içinde kalır
    else if (host) host.after(row);
    else {
      row.classList.add('inline-confirm-floating');
      // Açık bir kipli pencere (desk-dialog) varken sayfanın geri kalanı erişilemez: satır onun içine.
      const dialogs = [...document.querySelectorAll('dialog[open]')];
      (dialogs.pop() || document.body).append(row);
    }
    yes.focus();
  });
}

// M3-soru (2): ücretsiz katmanda (0 $) çağrı onayı sorulmaz; sunucu ücretli model ya da kitap metni görürse
// `consent_required` döner ve onay kutusu yalnız o zaman açılır.
async function decision(task, action, node, feedback = '', consent = false, after = null, onConsent = null) {
  node.disabled = true;
  try {
    await api('/api/karar', {id: task.id, action, feedback, consent});
    notify(action === 'approve' ? 'Öneri onaylandı.' : 'Yeni çalışma kuyruğa alındı.');
    await refresh();
    if (after) await after();
  } catch (error) {
    if (error.data?.consent_required && onConsent) onConsent();
    notify(error.message, true);
  } finally {
    node.disabled = false;
  }
}

function revision(task, action, target, after = null, needConsent = false) {
  if (target.querySelector('.revision')) return;
  if (action === 'retry' && !needConsent) {
    // Yeniden denemenin ara adımı yok: ücretsizse doğrudan sıraya girer.
    const node = target.querySelector('button') || target;
    decision(task, action, node, '', false, after, () => revision(task, action, target, after, true));
    return;
  }
  const box = element('div', '', 'revision');
  const textarea = element('textarea');
  if (action === 'revise') {
    textarea.rows = 2;
    textarea.maxLength = 1200;
    textarea.setAttribute('aria-label', 'Düzeltme talimatı');
    textarea.placeholder = 'Ne değişsin?';
    box.append(textarea);
  }
  const check = element('input');
  const consentLabel = element('label');
  consentLabel.hidden = !needConsent;
  if (task.mode === 'gemini') {
    check.type = 'checkbox';
    consentLabel.append(check, document.createTextNode(' Ücretli model: önceki talimatın ve varsa bu düzeltme metninin Gemini’ye gönderilmesine izin veriyorum.'));
    box.append(consentLabel);
  }
  box.append(button('Yeni çalışmayı başlat', event => {
    if (action === 'revise' && !textarea.value.trim()) {
      notify('Düzeltme talimatı yaz.', true);
      return;
    }
    if (task.mode === 'gemini' && !consentLabel.hidden && !check.checked) {
      notify('Ücretli çağrı için gönderim iznini işaretle.', true);
      return;
    }
    decision(task, action, event.currentTarget, textarea.value.trim(), check.checked, after,
      () => { consentLabel.hidden = false; check.focus(); });
  }));
  target.append(box);
  if (action === 'revise') textarea.focus();
}

function taskCard(task, old, index, after = null) {
  const card = element('details', '', 'task');
  card.dataset.id = task.id;
  card.open = old ? old.open : index === 0 && task.state === 'Onay bekliyor';
  const summary = element('summary');
  summary.append(element('span', task.state, 'status'), element('strong', task.title));
  card.append(summary, element('p', task.brief));
  if (task.feedback) card.append(element('p', 'Düzeltme isteği: ' + task.feedback, 'sub'));
  const modelInfo = Object.entries(task.models).map(([role, model]) => role + ' · ' + model).join(' / ');
  card.append(element('p', task.mode === 'demo' ? 'Yerel demo · ' + task.roles.join(', ') : modelInfo, 'sub'));
  if (task.result && (!isPhone || filter === 'pending' || task.state === 'Hata')) card.append(element('p', task.result, 'result'));
  if (!isPhone && task.room_receipts?.length) {
    const report = element('details');
    report.append(element('summary', 'Oda ön kontrolleri · ' + task.room_receipts.length));
    for (const receipt of task.room_receipts) {
      const card = element('div', '', 'studio-record');
      card.append(element('strong', receipt.room + ' → ' + receipt.agent),
        element('p', 'Otomatik kayıt · gerçek eser incelenmedi · kullanıcı kabulü gerekli.'));
      for (const check of receipt.checks) {
        card.append(element('p', (check.ok ? '✓ ' : '○ ') + check.label));
      }
      if (receipt.inherited_from) card.append(element('p', 'Önceki görevden devralındı; yeniden üretilmedi.'));
      report.append(card);
    }
    card.append(report);
  }
  if (!isPhone && task.room_ai_reviews?.length) {
    const reports=element('details');
    reports.append(element('summary','Kullanıcının onayladığı ayrı oda Gemini değerlendirmeleri · '+
      task.room_ai_reviews.length));
    for(const review of task.room_ai_reviews) {
      reports.append(element('h3',review.room+' · '+review.model),
        element('p',review.review,'result'),
        element('p',review.inherited_from ?
          'Önceki görevden devralındı; yeni ücretli model çağrısı yapılmadı.' :
          'Yalnız verilen metin incelendi; gerçek eser dosyası doğrulanmadı.'));
    }
    card.append(reports);
  }
  if (!isPhone && task.steps?.length) {
    const completed = element('details');
    completed.append(element('summary', 'Tamamlanan ajan adımları · ' + task.steps.length));
    for (const step of task.steps) {
      completed.append(element('h3', (step.position + 1) + '. ' + step.role), element('p', step.output, 'result'));
    }
    card.append(completed);
  }
  if (!isPhone && task.contexts?.length) card.append(specializationSummary(task.contexts));
  if (!isPhone) for (const job of task.team_jobs || []) card.append(button('Ekip teslimi · ' + job.agent, async () => {
    try { await openOpportunityJob({work:job.work,job:job.id}, await api('/api/eserler')); }
    catch (error) { notify(error.message, true); }
  }));
  if (!isPhone) {
    const history = element('details');
    history.open = old?.querySelector('details')?.open || false;
    const log = element('ol', '', 'log');
    for (const note of task.events) {
      log.append(element('li', note.sender + ' → ' + note.recipient + ' · ' + note.message));
    }
    history.append(element('summary', 'Görev geçmişi'), log);
    card.append(history);
  }
  if ((!isPhone || filter === 'pending' || task.state === 'Hata') && (task.state === 'Onay bekliyor' || task.state === 'Hata')) {
    const actions = element('div', '', 'actions');
    if (task.state === 'Onay bekliyor') {
      actions.append(button('Öneriyi onayla', event => decision(task, 'approve', event.currentTarget, '', false, after)));
      actions.append(button('Düzeltme iste', () => revision(task, 'revise', actions, after)));
    } else {
      actions.append(button('Kaldığı yerden dene', () => revision(task, 'retry', actions, after)));
    }
    card.append(actions);
  }
  return card;
}

function render() {
  const list = byId('task-list');
  const previous = new Map(Array.from(list.children, node => [node.dataset.id, node]));
  const roomTasks = selectedRoom === 'Meczup' ? tasks : tasks.filter(task => taskBelongsToRoom(task, selectedRoom));
  const shown = filter === 'pending' ? roomTasks.filter(task => task.state === 'Onay bekliyor') : roomTasks;
  const next = shown.map((task, index) => {
    const old = previous.get(task.id);
    const key = filter + JSON.stringify(task);
    if (old?.dataset.version === key) return old;
    const card = taskCard(task, old, index);
    card.dataset.version = key;
    return card;
  });
  if (!next.length) next.push(element('p', filter === 'pending' ? 'Bekleyen onay yok.' : rooms[selectedRoom].working ? 'Henüz görev yok.' : 'Bu odanın görev akışı henüz bağlı değil.', 'empty'));
  for (const child of [...list.children]) {
    if (!next.includes(child)) child.remove();
  }
  next.forEach((child, index) => {
    if (list.children[index] !== child) list.insertBefore(child, list.children[index] || null);
  });
  const active = tasks.filter(task => ['Kuyrukta', 'Çalışıyor'].includes(task.state));
  const pending = tasks.filter(task => task.state === 'Onay bekliyor').length;
  const activeParts = [active.length + ' çalışan veya sıradaki ajan görevi'];
  if (!isPhone && activeRoomJobs > 0) activeParts.push(activeRoomJobs + ' açık oda işi');
  if (!isPhone && activeRuns > 0) activeParts.push(activeRuns + ' etkin akış');
  byId('active').textContent = activeParts.join(' · ');
  const roomPending = roomTasks.filter(task => task.state === 'Onay bekliyor').length;
  byId('pending').textContent = roomPending + ' onay bekliyor';
  if (isPhone) window.phonePendingTasks = pending;  // S9: Onay sayısına telefon.js ekler
  byId('open-tasks').textContent = pending ? 'İşler · ' + pending + ' onay' : 'İşler';
  if (chosenAgent) renderAgentWork(chosenAgent);

  const hot = key => active.some(task => key === 'Meczup' || taskBelongsToRoom(task, key));
  for (const node of document.querySelectorAll('[data-graph-room]')) {
    const key = node.dataset.graphRoom;
    node.classList.toggle('is-active', hot(key));
    node.classList.toggle('has-approval', key === 'Meczup' && pending > 0);
  }
}

async function refresh() {
  if (refreshing) { refreshAgain = true; return; }
  if (!token) return;
  refreshing = true;
  try {
    const data = await api('/api/atolye');
    const firstConnection = !connected;
    connected = true;
    // M9-c: ekran dili sunucuda (telefon da aynı dili kullanır); farklıysa bir kez yeniden yüklenir.
    if (window.MeczupDil) { if (data.lang) MeczupDil.uygula(data.lang); if (firstConnection) MeczupDil.baglan(api); }
    try { sessionStorage.setItem('meczup-code', token); } catch {}
    if (rememberPhone && /^[A-Za-z0-9_-]{43}$/.test(token)) {
      try { localStorage.setItem('meczup-phone-code', token); } catch {}
    }
    byId('connection').textContent = 'Bağlı';
    byId('connection').classList.add('online');
    if (!isPhone) {
      const state = byId('phone-connection-state');
      const label = data.phoneConnected ? 'Telefon bağlı' : 'Telefon bağlı değil';
      if (state.textContent !== label) state.textContent = label;
      state.classList.toggle('online', Boolean(data.phoneConnected));
    }
    byId('login').hidden = true;
    byId('workspace').hidden = false;
    if (!isPhone) document.body.classList.add('desk-ready');
    if (!isPhone && firstConnection) refreshToday(true);
    if (!isPhone && firstConnection && typeof maybeShowMemorySeed === 'function') maybeShowMemorySeed();
    if (isPhone) {
      if (typeof updatePhoneTeamStatus === 'function') updatePhoneTeamStatus(data.team_deliveries || []);
      // S9: üst satır, Onay listesi ve Meczup sohbeti telefon.js'te (masadaki bileşenlerle).
      if (typeof refreshUnifiedPhoneView === 'function') refreshUnifiedPhoneView(firstConnection);
    }
    byId('mode-row').hidden = isPhone && !data.gemini;
    byId('demo-label').hidden = !isPhone || data.gemini;
    byId('gemini-option').disabled = !data.gemini;
    byId('gemini-option').textContent = data.gemini ? 'Gemini · canlı görev' : 'Gemini · anahtar bekleniyor';
    byId('model-info').textContent = 'İzinli modeller: ' + Object.values(data.models).join(' / ');
    if (data.liveTiers && typeof data.liveTiers === 'object') {
      window.liveModelTiers = data.liveTiers;
      updateModelTierHint();
    }
    const works = data.taskWorks || [];
    const workSignature = JSON.stringify(works);
    if (workSignature !== taskWorksSignature) {
      taskWorksSignature = workSignature;
      const select = byId('task-work');
      const selected = select.value;
      select.replaceChildren(new Option('Genel görev', ''), ...works.map(work => new Option(work.title, work.id)));
      select.value = works.some(work => work.id === selected) ? selected : '';
      select.hidden = byId('task-work-label').hidden = isPhone;
    }
    const nextRoomJobs = Number(data.activeRoomJobs || 0);
    const nextRuns = Number(data.activeRuns || 0);
    const liveChanged = nextRoomJobs !== activeRoomJobs || nextRuns !== activeRuns;
    activeRoomJobs = nextRoomJobs;
    activeRuns = nextRuns;
    if (!isPhone) {
      const topBar = byId('top-status-bar');
      const livePill = byId('atelier-live-status');
      const focusSelect = byId('active-work-focus');
      if (topBar) topBar.hidden = false;
      if (focusSelect && Array.isArray(works)) {
        const curFocus = window.activeFocusWork || '';
        const focusSig = works.map(w => w.id + ':' + w.title).join('|');
        if (focusSelect.dataset.sig !== focusSig) {
          focusSelect.dataset.sig = focusSig;
          focusSelect.replaceChildren(new Option('Odak: Tüm eserler', ''), ...works.map(w => new Option('Odak: ' + w.title, w.id)));
          if ([...focusSelect.options].some(o => o.value === curFocus)) focusSelect.value = curFocus;
        }
      }
      if (livePill) {
        const runningTasks = (data.tasks || []).filter(t => ['Kuyrukta', 'Çalışıyor'].includes(t.state)).length;
        const approvalTasks = (data.tasks || []).filter(t => t.state === 'Onay bekliyor').length;
        const activeRooms = Number(data.activeRoomsCount || 0);
        const activeAgents = Number(data.activeAgentsCount || 0);
        const activeJobs = nextRoomJobs + nextRuns + runningTasks;
        const pendingMeczup = Number(data.pendingMeczupApprovals || 0);
        const pendingToday =
          Number(data.pendingCharacterPosts || 0) +
          Number(data.pendingComments || 0) +
          Number(data.pendingPublications || 0) +
          Number(data.pendingResearchPitches || 0) +
          Number(data.pendingSpecialistSuggestions || 0) +
          Number(data.pendingSkillGrowth || 0) +
          Number(data.pendingTrustSuggestions || 0);
        const totalApprovals = pendingMeczup + pendingToday + approvalTasks;
        // S12 (c): üst çubuk AKTİF ÇALIŞANLARI gösterir; boşta "Sakin · 10 oda hazır".
        const live = data.liveStatus || {};
        const base = live.label || (activeJobs
          ? activeRooms + ' oda · ' + activeAgents + ' ajan · ' + activeJobs + ' iş çalışıyor'
          : 'Sakin · 10 oda hazır');
        livePill.textContent = base + (totalApprovals > 0 ? ' · ' + totalApprovals + ' onay' : '');
        livePill.classList.toggle('is-approval', totalApprovals > 0);
        livePill.classList.toggle('is-busy', Boolean(live.jobs || (live.active_rooms || []).length));
        livePill.title = 'Şu an çalışan odalar, ajanlar ve işler; bekleyen onaylar. Dokununca ayrıntı.';
        window.latestTopApprovals = {meczup: pendingMeczup, todayInbox: pendingToday, total: totalApprovals,
          activeJobs: Number(live.jobs ?? activeJobs)};
        const modelPill = byId('model-status');
        const model = data.modelStatus || {label: data.gemini ? 'Gemini bağlı' : 'Model bağlı değil · yerel çalışma', level: data.gemini ? 'ok' : 'off'};
        if (modelPill) {
          modelPill.textContent = model.label;
          modelPill.dataset.level = model.level;
          modelPill.title = model.detail || '';
        }
        paintRoomBadges(live.rooms || {}, pendingMeczup);
        const todayBtn = byId('open-today');
        if (todayBtn) {
          todayBtn.dataset.count = totalApprovals > 0 ? String(totalApprovals) : '';
          todayBtn.setAttribute('aria-label', 'Bugün' + (totalApprovals ? ' · ' + totalApprovals + ' onay bekliyor' : ''));
        }
      }
      if (firstConnection && typeof window.refreshPersonalHome === 'function') window.refreshPersonalHome();
    }
    const next = JSON.stringify(data.tasks);
    if (next !== signature || liveChanged) { tasks = data.tasks; signature = next; render(); }
  } catch (error) {
    byId('connection').textContent = 'Bağlantı yok';
    byId('connection').classList.remove('online');
    if (!connected) notify(error.message, true);
  } finally {
    refreshing = false;
    if (refreshAgain) { refreshAgain = false; refresh(); }
  }
}

byId('login').addEventListener('submit', async event => {
  event.preventDefault();
  token = byId('code').value.trim();
  await refresh();
  if (connected && token) {
    byId('code').value = '';
  }
});

byId('mode').addEventListener('change', () => {
  byId('consent').checked = false;
  byId('consent-label').hidden = true;  // M3-soru (2): yalnız ücretli çağrıda sunucu isteyince açılır
  byId('consent-area').hidden = byId('mode').value !== 'gemini';
});
let deskReturnFocus = null;
function openDesk(panel, label) {
  const dialog = byId('desk-dialog');
  const wasOpen = dialog.open;
  if (!wasOpen) deskReturnFocus = document.activeElement;
  for (const section of byId('desk-content').children) section.hidden = section !== panel;
  dialog.classList.toggle('studio-wide', panel.dataset.dialogStyle === 'wide');
  dialog.classList.toggle('studio-chat', panel.dataset.dialogStyle === 'chat');
  dialog.setAttribute('aria-label', label);
  if (typeof chatWorkspace !== 'undefined') chatWorkspace.raise(dialog);
  if (deskWindow) {
    deskWindow.use(dialog.classList.contains('studio-chat') ? 'sohbet' : label, !wasOpen);
  }
  if (!wasOpen) {
    if (isPhone) dialog.showModal();
    else dialog.show();
  }
}
function showComposer(show) {
  byId('task-form').hidden = !show;
  if (show) openDesk(document.querySelector('.compose'), 'Yeni talimat');
  else byId('desk-dialog').close();
}
byId('toggle-composer').addEventListener('click', () => {
  showComposer(true);
  byId('title').focus();
});
const deskDialog = byId('desk-dialog');
deskDialog.addEventListener('pointerdown', () => {
  if (typeof chatWorkspace !== 'undefined') chatWorkspace.raise(deskDialog);
});

function fitWindow(box, area, minimum, margin, edge = '', dx = 0, dy = 0) {
  const leftLimit = Math.min(margin, area.width / 2);
  const topLimit = Math.min(margin, area.height / 2);
  const rightLimit = area.width - leftLimit;
  const bottomLimit = area.height - topLimit;
  const minWidth = Math.min(minimum.width, rightLimit - leftLimit);
  const minHeight = Math.min(minimum.height, bottomLimit - topLimit);
  const clamp = (value, min, max) => Math.min(Math.max(value, min), max);
  const width = clamp(box.width, minWidth, rightLimit - leftLimit);
  const height = clamp(box.height, minHeight, bottomLimit - topLimit);
  const moving = !edge || edge === 'move';
  let left = clamp(box.left + (moving ? dx : 0), leftLimit, rightLimit - width);
  let top = clamp(box.top + (moving ? dy : 0), topLimit, bottomLimit - height);
  let right = left + width;
  let bottom = top + height;
  if (!moving) {
    if (edge.includes('w')) left = clamp(left + dx, leftLimit, right - minWidth);
    if (edge.includes('e')) right = clamp(right + dx, left + minWidth, rightLimit);
    if (edge.includes('n')) top = clamp(top + dy, topLimit, bottom - minHeight);
    if (edge.includes('s')) bottom = clamp(bottom + dy, top + minHeight, bottomLimit);
  }
  return {left, top, width:right - left, height:bottom - top};
}

function adjustableWindow(panel, {titlebar, boundary, namespace, minimum, onReset}) {
  const margin = 8;
  const reset = element('button', '↺', 'window-reset');
  reset.type = 'button';
  reset.title = 'Pencereyi varsayılana döndür';
  reset.setAttribute('aria-label', reset.title);
  const grip = element('span', '⠿', 'window-grip');
  grip.setAttribute('aria-hidden', 'true');
  titlebar.prepend(grip);
  titlebar.append(reset);
  const edges = ['n', 'ne', 'e', 'se', 's', 'sw', 'w', 'nw'];
  for (const edge of edges) {
    const handle = element('span', '', 'window-edge');
    handle.dataset.windowEdge = edge;
    handle.setAttribute('aria-hidden', 'true');
    panel.append(handle);
  }
  let profile;
  let geometry;
  let gesture;
  const storageKey = () => 'meczup-window:' + namespace + ':' + profile;
  const area = () => boundary ? {width:boundary.clientWidth, height:boundary.clientHeight} :
    {width:document.documentElement.clientWidth, height:document.documentElement.clientHeight};
  const current = () => {
    const rect = panel.getBoundingClientRect();
    return {left:boundary ? panel.offsetLeft : rect.left, top:boundary ? panel.offsetTop : rect.top,
      width:rect.width, height:rect.height};
  };
  const paint = box => {
    for (const [key, value] of Object.entries(box)) panel.style.setProperty('--window-' + key, value + 'px');
    panel.classList.add('window-positioned');
  };
  const apply = () => {
    if (geometry) paint(fitWindow(geometry, area(), minimum, margin));
    else panel.classList.remove('window-positioned');
  };
  const use = (name, reload = false) => {
    if (profile === name && !reload) return;
    profile = name;
    gesture = null;
    panel.classList.remove('window-moving');
    geometry = null;
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey()));
      if (saved && ['left', 'top', 'width', 'height'].every(key => Number.isFinite(saved[key]))) geometry = saved;
    } catch {}
    apply();
  };
  reset.addEventListener('click', () => {
    try { localStorage.removeItem(storageKey()); } catch {}
    geometry = null;
    apply();
    onReset?.();
  });
  panel.addEventListener('pointerdown', event => {
    if (event.button !== 0 || gesture || !event.isPrimary) return;
    const edge = event.target.closest('[data-window-edge]')?.dataset.windowEdge;
    const dragArea = event.target.closest('.window-titlebar, .chat-header');
    if (!edge && (!dragArea || event.target.closest('button, summary, details, input, select, textarea, a'))) return;
    event.preventDefault();
    gesture = {id:event.pointerId, x:event.clientX, y:event.clientY, box:current(), edge:edge || 'move', changed:false};
    panel.setPointerCapture(event.pointerId);
    panel.classList.add('window-moving');
  });
  panel.addEventListener('pointermove', event => {
    if (gesture?.id !== event.pointerId) return;
    const dx = event.clientX - gesture.x;
    const dy = event.clientY - gesture.y;
    if (!gesture.changed && Math.abs(dx) + Math.abs(dy) < 3) return;
    gesture.changed = true;
    paint(fitWindow(gesture.box, area(), minimum, margin, gesture.edge, dx, dy));
  });
  const finish = event => {
    if (gesture?.id !== event.pointerId) return;
    if (event.type === 'pointerup' && gesture.changed) {
      geometry = current();
      try { localStorage.setItem(storageKey(), JSON.stringify(geometry)); } catch {}
    } else if (gesture.changed) {
      apply();
      if (!geometry) onReset?.();
    }
    gesture = null;
    panel.classList.remove('window-moving');
  };
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) panel.addEventListener(name, finish);
  window.addEventListener('resize', () => { if (!gesture && geometry) apply(); });
  if (boundary && typeof ResizeObserver !== 'undefined') {
    const observer = new ResizeObserver(() => { if (!gesture && geometry) apply(); });
    observer.observe(boundary);
  }
  return {use, get positioned() { return panel.classList.contains('window-positioned'); }};
}

const deskTitlebar = byId('desk-titlebar');
deskTitlebar.hidden = false;
byId('desk-close').addEventListener('click', () => deskDialog.close());
const deskWindow = isPhone ? null : adjustableWindow(deskDialog, {
  titlebar:deskTitlebar, namespace:'atolye', minimum:{width:320, height:300}
});
const agentBubble = byId('agent-detail');
const agentWindow = isPhone ? null : adjustableWindow(agentBubble, {
  titlebar:agentBubble.querySelector('.window-titlebar'), boundary:byId('room-graph'),
  namespace:'ajan', minimum:{width:200, height:140}, onReset:positionAgentBubble
});
byId('desk-dialog').addEventListener('close', () => deskReturnFocus?.focus({preventScroll:true}));

// M9-c: Ayarlar → Dil. Seçim sunucuda saklanır; telefon da aynı dili kullanır. Değişince ekran yeniden kurulur.
for (const radio of document.querySelectorAll('input[name="ui-language"]')) {
  radio.checked = radio.value === (window.MeczupDil ? MeczupDil.dil() : 'tr');
  radio.addEventListener('change', async () => {
    if (!radio.checked) return;
    try { await api('/api/dil', {lang: radio.value}); MeczupDil.uygula(radio.value); }
    catch { notify('Ayar kaydedilemedi.', true); }
  });
}

let pendingTaskRequest;
let pendingTaskContext;
// M3b-5: kurulum tercihleri tek yerde (Ayarlar → Sohbet ve görev); sohbet ve görev formları buradan okur,
// her formda ayrı onay kutusu yok. Ek oda değerlendirmesi sahibin açık tercihi olmadan hiç açılmaz.
function ownerPref(key) {
  try { return localStorage.getItem('meczup-ayar-' + key) === '1'; } catch { return false; }
}
for (const [id, key] of [['setting-context-preview', 'baglam-onizle'], ['setting-room-review', 'oda-degerlendirme']]) {
  const box = byId(id);
  if (!box) continue;
  box.checked = ownerPref(key);
  box.addEventListener('change', () => {
    try { localStorage.setItem('meczup-ayar-' + key, box.checked ? '1' : '0'); }
    catch { notify('Ayar bu cihazda saklanamadı.', true); }
  });
}
const roomReviewControl = {get checked() { return ownerPref('oda-degerlendirme'); }};
let taskSkillsSequence = 0;
const selectedTaskSkills = () => [...byId('task-skill-items').querySelectorAll('input[type="checkbox"]:checked')]
  .map(control => control.value);
async function refreshTaskSkills() {
  const version = ++taskSkillsSequence;
  const panel = byId('task-skills'), items = byId('task-skill-items');
  panel.hidden = true; items.replaceChildren();
  if (isPhone || !taskTarget || !byId('task-work').value) return;
  const agent = {'Kurgu':'Video Kurgucusu','Tasarı':'Proje Yürütücüsü'}[taskTarget] || taskTarget;
  const room = Object.keys(rooms).find(key => roomAgents(key).includes(agent));
  if (!room) return;
  try {
    const data = await api('/api/ajan-becerileri?' + new URLSearchParams({
      work:byId('task-work').value,room,agent
    }));
    if (version !== taskSkillsSequence) return;
    const available = data.skills.filter(skill => skill.enabled);
    for (const skill of available) {
      const input = document.createElement('input');
      input.type = 'checkbox'; input.value = skill.id;
      const label = element('label');
      label.append(input, document.createTextNode(' ' + skill.name + ' · v' + skill.version));
      items.append(label);
    }
    panel.hidden = !available.length;
  } catch (_error) {
    // A project may not permit this room. Do not show a skill outside its scope.
    if (version === taskSkillsSequence) panel.hidden = true;
  }
}
const STRONG_TIER_RE = /(güvenlik|guvenlik|para|bütçe|butce|harcama|yetki|silme|veri kaybı|görsel yön|gorsel yon|sanat yön|sanat yon|sahne süreklili|klip yönetmen|yayın onayı|canlı yayın|finans|sözleşme|telif)/i;
const CHEAP_TIER_RE = /(özet|ozet|sınıfla|sinifla|biçim|bicim|liste|yazım|yazim|imla|etiket|tara|tarama|kısalt|kisalt|format|başlık listesi)/i;
function updateModelTierHint() {
  const hint = byId('model-tier-hint');
  if (!hint) return;
  const text = ((byId('title')?.value || '') + ' ' + (byId('brief')?.value || '')).trim();
  if (!text) { hint.hidden = true; hint.textContent = ''; return; }
  const tiers = window.liveModelTiers || {};
  const mStrong = tiers.strong || 'Gemini Pro';
  const mStandard = tiers.standard || 'Gemini Flash';
  const mCheap = tiers.cheap || 'Gemini Flash-Lite';
  let label = 'Orta / Varsayılan · ' + mStandard + ' (normal üretim, metin, plan)';
  if (STRONG_TIER_RE.test(text)) label = 'Güçlü / Kritik · ' + mStrong + ' (görsel yön, bütçe, yetki veya güvenlik)';
  else if (text.length <= 280 && CHEAP_TIER_RE.test(text)) label = 'Ucuz / Mekanik · ' + mCheap + ' (özet, liste, biçimlendirme)';
  hint.textContent = 'Önerilen kademe: ' + label;
  hint.hidden = false;
}
byId('title')?.addEventListener('input', updateModelTierHint);
byId('brief')?.addEventListener('input', updateModelTierHint);
byId('task-work').addEventListener('change', refreshTaskSkills);
byId('task-form').addEventListener('reset', () => { ++taskSkillsSequence; byId('task-skills').hidden = true;
  byId('task-skill-items').replaceChildren(); const hint = byId('model-tier-hint'); if (hint) { hint.hidden = true; hint.textContent = ''; } });
byId('task-form').addEventListener('submit', async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const submit = form.querySelector('[type=submit]');
  const mode = byId('mode').value;
  if (mode === 'gemini' && !byId('consent-label').hidden && !byId('consent').checked) {
    notify('Ücretli çağrı için Gemini’ye gönderim onayını işaretle.', true);
    return;
  }
  submit.disabled = true;
  try {
    const payload = {title:byId('title').value, brief:byId('brief').value, mode, consent:byId('consent').checked,
      assigned_role:taskTarget, work:byId('task-work').value,
      room_review:mode==='gemini'&&!isPhone&&roomReviewControl.checked,
      route:taskTarget ? 'agent' : taskRoom ? 'room' : 'meczup', room:taskRoom, company_job:taskCompanyJob,
      include_context:Boolean(!isPhone && byId('task-work').value && byId('task-context')?.checked),
      skill_ids:!isPhone && byId('task-context')?.checked ? selectedTaskSkills() : [],
      include_personal_context:!!(!isPhone && byId('task-context')?.checked && byId('task-personal')?.checked)};
    if (typeof taskRevisionOf === 'string' && taskRevisionOf) payload.revision_of = taskRevisionOf;
    const fingerprint = JSON.stringify(payload);
    if (pendingTaskRequest?.fingerprint !== fingerprint) pendingTaskRequest = {fingerprint, id:newRequestId()};
    if ((payload.include_context || payload.room_review) && pendingTaskContext?.fingerprint !== fingerprint) {
      const review = await api('/api/gorev-onizle', {...payload, request_id:pendingTaskRequest.id});
      if (!payload.include_context && review.free) {
        // Yalnız ücretsiz oda denetimi (0 $): gösterilecek eser bağlamı yok, ara adım yok.
        pendingTaskContext = {fingerprint, approval:review.approval};
        setTimeout(() => form.requestSubmit());
        return;
      }
      const preview = byId('task-context-preview');
      preview.hidden = false;
      const confirm = button(payload.room_review ? 'Planı ve ek oda Gemini denetimini onayla' : 'Bu bağlamla görevi aç', () => {
        pendingTaskContext = {fingerprint, approval:review.approval};
        form.requestSubmit();
      });
      preview.replaceChildren(element('p', review.cost),
        element('p', 'Yönlendirme: ' + (review.routing || []).map(target => target.room + ' → ' + target.agent).join(' / ')),
        ...(payload.room_review ? [element('p',review.room_review_steps +
          ' adet ek ücretli oda Gemini çağrısı yapılacak. Gerçek ses/video/dosya incelemesi değildir.')] : []),
        element('p', Object.entries(review.models || {}).map(([role,model]) => role + ' · ' + model).join(' / ')),
        specializationSummary(review.contexts),
        ...(payload.revision_of ? [element('p','Önceki ajan taslağı korunarak yeni bağlamla düzeltme çalışması açılacak.')] : []),
        element('p', 'Gösterilen iş tanımı ve kayıtlar görev metniyle birlikte kullanılacak. Gemini seçiliyse dış servise gönderilir. Tercihler harcama veya yayın onayı vermez.'), confirm);
      return;
    }
    await api('/api/gorev', {...payload, request_id:pendingTaskRequest.id,
      ...((payload.include_context || payload.room_review) ? {context_approval:pendingTaskContext.approval} : {})});
    pendingTaskRequest = null;
    pendingTaskContext = null;
    if (byId('task-context-preview')) byId('task-context-preview').hidden = true;
    form.reset();
    setTaskTarget('');
    byId('consent-area').hidden = true;
    byId('consent-label').hidden = true;
    if (isPhone) setPhoneTab('status');
    else showComposer(false);
    notify(payload.route === 'meczup' ? 'Meczup görevi aldı.' :
      payload.route === 'room' ? 'Görev doğrudan odaya iletildi.' : 'Görev doğrudan ajana iletildi.');
    await refresh();
  } catch (error) {
    if (error.status === 400 || error.status === 409) pendingTaskContext = null;
    if (error.data?.consent_required) { byId('consent-label').hidden = false; byId('consent').focus(); }
    notify(error.message, true);
  } finally {
    submit.disabled = false;
  }
});

const graphWidth = 720;
let graphHeight = 460;
const graphCenter = {x: 360, y: 225};
const roomButtons = new Map();
let roomQueue;
let chosenAgent = null;
let agentAnchor = null;
const compactGraph = matchMedia("(max-width: 780px)");
const outerRooms = ['Tasarı', 'Müzisyen', 'Kurgu', 'social', 'marketing', 'analysis', 'finance', 'ledger', 'mail', 'Redaktör'];
roomQueue = [...outerRooms];
const graphLabels = {social:'Sosyal Medya', marketing:'Pazarlama', mail:'İş Birlikleri'};
const agentIcons = {
  'Şair':'❧', 'Yazar':'Aa', 'Editör':'✎', 'Redaktör':'✓', 'Mizanpajcı':'▤', 'Kitap Yayıncısı':'↥',
  'Müzisyen':'♫', 'Aranjör':'♯', 'Ses Prodüktörü':'≋', 'Müzik Yayıncısı':'♬',
  'Ressam':'◈', 'Görsel Yönetmen':'◐', 'Video Kurgucusu':'▸',
  'Proje Yürütücüsü':'▦', 'Araştırmacı':'⌕', 'Sosyal Medya Yayıncısı':'⇗',
  'Sosyal Medya Koordinatörü':'⌘', 'YouTube':'▸', 'Instagram':'◉', 'TikTok':'♪', 'X':'𝕏',
  'Gelen Kutusu Sorumlusu':'✉︎', 'İş Birliği Sorumlusu':'↔', 'Sponsorluk Sorumlusu':'◇',
  'Bütçe Takipçisi':'₺', 'Borsa Takibi · İleride':'⌁', 'Al-Sat Botu · İleride':'↕',
  'Kampanya Stratejisti':'✷', 'SEO ve GEO Uzmanı':'⌕', 'ASO ve Mobil Reklam Uzmanı':'▣',
  'Reklam ve Bütçe Uzmanı':'₺', 'AdSense ve Gelir Uzmanı':'↗', 'Tanıtım İş Birlikleri Uzmanı':'↔',
  'Makro Analist':'⌁', 'Strateji Araştırmacısı':'↕', 'Performans Analisti':'▥', 'Gündem Editörü':'▤', 'Fırsat Takipçisi':'✦'
};
const branchText = {
  Redaktör:'A · a · e · z · A · a · e', Müzisyen:'♪ · ♫ · ♩ · ♪ · ♫',
  Kurgu:'▸ · ▪ · ▸ · ▪ · ▸', Tasarı:'◇ · ◇ · ◇', social:'⇗ · ⇗ · ⇗',
  marketing:'✷ · ↗ · ✷', mail:'· — · — ·', ledger:'₺ · ₺ · ₺', finance:'⌁ · ⌁ · ⌁', analysis:'· ◌ · ◌ ·'
};

function placeGraphNode(node, point) {
  node.style.left = (point.x / graphWidth * 100) + '%';
  node.style.top = (point.y / graphHeight * 100) + '%';
}

function graphBranch(key, start, end, sequence, index, focused, agent) {
  const ns = 'http://www.w3.org/2000/svg';
  const path = document.createElementNS(ns, 'path');
  const id = 'branch-' + index;
  const midX = start.x + (end.x - start.x) * .42;
  const midY = start.y + (end.y - start.y) * (focused ? .48 : .68);
  path.id = id;
  if (!focused || activeAgents.has(agent)) path.dataset.graphRoom = key;
  if (agent === 'Müzisyen') path.classList.add('dot-branch');
  if (agent === 'Yazar') path.classList.add('word-branch');
  const curve = (from, to) => 'M ' + from.x + ' ' + from.y + ' Q ' + midX + ' ' + midY + ' ' + to.x + ' ' + to.y;
  path.setAttribute('d', curve(start, end));
  byId('graph-links').append(path);
  if (!sequence) return;
  const text = document.createElementNS(ns, 'text');
  const glyphs = document.createElementNS(ns, 'textPath');
  if (end.x < start.x) {
    const guide = document.createElementNS(ns, 'path');
    guide.id = id + '-guide';
    guide.classList.add('branch-guide');
    guide.setAttribute('d', curve(end, start));
    byId('graph-links').append(guide);
    glyphs.setAttribute('href', '#' + guide.id);
  } else {
    glyphs.setAttribute('href', '#' + id);
  }
  if (agent === 'Yazar') text.classList.add('branch-words');
  glyphs.setAttribute('startOffset', '48%');
  glyphs.textContent = sequence;
  text.append(glyphs);
  byId('graph-links').append(text);
}

function paintGraph(key, agents) {
  const focused = key !== 'Meczup';
  const narrow = focused && compactGraph.matches;
  const graph = byId('room-graph');
  graphHeight = narrow ? 760 : 460;
  graph.classList.toggle('is-focused', focused);
  graph.classList.toggle('is-narrow', narrow);
  const root = focused ? (narrow ? {x:360, y:177} : {x:184, y:228}) : graphCenter;
  const roomCenter = narrow ? {x:360, y:482} : {x:493, y:194};
  const hub = byId('graph-hub');
  hub.dataset.graphRoom = 'Meczup';
  hub.disabled = !focused;
  hub.setAttribute('aria-label', focused ? 'Meczup ve tüm odalara dön' : 'Meczup');
  byId('back-to-rooms').hidden = !focused;
  placeGraphNode(hub, root);
  const links = byId('graph-links');
  links.setAttribute('viewBox', '0 0 720 ' + graphHeight);
  links.replaceChildren();
  const neighboringRooms = roomQueue;
  for (const [index, room] of outerRooms.entries()) {
    const slot = neighboringRooms.indexOf(room);
    const angle = focused
      ? ((narrow ? 145 : 55) + slot * 250 / (neighboringRooms.length - 1)) * Math.PI / 180
      : slot * 2 * Math.PI / outerRooms.length - Math.PI / 2;
    const radiusX = focused ? (narrow ? 220 : 132) : 248;
    const radiusY = focused ? 133 : 157;
    const end = room === key ? roomCenter : {
      x:root.x + radiusX * Math.cos(angle), y:root.y + radiusY * Math.sin(angle)
    };
    const node = roomButtons.get(room);
    node.setAttribute('aria-expanded', String(room === key));
    node.dataset.slot = room === key ? 'open' : String(slot);
    node.classList.toggle('open-room', room === key);
    placeGraphNode(node, end);
    graphBranch(room, root, end, focused && room !== key ? '' : branchText[room], index, false);
  }
  const layer = byId('graph-agents');
  layer.replaceChildren();
  const agentOrder = key === 'Redaktör'
    ? agents.map(name => name === 'Yazar' ? 'Editör' : name === 'Editör' ? 'Yazar' : name)
    : agents;
  agentOrder.forEach((name, index) => {
    const angle = agents.length === 1 ? (narrow ? Math.PI / 2 : 0)
      : ((narrow ? -38 : -132) + index * (narrow ? 256 : 264) / (agents.length - 1)) * Math.PI / 180;
    const end = {
      x:roomCenter.x + (narrow ? 220 : 135) * Math.cos(angle),
      y:roomCenter.y + (narrow ? 114 : 125) * Math.sin(angle)
    };
    const icon = agentIcons[name] || '◇';
    const node = button('', () => selectAgent(name, node));
    node.className = 'graph-node agent-object';
    node.setAttribute('aria-label', name);
    node.setAttribute('aria-pressed', 'false');
    if (activeAgents.has(name)) node.dataset.graphRoom = key;
    node.append(element('span', icon, 'graph-icon'), element('span', name, 'graph-label'));
    placeGraphNode(node, end);
    const marks = name === 'Müzisyen' ? '' : name === 'Yazar' ? 'söz · cümle · hikâye' : icon + ' · ' + icon;
    graphBranch(key, roomCenter, end, marks, index + outerRooms.length, true, name);
    layer.append(node);
  });
}

// S12 (d): oda düğümlerinde canlı durum rozeti (yürüyen iş, bekleyen onay).
function paintRoomBadges(roomState, meczupApprovals = 0) {
  for (const [key, node] of roomButtons) {
    const state = roomState[key] || {};
    const running = Number(state.running || 0), approvals = Number(state.approvals || 0);
    node.classList.toggle('is-running', running > 0);
    let badge = node.querySelector('.graph-badge');
    if (!running && !approvals) { badge?.remove(); node.setAttribute('aria-label', rooms[key].name); continue; }
    if (!badge) { badge = element('span', '', 'graph-badge'); node.append(badge); }
    badge.classList.toggle('is-approval', approvals > 0);
    badge.textContent = approvals > 0 ? String(approvals) : String(running);
    const words = [running ? running + ' iş yürüyor' : '', approvals ? approvals + ' onay bekliyor' : ''].filter(Boolean);
    badge.title = words.join(' · ');
    node.setAttribute('aria-label', rooms[key].name + ' · ' + words.join(' · '));
  }
  const hub = byId('graph-hub');
  if (hub) {
    let badge = hub.querySelector('.graph-badge');
    if (!meczupApprovals) badge?.remove();
    else {
      if (!badge) { badge = element('span', '', 'graph-badge is-approval'); hub.append(badge); }
      badge.textContent = String(meczupApprovals);
      badge.title = meczupApprovals + ' Meczup paketi onayını bekliyor';
    }
  }
}

function initializeGraph() {
  for (const key of outerRooms) {
    // Açık odaya yeniden dokunmak odayı kapatmaz (cihazda düğmeler görünmeden genel görünüme dönüyordu);
    // genel görünüme Meczup, "← Tüm odalar", boş alan ya da Esc döndürür.
    const node = button('', () => selectRoom(key));
    node.className = 'graph-node graph-room';
    node.dataset.graphRoom = key;
    node.setAttribute('aria-label', rooms[key].name);
    node.setAttribute('aria-controls', 'graph-agents');
    node.append(element('span', roomSymbols[key], 'graph-icon'),
      element('span', graphLabels[key] || rooms[key].name, 'graph-label'));
    roomButtons.set(key, node);
    byId('graph-nodes').append(node);
  }
}

function selectRoom(key, moveFocus = false) {
  const previous = selectedRoom;
  if (key !== previous) {
    if (key !== 'Meczup') roomQueue = roomQueue.filter(room => room !== key);
    if (previous !== 'Meczup') roomQueue.push(previous);
  }
  selectedRoom = key;
  const mapPanel = document.querySelector('.panel.map');
  if (mapPanel) mapPanel.classList.toggle('is-overview', key === 'Meczup');
  byId('room-chat').hidden = key === 'Meczup';
  byId('assign-room').hidden = key === 'Meczup';
  byId('room-marketing').hidden = key !== 'marketing';
  byId('room-analysis').hidden = key !== 'analysis';
  byId('room-ledger').hidden = key !== 'ledger';
  const room = rooms[key];
  byId('map-title').textContent = key === 'Meczup' ? 'Çalışma odaları' : room.name;
  byId('queue-title').textContent = key === 'Meczup' ? 'Görevler' : room.name + ' görevleri';
  closeAgent();
  paintGraph(key, roomAgents(key));
  if (moveFocus) (roomButtons.get(previous) || byId('graph-nodes').querySelector('button'))?.focus({preventScroll:true});
  // Oda açılınca "Odaya görev ver / Odayla konuş" satırı görünür alana gelsin (bölüm kaydırılmışsa gizli kalıyordu).
  if (key !== 'Meczup') document.querySelector('.panel.map > .section-head')?.scrollIntoView({block:'nearest'});
  render();
}

function closeAgent(restoreFocus = false) {
  const anchor = agentAnchor;
  chosenAgent = null;
  agentAnchor = null;
  byId('agent-detail').hidden = true;
  for (const node of document.querySelectorAll('.agent-object[aria-pressed="true"]')) node.setAttribute('aria-pressed', 'false');
  if (restoreFocus) anchor?.focus({preventScroll:true});
}

function showTasks() {
  for (const control of document.querySelectorAll('[data-filter]')) {
    control.setAttribute('aria-pressed', String(control.dataset.filter === 'all'));
  }
  filter = 'all';
  render();
  openDesk(byId('queue'), 'Görevler');
}

const activeJobStates = new Set(['Kuyrukta', 'Çalışıyor', 'Onay bekliyor']);
const jobDay = new Intl.DateTimeFormat('en-CA', {year:'numeric', month:'2-digit', day:'2-digit'});
const jobTime = new Intl.DateTimeFormat('tr-TR', {dateStyle:'medium', timeStyle:'short'});

function jobDateKey(value) {
  const parts = Object.fromEntries(jobDay.formatToParts(new Date(value)).map(part => [part.type, part.value]));
  return parts.year + '-' + parts.month + '-' + parts.day;
}

function agentJob(task, showDate = false) {
  const item = button('', () => {
    showTasks();
    const card = Array.from(byId('task-list').children).find(entry => entry.dataset.id === task.id);
    if (card) {
      card.open = true;
      card.scrollIntoView({block:'nearest'});
    }
  });
  item.className = 'agent-job';
  const status = showDate ? task.state + ' · ' + jobTime.format(new Date(task.created)) : task.state;
  item.append(element('span', task.title), element('small', status));
  return item;
}

function renderAgentWork(name) {
  const canAssign = activeAgents.has(name);
  const entries = canAssign ? tasks.filter(task => task.roles.includes(agentTaskRole(name))) : [];
  const work = byId('agent-work');
  const current = entries.filter(task => activeJobStates.has(task.state));
  work.replaceChildren(...(current.length ? current.map(task => agentJob(task)) : [
    element('p', canAssign ? 'Şu anda açık iş yok.' : 'Görev akışı henüz bağlı değil.')
  ]));

  const history = byId('agent-history');
  history.hidden = !canAssign;
  const date = byId('agent-date').value;
  byId('agent-clear-date').hidden = !date;
  const earlier = entries.filter(task => !activeJobStates.has(task.state) &&
    (!date || jobDateKey(task.created) === date));
  const list = byId('agent-history-list');
  const scroll = list.scrollTop;
  list.replaceChildren(...(earlier.length ? earlier.map(task => agentJob(task, true)) : [
    element('p', date ? 'Bu tarihte kayıtlı iş yok.' : 'Henüz geçmiş iş yok.')
  ]));
  list.scrollTop = scroll;
  positionAgentBubble();
}

function positionAgentBubble() {
  if (!agentAnchor || agentWindow?.positioned) return;
  const bubble = byId('agent-detail');
  const graph = byId('room-graph').getBoundingClientRect();
  const anchor = agentAnchor.getBoundingClientRect();
  const width = bubble.offsetWidth;
  const height = bubble.offsetHeight;
  const above = anchor.top - graph.top - height - 8;
  const below = anchor.bottom - graph.top + 8;
  const preferAbove = anchor.top - graph.top < graph.height / 2;
  const aboveFits = above >= 8;
  const belowFits = below + height <= graph.height - 8;
  const y = aboveFits && (preferAbove || !belowFits) ? above : below;
  const x = anchor.left + (anchor.width - width) / 2 - graph.left;
  bubble.style.setProperty('--agent-left', Math.max(8, Math.min(x, graph.width - width - 8)) + 'px');
  bubble.style.setProperty('--agent-top', Math.max(8, Math.min(y, graph.height - height - 8)) + 'px');
}

function selectAgent(name, selected) {
  if (chosenAgent === name) { closeAgent(true); return; }
  chosenAgent = name;
  agentAnchor = selected;
  for (const control of document.querySelectorAll('.agent-object')) {
    control.setAttribute('aria-pressed', String(control === selected));
  }
  byId('agent-name').textContent = name;
  byId('agent-history').open = false;
  byId('agent-date').value = '';
  const canAssign = activeAgents.has(name);
  const assign = byId('assign-agent');
  assign.hidden = !canAssign;
  assign.onclick = () => {
    setTaskTarget(agentTaskRole(name), name);
    showComposer(true);
    byId('title').focus();
  };
  const bubble = byId('agent-detail');
  agentWindow?.use(JSON.stringify([selectedRoom, name]), true);
  bubble.hidden = false;
  renderAgentWork(name);
}
window.addEventListener('resize', positionAgentBubble);

function setTaskTarget(role, label = '') {
  taskTarget = role;
  taskRoom = '';
  taskCompanyJob = '';
  taskRevisionOf = '';
  byId('target-agent').hidden = !role;
  byId('target-agent-name').textContent = label;
  void refreshTaskSkills();
}
byId('clear-agent').addEventListener('click', () => setTaskTarget(''));
byId('assign-room').addEventListener('click', () => {
  setTaskTarget('');
  taskRoom = selectedRoom;
  byId('target-agent').hidden = false;
  byId('target-agent-name').textContent = rooms[selectedRoom].name + ' · oda ajanı seçecek';
  void refreshTaskSkills();
  showComposer(true);
});

const weeklyTemplate = [
  [
    "Pazartesi",
    "Kitap",
    "Meczup için redaksiyon notlarını çıkar."
  ],
  [
    "Salı",
    "Müzik",
    "Eşik’in ana kayıt ve künye teslimini kontrol et."
  ],
  [
    "Çarşamba",
    "YouTube",
    "Uzun video ile Shorts’un başlık ve kapaklarını hazırla."
  ],
  [
    "Çarşamba",
    "Instagram",
    "Reels ve hikâye taslağını gözden geçir."
  ],
  [
    "Perşembe",
    "TikTok",
    "Dikey kesitin açılışını ve altyazısını kontrol et."
  ],
  [
    "Perşembe",
    "X",
    "Onaylı dizeyle duyuru taslağını hazırla."
  ],
  [
    "Cuma",
    "İş birlikleri",
    "Yanıt bekleyen sponsorluk tekliflerini sırala."
  ],
  [
    "Cuma",
    "Muhasebe",
    "Haftalık gelir, gider ve bekleyen ödemeleri özetle."
  ],
  [
    "Cuma",
    "Performans",
    "İzlenme ve izlenme süresini mecra bazında karşılaştır."
  ]
];
const bulletinArchive = {
  "date": "2026-11-11",
  "entries": [
    {
      "title": "Salt’ta 15 Yıl: Sergi Afişleri",
      "note": "16 Eylül–27 Aralık 2026 · Salt Beyoğlu",
      "first": "Salt’ın seçkisinden tek afiş belirle, tasarımcı künyesini ve görsel kullanım koşullarını incele.",
      "source": "Salt",
      "url": "https://saltonline.org/tr/salt-ta-15-yil-sergi-afisleri-3091"
    },
    {
      "title": "Sesli Karşılaşmalar: Yaşsız Zaman",
      "note": "13 Kasım 2026 · 19.00 · Müze Gazhane",
      "first": "Eşik’ten onaylı bir dizeyi önce yalın sesle, sonra akustik gitarla söyleyen kısa bir kesit tasarla. Kendi görüntülerini ve ses kaydını kullan.",
      "source": "Kültür İstanbul",
      "url": "https://kultur.istanbul/etkinlik/sesli-karsilasmalar/"
    },
    {
      "title": "TBD–Halıcı Bilgisayarla Beste Yarışması",
      "note": "14 Kasım 2026 · 17.00",
      "first": "Altyapı ses dosyası ve kesintisiz performans videosu isteniyor. Kullanım ve yayın maddelerini, sahneye katılımı şartnamede incele.",
      "source": "Düzenleyicinin katılım koşulları",
      "url": "https://beste.halici.com.tr/2026/kosullar/"
    },
    {
      "title": "2027 Yelkensiz Şiir Ödülü",
      "note": "31 Ocak 2027 · Saat duyuruda belirtilmemiş",
      "first": "Meczup kitabının tam metnini paylaşmadan, seçilecek 1–3 şiir için telif ve kitapta yeniden basım koşulunu düzenleyiciyle doğrula.",
      "source": "Edebiyat Haber · İkincil kaynak · Düzenleyici teyidi gerekli",
      "url": "https://www.edebiyathaber.net/2027-yelkensiz-siir-odulu-basvurulari-acildi/"
    },
    {
      "title": "2027 Ceyhun Atuf Kansu Şiir Ödülü",
      "note": "1 Ocak 2027 · Basılı 5 nüsha teslim",
      "first": "Yayımlanmamış Meczup dosyasını buluta yüklemeden, Mizanpajcı ile 5 basılı prova kopyası hazırlık takvimini ve teslim adresini kontrol et.",
      "source": "Edebiyat Haber · İkincil kaynak · Düzenleyici teyidi gerekli",
      "url": "https://www.edebiyathaber.net/2027-ceyhun-atuf-kansu-siir-odulu-basvurulari-acildi/"
    },
    {
      "title": "Ekolojik Öykü ve Şiir Ödülü",
      "note": "15 Mart 2027 · E-posta ile başvuru",
      "first": "AI katkısı olmayan, tamamen insan yazımı ve yayımlanmamış uygun temalı şiir olup olmadığını yerel arşivde kontrol et.",
      "source": "Edebiyat Haber · İkincil kaynak · Düzenleyici teyidi gerekli",
      "url": "https://www.edebiyathaber.net/ekolojik-oyku-ve-siir-odulu-basvurulari-acildi/"
    },
    {
      "title": "MESAM 40. Yıl Beste Yarışması",
      "note": "30 Kasım 2026 · 18.00",
      "first": "Güfte uzunluğu, süre, rumuz, belgeler ve kullanım şartları kaynakta kontrol edilmeli.",
      "source": "MESAM şartnamesi",
      "url": "https://yarisma.mesam.org.tr/sartname.pdf"
    },
    {
      "title": "Kemal Özer Şiir Ödülü",
      "note": "31 Ocak 2027 · Saat duyuruda belirtilmemiş",
      "first": "İkincil kaynak. Takvim, ücret, teslim biçimi ve yayın koşulları Artshop ile teyit edilmeli.",
      "source": "Edebiyat Haber · Düzenleyici bülteninin aktarımı",
      "url": "https://www.edebiyathaber.net/kemal-ozer-siir-odulu-basvurulari-devam-ediyor/"
    }
  ]
};

function showRoomResource(key) {
  if (key !== 'Tasarı' && key !== 'analysis') return;
  const list = byId('resource-items');
  const weekly = key === 'Tasarı';
  byId('resource-title').textContent = weekly ? 'Haftalık iş planı' : 'Gündem ve Fırsatlar';
  byId('resource-status').textContent = weekly
    ? 'Örnek haftalık plan'
    : 'Arşiv · ' + new Intl.DateTimeFormat('tr-TR', {dateStyle:'long', timeZone:'UTC'}).format(new Date(bulletinArchive.date));
  const entries = weekly ? weeklyTemplate.map(([day, area, note]) => ({title:day + ' · ' + area, note})) : bulletinArchive.entries;
  list.replaceChildren(...entries.map(entry => {
    const card = element('article', '', 'resource-entry');
    card.append(element('h3', entry.title), element('p', entry.note));
    if (entry.first) card.append(element('p', entry.first));
    if (entry.url?.startsWith('https://')) {
      const source = element('a', entry.source || 'Kaynak');
      source.href = entry.url;
      card.append(source);
    }
    return card;
  }));
  if (!weekly) {
    list.prepend(studioButton('Fırsat takibini aç', showOpportunities));
  }
}

byId('graph-hub').addEventListener('click', () => selectRoom('Meczup', true));
byId('back-to-rooms').addEventListener('click', () => selectRoom('Meczup', true));
if (!isPhone) {
  const pairingDialog = byId('phone-pairing');
  const pairingStatus = byId('phone-pairing-status');
  const pairingResult = byId('phone-pairing-result');
  const createPairing = byId('create-phone-pairing');
  const revokePairing = byId('revoke-phone-pairing');
  const remoteUrlInput = byId('phone-remote-url');
  const saveRemoteBtn = byId('save-phone-remote');
  byId('pair-phone').addEventListener('click', () => {
    pairingStatus.textContent = '';
    if (remoteUrlInput) {
      api('/api/telefon-uzak').then(info => {
        remoteUrlInput.value = (info.remote || '').replace(/\/telefon$/, '');
      }).catch(() => {});
    }
    pairingDialog.showModal();
    // S12 (h): eşli telefon yoksa QR hemen çıkar (iptal edilecek eski bağlantı yok).
    api('/api/telefon-eslestir', {action:'status'}).then(info => {
      createPairing.textContent = info.paired ? 'Yeni QR oluştur (eski telefonun bağlantısı kesilir)' : 'Yeni QR oluştur';
      if (!info.paired && info.ready && !pairingResult.childElementCount) changePhonePairing('pair');
      else if (info.paired) pairingStatus.textContent = 'Bir telefon eşli. Yeni telefon için QR oluştur.';
      else if (!info.ready) pairingStatus.textContent = 'Telefon için yerel ağ ya da ev dışı adres bekleniyor; aşağıdan ekleyebilirsin.';
    }).catch(() => {});
  });
  saveRemoteBtn?.addEventListener('click', async () => {
    saveRemoteBtn.disabled = true;
    pairingStatus.textContent = '';
    try {
      const saved = await api('/api/telefon-uzak', {remote_url: (remoteUrlInput?.value || '').trim()});
      pairingStatus.textContent = saved.remote
        ? 'Uzak telefon adresi kaydedildi (' + saved.remote + '). Yeni kod oluşturduğunda QR buna göre çıkar.'
        : 'Uzak telefon adresi temizlendi.';
    } catch (error) {
      pairingStatus.textContent = error.message;
    } finally {
      saveRemoteBtn.disabled = false;
    }
  });
  pairingDialog.addEventListener('close', () => pairingResult.replaceChildren());
  async function changePhonePairing(action) {
    createPairing.disabled = revokePairing.disabled = true;
    pairingStatus.textContent = '';
    try {
      const result = await api('/api/telefon-eslestir', {action});
      pairingResult.replaceChildren();
      if (action === 'revoke') {
        pairingStatus.textContent = 'Telefon erişimi kaldırıldı.';
        return;
      }
      createPairing.textContent = 'Yeni QR oluştur (eski telefonun bağlantısı kesilir)';
      const manual = element('details', '', 'pairing-manual');
      manual.append(element('summary', 'QR okunmuyorsa: kodu elle gir'), element('p', 'Bağlantı kodu: ' + result.code));
      for (const [label, address] of [['Özel ağ (HTTPS)', result.remote], ['Yerel ağ', result.lan]]) {
        if (!address) continue;
        const block = element('section');
        const canvas = element('canvas');
        canvas.setAttribute('aria-label', label + ' eşleştirme QR kodu');
        const link = element('a', address);
        link.href = address + '#baglan=' + result.code;
        block.append(element('h3', label), canvas, element('p'));
        block.lastElementChild.append(link);
        pairingResult.append(block);
        window.drawMeczupPairingCode(canvas, link.href);
      }
      pairingResult.append(manual);
    } catch (error) {
      pairingStatus.textContent = error.message;
    } finally {
      createPairing.disabled = revokePairing.disabled = false;
    }
  }
  createPairing.addEventListener('click', () => changePhonePairing('pair'));
  revokePairing.addEventListener('click', () => changePhonePairing('revoke'));
  initializeGraph();
  selectRoom('Meczup');
  compactGraph.addEventListener('change', () => selectRoom(selectedRoom));
  for (const [id, key] of [['open-weekly','Tasarı'], ['open-bulletin','analysis']]) {
    byId(id).addEventListener('click', () => {
      showRoomResource(key);
      openDesk(byId('room-resource'), byId('resource-title').textContent);
    });
  }
  byId('open-tasks').addEventListener('click', showTasks);
  byId('agent-history').addEventListener('toggle', positionAgentBubble);
  byId('agent-date').addEventListener('change', () => renderAgentWork(chosenAgent));
  byId('agent-clear-date').addEventListener('click', () => {
    byId('agent-date').value = '';
    renderAgentWork(chosenAgent);
    byId('agent-date').focus();
  });
  document.addEventListener('click', event => {
    if (deskDialog.open || event.target.closest('#agent-detail, .agent-object')) return;
    if (chosenAgent) closeAgent();
    else if (selectedRoom !== 'Meczup' && event.target.closest('#room-graph') && !event.target.closest('button')) {
      selectRoom('Meczup');
    }
  }, true);
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || byId('desk-dialog').open) return;
    if (chosenAgent) closeAgent(true);
    else if (selectedRoom !== 'Meczup') selectRoom('Meczup', true);
  });
}
for (const tab of document.querySelectorAll('[data-filter]')) {
  tab.addEventListener('click', () => {
    document.querySelector('[data-filter][aria-pressed=true]').setAttribute('aria-pressed', 'false');
    tab.setAttribute('aria-pressed', 'true');
    filter = tab.dataset.filter;
    render();
  });
}
function setPhoneTab(tab) {
  // S9: iki sekme — Meczup (sohbet) ve Onay (masadaki Bugün kartlarının aynısı, tek liste).
  phoneTab = tab === 'approvals' ? 'approvals' : 'meczup';
  filter = 'pending';
  byId('phone-chat-host').hidden = phoneTab !== 'meczup';
  byId('phone-unified-host').hidden = phoneTab !== 'approvals';
  byId('queue').hidden = phoneTab !== 'approvals' || !window.phonePendingTasks;
  byId('queue-title').textContent = 'Ajan görevleri';
  for (const control of document.querySelectorAll('[data-phone-tab]')) {
    control.setAttribute('aria-pressed', String(control.dataset.phoneTab === phoneTab));
  }
  render();
  if (typeof refreshUnifiedPhoneView === 'function') refreshUnifiedPhoneView(true);
}

for (const control of document.querySelectorAll('[data-phone-tab]')) {
  control.addEventListener('click', () => setPhoneTab(control.dataset.phoneTab));
}
if (document.readyState === 'complete') refresh();
else document.addEventListener('DOMContentLoaded', () => refresh(), {once: true});
// M13: 2 sn yoklama yerine olay; bağlantı durumu için seyrek yedek yoklama.
degisinceCalistir(refresh, {yedek: 10000});
document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
