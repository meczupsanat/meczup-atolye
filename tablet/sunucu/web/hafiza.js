'use strict';
// S5 + S6: four-layer memory panel (decisions, agenda, weekly digest, starting memory).
// S23 single decision concept (legacy notes, room-chat decisions) · S24 series links.

const MEMORY_API = '/api/hafiza-katmanlari';

function memorySeedCard(seed, reload) {
  const card = element('article', '', 'studio-record memory-seed');
  card.append(element('h3', 'Başlangıç hafızası · ' + seed.items.length + ' karar'),
              element('p', seed.notice, 'sub'));
  const list = element('ul', '', 'memory-seed-list');
  const boxes = [];
  for (const item of seed.items) {
    const row = element('li');
    const box = studioControl('input', {type: 'checkbox', checked: true});
    box.dataset.seed = String(item.seed_no);
    boxes.push(box);
    const label = element('label');
    label.append(box, element('strong', ' ' + item.title + ' '), element('span', '· ' + item.scope_label, 'sub'));
    row.append(label, element('p', item.note, 'sub'));
    list.append(row);
  }
  const load = studioButton('Seçilenleri onaylı karar olarak yükle', async () => {
    const exclude = boxes.filter(b => !b.checked).map(b => Number(b.dataset.seed));
    const result = await api(MEMORY_API, {action: 'seed_load', confirmed: true, exclude});
    notify(result.seed.loaded_now + ' karar yüklendi. Her biri tek dokunuşla geri alınabilir.');
    byId('memory-seed-strip')?.remove();
    reload();
  });
  const decline = studioButton('Yükleme, boş başla', async () => {
    if (!await askInline('Başlangıç hafızası yüklenmesin mi? Bu seçim kalıcıdır; kararları sonra elle ekleyebilirsin.',
      decline, 'Boş başla', 'Vazgeç')) return;  // M8: sayfa içi onay
    await api(MEMORY_API, {action: 'seed_decline'});
    byId('memory-seed-strip')?.remove();
    reload();
  });
  card.append(list, element('div', '', 'studio-actions'));
  card.lastChild.append(load, decline);
  return card;
}

const MEMORY_SCOPES = [['work', 'Tek eser'], ['series', 'Seri'], ['room', 'Oda'], ['channel', 'Kanal geneli'], ['book', 'Kitap']];

// S23: one scope picker for legacy moves and room-chat decisions. A single-work
// decision is keyed by the work id, so a renamed or same-titled work never
// receives another work's decision.
function memoryScopeFields(initial = {}, ctx = {}) {
  const scope = studioSelect(MEMORY_SCOPES);
  scope.value = initial.scope_kind || (ctx.work ? 'work' : 'series');
  const key = studioControl('input', {maxLength: 160});
  const keyField = studioField('Kapsam adı', key);
  const fixed = element('p', '', 'sub memory-scope-fixed');
  const topics = studioControl('input', {maxLength: 80, placeholder: 'yayin, altyazi, kredi, gorsel'});
  topics.value = (initial.topics || []).join(', ');
  const topicsField = studioField('Konular (kanal geneli için zorunlu)', topics);
  const ownWork = () => scope.value === 'work' && Boolean(ctx.work);
  const sync = () => {
    const kind = scope.value;
    fixed.hidden = !ownWork();
    fixed.textContent = ownWork() ? 'Bu eser: ' + (ctx.workTitle || ctx.work) : '';
    keyField.hidden = ownWork() || kind === 'channel' || kind === 'book';
    topicsField.hidden = kind !== 'channel';
    if (kind === 'room' && !key.value) key.value = ctx.room || '';
    key.placeholder = kind === 'series' ? 'Seri adı, ör. Ses ve Yankı' : kind === 'room' ? 'Oda' : 'Eser adı';
  };
  if (initial.scope_key && !(initial.scope_kind === 'work' && initial.scope_key === ctx.work)) key.value = initial.scope_key;
  scope.addEventListener('change', () => { key.value = ''; sync(); });
  sync();
  return {
    nodes: [studioField('Kapsam', scope), fixed, keyField, topicsField],
    value: () => ({scope_kind: scope.value,
      scope_key: ownWork() ? ctx.work : (scope.value === 'channel' || scope.value === 'book') ? '' : key.value.trim(),
      topics: topics.value}),
  };
}

