'use strict';
// GEL-006 → S12: sohbet kendiliğinden görev açmaz; yalnız 2. kişi emir kipini Meczup başlatır (6i)
// ya da sahip mesajları seçip "Talimata çevir" der (chatTools). Her iş tek dokunuşla geri alınır.
let meczupChatDraft = '';
const meczupChatSettings = {};
let meczupSavedParts = [];

// An explicit affirmative phrase opens a DRAFT, never a task or paid call.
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

function meczupTaskDraft(text) {
  const chosen = String(text || '').trim().slice(0, 4000);
  if (!chosen) throw new Error('Talimatlaştırılacak metni veya cümleyi seç.');
  // No /api/gorev call here. Existing task form remains the approval gate.
  setTaskTarget('');
  byId('task-work').value = '';
  byId('title').value = chosen.split('\n')[0].slice(0, 90);
  byId('brief').value = chosen;
  byId('task-context-preview').hidden = true;
  showComposer(true);
  byId('brief').focus();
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
    box.append(element('span', 'İş olarak başlatayım mı?', 'chat-launch-text'));
    if (!launch.work && launch.choice) {
      box.append(workChoiceLine(launch.choice, start, 'chat-select-ask work-choice'));
    } else {
      box.append(studioButton('Başlat', () => start({work:launch.work || ''})));
    }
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
  const control = studioButton('🎙', () => listen());
  control.classList.add('chat-voice');
  control.setAttribute('aria-label', 'Sesle söyle');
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
      const response = await fetch('/api/ses-yazi', {method:'POST',
        headers:{Authorization:'Bearer ' + token, 'Content-Type':blob.type || 'audio/webm'}, body:blob});
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || 'Ses yazıya çevrilemedi.');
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

