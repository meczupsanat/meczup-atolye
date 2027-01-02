'use strict';
// S9 — Telefon (6h + 6k + 4 Aralık kararları). Telefonun tek yüzeyi Meczup sohbeti:
// * Altta yalnız iki sekme: "Meczup" (masadaki sohbetin aynısı — niyet kuralı, mesaj araçları, Geri al,
//   "Kaldığımız yer" çipi, eser sorusu, S27 model seçicisi; Bugün özeti ilk mesaj, odalardan gelen
//   bildirimler Meczup'un ağzından) ve "Onay N" (masadaki Bugün kartlarının aynısı, tek liste, en yenisi üstte).
// * Üstte tek satır: canlı durum + model durumu (masadaki S12 etiketleri).
// * Fazladan düğme yok; her kart kimden geldiğini söyler ("Müzik Atölyesi → Meczup"). Ayar, bağlantı, anahtar ve
//   dosya indirme ana cihazda kalır. Flow kartındaki "Klibi getir" telefondan doğrudan tablete yükler (bulut yok).

let phoneSummary = null;
let phoneSummaryBusy = false;
let phoneSummaryPending = false;
let phoneSummaryAt = 0;
let phoneApprovalsSig = '';
let phoneChatStamp = null;
const PHONE_SUMMARY_MS = 6000;

const phoneRoomName = room => (typeof roomNames !== 'undefined' && roomNames[room]) || room || '';
const phoneStamp = value => {
  if (!value) return '';
  try { return studioDate(value); } catch { return String(value).slice(0, 16).replace('T', ' '); }
};

// Bugün özeti: Meczup'un sohbetteki ilk mesajı (masadaki özetin satırları; kartlar Onay sekmesinde).
function phoneBriefTurn() {
  const brief = phoneSummary?.brief;
  if (!brief) return null;
  const card = element('article', '', 'meczup-dialogue-turn is-assistant is-brief');
  card.setAttribute('aria-label', 'Meczup’un günlük özeti');
  card.append(element('strong', 'Meczup · Bugün', 'meczup-dialogue-label'),
    element('p', (brief.greeting || 'Merhaba.') + ' Bugünün özeti:', 'meczup-dialogue-text'));
  const list = element('ul', '', 'phone-brief-lines');
  for (const line of brief.lines || []) list.append(element('li', line));
  for (const notice of brief.model_notices || []) {
    if (notice.kind === 'price_offer') continue;  // D14(c): fiyat kaydı ana cihazda karar verilir
    const item = element('li', notice.text + ' ');
    item.dataset.card = s28Notice(notice.kind);  // M23
    const action = notice.kind === 'migrated' || notice.undo ? 'undo' : 'seen';
    item.append(studioButton(action === 'undo' ? 'Geri al' : 'Tamam', async () => {
      await api('/api/model-bildirim', {id: notice.id, action});
      item.remove();
    }));
    if (notice.kind === 'character') {  // M2c: karakter önerisi — Ekle / Hayır
      item.replaceChildren(notice.text + ' ',
        studioButton('Ekle', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'add'}); item.remove(); }),
        studioButton('Hayır', async () => { await api('/api/model-bildirim', {id: notice.id, action: 'seen'}); item.remove(); }));
      list.append(item);
      continue;
    }
    // M2c: öğrenilmiş iniş satırı (M4: uygulanan otomasyon önerisi de) — Geri al yanında Tamam.
    if ((notice.kind === 'learning' || notice.kind === 'owner_action') && notice.undo) item.append(studioButton('Tamam', async () => {
      await api('/api/model-bildirim', {id: notice.id, action: 'seen'});
      item.remove();
    }));
    list.append(item);
  }
  if (brief.quiet) list.append(element('li', 'Bugün sakin: bekleyen onay, takılan ya da sıradaki iş yok.'));
  if (!list.children.length) return null;
  card.append(list);
  return card;
}

