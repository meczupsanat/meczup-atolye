'use strict';
// M9-c / M9-d: ekran dili tek katmandan (sahip, 5–6 Aralık 2026).
// Türkçe kipte: arayüz Türkçe; dışarıdan gelen İngilizce içerik (gündem başlığı, yorum, model açıklaması, servis
// hatası) Türkçeye çevrilerek gösterilir, aslı saklanır (çift tıklayınca aslı ↔ çevirisi).
// English kipte: ekrandaki her metin İngilizce. Ana gezinme ve Ayarlar aşağıdaki sözlükten (modelsiz de çalışır);
// gerisini Atölye ücretsiz katmanda bir kez çevirir ve saklar (/api/ceviri, sahibin kararı 6 Aralık 16:24).
// Bütün metin (element(), doğrudan textContent, index.html, placeholder/aria-label/title) aynı gözcüden geçer.
// Sahibin kendi yazdıkları ve eser içeriği çeviriye gitmez: data-ceviri="yok" taşıyan alanın içi atlanır.
(() => {
  const KEY = 'meczup-dil';
  let lang = 'tr';
  try { lang = localStorage.getItem(KEY) === 'en' ? 'en' : 'tr'; } catch {}
  document.documentElement.lang = lang;
  // L21 (Ö59): tarih ve sayı biçimleri seçili dilde (English kipte en-GB; Türkçe kipte tr-TR).
  window.ekranYereli = () => (lang === 'en' ? 'en-GB' : 'tr-TR');

  // Modelsiz de İngilizce kalan çekirdek: index.html'deki her metin + dil seçimi.
  const CORE = {
    '0 etkin görev':'0 active tasks', '0 onay bekliyor':'0 awaiting approval', 'Adresi kaydet':'Save address',
    'Ajan teslimlerini ayrıca oda modeliyle değerlendir':'Also review agent deliveries with the room model',
    'Alt çalışma alanı':'Bottom workspace', 'Atölye':'Atölye', 'Atölye aracı':'Atölye tool',
    'Atölye araçları':'Atölye tools', 'Atölye bağlantı kodu':'Atölye connection code',
    'Atölye bağlantıları':'Atölye connections', 'Atölye gelişimi':'Atölye Growth', 'Atölye’ye bağlan':'Connect to Atölye', 'Ayarlar':'Settings',
    'Açık sohbetler':'Open chats',
    'Açıkken Meczup hiçbir işi kendiliğinden başlatmaz; her talimatta “İş olarak başlatayım mı?” diye sorar.':
      'When on, Meczup starts no work by itself; for every instruction it asks “Shall I start this as a job?”.',
    'Bağlan':'Connect', 'Bağlantı bekleniyor':'Waiting for connection', 'Bağlı':'Connected',
    'Bağlı model ve bütçe durumu':'Connected model and budget status', 'Başlık':'Title',
    'Bir hedef üzerinde çalış':'Work on a goal', 'Bu ajana görev ver':'Give this agent a task',
    'Bu görev ücretli model kullanıyor (maliyeti önceden bilinmiyor; kayıtlı bütçe sınırları uygulanır): başlığın, talimatın ve ajan notlarının Gemini’ye gönderilmesini onaylıyorum.':
      'This task uses a paid model (cost not known in advance; saved budget limits apply): I approve sending the title, instruction and agent notes to Gemini.',
    'Bu göreve izinli beceri ekle':'Add an allowed skill to this task', 'Bugün':'Today',
    'Bugünkü çalışmalar':'Today’s work', 'Devam eden çalışmalar':'Ongoing work', 'Dosya ekle':'Add file',
    'Durum kontrol ediliyor…':'Checking status…', 'Ekip akışları':'Team flows',
    'Emir kipinde de önce sor':'Ask first even for commands', 'Eser':'Work', 'Eser muhasebesi':'Work accounts',
    'Eserler':'Works', 'Esin Atlası':'Inspiration Atlas', 'Ev dışından erişim (isteğe bağlı)':'Access from outside home (optional)',
    'Gelişim':'Development', 'Gemini · anahtar bekleniyor':'Gemini · waiting for key', 'Genel görev':'General task',
    'Geçmiş işler':'Past jobs', 'Google raporları':'Google reports', 'Bağlantı':'Connection', 'Meczup nasıl çalışsın':'How Meczup works',
    'Göndermeden önce bağlamı ayrı önizle':'Preview the context separately before sending',
    'Görev filtresi':'Task filter', 'Görev tarihi':'Task date', 'Görevler':'Tasks',
    'Gündem ve Fırsatlar':'Agenda and Opportunities', 'Haftalık plan':'Weekly plan', 'Kaldır':'Remove',
    'Kampanyalar':'Campaigns', 'Kapat':'Close', 'Kaydet':'Save', 'Kurallar ve kurulum':'Rules and setup',
    'Meczup sohbeti':'Meczup chat', 'Meczup çalışma alanı':'Meczup workspace',
    'Meczup\'un onaylı kişisel çalışma ilkelerini de önizleyerek ekle':'Also add Meczup’s approved personal working principles, with a preview',
    'Meczup’a gönder':'Send to Meczup', 'Meczup’a sohbet mesajı':'Chat message to Meczup',
    'Sohbeti küçült':'Minimise chat', 'Sohbeti aç':'Open chat', 'Meczup’la konuş veya bir iş ver…':'Talk to Meczup or give a task…', 'Meczup’la konuş…':'Talk to Meczup…', 'Yaz…':'Type…',
    'Meczup’la konuş':'Talk to Meczup', 'Meczup’la konuş… Merhaba demek görev başlatmaz.':'Talk to Meczup… Saying hello starts no task.',
    'Meczup’un Hafızası':'Meczup’s Memory', 'Model durumu…':'Model status…',
    'Model ve platform bağlantıları':'Model and platform connections', 'Bağlantılar':'Connections', 'Ne yapılmasını istiyorsun?':'What do you want done?',
    'Notlar':'Notes',
    'Oda değerlendirmesi her teslimde ek bir model çağrısı yapar; ücretsiz katmanda 0 $. İkisi de bu cihazda saklanır.':
      'Room review makes one extra model call per delivery; $0 on the free tier. Both are stored on this device.',
    'Odak: Tüm eserler':'Focus: All works', 'Odaklanılan eser':'Focused work', 'Odaya görev ver':'Give the room a task',
    'Odayla konuş':'Talk to the room', 'Onay':'Approval', 'Onaylar':'Approvals',
    'Onaylı ajan yöntemini, gerekiyorsa becerileri ve ilgili kuralları önizleyerek ekle':'Add the approved agent method, skills if needed and related rules, with a preview',
    'Onayını bekleyenler':'Awaiting your approval', 'Pencereyi kapat':'Close window', 'Performans':'Performance',
    'Sohbet et':'Chat', 'Sohbet et · iş ver':'Chat · give work', 'Sohbet ve görev':'Chat and tasks', 'Sohbeti aç':'Open chat',
    'Sunucu ve yedekleme':'Server and backup', 'Sunucu çalışıyor':'Server running', 'Sunucuyu durdur':'Stop server',
    'Talimat':'Instruction', 'Telefon bağlantısı':'Phone connection', 'Telefon bağlı değil':'Phone not connected',
    'Telefon bağlı':'Phone connected', 'Telefon erişimini kaldır':'Remove phone access', 'Telefon paneli':'Phone panel',
    'Telefonu eşleştir':'Pair phone',
    'Telefonun kamerasıyla QR kodu okut; bağlantı kendiliğinden kurulur.':'Scan the QR code with the phone camera; the connection sets itself up.',
    'Tüm eserler':'All works', 'Tüm tarihler':'All dates', 'Tümü':'All',
    'Uzak telefon adresi (Tailscale / HTTPS)':'Remote phone address (Tailscale / HTTPS)',
    'Yalnız seçili eser ve ajanın önceden onaylanmış becerileri. Yerel demo, beceriyi gerçek modelle çalıştırmaz.':
      'Only the selected work’s and agent’s previously approved skills. Local demo does not run the skill with a real model.',
    'Yayın takvimi':'Publishing calendar', 'Yeni QR oluştur':'Create new QR', 'Yeni talimat':'New instruction',
    'Yeni çalışma notu':'New work note', 'Yerel demo':'Local demo', 'Yerel demo · örnek ajan yanıtları':'Local demo · sample agent replies',
    'Yönetim':'Management', 'ZIP yedeği al':'Take ZIP backup',
    'https://cihaz.tailnet.ts.net veya http://100.x.y.z:8766':'https://device.tailnet.ts.net or http://100.x.y.z:8766',
    'Çalışma biçimi':'Working mode', 'Çalışma odaları':'Work rooms', 'Örn. Eşik · Klip girişi':'E.g. Eşik · Clip intro',
    'İş Akışı':'Workflow', 'Şu an çalışan odalar, ajanlar ve işler; dokununca ayrıntı':'Rooms, agents and jobs running now; tap for details',
    '← Tüm odalar':'← All rooms', 'Dil':'Language', 'Ekran dili':'Screen language',
    'Türkçe seçiliyken dışarıdan gelen İngilizce içerik Türkçeye çevrilir (aslı için çift tıkla). English seçilince ekran İngilizceye geçer; Atölye çevirileri ücretsiz katmanda bir kez yapıp saklar.':
      'With Türkçe, incoming English content is translated into Turkish (double-click for the original). With English the screen switches to English; Atölye translates once on the free tier and keeps the result.',
    'Ayar kaydedilemedi.':'Setting could not be saved.',
  };
  const TR_LETTER = /[çğıöşüÇĞİÖŞÜ]/;
  // Harf içermeyen, adres/dosya adı ya da özel ad olan metin çevrilmez.
  const KEEP = new Set(['Meczup', 'Meczup Atölye', 'Atölye', 'Eşik', 'İz ve Gölge', 'Ses ve Yankı', 'YouTube',
    'Instagram', 'TikTok', 'X', 'Threads', 'Suno', 'Flow', 'Gemini', 'Drive', 'Gmail', 'AdSense', 'EVDS', 'GitHub',
    'Tailscale', 'Türkçe', 'English', 'Google', 'Meta', 'Facebook', 'MP4', 'WebM', 'PDF', 'SRT', 'API', 'OK']);
  const EN_WORDS = new Set(('the and of to in is for with on a an are was were from by this that at as be it has have '
    + 'will not your you new more can how what why when who about after its their our we they or but all just '
    + 'than into over said says out up one two first last top best now').split(' '));
  const TR_WORDS = new Set(('ve bir bu için ile da de ya ne yok var mı mi daha çok gibi kadar sonra önce şimdi '
    + 'tamam kaydet bekliyor eser oda ajan iş işi gönder onayla kapat aç yeni geri al dene durdu hazır '
    + 'bugün yarın dün saat gün hafta ay yıl kişi sohbet talimat teslim karar bağlı bağla dosya').split(' '));
  const skipText = text => !/[^\W\d_]{2}/u.test(text) || /^(https?:|www\.|\/)/.test(text)
    || /^[\w.-]+\.(?:[a-z0-9]{2,4})$/i.test(text) || /^\S+@\S+$/.test(text) || KEEP.has(text);
  const words = text => text.toLocaleLowerCase('tr').match(/[\p{L}]+/gu) || [];
  // Türkçe harfli özel adlar (eser/seri adları) Türkçe sayılmaz.
  const TR_NAMES = /Meczup Atölye|Atölye|Eşik|İz ve Gölge|Ses ve Yankı|Türkçe/g;
  function turkceMi(text) {
    if (!text || skipText(text.trim())) return false;
    text = text.replace(TR_NAMES, ' ');
    if (!/[^\W\d_]{2}/u.test(text)) return false;
    if (TR_LETTER.test(text)) return true;
    return words(text).some(w => TR_WORDS.has(w));
  }
  function ingilizceMi(text) {
    const t = (text || '').trim();
    if (!t || TR_LETTER.test(t) || skipText(t)) return false;
    const list = words(t);
    if (list.length < 3) return false;
    const hits = list.filter(w => EN_WORDS.has(w) || /^[a-z]{3,}(?:ing|tion|tions|ment|ness|ed|ly|ies)$/.test(w)).length;
    return hits >= 2 && !list.some(w => TR_WORDS.has(w));
  }

  const target = () => (lang === 'en' ? 'en' : 'tr');
  const memory = new Map();  // 'en|aslı' → çeviri
  try {
    for (const [k, v] of JSON.parse(localStorage.getItem('meczup-ceviri') || '[]')) memory.set(k, v);
  } catch {}
  let saveTimer = 0;
  function remember(dir, src, dst) {
    memory.set(dir + '|' + src, dst);
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      try { localStorage.setItem('meczup-ceviri', JSON.stringify([...memory].slice(-3000))); } catch {}
    }, 800);
  }
  function lookup(src) {
    if (lang === 'en' && Object.prototype.hasOwnProperty.call(CORE, src)) return CORE[src];
    return memory.get(target() + '|' + src);
  }
  // English kipte harf taşıyan her metin çevrilir (Türkçe harfsiz Türkçe de olur: "Kampanyalar"); yalnız zaten
  // İngilizce görünen ASCII metin, özel ad, adres ve dosya adı gitmez. Model özel adları olduğu gibi bırakır.
  function englishAlready(text) {
    if (/[^\x00-\x7F]/.test(text)) return false;
    const list = words(text);
    return list.some(w => EN_WORDS.has(w)) && !list.some(w => TR_WORDS.has(w));
  }
  function wants(src) {
    if (lang !== 'en') return ingilizceMi(src);
    if (Object.prototype.hasOwnProperty.call(CORE, src)) return true;
    return !skipText(src) && !englishAlready(src) && /[^\W\d_]{2}/u.test(src.replace(TR_NAMES, ' '));
  }

  const textState = new WeakMap();  // metin düğümü → {src, shown}
  const attrState = new WeakMap();  // öğe → {ad: {src, shown}}
  const ATTRS = ['placeholder', 'aria-label', 'data-tip', 'title'];
  const pending = new Set();
  const failedUntil = new Map();
  const waiting = new Map();  // aslı → bekleyen düğümler/öznitelikler
  let flushTimer = 0;
  let apiFn = null;

  // Yazma alanının içi (sahibin yazdığı) çevrilmez, ama ipucu ve adı arayüzün sözüdür (31).
  const skipAttr = el => skipNode(el.tagName === 'TEXTAREA' && el.dataset.ceviri !== 'yok' ? el.parentElement : el);
  function skipNode(el) {
    for (let node = el; node && node.nodeType === 1; node = node.parentElement) {
      const tag = node.tagName;
      if (tag === 'SCRIPT' || tag === 'STYLE' || tag === 'TEXTAREA' || tag === 'CODE' || tag === 'PRE') return true;
      if (node.dataset && node.dataset.ceviri === 'yok') return true;
      if (node.isContentEditable) return true;
    }
    return false;
  }
  function queue(src, apply) {
    if (!apiFn || (failedUntil.get(src) || 0) > Date.now()) return;
    if (!waiting.has(src)) waiting.set(src, []);
    waiting.get(src).push(apply);
    pending.add(src);
    clearTimeout(flushTimer);
    flushTimer = setTimeout(flush, 300);
  }
  function handleText(node) {
    const raw = node.data;
    const state = textState.get(node);
    if (state && raw === state.shown) return;
    const lead = raw.match(/^\s*/)[0], tail = raw.match(/\s*$/)[0];
    const src = raw.trim();
    if (!src || !wants(src) || skipNode(node.parentElement)) return;
    const put = dst => {
      if (!node.isConnected && node.parentNode === null) return;
      if (node.data !== raw && !(textState.get(node) && node.data === textState.get(node).shown)) return;
      const shown = lead + dst + tail;
      textState.set(node, {src: raw, shown});
      node.data = shown;
      if (lang !== 'en' && node.parentElement) {
        node.parentElement.dataset.asli = '1';
        if (!node.parentElement.title) node.parentElement.title = 'Çevrildi · aslı için çift tıkla';
      }
    };
    const known = lookup(src);
    if (known) put(known); else queue(src, put);
  }
  function handleAttr(el, name) {
    const raw = el.getAttribute(name);
    if (!raw) return;
    const states = attrState.get(el) || {};
    if (states[name] && states[name].shown === raw) return;
    const src = raw.trim();
    if (!wants(src) || skipAttr(el)) return;
    const put = dst => {
      if (el.getAttribute(name) !== raw) return;
      states[name] = {src: raw, shown: dst};
      attrState.set(el, states);
      el.setAttribute(name, dst);
    };
    const known = lookup(src);
    if (known) put(known); else queue(src, put);
  }
  function walk(root) {
    if (root.nodeType === 3) { handleText(root); return; }
    if (root.nodeType !== 1) return;
    for (const name of ATTRS) if (root.hasAttribute(name)) handleAttr(root, name);
    if (skipNode(root)) return;
    const it = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let node = it.nextNode(); node; node = it.nextNode()) {
      if (node.nodeType === 3) handleText(node);
      else for (const name of ATTRS) if (node.hasAttribute(name)) handleAttr(node, name);
    }
  }
  async function flush() {
    const batch = [...pending].slice(0, 60);
    batch.forEach(src => pending.delete(src));
    if (!batch.length || !apiFn) return;
    let data = {items: {}, pending: batch};
    try { data = await apiFn('/api/ceviri', {to: target(), texts: batch}); }
    catch { /* bağlantı yoksa metin olduğu gibi kalır */ }
    for (const src of batch) {
      const dst = data.items && data.items[src];
      const appliers = waiting.get(src) || [];
      waiting.delete(src);
      if (dst) { remember(target(), src, dst); appliers.forEach(fn => fn(dst)); }
      else failedUntil.set(src, Date.now() + 60000);  // ücretsiz katman yok/kota: bir dakika sonra yeniden
    }
    if (pending.size) flush();
  }

  // Türkçe kipte çevrilen dış içeriğin aslı: çift tıklayınca aslı ↔ çevirisi.
  document.addEventListener('dblclick', event => {
    const el = event.target.closest && event.target.closest('[data-asli]');
    if (!el) return;
    for (const node of el.childNodes) {
      const state = node.nodeType === 3 && textState.get(node);
      if (!state) continue;
      const translated = state.translated || state.shown;
      node.data = node.data === translated ? state.src : translated;
      textState.set(node, {src: state.src, shown: node.data, translated});
    }
  });

  let observer = null;
  function start() {
    if (observer || !document.body) return;
    observer = new MutationObserver(records => {
      for (const record of records) {
        if (record.type === 'characterData') handleText(record.target);
        else if (record.type === 'attributes') handleAttr(record.target, record.attributeName);
        else record.addedNodes.forEach(walk);
      }
    });
    observer.observe(document.body, {subtree: true, childList: true, characterData: true,
      attributes: true, attributeFilter: ATTRS});
    walk(document.body);
  }

  window.MeczupDil = {
    dil: () => lang,
    turkceMi, ingilizceMi,
    // atolye.js bağlanınca: istek işlevi (yetki başlığıyla) verilir, gözcü başlar.
    baglan(fn) { apiFn = fn; start(); },
    // Sunucudaki seçim cihazdakinden farklıysa (telefon da aynı dili kullanır) bir kez yeniden yüklenir.
    uygula(value) {
      const next = value === 'en' ? 'en' : 'tr';
      if (next === lang) return;
      try { localStorage.setItem(KEY, next); } catch {}
      location.reload();
    },
    // Çevrilmiş öğenin aslı (S28 dokunuşu sunucuda Türkçe düğme adından sınıflanır; English kipte de doğru sayılsın).
    asli(el, name) {
      if (name) { const st = (attrState.get(el) || {})[name]; const now = el.getAttribute(name);
        return st && now === st.shown ? st.src : now; }
      let text = '';
      const it = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      for (let n = it.nextNode(); n; n = it.nextNode()) { const st = textState.get(n); text += st && n.data === st.shown ? st.src : n.data; }
      return text;
    },
    cevir: src => lookup(src) || src,
    _durum: () => ({pending: pending.size, cached: memory.size}),
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => { if (lang === 'en') walkCore(); });
  else if (lang === 'en') walkCore();
  // Bağlanmadan önce (giriş ekranı) yalnız çekirdek sözlük uygulanır; model çağrısı yok.
  function walkCore() { if (document.body) walk(document.body); }
})();