// "Kaldığımız yer" çipi (soru değil): Meczup belirsiz talimatı hangi esere bağlayacağını gösterir.
// Dokununca: son eser · başka eser · yeni eser / araştırma · serbest sohbet · Meczup seçsin.
function meczupContextChip(ctx, form, entry, refreshChat) {
  if (!ctx) return null;
  const chip = studioButton('◉ ' + ctx.chip, () => {
    const open = form.querySelector('.chat-context-menu');
    if (open) { open.remove(); chip.setAttribute('aria-expanded', 'false'); return; }
    const set = async (mode, work = '') => {
      await api('/api/hiyerarsi-islem', {action:'chat_context', mode, work, focus:window.activeFocusWork || ''});
      await refreshChat();
    };
    const menu = element('div', '', 'chat-context-menu work-choice');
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
      if (chatWorkspace.has('meczup')) await showMeczupChat('', true, false);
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

// M2: açık sohbet, değişiklik damgasına bakar (4 sn, 0 token); işin durumu ya da yeni haber gelince yeniden çizilir.
// Sahip yazarken bekler; sohbet kapalı ya da sekme gizliyken sormaz.
let meczupChatWatch = null;
function meczupWatch(version, panel, input) {
  clearInterval(meczupChatWatch);
  meczupChatWatch = null;
  if (!version) return;
  let busy = false;
  meczupChatWatch = setInterval(async () => {
    if (!panel.isConnected) { clearInterval(meczupChatWatch); meczupChatWatch = null; return; }
    if (document.hidden || busy || panel.closest('[hidden]')) return;
    if (document.activeElement === input && input.value.trim()) return;
    busy = true;
    try {
      const next = await api('/api/meczup-sohbet-surum');
      if (next.version && next.version !== version && panel.isConnected) {
        clearInterval(meczupChatWatch);
        meczupChatWatch = null;
        await showMeczupChat('', true, false);
      }
    } catch (_) {
      // bağlantı geri gelince sonraki turda yeniden denenir
    } finally {
      busy = false;
    }
  }, 4000);
}

async function showMeczupChat(seed = '', forceRefresh = false, autoFocus = true) {
  if (!forceRefresh && chatWorkspace.find('meczup', seed, autoFocus)) return;
  const panel = chatWorkspace.begin('meczup', 'Meczup', true, !forceRefresh, autoFocus);
  let state, planOptions, library;
  try {
    // S9: telefonda aynı sohbet; çok odalı plan ve eser kitaplığı ana cihazda kalır (telefon yalnız sohbeti okur).
    const loaded = await Promise.all([
      api(queryPath('/api/meczup-sohbet', {focus:window.activeFocusWork || ''})),
      isPhone ? {items:[]} : api('/api/meczup-sohbet-planlar'), isPhone ? {works:[]} : api('/api/eserler')
    ]);
    [state, {items:planOptions}, library] = loaded;
  } catch (error) {
    if (panel.isConnected) panel.append(element('p', error.message, 'studio-error'),
      studioButton('Sohbeti yeniden yükle', () => showMeczupChat(seed, true)));
    return;
  }
  if (!panel.isConnected) return;
  const transcript = element('div','', 'studio-transcript chat-transcript meczup-dialogue');
  transcript.setAttribute('role','log');
  transcript.setAttribute('aria-label','Meczup sohbet geçmişi');
  transcript.tabIndex = 0;
  const refreshChat = () => showMeczupChat('', true, false);
  const planWorks = library.works.filter(item => item.rooms.length >= 2);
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
      await refreshChat();
    },
    compile: items => api('/api/hiyerarsi-islem', {action:'chat_compile', conversation:'meczup', items}),
    // Taslak geçicidir: istenirse çalıştırmak yerine çok odalı Meczup planına aktarılır.
    draftActions: (items, draftText) => planWorks.length ? [studioButton('Plan olarak aç', async () => {
      const target = planWorks.some(item => item.id === window.activeFocusWork) ? window.activeFocusWork : planWorks[0].id;
      const previous = await api(queryPath('/api/talimat-parcalari', {work:target, conversation:'meczup'}));
      const compiled = await api('/api/meczup-talimat-derle', {
        work:target, parts:items.map(item => ({turn:item.turn, side:item.side, text:item.text})),
        expected_version:previous.version
      });
      await showMeczupPlan(draftText() || compiled.brief, {work:target, version:compiled.version});
    })] : [],
    onPartsChange: parts => { meczupSavedParts = parts.map(part => ({turn:part.turn, side:part.side, text:part.text})); }
  });

  const renderTurn = (label, content, turn, side) => {
    const card = element('article','', 'meczup-dialogue-turn ' + (side === 'message' ? 'is-user' : 'is-assistant'));
    const header=element('strong',label,'meczup-dialogue-label');
    const body=element('p',content,'meczup-dialogue-text');
    body.style.whiteSpace = 'pre-wrap';
    card.append(header, body);
    card.append(tools.message(body, {turn, side, text:content, speaker:side === 'message' ? 'Sen' : 'Meczup'}, card));
    transcript.append(card);
    return card;
  };
  // S9 (6k): telefonda Bugün özeti sohbetin ilk mesajıdır (Meczup'un ağzından; kartlar Onay sekmesinde).
  const phoneBrief = isPhone && typeof phoneBriefTurn === 'function' ? phoneBriefTurn() : null;
  if (phoneBrief) transcript.append(phoneBrief);
  // S12 (a): boş sohbet yer kaplamaz; çerçeve yalnız yazma satırı kadar kalır.
  transcript.hidden = !state.turns.length && !phoneBrief;
  panel.closest('.chat-frame')?.classList.toggle('is-empty', !state.turns.length && !phoneBrief);
  for (const turn of state.turns) {
    // Silsileyle haber: oda → Meczup → sen. Sahip mesajı yok; yalnız Meczup konuşur.
    if (turn.mode === 'bildirim') { renderTurn('Meczup · bildirim', turn.answer, turn.id, 'answer').classList.add('is-notice'); continue; }
    renderTurn('Sen',turn.message,turn.id,'message');
    const answer = renderTurn('Meczup'+(turn.mode==='local'&&!turn.launch?' · yerel kayıt':''),turn.answer,turn.id,'answer');
    if (turn.launch) answer.append(meczupLaunchCard(turn.id, turn.launch, library.works, refreshChat));
  }
  panel.append(transcript);
  syncAskFirst(state.intent_state);
  if (state.intent_state?.suggestion) panel.append(meczupSuggestionLine(state.intent_state.suggestion));
  panel.append(tools.draft, tools.strip);
  if (meczupSavedParts.length) tools.setParts(meczupSavedParts);
  const checkRequest=async requestId=>{
    const result=await api(queryPath('/api/meczup-sohbet-durum',{request_id:requestId}));
    if(result.status==='done') {
      notify('Önceki Meczup yanıtı kayıtlı. Sohbet yeniden gösteriliyor.');
      await showMeczupChat('', true);
    } else if(result.status==='pending') {
      notify('İstek hâlâ işleniyor. Aynı ücretli istek yeniden başlatılmadı.');
    } else if(result.status==='uncertain') {
      notify('İstek sonucu belirsiz. Yeniden ücretlendirme otomatik yapılmayacak.',true);
    } else {
      notify(result.message||'Sohbet isteği bulunamadı.',true);
    }
  };
  if (state.unresolved_requests?.length) {
    const pending=element('details');
    pending.append(element('summary','Yarım kalan / sonucu belirsiz Meczup istekleri · '+
      state.unresolved_requests.length));
    for(const row of state.unresolved_requests) {
      const item=element('div','','studio-record');
      item.append(element('p',(row.state==='pending'?'İşleniyor':'Sonucu belirsiz')+
        ' · '+row.request_id.slice(-8)+' · '+row.created),
        studioButton('Bu isteğin durumunu kontrol et',()=>checkRequest(row.request_id)));
      pending.append(item);
    }
    panel.append(pending);
  }

  const mode=studioSelect([...(state.gemini?[['gemini','Gemini · gerçek serbest sohbet']]:[]),
    ...((state.gateway_models||[]).some(m=>m.connected)?[['gateway','Diğer bağlı model']]:[]),
    ['local','Yerel kayıt · yapay zekâ yanıtı yok']]);
  const model=studioSelect([]);
  const preferredPro = meczupChatSettings.model || state.default_model || '';
  if (state.gemini) fillGeminiPicker(model,state.models,state.priced_models,preferredPro);
  // S27: "Otomatik" = sohbet ücretsiz (Hydrogen), iş anları Pro. Elle seçilen model bu sohbete ve buradan
  // başlayan yeni işin Meczup adımlarına geçer; sayfa yenilenince Otomatik'e döner (bellekte tutulur).
  const fillChatModel=()=>{
    if(mode.value==='gateway')model.replaceChildren(...(state.gateway_models||[]).filter(m=>m.connected&&m.enabled).map(m=>new Option(m.provider+' · '+m.model,m.id)));
    else if(state.gemini){
      fillGeminiPicker(model,state.models,state.priced_models,meczupChatSettings.model || '');
      const auto=new Option('Otomatik · sohbet ücretsiz, iş Pro','auto');
      model.prepend(auto);
      if(!meczupChatSettings.model||meczupChatSettings.model==='auto')model.value='auto';
    }
    else model.replaceChildren();
    showModelCost();
  };
  const modelCost=element('p','','chat-model-cost');
  const usd=micros=>(micros/1000000).toLocaleString('tr-TR',{maximumFractionDigits:2});
  function showModelCost(){
    if(mode.value!=='gemini'){modelCost.textContent='';return}
    const budget=state.budget&&state.budget.cap_usd?' · bu ay '+Number(state.budget.spent_usd||0).toLocaleString('tr-TR',{maximumFractionDigits:2})+' $ / '+state.budget.cap_usd+' $':'';
    if(model.value==='auto'){
      const auto=state.auto_models||{};
      modelCost.textContent='Sohbet '+(auto.chat||'Hydrogen')+' (ücretsiz katman) · iş anları '+(auto.work||'Pro')+budget;
      return;
    }
    const chosen=(state.models||{})[model.value]||model.value;
    const micros=(state.chat_costs||{})[chosen];
    modelCost.textContent=chosen+(typeof micros==='number'?' · mesaj başı ~'+usd(micros)+' $':'')+' · bu sohbetten başlayan işlerde de'+budget;
  }
  model.addEventListener('change',showModelCost);
  if ([...mode.options].some(option => option.value === meczupChatSettings.mode)) mode.value = meczupChatSettings.mode;
  mode.addEventListener('change',fillChatModel);fillChatModel();
  if (meczupChatSettings.model && [...model.options].some(option => option.value === meczupChatSettings.model)) model.value = meczupChatSettings.model;
  const shared=studioControl('input',{type:'checkbox',checked:meczupChatSettings.shared ?? true});
  const previewBeforeSend=studioControl('input',{type:'checkbox',checked:meczupChatSettings.previewBeforeSend ?? false});
  const includePlan=studioControl('input',{type:'checkbox',checked:false});
  const planPicker=studioSelect(planOptions.map(item=>
    [item.plan,item.work_title+' · '+item.title]));
  const chosenPlan=()=>planOptions.find(item=>item.plan===planPicker.value);
  const message=studioControl('textarea',{rows:2,maxLength:4000,required:true,
    value:seed || meczupChatDraft,placeholder:isPhone?'Meczup’la konuş veya bir iş ver…':'Meczup’la konuş veya bir iş ver… (Ctrl+Enter ile gönder)'});
  message.setAttribute('aria-label','Meczup’a sohbet mesajı');
  message.dataset.chatInput = 'true';
  const consentDetails=element('details');
  consentDetails.append(element('summary','Model ve paylaşılacak bağlam ayarları'));
  const shareLabel=element('label');
  shareLabel.append(shared,document.createTextNode(' Mevcut eser, güncel karar ve görev özetimi de dahil et'));
  const previewLabel=element('label');
  previewLabel.append(previewBeforeSend,document.createTextNode(' Göndermeden önce bağlamı ayrı önizle'));
  consentDetails.append(studioField('Sohbet kipi',mode),
    studioField('Model',model),modelCost,shareLabel,previewLabel);
  if(planOptions.length) {
    const planLabel=element('label');
    planLabel.append(includePlan,document.createTextNode(
      ' Seçtiğim planın yalnızca güncel durumunu (oda/ajan/teslim onayı) bu sohbete ekle'));
    const localReport=element('section','','studio-record');
    const viewStatus=studioButton('Seçili planın durumunu önce yerelde göster',async()=>{
      const selected=chosenPlan();
      if(!selected)throw new Error('Önce onaylı Meczup planını seç.');
      const report=await api(queryPath('/api/meczup-plan-rapor',
        {work:selected.work,plan:selected.plan}));
      localReport.replaceChildren(
        element('strong',report.title+' · '+report.state),
        element('p',report.completed+' / '+report.total+' aşama bağımsız denetimle onaylandı.'),
        element('p','Sıradaki karar: '+report.next_action),
        element('p','Bu yerel kontrol Gemini kredisi harcamaz; dosya/ses/video içeriğini analiz etmez.'));
      for(const stage of report.stages)
        localReport.append(element('p',(stage.index+1)+'. '+stage.room+
          ' → '+stage.agent+' · '+stage.state+
          (stage.version?' · teslim v'+stage.version:'')+
          (stage.review?' · denetim: '+stage.review.verdict:'')));
    });
    consentDetails.append(studioField('Sohbette konuşmak istediğin onaylı plan',planPicker),
      planLabel,viewStatus,localReport);
  }
  const preview=element('section','', 'chat-review');
  preview.hidden=true;
  const status=element('p','', 'chat-status');status.setAttribute('role','status');
  const refresh=async submitted=>{
    if (meczupChatDraft === submitted) meczupChatDraft='';
    if (chatWorkspace.has('meczup')) await showMeczupChat('', true, false);
  };
  let reviewVersion=0;
  const clearReview=()=>{reviewVersion++;preview.hidden=true;preview.replaceChildren()};
  const send=studioForm('Meczup’a sohbet mesajı gönder',async()=>{
    const typed=message.value.trim();
    if(!typed)return;
    if (!isPhone && meczupExplicitTaskCommand(typed)) {
      meczupTaskDraft(meczupConversationTaskDraft(state.turns));
      notify('Düzenlenebilir talimat taslağı açıldı.');
      return;
    }
    meczupChatDraft=typed;
    const chosen=chosenPlan();
    if(includePlan.checked&&!chosen)
      throw new Error('Sohbete eklenecek onaylı Meczup planını seç.');
    const payload={mode:mode.value,model:model.value,message:typed,
      include_shared:shared.checked,include_plan_status:includePlan.checked,
      ...(includePlan.checked?{plan_work:chosen.work,plan_id:chosen.plan}:{}),
      auto_intent:true, work:window.activeFocusWork||'',
      request_id:newRequestId()};
    if(payload.mode==='local'){
      status.textContent='Yerel mesaj kaydediliyor…';
      try {await api('/api/meczup-sohbet',payload);await refresh(typed)}
      finally {status.textContent=''}
      return;
    }
    if(!payload.model)throw new Error('Kullanılabilir bağlı bir model seç.');
    const version=++reviewVersion;
    // K4 Layer 1: Direct natural chat for Gemini without HMAC preview ceremony unless user explicitly enables preview
    if(payload.mode==='gemini' && !previewBeforeSend.checked && state.k4_direct_enabled !== false){
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,k4_direct:true});await refresh(typed)}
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
      try{await api('/api/meczup-sohbet',{...payload,mode:'local',request_id:newRequestId()});await refresh(typed)}
      finally{status.textContent=''}
      return;
    }
    const details=element('details');
    details.append(element('summary','Modele gidecek bağlamı ve konuşma geçmişini oku'),
      element('pre',review.prompt,'studio-preview'));
    const sendNow=studioButton('Bu içeriği modele gönder',async()=>{
      sendNow.disabled=true;
      status.textContent='Meczup yanıtlıyor…';
      try{await api('/api/meczup-sohbet',{...payload,approval:review.approval,consent:true});await refresh(typed)}
      finally{status.textContent='';sendNow.disabled=false}
    });
    const check=studioButton('Bu gönderimin durumunu kontrol et',()=>checkRequest(payload.request_id));
    const cancel=studioButton('Sohbete dön',()=>{clearReview();message.focus()});
    preview.replaceChildren(element('strong','Bu bir SOHBET; görev veya talimat oluşturulmaz.'),
      element('p',review.model+' · '+review.history_count+' önceki tur · '+
        (review.shared_summary?'Ortak eser/hafıza özeti dahil':'Ortak çalışma kayıtları dahil değil')),
      element('p',review.plan_summary?
        'Onaylı plan durumu eklenecek: '+review.plan_summary.plan+
        ' · '+review.plan_summary.aşama+'/'+review.plan_summary.toplam+' denetimli aşama':
        'Onaylı plan durumları paylaşılmayacak.'),
      element('p',review.cost),details,sendNow,check,cancel);
    preview.hidden=false;
  });
  const edit=()=>{
    meczupChatDraft=message.value;
    Object.assign(meczupChatSettings, {
      mode:mode.value, model:model.value, shared:shared.checked, previewBeforeSend:previewBeforeSend.checked
    });
    clearReview();
  };
  for(const e of [message,mode,model,shared,previewBeforeSend,includePlan,planPicker])
    e.addEventListener('input',edit);
  mode.addEventListener('change',()=>{model.disabled=mode.value==='local';clearReview()});
  model.disabled=mode.value==='local';
  message.addEventListener('keydown',event=>{
    if(event.key==='Enter'&&(event.ctrlKey||event.metaKey)&&!event.isComposing){
      event.preventDefault();send.form.requestSubmit();
    }
  });
  // S12 (b): yalnız "Dosya ekle" ve "Gönder"; niyeti Meczup anlar (meczup_intent, 0 token).
  const attachBtn = studioButton('Dosya ekle', () => byId('bottom-file')?.click());
  attachBtn.classList.add('chat-attach');
  consentDetails.classList.add('chat-settings');
  consentDetails.firstElementChild.textContent = 'Sohbet ayarları';

  send.form.classList.add('chat-composer');
  const entry = element('div', '', 'chat-entry-row');
  const chip = meczupContextChip(state.chat_context, send.form, entry, refreshChat);
  // S9: telefonda "Dosya ekle" yok (dosya ana cihazda eklenir; Flow klibi Onay'daki karttan gelir).
  const voice = meczupVoiceButton(message);  // S19
  entry.append(...(isPhone ? [] : [attachBtn]), ...(chip ? [chip] : []), message, ...(voice ? [voice] : []), send.action);
  send.form.append(status, preview, entry, consentDetails);
  send.action.textContent = 'Gönder';
  send.action.classList.add('chat-send');
  panel.append(send.form);
  transcript.scrollTop=transcript.scrollHeight;
  if (!forceRefresh && autoFocus) message.focus();
  meczupWatch(state.version, panel, message);
}