// Onay kartı: özet satırı (kimden · ne · neden), dokununca içerik ve karar düğmeleri.
function phoneApprovalCard(from, title, reason, fill, className = '', key = '') {
  const card = element('details', '', 'phone-approval' + (className ? ' ' + className : ''));
  if (key) card.dataset.phoneCard = key;
  // M23: S28 kart adı (masadaki aynı kartla aynı ad)
  card.dataset.card = className === 'owner-action' ? 'otomasyon-onerisi' : S28_CARDS[String(key).split(':')[0]] || 'telefon-onayi';
  const summary = element('summary');
  summary.append(element('span', from, 'flow-card-from'), element('strong', title, 'phone-approval-title'));
  if (reason) summary.append(element('span', reason, 'phone-approval-reason'));
  card.append(summary);
  let filled = false;
  card.addEventListener('toggle', () => {
    if (!card.open || filled) return;
    filled = true;
    const body = element('div', '', 'phone-approval-body');
    fill(body);
    // L14 (Ö17): başlıkta yazan soru gövdede ikinci kez yazılmaz.
    const same = text => String(text || '').replace(/\s+/g, ' ').trim().toLocaleLowerCase('tr');
    for (const p of body.querySelectorAll('.phone-approval-text'))
      if (same(p.textContent) === same(title)) p.remove();
    card.append(body);
    // Karar düğmeleri görünsün: açılan kart ekranın altında kaldıysa düğmelere kadar kaydırılır.
    const actions = body.querySelector('.flow-card-actions') || body;
    requestAnimationFrame(() => actions.scrollIntoView({block: 'nearest'}));
  });
  return card;
}

const phoneRow = (...buttons) => {
  const row = element('div', '', 'flow-card-actions');
  row.append(...buttons);
  return row;
};

async function phoneDecide(path, body, message) {
  const result = await api(path, body);
  if (message) notify(message);
  await refreshUnifiedPhoneView(true);
  refresh();
  return result;
}

function phoneRevision(body, send) {
  // "Düzelt": not yazılınca gider (ayrı ekran yok).
  if (body.querySelector('.phone-revision')) { body.querySelector('.phone-revision textarea').focus(); return; }
  const box = element('div', '', 'phone-revision');
  const note = studioControl('textarea', {rows: 3, maxLength: 1000, placeholder: 'Ne değişsin?'});
  note.setAttribute('aria-label', 'Düzeltme notu');
  box.append(note, studioButton('Düzeltmeyi gönder', async () => {
    if (!note.value.trim()) throw new Error('Ne değişsin, yaz.');
    await send(note.value.trim());
  }));
  body.append(box);
  note.focus();
}