// S23: "Karar olarak kaydet" in a room chat opens a scoped decision directly.
function memoryDecisionDraft(ctx, done, initial = {}, supersedes = '') {
  const box = element('div', '', 'memory-decision-draft');
  const scope = memoryScopeFields(initial, ctx);
  const title = studioControl('input', {required: true, maxLength: 140});
  title.value = initial.title || '';
  const note = studioControl('textarea', {required: true, maxLength: 2000, rows: 4});
  note.value = String(initial.note || ctx.note || '').slice(0, 2000);
  const forbids = studioControl('input', {maxLength: 300, placeholder: 'Ör. fısıltı, gündüz'});
  forbids.value = (initial.forbids || []).join(', ');
  const created = studioForm(supersedes ? 'Düzeltilmiş kararı kaydet' : 'Kararı kaydet', async () => {
    await api(MEMORY_API, {action: 'add_decision', confirmed: true, ...scope.value(),
      title: title.value, note: note.value, forbids: forbids.value, supersedes});
    notify(supersedes ? 'Karar düzeltildi; eskisi silinmedi, geçersiz işaretlendi.'
      : 'Karar kaydedildi; yalnız kendi kapsamında çağrılır. Hafıza panelinden geri alabilirsin.');
    if (done) await done();
  });
  created.form.append(element('p', 'Karar yalnız seçtiğin kapsamda çağrılır ve tek dokunuşla geri alınabilir.', 'sub'),
    ...scope.nodes, studioField('Başlık', title), studioField('Karar', note),
    studioField('Kaçınılacak ifadeler (iş öncesi uyarı)', forbids), created.action);
  box.append(element('h3', supersedes ? 'Kararı düzelt' : 'Karar olarak kaydet'), created.form);
  queueMicrotask(() => title.focus());
  return box;
}

function memoryScopeText(decision) {
  const key = decision.scope_title || decision.scope_key;
  return decision.scope_label + (key && key !== decision.scope_label ? ' · ' + key : '');
}

// S23: one tap in a room chat saves the decision (scope, title and avoid-phrases
// derived locally); the owner can still correct or revoke it right here.
async function memoryQuickDecision(host, ctx, done) {
  const {decision} = await api(MEMORY_API, {action: 'chat_decision', work: ctx.work || '', room: ctx.room || '',
    note: ctx.note});
  const box = element('div', '', 'memory-decision-saved');
  box.append(element('h3', 'Karar kaydedildi'),
    element('p', decision.title + ' · ' + memoryScopeText(decision), 'sub'));
  if (decision.forbids.length) box.append(element('p', 'İş öncesi uyarılacak ifadeler: ' + decision.forbids.join(', '), 'sub'));
  const actions = element('div', '', 'studio-actions');
  actions.append(
    studioButton('Düzelt', () => host.replaceChildren(memoryDecisionDraft(ctx, done, decision, decision.id))),
    studioButton('Geri al', async () => {
      await api(MEMORY_API, {action: 'revoke', id: decision.id, note: 'Oda sohbetinde hemen geri alındı.'});
      notify('Karar geri alındı.');
      if (done) await done();
    }));
  box.append(actions);
  host.replaceChildren(box);
  box.scrollIntoView({block: 'nearest'});
  notify('Karar kaydedildi · ' + memoryScopeText(decision) + '. Düzeltmek ya da geri almak için hafıza bölümüne bak.');
  return decision;
}

