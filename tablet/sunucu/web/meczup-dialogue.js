'use strict';
// GEL-006 → S12: sohbet kendiliğinden görev açmaz; yalnız 2. kişi emir kipini Meczup başlatır (6i)
// ya da sahip mesajları seçip "Talimata çevir" der (chatTools). Her iş tek dokunuşla geri alınır.
let meczupChatDraft = '';
const meczupChatSettings = {};
let meczupSavedParts = [];
let meczupSavedPicks = [];

// M17: sunucu (meczup_intent.explicit_convert) aynı kalıpla son konuşmayı doğrudan işe çevirir; bu ikiz kalıbı testte korur.
function meczupExplicitTaskCommand(value) {
  const message = String(value || '').trim().toLocaleLowerCase('tr-TR')
    .replace(/\s+/g,' ').replace(/[.!?…]+$/u,'').trim();
  const subject = '(?:bunu|bu konuşmayı|konuştuklarımızı|konuştuğumuz konuyu|' +
    'konuşup kararlaştırdığımız şeyi|kararlaştırdığımızı|kararlaştırdığımız şeyi|' +
    'anlaştığımız konuyu|üzerinde anlaştığımız konuyu)';
  const asTask = new RegExp('^' + subject +
    '\\s+(?:bir\\s+)?(?:talimat|görev)\\s+olarak\\s+(?:al|kaydet|hazırla)$','u');
  const convert = new RegExp('^' + subject +
    '\\s+(?:göreve|talimata)\\s+(?:dönüştür|çevir)$','u');
  return asTask.test(message) || convert.test(message) ||
    /^bu konuşmadan\s+(?:bir\s+)?(?:talimat|görev)\s+(?:çıkar|hazırla)$/u.test(message);
}

function meczupConversationTaskDraft(turns) {
  if (!Array.isArray(turns) || !turns.length) {
    throw new Error('Önce Meczup’la konuş veya doğrudan yeni talimat ver.');
  }
  const excerpt = turns.filter(turn => turn.mode !== 'bildirim').slice(-6).map(turn =>
    'Sen: ' + String(turn.message || '').slice(0,1400) +
    '\nMeczup: ' + String(turn.answer || '').slice(0,1400)).join('\n\n');
  return ('Meczup ile kararlaştırılan görev taslağı. Kapsamı, eseri ve ilgili odayı ' +
    'göndermeden önce düzenle. Bu geçmiş henüz bir görev değildir.\n\n' +
    excerpt.slice(-3700)).slice(0,4000);
}

if (typeof module !== 'undefined') {
  module.exports = {meczupExplicitTaskCommand, meczupConversationTaskDraft};
}


function chosenTextFrom(node, fallback) {
  const selection = window.getSelection();
  if (selection && selection.rangeCount && selection.toString().trim() &&
      node.contains(selection.anchorNode) && node.contains(selection.focusNode)) {
    return selection.toString().trim().slice(0, 4000);
  }
  return String(fallback || '').slice(0, 4000);
}