function phoneApprovalItems(data) {
  const items = [];
  const add = (when, node) => items.push({when: String(when || ''), node});
  const again = () => refreshUnifiedPhoneView(true);

  for (const ch of data.hierarchy_approvals || []) {
    const direct = ch.meczup_cc && ch.supervisor !== 'Meczup';
    const from = direct ? phoneRoomName(ch.supervisor) + ' → Meczup' : 'Meczup';
    const reason = (direct ? 'Doğrudan oda teslimi' : 'Son onay paketi') +
      (ch.meczup_read?.line ? ' · ' + ch.meczup_read.line : '');
    add(ch.updated, phoneApprovalCard(from, [ch.work_title, ch.title].filter(Boolean).join(' · '), reason, body => {
      if (ch.room_plan?.line) body.append(element('p', ch.room_plan.line, 'sub'));
      const summary = String(ch.final_summary || ch.owner_package?.meczup_note || '').trim();
      if (summary) body.append(element('p', summary.slice(0, 1600), 'phone-approval-text'));
      body.append(phoneRow(
        studioButton('Onayla', () => phoneDecide('/api/telefon-karar',
          {kind: 'hierarchy', work: ch.work, chain: ch.id, decision: 'approve', confirmed: true}, 'Onay paketi kabul edildi.')),
        studioButton('Düzelt', () => phoneRevision(body, feedback => phoneDecide('/api/telefon-karar',
          {kind: 'hierarchy', work: ch.work, chain: ch.id, decision: 'revise', feedback, request_id: newRequestId()},
          'Düzeltme Meczup üzerinden ilgili odaya iletildi.')))));
    }, 'is-package', 'paket:' + ch.id));
  }

  // M15: sohbette sorulan ve cevap bekleyen işler ("İş olarak başlatayım mı?" / "Hangi eser için?").
  // Sohbette cevaplanırsa buradan, burada cevaplanırsa sohbetten kalkar (aynı kayıt).
  for (const q of data.owner_questions || []) {
    add(q.created, phoneApprovalCard(q.from + ' → Sen', q.title, q.question + ' · ' + q.when, body => {
      body.append(element('p', q.goal || q.title, 'phone-approval-text'));
      if (q.work_title) body.append(element('p', 'Eser: ' + q.work_title, 'sub'));
      const row = element('div', '', 'flow-card-actions');
      row.append(...todayOfferActions({kind: 'chat_offer', id: q.id, work: q.work, choice: q.choice}, body,
        async () => { await refreshUnifiedPhoneView(true); refresh(); }));
      body.append(row);
    }, 'is-question', 'soru:' + q.id));
  }

  // M18: ajanın sahipten istediği malzeme/onay ve Meczup'un oda önerisi (sohbette cevaplanırsa buradan kalkar).
  for (const n of data.owner_needs || []) {
    add(n.created, phoneApprovalCard(n.from + ' → Sen', n.title, n.question + ' · ' + n.goal, body => {
      if (n.work_title) body.append(element('p', 'Eser: ' + n.work_title, 'sub'));
      const row = element('div', '', 'flow-card-actions');
      row.append(...todayOwnerActions({kind: 'owner_need', id: n.id, apply_label: n.apply_label, needs_answer: n.needs_answer,
        optional_answer: n.optional_answer, need_kind: n.need_kind, tablet_only: n.tablet_only},
        async () => { await refreshUnifiedPhoneView(true); refresh(); }));
      body.append(row);
    }, 'is-question', 'ihtiyac:' + n.id));
  }

  // Duran iş (kendiliğinden yeniden denenmeyecek): neden + Yeniden dene / Geri al.
  for (const st of data.stopped_decisions || []) {
    add(st.created, phoneApprovalCard('Meczup', [st.work_title, st.title].filter(Boolean).join(' · '),
      'Durdu · ' + (st.reason || 'nedeni kaydedilmedi'), body => {
        body.append(phoneRow(
          studioButton('Yeniden dene', () => phoneDecide('/api/hiyerarsi-islem', {action: 'stopped_retry', run: st.id}, 'İş yeniden denenecek.')),
          studioButton('Geri al', () => phoneDecide('/api/hiyerarsi-islem', {action: 'chain_undo', run: st.id}))));
      }, 'is-stopped', 'durdu:' + st.id));
  }

  for (const item of data.team_deliveries || []) {
    add(item.created, phoneApprovalCard(phoneRoomName(item.room) + (item.agent ? ' (' + item.agent + ')' : '') + ' → Meczup',
      [item.work_title, item.title].filter(Boolean).join(' · '), 'Ekip teslimi · v' + item.version, body => {
        body.append(element('p', 'Dosyaları ve denetim bulgularını inceleyip sürümü onaylarsın ya da düzeltme istersin.', 'sub'),
          phoneRow(studioButton('Teslim v' + item.version + ' incele', () => showPhoneTeamDelivery(item.id, item.version))));
      }, '', 'teslim:' + item.id + ':' + item.version));
  }

  for (const pub of data.publications || []) {
    const mode = (typeof publicationModes !== 'undefined' && publicationModes[pub.mode]) || pub.mode;
    add(pub.created || pub.due, phoneApprovalCard('Sosyal Medya → Meczup', pub.title,
      'Yayın onayı · ' + pub.platform + ' · ' + phoneStamp(pub.due), body => {
        if (pub.mode !== 'test') body.append(element('p', mode, 'sub'));
        body.append(element('p', pub.body || '', 'phone-approval-text'));
        const check = studioControl('input', {type: 'checkbox'});
        const label = element('label', '', 'phone-check');
        label.append(check, document.createTextNode(' Hesabı, içeriği ve saati kontrol ettim.'));
        const approve = studioButton('Onayla', () => phoneDecide('/api/yayin-karar',
          {id: pub.id, action: 'approve', confirmed: true}, 'Yayın onaylandı.'));
        approve.disabled = true;
        check.addEventListener('change', () => { approve.disabled = !check.checked; });
        // L14 (Ö17): kontrol kutusu karar düğmeleriyle aynı (ekranda kalan) satırda.
        const decide = phoneRow(approve,
          studioButton('İptal et', () => phoneDecide('/api/yayin-karar', {id: pub.id, action: 'cancel'}, 'Yayın iptal edildi.')));
        decide.prepend(label);
        body.append(decide);
      }, '', 'yayin:' + pub.id));
  }

  // Odalardan gelen kartlar: masadaki Bugün bileşenlerinin aynısı (Suno, müzik odası, Flow).
  const brief = data.brief || {};
  for (const job of brief.suno || []) add(job.updated, sunoCard(job, again, {showWork: true}));
  for (const op of brief.music || []) add(op.updated, musicOpCard(op, again, {showWork: true}));
  const flow = brief.flow || {};
  for (const request of flow.requests || []) add(request.updated || request.created, flowRequestCard(request, again, {showWork: true}));
  for (const item of flow.unmatched || []) add(item.created, flowUnmatchedLine(item, again));
  for (const item of flow.sound || []) add(item.updated, flowSoundLine(item, again));
  if (flow.offer) add('', flowOfferCard(flow.offer, again));
  if (flow.brake) add('', flowBrakeLine(again));
  if (brief.finance && typeof financeCard === 'function') add(brief.finance.updated, financeCard(brief.finance, again, {phone: true}));

  for (const post of data.character_posts || []) {
    add(post.created, phoneApprovalCard('Sosyal Medya → Meczup',
      'Paylaşım · ' + post.platforms.join(', ') + ' · ' + post.title,
      post.owner_reason || 'Paylaşım onayı', body => {
        const metinler = paylasimMetinleri(post);
        if (post.why) body.append(element('p', post.why, 'phone-approval-text'));
        body.append(metinler.box, phoneRow(
          studioButton('Onayla', () => phoneDecide('/api/telefon-karar', {kind: 'character_post', id: post.id, decision: 'approve', ...metinler.karar()}, 'Paylaşım onaylandı.')),
          studioButton('Reddet', () => phoneDecide('/api/telefon-karar', {kind: 'character_post', id: post.id, decision: 'reject'}))));
      }, '', 'paylasim:' + post.id));
  }

  for (const c of data.comments || []) {
    add(c.created, phoneApprovalCard('Sosyal Medya → Meczup',
      'Yorum · ' + (SOCIAL_PROVIDER_LABELS[c.platform] || c.platform) + ' · ' + (c.author || 'İzleyici'),
      c.owner_reason || 'Yanıt onayı', body => {
        const reply = studioControl('textarea', {rows: 3, maxLength: 600, value: c.draft_reply || ''});
        reply.setAttribute('aria-label', 'Yanıt');
        body.append(element('p', c.body, 'phone-approval-text'), reply, phoneRow(
          studioButton('Yanıtla', () => phoneDecide('/api/telefon-karar',
            {kind: 'comment', id: c.id, decision: 'approve', reply_text: reply.value.trim(), send_live: true}, 'Yorum yanıtı onaylandı.')),
          studioButton('Kapat', () => phoneDecide('/api/telefon-karar', {kind: 'comment', id: c.id, decision: 'dismiss'}))));
      }, '', 'yorum:' + c.id));
  }

  for (const pitch of data.research_pitches || []) {
    add(pitch.created, phoneApprovalCard(phoneRoomName(pitch.room) + (pitch.agent ? ' (' + pitch.agent + ')' : '') + ' → Meczup',
      'Araştırma önerisi · ' + pitch.title, pitch.work ? 'Başlarsa oda çalışmaya başlar' : 'Başlarsa yeni bir araştırma eseri açılır, oda orada çalışır', body => {
        body.append(element('p', pitch.commentary || '', 'phone-approval-text'), element('p', 'Kaynak: ' + (pitch.source_says || ''), 'sub'), phoneRow(
          studioButton('Onayla ve başlat', () => phoneDecide('/api/telefon-karar',
            {kind: 'research_pitch', id: pitch.id, decision: 'approved', launch_chain: true}, 'Araştırma başladı.')),
          studioButton('Ertele', () => phoneDecide('/api/telefon-karar', {kind: 'research_pitch', id: pitch.id, decision: 'deferred'})),
          studioButton('Reddet', () => phoneDecide('/api/telefon-karar', {kind: 'research_pitch', id: pitch.id, decision: 'rejected'}))));
      }, '', 'arastirma:' + pitch.id));
  }

  for (const sug of data.specialist_suggestions || []) {
    add(sug.created, phoneApprovalCard('Meczup', 'Yeni uzman önerisi · ' + sug.suggested_agent,
      '“' + sug.domain + '” alanı ' + sug.count + ' kez uzman boşluğuna düştü', body => {
        body.append(phoneRow(
          studioButton('Onayla', () => phoneDecide('/api/telefon-karar', {kind: 'specialist_suggestion', id: sug.id, decision: 'approved'}, 'Uzman eklendi.')),
          studioButton('Kapat', () => phoneDecide('/api/telefon-karar', {kind: 'specialist_suggestion', id: sug.id, decision: 'dismissed'}))));
      }, '', 'uzman:' + sug.id));
  }

  for (const cand of data.skill_growth_candidates || []) {
    add(cand.created, phoneApprovalCard((cand.agent || 'Ajan') + ' → Meczup', 'Beceri gelişimi · ' + cand.skill_name,
      'Ajan bir beceri öneriyor', body => {
        body.append(element('p', cand.description || '', 'phone-approval-text'), phoneRow(
          studioButton('Onayla', () => phoneDecide('/api/telefon-karar', {kind: 'skill_growth', id: cand.id, decision: 'approved'}, 'Beceri onaylandı.')),
          studioButton('Reddet', () => phoneDecide('/api/telefon-karar', {kind: 'skill_growth', id: cand.id, decision: 'rejected'}))));
      }, '', 'beceri:' + cand.id));
  }

  // M4: otomasyon önerileri (güven ver, onayı kaldır, Meczup yapsın) — masadaki Bugün satırıyla aynı kaynak.
  for (const a of data.owner_actions || []) {
    add(a.created, phoneApprovalCard(a.from || 'Meczup', a.title, a.remedy.startsWith('hesap_') ? 'Hesap ayarı' : 'Otomasyon önerisi', body => {
      body.append(element('p', a.detail || '', a.remedy.startsWith('hesap_') ? 'sub hesap-metni' : 'sub'), phoneRow(
        studioButton(a.apply_label || 'Uygula', async () => {
          if (a.remedy === 'hesap_metni') await hesapMetniKopyala(a.detail);
          return phoneDecide('/api/telefon-karar', {kind: 'owner_action', id: a.key, decision: 'apply'},
            a.remedy === 'hesap_metni' ? 'Metin kopyalandı; profilini açıp yapıştır.' : 'Uygulandı; Bugün’de tek dokunuşla geri alabilirsin.');
        }),
        studioButton('Hayır', () => phoneDecide('/api/telefon-karar', {kind: 'owner_action', id: a.key, decision: 'decline'}))));
    }, 'owner-action', a.key));
  }
  // Tek liste, en yenisi üstte (zamanı olmayan kart sona).
  items.sort((a, b) => (b.when > a.when) - (b.when < a.when));
  return items.map(item => item.node);
}