function memoryAutomaticNotice(automatic) {
  if (!automatic) return;
  const parts = [];
  if (automatic.moved) parts.push(automatic.moved + ' eski karar notu kapsamlı karara taşındı');
  if (automatic.linked && automatic.linked.length) parts.push(automatic.linked.map(l => l.title).join(', ') +
    ' → ' + [...new Set(automatic.linked.map(l => l.series))].join(', ') + ' serisine bağlandı');
  if (parts.length) notify('Hafıza kendiliğinden güncellendi: ' + parts.join('; ') + '. Hafıza panelinden geri alabilirsin.');
  const opened = automatic.text_opened || [];
  if (opened.length) notify('Kitap kuralları sadeleşti: ' + opened.map(o => o.title).join(', ') +
    ' için yapay zekâ artık tam metni görüyor (yalnız ücretli kanaldan; ücretsiz katmana gitmez). ' +
    'Kamuya açık metinde dize sınırı sürüyor. Eser → elle yap → Kitap metni → "Eski kalkana dön" ile tek dokunuşla geri alınır.');
}

function memoryLegacyCard(items, reload) {
  const card = element('article', '', 'studio-record memory-legacy');
  card.append(element('h3', 'Kapsamı belirlenemeyen eski karar notları · ' + items.length),
    element('p', 'Eski "Karar" notları kendiliğinden kapsamlı karara taşınır. Bunların eseri ya da odası olmadığı için ' +
      'kapsamı senin seçmen gerekiyor. Eski not silinmez; bırakırsan sıradan not olarak kalır.', 'sub'));
  const list = element('ul', '', 'memory-legacy-list');
  for (const item of items) {
    const row = element('li', '', 'memory-legacy-item');
    const suggestion = item.suggestion;
    const scope = memoryScopeFields(suggestion, {work: item.work, workTitle: item.work_title, room: item.room});
    const title = studioControl('input', {maxLength: 140});
    title.value = suggestion.title;
    const note = studioControl('textarea', {maxLength: 2000, rows: 3});
    note.value = suggestion.note;
    row.append(element('p', (item.work_title ? item.work_title + ' · ' : '') + String(item.created).slice(0, 10), 'sub'),
      ...scope.nodes, studioField('Başlık', title), studioField('Karar', note));
    const actions = element('div', '', 'studio-actions');
    actions.append(
      studioButton('Kapsamlı karara taşı', async () => {
        await api(MEMORY_API, {action: 'legacy_move', memory: item.memory, confirmed: true, ...scope.value(),
          title: title.value, note: note.value});
        notify('Karar taşındı. Eski not silinmedi, "taşındı" diye işaretlendi.');
        reload();
      }),
      studioButton('Not olarak kalsın', async () => {
        await api(MEMORY_API, {action: 'legacy_keep', memory: item.memory});
        reload();
      }));
    row.append(actions);
    list.append(row);
  }
  card.append(list);
  return card;
}

// S24: series decisions reach a work only through its profile link.
function memorySeriesCard(series, reload) {
  const card = element('article', '', 'studio-record memory-series');
  card.append(element('h3', 'Seri bağları'),
    element('p', 'Seri kararları bir esere yalnız eser profilindeki seri bağıyla ulaşır.', 'sub'));
  const suggested = new Set();
  const list = element('ul', '', 'memory-series-list');
  for (const item of series.linked) {
    const row = element('li', '', 'memory-series-linked');
    row.append(element('strong', item.title + ' → ' + item.series),
      element('span', item.automatic ? ' · otomatik bağlandı' : ' · sen bağladın', 'sub'),
      studioButton('Bağı kaldır', async () => {
        await api(MEMORY_API, {action: 'series_unlink', work: item.work});
        notify(item.title + ' bağı kaldırıldı; bir daha kendiliğinden bağlanmaz.');
        reload();
      }));
    list.append(row);
  }
  for (const item of series.suggestions) {
    suggested.add(item.work);
    const row = element('li', '', 'memory-series-suggestion');
    row.append(element('strong', item.title + ' · “' + item.series + '” serisine bağlansın mı?'),
      element('p', 'Eşleşme kesin değil (birden çok seri ya da genel bir ad). Adı geçen seri kararı: ' +
        item.because.join(', '), 'sub'));
    const actions = element('div', '', 'studio-actions');
    actions.append(
      studioButton('Bağla', async () => {
        await api(MEMORY_API, {action: 'series_link', work: item.work, series: item.series, confirmed: true});
        notify(item.title + ' artık “' + item.series + '” kararlarını alıyor.');
        reload();
      }),
      studioButton('Bağlama', async () => {
        await api(MEMORY_API, {action: 'series_decline', work: item.work, series: item.series});
        reload();
      }));
    row.append(actions);
    list.append(row);
  }
  for (const work of series.unlinked.filter(w => !suggested.has(w.work))) {
    const row = element('li', '', 'memory-series-unlinked');
    row.append(element('strong', work.title), element('p', '⚠ Seri kararları bu esere ulaşmıyor.', 'memory-warning'));
    const choice = studioSelect(series.series.map(name => [name, name]));
    choice.setAttribute('aria-label', work.title + ' için seri');
    // M17-c6: adı seriyi taşıyan eser kendisi bağlanır (memory_unify.auto_link); adı geçmeyen eseri bağlamak sahibin seçimi.
    const actions = companyDetails('Elle seçenekler · seriye bağla');
    actions.append(choice, studioButton('Seriye bağla', async () => {
      await api(MEMORY_API, {action: 'series_link', work: work.work, series: choice.value, confirmed: true});
      reload();
    }));
    row.append(actions);
    list.append(row);
  }
  card.append(list);
  return card;
}