// S12 (b): Meczup'un sohbetten başlattığı ya da sorduğu iş, turun altında tek satır + tek dokunuş.
// M12: Meczup cevabı için küçük, güvenli Markdown (HTML dizesi yok; yalnız metin düğümü ve sabit etiketler).
// Desteklenen: **kalın**, *italik* / _italik_, `kod`, ```kod bloğu```, # başlık, - / * / • liste, 1. sıralı liste,
// [bağlantı](https://…). Başka her şey düz metin kalır.
function meczupInline(text) {
  const out = document.createDocumentFragment();
  const re = /(`[^`\n]+`)|(\*\*[^*\n]+\*\*|__[^_\n]+__)|(\*[^*\s][^*\n]*\*|_[^_\s][^_\n]*_)|\[([^\]\n]+)\]\((https?:\/\/[^)\s]+)\)/g;
  let at = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > at) out.append(document.createTextNode(text.slice(at, m.index)));
    if (m[1]) out.append(element('code', m[1].slice(1, -1)));
    else if (m[2]) { const b = document.createElement('strong'); b.append(meczupInline(m[2].slice(2, -2))); out.append(b); }
    else if (m[3]) { const i = document.createElement('em'); i.append(meczupInline(m[3].slice(1, -1))); out.append(i); }
    else { const a = element('a', m[4]); a.href = m[5]; a.target = '_blank'; a.rel = 'noopener noreferrer'; out.append(a); }
    at = re.lastIndex;
  }
  if (at < text.length) out.append(document.createTextNode(text.slice(at)));
  return out;
}
function meczupMarkdown(text) {
  const box = element('div', '', 'meczup-dialogue-text meczup-md');
  const lines = ekranMetni(String(text || '')).split('\n');
  let para = [], list = null;
  const flush = () => {
    if (para.length) { const p = document.createElement('p'); para.forEach((line, n) => { if (n) p.append(document.createElement('br')); p.append(meczupInline(line)); }); box.append(p); para = []; }
  };
  for (let n = 0; n < lines.length; n++) {
    const line = lines[n];
    if (/^\s*```/.test(line)) {
      flush(); list = null;
      const code = [];
      for (n++; n < lines.length && !/^\s*```/.test(lines[n]); n++) code.push(lines[n]);
      box.append(element('pre', code.join('\n')));
      continue;
    }
    const head = line.match(/^\s{0,3}#{1,4}\s+(.*)$/);
    const bullet = line.match(/^\s*[-*•]\s+(.*)$/);
    const number = line.match(/^\s*(\d+)[.)]\s+(.*)$/);
    if (head) { flush(); list = null; const h = element('p', '', 'meczup-md-head'); const b = document.createElement('strong'); b.append(meczupInline(head[1])); h.append(b); box.append(h); }
    else if (bullet || number) {
      flush();
      const tag = bullet ? 'UL' : 'OL';
      if (!list || list.tagName !== tag) { list = document.createElement(tag.toLowerCase()); box.append(list); }
      const li = document.createElement('li'); li.append(meczupInline(bullet ? bullet[1] : number[2])); if (number) li.value = Number(number[1]); list.append(li);  // aralarında boş satır olsa da sıra sürer
    } else if (!line.trim()) { flush(); list = null; }
    else { list = null; para.push(line); }
  }
  flush();
  return box;
}

function meczupLaunchCard(turn, launch, works = [], refreshChat = () => showMeczupChat('', true, false)) {
  const box = element('div', '', 'chat-launch is-' + launch.state);
  const start = async (extra = {}) => {
    let result;
    try {
      result = await api('/api/hiyerarsi-islem', {action:'chat_launch', turn, ...extra});
    } catch (error) {
      if (!error.data?.work_choice) throw error;
      // S25-a: eser belirsiz — tek satır soru; sessizce bir esere bağlanmaz.
      box.querySelector('.work-choice')?.remove();
      box.append(workChoiceLine(error.data.work_choice, start, 'chat-select-ask work-choice'));
      return;
    }
    if (result.message) notify(result.message);
    await refreshChat();
  };
  const act = (label, action, extra = {}) => studioButton(label, async () => {
    if (action === 'chat_launch') return start(extra);
    const result = await api('/api/hiyerarsi-islem', {action, turn, ...extra});
    if (result.message) notify(result.message);
    await refreshChat();
  });
  if (launch.state === 'launched' && launch.progress) {
    // M2: işin canlı durumu aynı satırda (çalışıyor → son paket hazır → onaylandı); Geri al yalnız iş sürerken.
    const phase = launch.progress.phase;
    box.classList.add('is-' + phase);
    box.dataset.phase = phase;
    if (phase === 'running' || phase === 'revising') {
      box.append(element('span', (launch.intent === 'convert' ? 'Talimat çalışıyor · ' : 'İş başladı · ') +
        (launch.summary || 'Meczup yönetiminde'), 'chat-launch-text'),
        element('span', launch.progress.text, 'chat-launch-now'), act('Geri al', 'chat_undo'));
    } else if (phase === 'blocked') {
      // Duran iş: neden satırda; tek dokunuşla yeniden dene ya da geri al (telefonda da).
      box.append(element('span', launch.progress.text, 'chat-launch-text'),
        act('Yeniden dene', 'stopped_retry', {run: launch.run}), act('Geri al', 'chat_undo'));
    } else {
      box.append(element('span', launch.progress.text, 'chat-launch-text'));
    }
  } else if (launch.state === 'launched') {
    box.append(element('span', (launch.intent === 'convert' ? 'Talimat çalışıyor · ' : 'İş başladı · ') +
      (launch.summary || 'Meczup yönetiminde'), 'chat-launch-text'), act('Geri al', 'chat_undo'));
  } else if (launch.state === 'waiting') {
    // M2b: modele ulaşılamadı; iş tahminle başlatılmadı, modele ulaşınca kendisi başlar. Geri al iptal eder.
    box.classList.add('is-waiting');
    box.append(element('span', 'Plan bekliyor · ' + (launch.summary || 'modele ulaşınca başlar'), 'chat-launch-text'),
      act('Geri al', 'chat_undo'));
  } else if (launch.state === 'undone' || launch.state === 'dismissed') {
    box.append(element('span', launch.state === 'undone' ? 'Geri alındı' : 'Sohbet olarak kaldı', 'chat-launch-text'),
      act('Yeniden başlat', 'chat_launch', {work: launch.work || ''}));
  } else if (launch.state === 'accepted' || launch.state === 'replaced') {
    box.append(element('span', launch.label, 'chat-launch-text'));
  } else if (launch.state === 'offered') {
    // Cevap verilmezse hiçbir şey olmaz; "evet" yazmak ya da "Başlat" başlatır.
    // Yol haritası 8: eser belirsizken de "Başlat" var (işe adını Atölye verir); eser satırı elle seçenek.
    box.append(element('span', 'İş olarak başlatayım mı?', 'chat-launch-text'));
    box.append(studioButton('Başlat', () => start({work:launch.work || ''})));
    if (!launch.work && launch.choice) {
      box.append(workChoiceLine(launch.choice, start, 'chat-select-ask work-choice'));
    }
  }
  if (launch.auto_named && launch.work && launch.state !== 'undone') {
    // Yol haritası 8: işe adını Atölye verdi; ad satırda görünür ve tek dokunuşla değişir.
    const name = element('div', '', 'chat-launch-name');
    const field = element('input');
    field.value = launch.work_title || '';
    field.maxLength = 110;
    field.setAttribute('aria-label', 'Eserin adı');
    name.append(element('span', 'Eser adını Atölye verdi:', 'sub'), field,
      act('Adını değiştir', 'chat_rename', {get title() { return field.value; }}));
    box.append(name);
  }
  return box;
}

// S19 — sesle talimat: cihazın yerel ses tanıması (ücretsiz). Tablette Android'in ses tanıma ekranı (AtolyeVoice köprüsü),
// telefonda tarayıcının ses tanıması (yalnız güvenli bağlantıda: Tailscale HTTPS / yerel). Söylenen metin yazma satırına
// düşer; göndermek sende (metin olarak onaya düşer). Cihaz ses tanıyamıyorsa düğme hiç görünmez (klavyenin mikrofonu kalır).
function meczupVoiceButton(message) {
  const bridge = window.AtolyeVoice;
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  const native = typeof bridge?.postMessage === 'function';
  // D10: tanıma ekranı olmayan tablette (Google'sız MatePad) Atölye sesi WebView'da kaydeder, Gemini ücretsiz
  // katmanıyla yazıya çevirir. AtolyeMic köprüsü yalnız o durumda kurulur ve mikrofon iznini Android'den ister.
  const mic = !native && !isPhone && typeof window.AtolyeMic?.postMessage === 'function'
    && typeof navigator.mediaDevices?.getUserMedia === 'function' && typeof window.MediaRecorder === 'function';
  // Masada yalnız tabletin yerel köprüleri (WebView'da tarayıcı ses tanıması yok); telefonda tarayıcınınki.
  if (!native && !mic && !(isPhone && Speech && window.isSecureContext)) return null;
  const control = studioButton('Sesle söyle', () => listen());
  control.classList.add('chat-voice');
  simgeli(control, 'mikrofon', 'Sesle söyle');
  control.title = mic ? 'Sesle söyle (kaydedilir, yazıya çevrilip yazma satırına düşer)' : 'Sesle söyle (metin yazma satırına düşer)';
  control.setAttribute('aria-pressed', 'false');
  let recognizer = null;
  const put = text => {
    const said = String(text || '').trim();
    if (!said) { notify('Ses anlaşılamadı; yeniden dene.'); return; }
    message.value = (message.value.trim() ? message.value.trim() + ' ' : '') + said;
    message.dispatchEvent(new Event('input', {bubbles: true}));
    message.focus();
  };
  const done = () => {
    control.setAttribute('aria-pressed', 'false'); control.classList.remove('is-listening', 'is-working');
    control.disabled = false; recognizer = null;
  };
  // D10: kaydı yazıya çevir. Kayıt saklanmaz; yalnız istek süresince sunucuya gider.
  const transcribe = async blob => {
    control.disabled = true;
    control.classList.add('is-working');
    control.title = 'Yazıya çevriliyor…';
    try {
      const response = await sunucuyaSor('/api/ses-yazi', {method:'POST',
        headers:{Authorization:'Bearer ' + token, 'Content-Type':blob.type || 'audio/webm'}, body:blob});
      const data = await cevapOku(response, true, 'Ses yazıya çevrilemedi.');
      put(data.text);
    } catch (error) {
      notify(error.message, true);
    } finally {
      control.title = 'Sesle söyle (kaydedilir, yazıya çevrilip yazma satırına düşer)';
      done();
    }
  };
  const permit = () => new Promise(resolve => {
    window.AtolyeMic.onmessage = event => {
      let data = {};
      try { data = JSON.parse(event.data); } catch {}
      resolve(data.granted === true);
    };
    window.AtolyeMic.postMessage('permit');
  });
  const record = async () => {
    if (!(await permit())) { done(); notify('Mikrofon izni verilmedi.', true); return; }
    let stream;
    try { stream = await navigator.mediaDevices.getUserMedia({audio:true}); }
    catch { done(); notify('Mikrofon açılamadı.', true); return; }
    const type = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']
      .find(t => MediaRecorder.isTypeSupported?.(t)) || '';
    const chunks = [];
    const rec = new MediaRecorder(stream, type ? {mimeType:type} : undefined);
    const limit = setTimeout(() => rec.state !== 'inactive' && rec.stop(), 90000);
    rec.ondataavailable = event => { if (event.data?.size) chunks.push(event.data); };
    rec.onstop = () => {
      clearTimeout(limit);
      stream.getTracks().forEach(track => track.stop());
      const blob = new Blob(chunks, {type:(rec.mimeType || type || 'audio/webm')});
      if (blob.size < 256) { done(); notify('Ses anlaşılamadı; yeniden dene.'); return; }
      transcribe(blob);
    };
    recognizer = {stop: () => rec.state !== 'inactive' && rec.stop()};
    rec.start();
  };
  const listen = () => {
    if (control.getAttribute('aria-pressed') === 'true') {  // ikinci dokunuş durdurur
      recognizer?.stop?.();
      return;
    }
    control.setAttribute('aria-pressed', 'true');
    control.classList.add('is-listening');
    if (native) {
      bridge.onmessage = event => {
        done();
        let data = {};
        try { data = JSON.parse(event.data); } catch { data = {text: String(event.data || '')}; }
        if (data.error) notify(data.error, true);
        else put(data.text);
      };
      bridge.postMessage('listen');
      return;
    }
    if (mic) { record(); return; }
    recognizer = new Speech();
    recognizer.lang = 'tr-TR';
    recognizer.interimResults = false;
    recognizer.maxAlternatives = 1;
    let heard = '';
    recognizer.onresult = event => { heard = [...event.results].map(r => r[0]?.transcript || '').join(' '); };
    recognizer.onerror = event => {
      if (event.error === 'not-allowed' || event.error === 'service-not-allowed') notify('Mikrofon izni verilmedi.', true);
    };
    recognizer.onend = () => { done(); if (heard) put(heard); };
    try { recognizer.start(); } catch (error) { done(); notify(error.message, true); }
  };
  return control;
}

// Yazma alanının ipucu kutuya sığan en uzun sözdür; yarıda kesilmez (panel açılınca kutu daralır).
const ipucuSigdir = (() => {
  let pen;
  return (area, sozler) => {
    const fit = () => {
      if (!area.clientWidth) return;
      const style = getComputedStyle(area);
      pen ||= document.createElement('canvas').getContext('2d');
      pen.font = style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily;
      const room = area.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
      // 31: ölçülen, ekranda görünecek olandır (İngilizce kipte çevirisi); asıl söz Türkçe yazılır, dil.js gösterir.
      const next = sozler.find(soz => pen.measureText(MeczupDil.cevir(soz)).width <= room) || sozler.at(-1);
      if (MeczupDil.asli(area, 'placeholder') !== next) area.placeholder = next;
    };
    new ResizeObserver(fit).observe(area);
    document.fonts?.ready.then(fit);
  };
})();

// "Kaldığımız yer" çipi (soru değil): Meczup belirsiz talimatı hangi esere bağlayacağını gösterir.
// Dokununca: son eser · başka eser · yeni eser / araştırma · serbest sohbet · Meczup seçsin.
function meczupContextChip(ctx, form, entry, refreshChat) {
  if (!ctx) return null;
  const chip = studioButton('◉ ' + ctx.chip, () => {
    const open = form.querySelector('.chat-context-choice');
    if (open) { open.remove(); chip.setAttribute('aria-expanded', 'false'); return; }
    const set = async (mode, work = '') => {
      await api('/api/hiyerarsi-islem', {action:'chat_context', mode, work, focus:window.activeFocusWork || ''});
      await refreshChat();
    };
    const menu = element('div', '', 'chat-context-choice work-choice');
    menu.setAttribute('role', 'group');
    menu.setAttribute('aria-label', 'Kaldığımız yeri değiştir');
    menu.append(element('span', ctx.line, 'chat-context-line'));
    const last = ctx.choice?.last;
    if (last && !(ctx.mode === 'work' && ctx.work === last.id)) menu.append(studioButton('Son eser (' + last.title + ')', () => set('work', last.id)));
    const others = (ctx.choice?.works || []).filter(work => (!last || work.id !== last.id));
    if (others.length) {
      const picker = studioSelect(others.map(work => [work.id, work.title]));
      picker.setAttribute('aria-label', 'Başka eser');
      menu.append(picker, studioButton('Bu esere geç', () => set('work', picker.value)));
    }
    if (ctx.mode !== 'new') menu.append(studioButton('Yeni eser / araştırma', () => set('new')));
    if (ctx.mode !== 'free') menu.append(studioButton('Serbest sohbet', () => set('free')));
    if (ctx.manual) menu.append(studioButton('Meczup seçsin', () => set('auto')));
    form.insertBefore(menu, entry);
    chip.setAttribute('aria-expanded', 'true');
  });
  chip.classList.add('chat-context-chip');
  if (ctx.mode === 'free') chip.classList.add('is-free');
  chip.title = ctx.line + ' · değiştir';
  chip.setAttribute('aria-label', ctx.line + ' · değiştir');
  chip.setAttribute('aria-expanded', 'false');
  return chip;
}

// Ayarlar → Meczup sohbeti → "Emir kipinde de önce sor" (açıkken Meczup hiçbir işi kendiliğinden başlatmaz).
function syncAskFirst(intentState) {
  const box = byId('meczup-ask-first');
  if (!box || !intentState) return;
  box.checked = Boolean(intentState.ask_first);
  if (box.dataset.bound) return;
  box.dataset.bound = 'true';
  box.addEventListener('change', async () => {
    try {
      const next = await api('/api/hiyerarsi-islem', {action:'chat_ask_first', enabled:box.checked});
      box.checked = next.ask_first;
      notify(next.ask_first ? 'Meczup artık emir kipinde de önce soracak.' : 'Meczup açık emirleri yine kendisi başlatacak.');
      if (chatWorkspace.has('meczup')) void showMeczupChat('', true, false);
    } catch (error) {
      box.checked = !box.checked;
      notify(error.message, true);
    }
  });
}

// Geri almalar sıklaşınca tek satırlık öneri: "Emir kipinde de önce sor" açılsın mı?
function meczupSuggestionLine(suggestion) {
  const line = element('div', '', 'chat-launch chat-suggestion');
  line.setAttribute('role', 'status');
  const refresh = () => showMeczupChat('', true, false);
  line.append(element('span', suggestion.text, 'chat-launch-text'),
    studioButton('Aç', async () => {
      const next = await api('/api/hiyerarsi-islem', {action:'chat_ask_first', enabled:true});
      syncAskFirst(next);
      await refresh();
    }),
    studioButton('Şimdilik değil', async () => {
      await api('/api/hiyerarsi-islem', {action:'chat_suggestion_dismiss'});
      await refresh();
    }));
  return line;
}

// M2: açık sohbet, değişiklik damgasına bakar (M13: olayla, 0 token); işin durumu ya da yeni haber gelince yeniden çizilir.
// Sahip yazarken bekler; sohbet kapalı ya da sekme gizliyken sormaz.
let meczupChatWatch = null;
function meczupWatch(version, panel, input) {
  meczupChatWatch?.durdur();
  meczupChatWatch = null;
  if (!version) return;
  let busy = false;
  // M13: 4 sn yoklama yerine olay — sunucuda bir şey değişince damgaya bakılır (yedek 30 sn).
  const handle = degisinceCalistir(async () => {
    if (document.hidden || busy || panel.closest('[hidden]')) return;
    const typing = document.activeElement === input && input.value.trim();
    // M3b-T: sahibin önünde açık önizleme ya da süren gönderim varken yeniden çizme (önizleme bellekte;
    // silinirse "Bu içeriği modele gönder" kaybolur). Gönderilince/vazgeçilince sohbet zaten yenilenir.
    // Seçili mesaj/parça (Derle · Talimata çevir) da bellekte: seçim sürerken yeniden çizilmez.
    if (typing || panel.querySelector('.chat-review:not([hidden])') || panel.querySelector('.chat-status')?.textContent
        || panel.querySelector('.chat-select-strip:not([hidden])')) {
      setTimeout(() => handle.simdi(), 3000);  // sahip bitirince yeniden bakılır
      return;
    }
    busy = true;
    try {
      const next = await api('/api/meczup-sohbet-surum');
      if (next.version && next.version !== version && panel.isConnected) {
        handle.durdur();
        meczupChatWatch = null;
        await showMeczupChat('', true, false);
      }
    } catch (_) {
      // bağlantı geri gelince sonraki olayda yeniden denenir
    } finally {
      busy = false;
    }
  }, {canli: () => panel.isConnected});
  meczupChatWatch = handle;
}

function meczupWelcome(brief) {
  const card = element('article', '', 'meczup-dialogue-turn is-assistant is-brief');
  card.append(element('strong', 'Meczup · Bugün', 'meczup-dialogue-label'),
    element('p', brief.greeting || 'Merhaba.', 'meczup-dialogue-text'));
  const list = element('ul', '', 'brief-lines');
  for (const line of brief.lines || []) list.append(element('li', line));
  if (list.children.length) card.append(list);
  return card;
}

let meczupChatTicket = 0;
async function showMeczupChat(seed = '', forceRefresh = false, autoFocus = true) {
  if (!forceRefresh && chatWorkspace.find('meczup', seed, autoFocus)) return;
  // L20: yenilerken eski sohbet veri gelene kadar yerinde durur (eskiden her yenilemede ekran bir an boşalıyordu);
  // art arda gelen yenilemelerde yalnız sonuncusu çizilir.
  const ticket = ++meczupChatTicket;
  const current = forceRefresh ? document.querySelector('[data-conversation-key="meczup"] .chat-panel') : null;
  let panel = current?.querySelector('.chat-composer') ? null : chatWorkspace.begin('meczup', 'Meczup', true, !forceRefresh, autoFocus);
  let state, library, brief = null;
  try {
    // S9: telefonda aynı sohbet; eser kitaplığı ana cihazda kalır (telefon yalnız sohbeti okur).
    // M3-soru (1): eski elle plan (Meczup Planı) kalktı; sohbet artık onaylı plan listesi yüklemez.
    const loaded = await Promise.all([
      api(queryPath('/api/meczup-sohbet', {focus:window.activeFocusWork || ''})),
      isPhone ? {works:[]} : api('/api/eserler')
    ]);
    [state, library] = loaded;
    // L20: boş sohbette ekranın ortası boş kalmaz; Meczup günün özetiyle karşılar (telefondaki ilk mesajın aynısı).
    if (!isPhone && !state.turns.length) brief = (await api('/api/bugun').catch(() => ({}))).brief || null;
  } catch (error) {
    if (ticket !== meczupChatTicket) return;
    if (!panel) {
      const again = degisinceCalistir(() => { again.durdur(); return showMeczupChat(seed, true); }, {yedek: 5000, dugum: current});
    } else if (panel.isConnected) {
      // M13: "Sohbeti yeniden yükle" yerine bağlantı gelince kendiliğinden yeniden yüklenir.
      panel.append(element('p', error.message + ' · Bağlantı gelince kendiliğinden yeniden yüklenir.', 'studio-error'));
      const again = degisinceCalistir(() => { again.durdur(); return showMeczupChat(seed, true); }, {yedek: 5000, dugum: panel});
    }
    return;
  }
  if (ticket !== meczupChatTicket) return;
  panel ||= chatWorkspace.begin('meczup', 'Meczup', true, false, autoFocus);
  if (!panel.isConnected) return;
  const transcript = element('div','', 'studio-transcript chat-transcript meczup-dialogue');
  transcript.setAttribute('role','log');
  transcript.setAttribute('aria-label','Meczup sohbet geçmişi');
  transcript.tabIndex = 0;
  const refreshChat = () => showMeczupChat('', true, false);
  // Mesajdan talimata: Talimata çevir tek dokunuşla başlatır; Derle Pro ile tek talimat taslağı çıkarır.
  const tools = chatTools.conversation({
    convert: async (items, extra = {}) => {
      let result;
      try {
        result = await api('/api/hiyerarsi-islem', {action:'chat_convert', conversation:'meczup', items,
          text:extra.text || '', work:extra.work || '', work_choice:extra.work_choice || '',
          focus:window.activeFocusWork || ''});
      } catch (error) {
        if (error.data?.work_choice || (/hangi esere/.test(error.message) && library.works.length)) {
          tools.askWork(error.data?.work_choice || library.works, picked => tools.convert(items, {...extra, ...picked}));
          throw new Error('Talimatın hangi esere ait olduğunu seç.');
        }
        throw error;
      }
      notify(result.message);
      meczupSavedParts = [];
      meczupSavedPicks = [];
      await refreshChat();
    },
    compile: items => api('/api/hiyerarsi-islem', {action:'chat_compile', conversation:'meczup', items}),
    onPartsChange: parts => { meczupSavedParts = parts.map(part => ({turn:part.turn, side:part.side, text:part.text})); },
    onPickedChange: keys => { meczupSavedPicks = keys; }
  });

  const renderTurn = (label, content, turn, side) => {
    const card = element('article','', 'meczup-dialogue-turn ' + (side === 'message' ? 'is-user' : 'is-assistant'));
    const header=element('strong',label,'meczup-dialogue-label');
    // M12: Meczup'un cevabı Markdown'la (kalın, italik, kod, liste, başlık, bağlantı); sahibin mesajı olduğu gibi.
    const body=side === 'message' ? element('p',content,'meczup-dialogue-text') : meczupMarkdown(content);
    if (side === 'message') { body.style.whiteSpace = 'pre-wrap'; body.dataset.ceviri = 'yok'; }  // M9-c
    card.append(header, body);
    card.append(tools.message(body, {turn, side, text:content, speaker:side === 'message' ? 'Sen' : 'Meczup'}, card));
    transcript.append(card);
    return card;
  };
  // S9 (6k): telefonda Bugün özeti sohbetin ilk mesajıdır (Meczup'un ağzından; kartlar Onay sekmesinde).
  const phoneBrief = isPhone && typeof phoneBriefTurn === 'function' ? phoneBriefTurn() : null;
  if (phoneBrief) transcript.append(phoneBrief);
  if (brief) transcript.append(meczupWelcome(brief));
  transcript.hidden = !state.turns.length && !phoneBrief && !brief;
  for (const turn of state.turns) {
    // Silsileyle haber: oda → Meczup → sen. Sahip mesajı yok; yalnız Meczup konuşur.
    // L8 (Ö12): işin sonucu bildirimden ayrı: "Meczup · sonuç" (sunucu `model` sütununa 'sonuc' yazar).
    if (turn.mode === 'bildirim' && turn.model === 'sonuc') {
      const result = renderTurn('Meczup · sonuç', turn.answer, turn.id, 'answer');
      result.classList.add('is-result');
      const film = state.videos?.[turn.request_id];  // L17: kurgulanan klip burada izlenir
      if (film && !isPhone) result.append(resultVideo(film));
      const resimler = state.resimler?.[turn.request_id];  // C8: çizilen kapak burada görünür
      if (resimler?.length && !isPhone) result.append(resultImages(resimler));
      continue;
    }
    if (turn.mode === 'bildirim' && turn.model === 'donus') {  // B9: "bakıp döneceğim" dediği sorunun cevabı
      renderTurn('Meczup', turn.answer, turn.id, 'answer');
      continue;
    }
    if (turn.mode === 'bildirim') {
      const notice = renderTurn('Meczup · bildirim', turn.answer, turn.id, 'answer');
      notice.classList.add('is-notice');
      // L9: Meczup'un gizli kutu / bağlantı isteyen sorusu (gece yedeği): cevap yeri sorunun altında.
      const ask = state.owner_asks?.[turn.request_id];
      if (ask && typeof todayOwnerActions === 'function') {
        const row = element('div', '', 'flow-card-actions');
        row.append(...todayOwnerActions({kind: 'owner_need', ...ask}, refreshChat));
        notice.append(row);
      }
      continue;
    }
    renderTurn('Sen',turn.message,turn.id,'message');
    const answer = renderTurn('Meczup'+(turn.mode==='local'&&turn.model==='Yerel'?' · yerel kayıt':''),turn.answer,turn.id,'answer');
    if (turn.launch) answer.append(meczupLaunchCard(turn.id, turn.launch, library.works, refreshChat));
  }
  panel.append(transcript);
  syncAskFirst(state.intent_state);
  if (state.intent_state?.suggestion) panel.append(meczupSuggestionLine(state.intent_state.suggestion));
  panel.append(tools.draft, tools.strip);
  const savedPicks = meczupSavedPicks;  // setParts çizince boşalır; önce alınır
  if (meczupSavedParts.length) tools.setParts(meczupSavedParts);
  if (savedPicks.length) tools.setPicked(savedPicks);
  // M12: yarım kalan istekler tek satır — kaç tane, Yeniden dene (son mesajı yeni istekle gönderir), Bırak.
  // Durum kendiliğinden yoklanır (0 token): sonuçlanan istek satırdan düşer.
  if (state.unresolved_requests?.length) {
    const rows=state.unresolved_requests, last=rows.find(r=>r.message)||rows[0];
    const line=element('p','Yarım kalan '+rows.length+' istek'+(last.message?' · son: “'+last.message.slice(0,60)+'”':''),'chat-unresolved');
    line.dataset.card='yarim-kalan';
    if(last.message)line.append(studioButton('Yeniden dene',async()=>{
      await api('/api/meczup-sohbet-birak',{request_ids:rows.filter(r=>r.state!=='pending').map(r=>r.request_id)});
      message.value=last.message;send.form.requestSubmit();}));
    line.append(studioButton('Bırak',async()=>{
      await api('/api/meczup-sohbet-birak',{request_ids:rows.map(r=>r.request_id)});line.remove();}));
    panel.append(line);
    if(rows.some(r=>r.state==='pending'))setTimeout(async()=>{
      for(const r of rows.filter(r=>r.state==='pending')){
        try{const s=await api(queryPath('/api/meczup-sohbet-durum',{request_id:r.request_id}));
          if(s.status==='done'&&line.isConnected){await refreshChat();return;}}catch{}
      }},4000);
  }

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ...((state.gateway_models||[]).some(m=>m.connected)?[['gateway','Diğer bağlı model']]:[]),
    ['local','Modelsiz · Meczup kayıtlarından cevap verir']]);
  const model=studioSelect([]);
  const preferredPro = meczupChatSettings.model || state.default_model || '';
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,preferredPro);
  // S27: "Otomatik" = sohbet ücretsiz (Hydrogen), iş anları Pro. Elle seçilen model bu sohbete ve buradan
  // başlayan yeni işin Meczup adımlarına geçer; sayfa yenilenince Otomatik'e döner (bellekte tutulur).
  const fillChatModel=()=>{
    if(mode.value==='gateway')model.replaceChildren(...(state.gateway_models||[]).filter(m=>m.connected&&m.enabled).map(m=>new Option(m.provider+' · '+m.model,m.id)));
    else if(state.gemini){
      fillGeminiPicker(model,state.models,state.priced_models,meczupChatSettings.model || '');
      // L5 (Ö47): ucuzdan pahalıya sıralı; ücretliler (Pro, danışman) işaretli.
      const costs=state.chat_costs||{}, paidOnly=new Set(state.paid_only_models||[]);
      const costOf=o=>{const m=(state.models||{})[o.value]||o.value;return typeof costs[m]==='number'?costs[m]:Infinity;};
      const sorted=[...model.options].sort((a,b)=>costOf(a)-costOf(b));
      for(const o of sorted){const m=(state.models||{})[o.value]||o.value;
        if(paidOnly.has(m)&&!o.text.includes('ücretli'))o.text+=' · ücretli';}
      const keep=model.value;model.replaceChildren(...sorted);model.value=keep;
      const auto=new Option('Otomatik · sohbet ücretsiz, iş Pro','auto');
      model.prepend(auto);
      if(!meczupChatSettings.model||meczupChatSettings.model==='auto')model.value='auto';
    }
    else model.replaceChildren();
    showModelCost();
  };
  const modelCost=element('p','','chat-model-cost');
  const usd=micros=>(micros/1000000).toLocaleString(ekranYereli(),{maximumFractionDigits:2});
  function showModelCost(){
    if(mode.value!=='gemini'){modelCost.textContent='';return}
    const budget=state.budget&&state.budget.cap_usd?' · bu ay '+Number(state.budget.spent_usd||0).toLocaleString(ekranYereli(),{maximumFractionDigits:2})+' $ / '+state.budget.cap_usd+' $':'';
    if(model.value==='auto'){
      const auto=state.auto_models||{};
      modelCost.textContent=ekranMetni('Sohbet '+(auto.chat||'Hydrogen')+' (ücretsiz katman) · iş anları '+(auto.work||'Pro')+budget);
      return;
    }
    const chosen=(state.models||{})[model.value]||model.value;
    if((state.paid_only_models||[]).includes(chosen)&&!state.gemini_paid){
      modelCost.textContent=ekranMetni(chosen+' ücretli anahtarla çalışır; ücretli anahtar bağlı değil, sohbet ücretsiz modelle sürer.');
      return;
    }
    const micros=(state.chat_costs||{})[chosen];
    modelCost.textContent=chosen+(typeof micros==='number'?' · mesaj başı ~'+usd(micros)+' $':'')+' · bu sohbetten başlayan işlerde de'+budget;
  }
  model.addEventListener('change',showModelCost);
  if ([...mode.options].some(option => option.value === meczupChatSettings.mode)) mode.value = meczupChatSettings.mode;
  mode.addEventListener('change',fillChatModel);fillChatModel();
  if (meczupChatSettings.model && [...model.options].some(option => option.value === meczupChatSettings.model)) model.value = meczupChatSettings.model;
  const shared=studioControl('input',{type:'checkbox',checked:meczupChatSettings.shared ?? true});
  const previewBeforeSend={get checked(){return ownerPref('baglam-onizle');}};  // M3b-5: Ayarlar'dan
  const message=studioControl('textarea',{rows:2,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:'Meczup’la konuş veya bir iş ver…'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  message.dataset.chatInput = 'true';
  ipucuSigdir(message,['Meczup’la konuş veya bir iş ver…','Meczup’la konuş…','Yaz…']);
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de dahil et'));
  const settingsBody=element('div','','chat-settings-body');
  const modelField=studioField('Model',model);
  // L14 (Ö9): bağlı model yokken boş "Model" listesi gösterilmez.
  const syncModelField=()=>{modelField.hidden=!model.options.length;};
  mode.addEventListener('change',syncModelField);syncModelField();
  settingsBody.append(studioField('Sohbet kipi',mode),modelField,modelCost,shareLabel);
  consentDetails.append(settingsBody);
  const preview=element('section','', 'chat-review');
  preview.dataset.card='baglam-onizleme';  // M4: S28 dokunuşu (önizlemede "gönder" bir onaydır)
  preview.hidden=true;
  const status=element('p','', 'chat-status');status.setAttribute('role','status');
  // L20: yenileme beklenmez; eski yazma satırı o sırada kilitli kalmaz, art arda yazılan mesaj kaybolmaz.
  const refresh=submitted=>{
    if (meczupChatDraft === submitted) meczupChatDraft='';
    if (chatWorkspace.has('meczup')) void showMeczupChat('', true, false);
  };
  let reviewVersion=0;
  const clearReview=()=>{reviewVersion++;preview.hidden=true;preview.replaceChildren()};
  // M12: gönderince kutu hemen boşalır, mesaj sohbette hemen görünür (cevap gelince yerine gerçeği oturur);
  // gönderilemezse mesaj kutuya geri döner.
  let echo=null;
  const showEcho=typed=>{echo?.remove();echo=element('article','','meczup-dialogue-turn is-user is-pending');
    const text=element('p',typed,'meczup-dialogue-text');text.style.whiteSpace='pre-wrap';text.dataset.ceviri='yok';
    echo.append(element('strong','Sen','meczup-dialogue-label'),text);transcript.hidden=false;transcript.append(echo);
    transcript.scrollTop=transcript.scrollHeight;};
  const restore=typed=>{echo?.remove();echo=null;if(!message.value.trim())message.value=typed;meczupChatDraft=typed;};
  const send=studioForm('Meczup’a sohbet mesajı gönder',async()=>{
    const typed=message.value.trim();
    if(!typed)return;
    if(!isPhone)chatWorkspace.meczupWindow(true);  // L20: alt satırdan yazınca cevap pencerede görünür
    message.value='';showEcho(typed);
    try{await sendTyped(typed);}catch(error){restore(typed);throw error;}
  });
  async function sendTyped(typed){
    meczupChatDraft=typed;
    const payload={mode:mode.value,model:model.value,message:typed,
      include_shared:shared.checked,include_plan_status:false,
      auto_intent:true, work:window.activeFocusWork||'',
      request_id:newRequestId()};
    if(payload.mode==='local'){
      status.textContent='Meczup bakıyor…';
      try {await api('/api/meczup-sohbet',payload);refresh(typed)}
      finally {status.textContent=''}
      return;
    }
    if(!payload.model)throw new Error('Kullanılabilir bağlı bir model seç.');
    const version=++reviewVersion;
    // K4 Layer 1: Direct natural chat for Gemini without HMAC preview ceremony unless user explicitly enables preview
    if(payload.mode==='gemini' && !previewBeforeSend.checked && state.k4_direct_enabled !== false){
      status.textContent='Meczup düşünüyor…';
      // M13: cevap akışı — Meczup yazarken ilk kelimeler sohbette görünür; bitince kaydı yerine oturur.
      // G2: ilk söz gelene kadar yerinde "Düşünüyor…" durur.
      let soFar='';
      const live=element('article','','meczup-dialogue-turn is-meczup is-pending'),
        liveText=element('p','Düşünüyor…','meczup-dialogue-text');liveText.style.whiteSpace='pre-wrap';
      live.append(element('strong','Meczup','meczup-dialogue-label'),liveText);transcript.append(live);
      transcript.scrollTop=transcript.scrollHeight;
      const onDelta=part=>{
        if(!soFar)status.textContent='Meczup yanıtlıyor…';
        liveText.dataset.ceviri='yok';  // yarım cümle çeviriye gitmez; bitince sohbet yeniden çizilir, tamamı çevrilir (25)
        soFar+=part;liveText.textContent=ekranMetni(soFar);transcript.scrollTop=transcript.scrollHeight;
      };
      try{await apiAkis('/api/meczup-sohbet',{...payload,k4_direct:true},onDelta);status.textContent='';refresh(typed)}
      catch(error){live.remove();throw error}
      finally{status.textContent=''}
      return;
    }
    status.textContent='Sohbet bağlamı hazırlanıyor…';
    let review;
    try{review=await api('/api/meczup-sohbet-onizle',payload)}
    finally{status.textContent=''}
    if(version!==reviewVersion || !panel.isConnected || panel.hidden)return;
    if(review.intent==='instruction'){
      // İş talimatı modele gitmez; Meczup işi yerelde başlatır (geri alınabilir).
      status.textContent='Meczup işi başlatıyor…';
      try{await api('/api/meczup-sohbet',{...payload,mode:'local',request_id:newRequestId()});refresh(typed)}
      finally{status.textContent=''}
      return;
    }
    const details=element('details');
    details.append(element('summary','Modele gidecek bağlamı ve konuşma geçmişini oku'),
      element('pre',review.prompt,'studio-preview'));
    const sendNow=studioButton('Bu içeriği modele gönder',async()=>{
      sendNow.disabled=true;
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,approval:review.approval,consent:true});refresh(typed)}
      finally{status.textContent='';sendNow.disabled=false}
    });
    // M12: sonucu belirsiz kalan gönderim "Yarım kalan" satırına düşer (durumu kendiliğinden yoklanır).
    const cancel=studioButton('Sohbete dön',()=>{clearReview();restore(typed);message.focus()});
    // M12: onay kartı önce ne, kimden kime, neden onay istendiğini söyler.
    preview.replaceChildren(element('strong','Onay: mesajın ve bağlamı modele gidecek'),
      element('p','Ne: “'+typed.slice(0,120)+(typed.length>120?'…':'')+'” + '+review.history_count+' önceki tur'+
        (review.shared_summary?' + eser/hafıza özeti':'')),
      element('p','Kimden kime: Sen → Meczup → '+review.model),
      element('p','Neden soruluyor: '+(previewBeforeSend.checked?'Ayarlar’da “göndermeden önce bağlamı önizle” açık.':'bu gönderim onay istiyor.')+
        ' Bu bir sohbet; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.plan_summary?
        'Onaylı plan durumu eklenecek: '+review.plan_summary.plan+
        ' · '+review.plan_summary.aşama+'/'+review.plan_summary.toplam+' denetimli aşama':
        'Onaylı plan durumları paylaşılmayacak.'),
      element('p',review.cost),details,sendNow,cancel);
    preview.hidden=false;
  }
  const edit=()=>{
    meczupChatDraft=message.value;
    Object.assign(meczupChatSettings, {
      mode:mode.value, model:model.value, shared:shared.checked
    });
    clearReview();
  };
  for(const e of [message,mode,model,shared])
    e.addEventListener('input',edit);
  mode.addEventListener('change',()=>{model.disabled=mode.value==='local';clearReview()});
  model.disabled=mode.value==='local';
  message.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)&&!event.isComposing){
      event.preventDefault();send.form.requestSubmit();
    }
  });
  // S12 (b): yalnız "Dosya ekle" ve "Gönder"; niyeti Meczup anlar (meczup_intent, 0 token).
  // M12 · L6 (K7): dosya sohbete eklenir (tablette de ayrı pencere yok). Eser elle seçilmediyse Meczup bulur:
  // bekleyen malzeme → az önce konuşulan eser → dosya adı; bulamazsa son esere sessizce koymaz, tek satırla sorar.
  // Yazma satırındaki not, dosya esere girince sohbete talimat olarak gider.
  const chatFile = studioControl('input', {type:'file', multiple:true});
  chatFile.hidden = true;
  chatFile.addEventListener('change', () => studioAction(attachBtn, async () => {
    const chosen = state.chat_context?.manual && state.chat_context?.mode === 'work' ? state.chat_context.work : '';
    const work = chosen || window.activeFocusWork || '';
    let held = false;
    for (const file of [...chatFile.files]) {
      if (!file.size || file.size > 128 * 1024 * 1024) throw new Error('Dosya 1 bayt ile 128 MB arasında olmalı.');
      const response = await sunucuyaSor(queryPath('/api/eser-dosya', {work, name:file.name, chat_attach:'1', request_id:newRequestId()}), {
        method:'POST', headers:{Authorization:'Bearer ' + token, 'Content-Type':'application/octet-stream'}, body:file});
      const result = await cevapOku(response);
      held = held || Boolean(result.held);
    }
    chatFile.value = '';
    if (!held && message.value.trim()) send.form.requestSubmit();  // not: dosyanın ardından talimat
    else await refreshChat();
  }));
  const attachBtn = studioButton('Dosya ekle', () => chatFile.click());
  simgeli(attachBtn, 'dosya');
  attachBtn.classList.add('chat-attach');
  consentDetails.classList.add('chat-settings');
  consentDetails.firstElementChild.textContent = 'Sohbet ayarları';
  // M12: telefonda ayarlar yazma satırında tek ⚙ düğmesi; açılınca satırın üstünde küçük bir katman (sohbeti itmez).
  simgeli(consentDetails.firstElementChild, 'ayar');  // L20: tablette de aynı katman

  send.form.classList.add('chat-composer');
  const entry = element('div', '', 'chat-entry-row');
  const chip = meczupContextChip(state.chat_context, send.form, entry, refreshChat);
  const voice = meczupVoiceButton(message);  // S19
  entry.append(attachBtn, ...(chip ? [chip] : []), message, ...(voice ? [voice] : []),
    consentDetails, send.action);
  send.form.append(status, preview, entry, chatFile);
  send.action.textContent = 'Gönder';
  send.action.classList.add('chat-send');
  panel.append(send.form);
  transcript.scrollTop=transcript.scrollHeight;
  // L20: pencere açılınca ya da boyu değişince son mesaj altta kalır.
  if (typeof ResizeObserver === 'function') {
    let atEnd = true;
    transcript.addEventListener('scroll', () => { atEnd = transcript.scrollHeight - transcript.scrollTop - transcript.clientHeight < 40; });
    new ResizeObserver(() => { if (atEnd) transcript.scrollTop = transcript.scrollHeight; }).observe(transcript);
  }
  if (!isPhone) {
    const last = state.turns.at(-1);
    const said = String(last?.answer || last?.message || '').replace(/[*_`#>]/g, '').replace(/\s+/g, ' ').trim();
    chatWorkspace.meczupPeek(last?.id || '', state.unresolved_requests?.length ? 'Yarım kalan' : last?.model === 'sonuc' ? 'Meczup · sonuç' : 'Meczup',
      said.slice(0, 160) || 'Sohbeti aç');
  }
  if (!forceRefresh && autoFocus) message.focus();
  meczupWatch(state.version, panel, message);
}