function paintPhoneStatus(data) {
  const live = data.live || {};
  const model = data.model || {};
  const liveNode = byId('phone-live');
  const modelNode = byId('phone-model');
  if (liveNode) {
    liveNode.textContent = live.label || 'Sakin';
    liveNode.classList.toggle('is-busy', Boolean(live.busy));
  }
  if (modelNode) {
    modelNode.textContent = model.label || '';
    modelNode.dataset.level = model.level || '';
  }
  const total = Number(data.status?.pending_total || 0);  // L7 (K3): sunucunun tek sayısı (ajan işleri dahil)
  const count = byId('phone-count');
  if (count) count.textContent = String(total);
  const tab = document.querySelector('[data-phone-tab="approvals"]');
  if (tab) tab.setAttribute('aria-label', 'Onay · ' + total + ' bekliyor');
  phoneTitle(total);
  phoneKnownKeys = new Set([...phoneKnownKeys, ...(data.decision_keys || [])]);
}

// M15: telefonda sekme başlığında bekleyen sayı; sayfa arka plandayken dakikada bir hafif yoklama ve
// (güvenli bağlantıda, izin verildiyse) tarayıcı bildirimi. Bilgi amaçlı haber bildirim olmaz.
const PHONE_BASE_TITLE = document.title || 'Meczup Atölye';
let phoneKnownKeys = new Set();
function phoneTitle(total) {
  document.title = (total > 0 ? '(' + total + ') ' : '') + PHONE_BASE_TITLE;
}
const phoneCanNotify = () => isPhone && window.isSecureContext && typeof window.Notification === 'function';
function phoneNoticeOffer() {
  if (!phoneCanNotify() || Notification.permission !== 'default') return null;
  // Tarayıcı izni yalnız dokunuşla istenebilir: Onay listesinin başında tek satır, karar verilince kalkar.
  const line = element('p', 'Sayfa arka plandayken kararını bekleyen yeni bir şey olunca haber vereyim mi? ', 'phone-notice-offer');
  line.id = 'phone-notice-offer';
  line.append(studioButton('Bildirimleri aç', async () => {
    await Notification.requestPermission();
    line.remove();
  }));
  return line;
}
async function phoneBackgroundPoll() {
  if (!isPhone || !connected || !token || !document.hidden) return;
  try {
    const data = await api('/api/sahip-bekleyen');
    phoneTitle(Number(data.count || 0));
    const fresh = (data.keys || []).filter(key => !phoneKnownKeys.has(key));
    for (const key of data.keys || []) phoneKnownKeys.add(key);
    if (!fresh.length || !phoneCanNotify() || Notification.permission !== 'granted') return;
    const note = new Notification('Kararını bekleyen ' + (data.count > 1 ? data.count + ' şey var' : 'bir şey var'),
      {body: data.first || '', tag: 'meczup-kararlar', renotify: true});
    note.onclick = () => { window.focus(); setPhoneTab('approvals'); note.close(); };
  } catch (_error) {
    // Bağlantı yoksa sessiz; görünür olunca normal yenileme sürer.
  }
}
if (isPhone) setInterval(phoneBackgroundPoll, 60000);