function memoryDecisionRow(item, reload) {
  const row = element('li', '', 'memory-decision memory-' + item.state);
  const shownKey = item.scope_title || item.scope_key;
  const scope = item.scope_label + (shownKey && shownKey !== item.scope_label ? ' · ' + shownKey : '') +
    (item.topics && item.topics.length ? ' (' + item.topics.join(', ') + ')' : '');
  const origin = {legacy: ' · eski nottan taşındı', chat: ' · oda sohbetinden', seed: ' · başlangıç hafızası'}[item.origin] || '';
  row.append(element('strong', item.title), element('span', ' · ' + scope + ' · ' + item.state_label + origin, 'sub'),
             element('p', item.note, 'sub'));
  const actions = element('div', '', 'studio-actions');
  if (item.state === 'proposed') {
    actions.append(
      studioButton('Onayla', async () => {
        await api(MEMORY_API, {action: 'decide', id: item.id, decision: 'approve', confirmed: true}); reload();
      }),
      studioButton('Reddet', async () => {
        await api(MEMORY_API, {action: 'decide', id: item.id, decision: 'reject'}); reload();
      }));
  } else if (item.state === 'active') {
    actions.append(studioButton('Geri al', async () => {
      await api(MEMORY_API, {action: 'revoke', id: item.id}); reload();
    }));
  } else if (item.state === 'revoked') {
    actions.append(studioButton('Yeniden geçerli yap', async () => {
      await api(MEMORY_API, {action: 'restore', id: item.id, confirmed: true}); reload();
    }));
  }
  if (actions.childElementCount) row.append(actions);
  return row;
}

function memoryDecisionForm(data, reload) {
  const scope = studioSelect(data.scopes.map(s => [s.id, s.label]));
  const key = studioControl('input', {maxLength: 160, placeholder: 'Seri, eser veya oda adı'});
  const topics = studioControl('input', {maxLength: 80, placeholder: 'yayin, altyazi, kredi, gorsel'});
  const title = studioControl('input', {required: true, maxLength: 140});
  const note = studioControl('textarea', {required: true, maxLength: 2000, rows: 3});
  const forbids = studioControl('input', {maxLength: 300, placeholder: 'Ör. fısıltı, gündüz'});
  const supersedes = studioSelect([['', 'Yeni karar'], ...data.decisions.filter(d => d.state === 'active')
    .map(d => [d.id, 'Yerine geçsin: ' + d.title])]);
  const created = studioForm('Kararı onaylayıp kaydet', async () => {
    await api(MEMORY_API, {action: 'add_decision', confirmed: true, scope_kind: scope.value,
      scope_key: key.value, topics: topics.value, title: title.value, note: note.value,
      forbids: forbids.value, supersedes: supersedes.value});
    notify('Karar kaydedildi.' + (supersedes.value ? ' Eskisi silinmedi, geçersiz işaretlendi.' : ''));
    reload();
  });
  created.form.append(studioField('Kapsam', scope), studioField('Kapsam adı', key),
    studioField('Konular (kanal geneli için zorunlu)', topics), studioField('Başlık', title),
    studioField('Karar', note), studioField('Kaçınılacak ifadeler (iş öncesi uyarı)', forbids),
    studioField('Değiştirdiği karar', supersedes), created.action);
  const box = companyDetails('Yeni karar ekle');
  box.append(created.form);
  return box;
}