// atolye.js her yenilemede çağırır; telefon özeti en çok 6 sn'de bir çekilir (force: hemen).
async function refreshUnifiedPhoneView(force = false) {
  if (!isPhone || !connected) return;
  if (phoneSummaryBusy) { phoneSummaryPending = phoneSummaryPending || force; return; }
  if (!force && Date.now() - phoneSummaryAt < PHONE_SUMMARY_MS) return;
  const host = byId('phone-unified-host');
  if (!host) return;
  phoneSummaryBusy = true;
  phoneSummaryPending = false;
  try {
    const data = await api('/api/telefon-ozet');
    phoneSummaryAt = Date.now();
    phoneSummary = data;
    paintPhoneStatus(data);
    const sig = JSON.stringify([data.hierarchy_approvals?.map(c => [c.id, c.updated, c.meczup_read?.line]),
      data.team_deliveries, data.publications, data.brief?.suno, data.brief?.music, data.brief?.flow, data.brief?.finance?.id,
      data.character_posts, data.comments, data.research_pitches, data.specialist_suggestions,
      data.skill_growth_candidates, data.owner_actions, data.owner_questions, data.stopped_decisions]);
    if (force || (sig !== phoneApprovalsSig && !host.contains(document.activeElement))) {
      phoneApprovalsSig = sig;
      // Arka plan yenilemesi açık kartı kapatmaz.
      const opened = new Set([...host.querySelectorAll('details[data-phone-card][open]')].map(node => node.dataset.phoneCard));
      const cards = phoneApprovalItems(data);
      for (const card of cards) if (card.dataset?.phoneCard && opened.has(card.dataset.phoneCard)) card.open = true;
      const offer = phoneNoticeOffer();
      host.replaceChildren(...(offer ? [offer] : []), ...(cards.length ? cards :
        [element('p', 'Onayını bekleyen bir şey yok. Odalardan gelen her karar burada ve Meczup sohbetinde görünür.', 'phone-empty')]));
    }
    // Meczup sohbeti: ilk açılışta ve yeni tur/bildirim gelince (yazarken bölünmez).
    const chatHost = byId('phone-chat-host');
    const typing = chatHost && chatHost.contains(document.activeElement);
    if (phoneChatStamp === null || (data.chat_last !== phoneChatStamp && !typing)) {
      phoneChatStamp = data.chat_last;
      await showMeczupChat('', true, false);
      const log = chatHost?.querySelector('.chat-transcript');
      if (log) log.scrollTop = log.scrollHeight;
    }
  } catch (_error) {
    // Bağlantı koptuğunda sessiz; atolye.js bağlantı durumunu gösterir.
  } finally {
    phoneSummaryBusy = false;
    if (phoneSummaryPending) {
      phoneSummaryPending = false;
      refreshUnifiedPhoneView(true);
    }
  }
}