function memoryAgendaBlock(data, reload) {
  const block = element('article', '', 'studio-record');
  block.append(element('h3', 'Gündem (süreli)'),
    element('p', 'Süresi dolan gündem kaydı kendiliğinden işlere çağrılmaz.', 'sub'));
  const list = element('ul');
  for (const item of data.agenda) {
    const row = element('li');
    row.append(element('strong', item.title), element('span', ' · ' + item.expires.slice(0, 10) + ' tarihine kadar', 'sub'),
      studioButton('Kapat', async () => { await api(MEMORY_API, {action: 'close_agenda', id: item.id}); reload(); }));
    list.append(row);
  }
  if (!data.agenda.length) list.append(element('li', 'Aktif gündem kaydı yok.', 'sub'));
  const title = studioControl('input', {required: true, maxLength: 140});
  const note = studioControl('textarea', {maxLength: 1500, rows: 2});
  const days = studioControl('input', {type: 'number', min: 1, max: 90, value: 7});
  const form = studioForm('Gündeme ekle', async () => {
    await api(MEMORY_API, {action: 'add_agenda', title: title.value, note: note.value, days: Number(days.value)});
    reload();
  });
  form.form.append(studioField('Başlık', title), studioField('Not', note), studioField('Kaç gün geçerli', days), form.action);
  // M17-c6: gündem ve özel günler kendiliğinden izlenir (GEL-025 K9); kendi gündem kaydını eklemek sahibin seçimi.
  const elle = companyDetails('Elle seçenekler · gündeme kendin ekle');
  elle.append(form.form);
  block.append(list, elle);
  return block;
}

function memoryDigestBlock(digest) {
  const block = element('article', '', 'studio-record');
  block.append(element('h3', 'Haftalık hafıza özeti'));
  if (!digest) {
    block.append(element('p', 'İlk özet bir hafta içinde kendiliğinden hazırlanır.', 'sub'));
    return block;
  }
  const local = digest.local;
  block.append(element('p', digest.period_start.slice(0, 10) + ' – ' + digest.period_end.slice(0, 10), 'sub'));
  if (digest.summary) block.append(element('p', digest.summary));
  // Yol haritası 9: sıfırlar sıralanmaz; yalnız olan sayılar yazılır.
  const weekParts = [[local.new_decisions.length, 'yeni karar'], [local.lesson_count, 'ders'],
    [local.conflict_warnings, 'çelişki uyarısı']].filter(([n]) => n).map(([n, label]) => n + ' ' + label);
  const nowParts = [[local.active_decisions, 'geçerli karar'], [local.pending_proposals, 'bekleyen öneri']]
    .filter(([n]) => n).map(([n, label]) => n + ' ' + label);
  block.append(element('p', (weekParts.length ? 'Bu dönem: ' + weekParts.join(' · ') : 'Bu dönemde yeni karar, ders ya da çelişki yok.')
    + (nowParts.length ? ' Şu an ' + nowParts.join(' · ') + '.' : ''), 'sub'));
  return block;
}

function renderMemorySection(options = {}) {
  const wrap = element('section', '', 'studio-list memory-section');
  const host = element('div', '', 'studio-list');
  if (!options.untitled) wrap.append(element('h2', 'Hafıza · kararlar, dersler, gündem'));
  wrap.append(host);
  let shown = '';
  const load = async () => {
    const data = await api(MEMORY_API);
    if (!wrap.isConnected) return;
    host.replaceChildren();
    const stillWaiting = (data.seed && data.seed.state === 'pending') || (data.legacy || []).length ||
      ((data.series && data.series.suggestions) || []).length;
    if (!stillWaiting) byId('memory-seed-strip')?.remove();
    memoryAutomaticNotice(data.automatic);
    // L20 (Ö28): önce karar bekleyen (başlangıç hafızası) tek başına; sonra bölümler sekmede, aynı anda biri açık.
    if (data.seed && data.seed.state === 'pending') { host.append(memorySeedCard(data.seed, load)); return; }
    const decisions = element('article', '', 'studio-record');
    const active = data.decisions.filter(d => d.state === 'active').length;
    const waiting = data.decisions.filter(d => d.state === 'proposed').length;
    decisions.append(element('h3', 'Kararlar · ' + active + ' geçerli' + (waiting ? ' · ' + waiting + ' onay bekliyor' : '')));
    const list = element('ul', '', 'memory-decisions');
    for (const item of data.decisions) list.append(memoryDecisionRow(item, load));
    if (!data.decisions.length) list.append(element('li', 'Henüz kayıtlı karar yok.', 'sub'));
    decisions.append(list, elleSecenekler(memoryDecisionForm(data, load)));
    const links = [];
    if (data.legacy && data.legacy.length) links.push(memoryLegacyCard(data.legacy, load));
    if (data.series && (data.series.suggestions.length || data.series.unlinked.length || data.series.linked.length))
      links.push(memorySeriesCard(data.series, load));
    const tabs = [['Kararlar', [decisions]], ['Gündem', [memoryAgendaBlock(data, load)]], ['Haftalık özet', [memoryDigestBlock(data.digest)]],
      ...(links.length ? [['Bağlar', links]] : []), ...(options.extra ? [[options.extra[0], [options.extra[1]]]] : [])];
    const bar = element('div', '', 'memory-tabs'), body = element('div');
    bar.setAttribute('role', 'tablist');
    const show = name => {
      shown = name;
      for (const tab of bar.children) tab.setAttribute('aria-selected', String(tab.textContent === name));
      body.replaceChildren(...tabs.find(([label]) => label === name)[1]);
    };
    for (const [label] of tabs) {
      const tab = element('button', label);
      tab.type = 'button';
      tab.setAttribute('role', 'tab');
      tab.addEventListener('click', () => show(label));
      bar.append(tab);
    }
    host.append(bar, body);
    show(tabs.some(([label]) => label === shown) ? shown : stillWaiting && links.length ? 'Bağlar' : 'Kararlar');
  };
  load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error')));
  return wrap;
}

async function maybeShowMemorySeed() {
  // S6: on first open a non-blocking strip invites the owner to review the
  // starting memory. Nothing loads until the owner approves in the panel.
  try {
    const data = await api(MEMORY_API);
    memoryAutomaticNotice(data.automatic);
    if (byId('memory-seed-strip')) return;
    const seedPending = data.seed && data.seed.state === 'pending';
    // S23/S24: legacy decision notes and series-link suggestions wait here too.
    const waiting = (data.legacy || []).length + ((data.series && data.series.suggestions) || []).length;
    if (!seedPending && !waiting) return;
    const strip = element('div', '', 'memory-seed-strip');
    strip.id = 'memory-seed-strip';
    strip.setAttribute('role', 'status');
    const label = seedPending ? 'Başlangıç hafızası onay bekliyor · ' + data.seed.items.length + ' karar'
      : 'Hafıza önerisi bekliyor · ' + waiting;
    strip.append(studioButton(label, async () => {
        const panel = studioSection('Meczup’un Hafızası');
        panel.append(renderMemorySection({untitled: true}));
    }));
    const bar = byId('top-status-bar');
    if (bar) bar.append(strip);
  } catch (error) { /* the management panel still shows the starting memory */ }
}
