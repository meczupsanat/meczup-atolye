'use strict';
let acceptanceGithub = null;  // D14(f)
// S16 — uygulama içi kabul sihirbazı.
// Kayan, engellemeyen küçük bir panel: sahip Atölye'de gezinirken adım ekranda kalır
// ("şuna bas → bunu gördün mü? Evet / Hayır / Not"). Sürüm, cihaz, zaman ve Atölye'nin kendi
// kanıtı sunucuda eklenir. Panel yalnız açık bir kabul oturumu varken görünür; "Duraklat" gizler,
// Bugün kartı ya da Yönetim → Kabul sihirbazı ile kaldığı yerden sürer. Telefonda yok (tablet işi).
// M7: yeni sürümün ilk açılışında oturumu sunucu kendisi açar (Bugün'de "Başla" yok); panel açılışta gelir.

const acceptanceUi = {state: null, checked: false, busy: false};

function acceptancePref(key, value) {
  const name = 'meczup-kabul-' + key;
  try {
    if (value === undefined) return localStorage.getItem(name);
    if (value === null) localStorage.removeItem(name);
    else localStorage.setItem(name, String(value));
  } catch (_e) {}
  return null;
}

function acceptanceDevice() {
  return {kind: 'Tablet', ua: navigator.userAgent.slice(0, 300),
          w: Math.round(screen.width || 0), h: Math.round(screen.height || 0)};
}

async function acceptanceCall(body) {
  const data = await api('/api/kabul', {...body, device: acceptanceDevice()});
  if (data && 'session' in data) acceptanceUi.state = data;
  return data;
}

async function acceptanceLoad() {
  acceptanceUi.state = await api('/api/kabul');
  return acceptanceUi.state;
}

// ------------------------------------------------------------------ kayan panel

// M7-a: panel (ve küçük hapı) alttaki çalışma satırının (sohbet, not, akış) üstüne binmesin: satırın
// yüksekliği değiştikçe panel onun hemen üstüne oturur.
function acceptanceKeepAboveBottom(dock) {
  const bottom = document.getElementById('desk-bottom');
  const place = () => {
    const visible = bottom && !bottom.hidden && bottom.getBoundingClientRect().height > 0;
    const covered = visible ? Math.max(0, window.innerHeight - bottom.getBoundingClientRect().top) : 0;
    dock.style.setProperty('--acceptance-bottom', Math.round(covered + 12) + 'px');
  };
  place();
  if (bottom && typeof ResizeObserver === 'function') new ResizeObserver(place).observe(bottom);
  if (bottom && typeof MutationObserver === 'function') new MutationObserver(place).observe(bottom, {attributes: true, attributeFilter: ['hidden']});
  window.addEventListener('resize', place);
}

// L14 (K2): panel ve hapı incelenen pencerenin üstüne binmez. Panel açık kenar rayının (Bugün / Ayarlar)
// yanına oturur; açık pencere (Başlangıç hafızası, Eserler, Bağlantılar…) panelin kapladığı şeridi boş bırakıp
// kalan alanda açılır. Sahip pencereyi elle taşıdıysa (window-positioned) yerine dokunulmaz.
function acceptanceReserve() {
  const dock = document.getElementById('acceptance-dock');
  const body = document.body;
  const clear = () => {
    body.classList.remove('acceptance-reserve');
    body.style.removeProperty('--acceptance-reserve-left');
    body.style.removeProperty('--acceptance-reserve-right');
  };
  if (!dock) return clear();
  const right = dock.classList.contains('acceptance-right');
  const rail = document.querySelector(right ? '.desk-rail.desk-rail-right' : '.desk-rail:not(.desk-rail-right)');
  let inset = 12;
  if (rail && rail.classList.contains('is-open')) {
    const box = rail.getBoundingClientRect();
    inset = Math.round((right ? window.innerWidth - box.left : box.right) + 12);
  }
  dock.style.setProperty(right ? '--acceptance-right' : '--acceptance-left', inset + 'px');
  dock.style.removeProperty(right ? '--acceptance-left' : '--acceptance-right');
  if (dock.hidden || body.classList.contains('phone')) return clear();
  const box = dock.getBoundingClientRect();
  if (!box.width) return clear();
  const reserve = Math.round((right ? window.innerWidth - box.left : box.right) + 12);
  body.style.setProperty('--acceptance-reserve-left', right ? '0px' : reserve + 'px');
  body.style.setProperty('--acceptance-reserve-right', right ? reserve + 'px' : '0px');
  body.classList.add('acceptance-reserve');
}

function acceptanceWatchPlace(dock) {
  const again = () => requestAnimationFrame(acceptanceReserve);
  if (typeof ResizeObserver === 'function') new ResizeObserver(again).observe(dock);
  if (typeof MutationObserver === 'function') {
    new MutationObserver(again).observe(dock, {attributes: true, attributeFilter: ['hidden', 'class']});
    for (const rail of document.querySelectorAll('.desk-rail')) {
      new MutationObserver(again).observe(rail, {attributes: true, attributeFilter: ['class']});
      rail.addEventListener('transitionend', again);
    }
  }
  window.addEventListener('resize', again);
}

function acceptanceDock() {
  let dock = document.getElementById('acceptance-dock');
  if (!dock) {
    dock = element('aside', '', 'acceptance-dock');
    dock.id = 'acceptance-dock';
    dock.setAttribute('aria-label', 'Kabul sihirbazı');
    dock.hidden = true;
    document.body.append(dock);
    acceptanceKeepAboveBottom(dock);
    acceptanceWatchPlace(dock);
  }
  dock.classList.toggle('acceptance-right', acceptancePref('side') === 'right');
  return dock;
}

function acceptanceHide() {
  const dock = document.getElementById('acceptance-dock');
  if (dock) dock.hidden = true;
}

function acceptanceRender(finished) {
  const dock = acceptanceDock();
  const data = acceptanceUi.state;
  if (finished) return acceptanceRenderEnd(dock, finished);
  if (data && data.session && data.session.state === 'open' && !data.current && (data.watching || []).length)
    return acceptanceRenderWatching(dock, data);
  if (!data || !data.session || data.session.state !== 'open' || !data.current) return acceptanceHide();
  dock.hidden = false;
  const p = data.progress;
  const step = data.current;
  const collapsed = acceptancePref('collapsed') === '1';
  dock.classList.toggle('acceptance-collapsed', collapsed);
  if (collapsed) {
    const pill = button('Kabul ' + p.done + '/' + p.total + ' · ' + step.group, () => {
      acceptancePref('collapsed', null);
      acceptanceRender();
    });
    pill.className = 'acceptance-pill';
    pill.setAttribute('aria-label', 'Kabul sihirbazını aç: ' + p.done + ' / ' + p.total + ' adım');
    dock.replaceChildren(pill);
    return;
  }
  const head = element('div', '', 'acceptance-head');
  head.append(element('strong', 'Kabul · ' + step.group_title));
  const tools = element('div', '', 'acceptance-tools');
  const icon = (glyph, label, action) => {
    const control = button(glyph, action);
    control.setAttribute('aria-label', label);
    control.title = label;
    return control;
  };
  const small = icon('▾', 'Küçült', () => { acceptancePref('collapsed', '1'); acceptanceRender(); });
  const side = icon('⇄', 'Paneli öbür kenara al', () => {
    acceptancePref('side', acceptancePref('side') === 'right' ? null : 'right');
    acceptanceRender();
  });
  const pause = icon('⏸', 'Duraklat', async () => {
    await acceptanceCall({action: 'pause'});
    acceptanceHide();
    notify('Kabul duraklatıldı; Bugün’den ya da Yönetim → Kabul sihirbazı’ndan kaldığın yerden sürer.');
    if (typeof refreshToday === 'function') refreshToday(true);
  });
  tools.append(small, side, pause);
  head.append(tools);

  const bar = element('div', '', 'acceptance-bar');
  bar.setAttribute('role', 'progressbar');
  bar.setAttribute('aria-valuemin', '0');
  bar.setAttribute('aria-valuemax', String(p.total));
  bar.setAttribute('aria-valuenow', String(p.done));
  const fill = element('span');
  fill.style.width = Math.round(100 * p.done / Math.max(1, p.total)) + '%';
  bar.append(fill);
  const meta = [p.done + '/' + p.total + ' adım', 'Nerede: ' + step.device_label];
  if (p.counts.auto) meta.push('Atölye kendisi ' + p.counts.auto);
  if (p.counts.watching) meta.push('izlenen ' + p.counts.watching);
  if (p.counts.no) meta.push(p.counts.no + ' hayır');
  if (p.counts.later) meta.push(p.counts.later + ' sonraya');
  if (step.answer) meta.push('önceki cevap: ' + ({yes: 'Evet', no: 'Hayır', skip: 'Atlandı', later: 'Sonra'}[step.answer] || step.answer));

  const body = element('div', '', 'acceptance-body');
  const doLine = element('p', '', 'acceptance-do');
  doLine.append(element('b', 'Yap: '), document.createTextNode(step.do));
  const seeLine = element('p', '', 'acceptance-see');
  seeLine.append(element('b', 'Gördün mü? '), document.createTextNode(step.see));
  body.append(element('p', meta.join(' · '), 'acceptance-meta'), doLine, seeLine);
  if (step.screens) {  // S29: tek ekran bakışı — otomatik testlerin sınadığı ekranlar
    const list = element('details', '', 'acceptance-screens');
    list.append(element('summary', step.screens.length + ' ekran'));
    const ul = element('ul');
    for (const s of step.screens) ul.append(element('li', s.device + ' · ' + s.do + ' → ' + s.see));
    list.append(ul);
    body.append(list);
  }
  if (step.later) body.append(element('p', 'Bu adıma ' + step.later + ' bakılır; şimdi “Sonra” diyebilirsin, liste sonunda yeniden gelir.', 'acceptance-later'));
  if (step.evidence) {
    const ev = element('details', '', 'acceptance-evidence');
    ev.append(element('summary', 'Atölye’nin eklediği kanıt'), element('pre', step.evidence));
    body.append(ev);
  }
  const note = element('textarea', '', 'acceptance-note');
  note.rows = 2;
  note.maxLength = 1500;
  note.placeholder = 'Not (isteğe bağlı): ne gördün, ne beklerdin?';
  note.setAttribute('aria-label', 'Not');
  note.value = acceptancePref('draft-' + step.id) || step.note || '';
  note.addEventListener('input', () => acceptancePref('draft-' + step.id, note.value || null));
  body.append(note);

  const send = kind => async () => {
    if (acceptanceUi.busy) return;
    acceptanceUi.busy = true;
    try {
      const payload = {action: 'answer', step: step.id, answer: kind, note: note.value};
      if (step.evidence_key === 'fps3d' && typeof cinecodeSpaceSlow === 'function') payload.fps3d = cinecodeSpaceSlow();
      const data = await acceptanceCall(payload);
      acceptancePref('draft-' + step.id, null);
      acceptanceRender(data.finished || null);
      if (data.finished && typeof refreshToday === 'function') refreshToday(true);
    } catch (err) {
      notify(err.message, true);
    } finally {
      acceptanceUi.busy = false;
    }
  };
  const actions = element('div', '', 'acceptance-actions');
  const yes = button('Evet', send('yes'));
  yes.className = 'acceptance-yes';
  const no = button('Hayır', send('no'));
  no.className = 'acceptance-no';
  actions.append(yes, no, button('Atla', send('skip')), button('Sonra', send('later')),
    button('Geri', async () => {
      // Yol haritası 2: Geri de diğer düğmeler gibi meşgul kilidi ve hata bildirimiyle çalışır.
      if (acceptanceUi.busy) return;
      acceptanceUi.busy = true;
      try {
        const data = await acceptanceCall({action: 'back'});
        if (data && data.at_start) notify('Bu ilk sorulan adım; daha geriye gidilecek adım yok.');
        acceptanceRender();
      } catch (err) {
        notify(err.message, true);
      } finally {
        acceptanceUi.busy = false;
      }
    }));
  dock.replaceChildren(head, bar, body, actions);
}

// S29: sahibe soracak adım kalmadı; Atölye kalanları kendisi izliyor (olay olunca ya da doğrulayınca sorar).
function acceptanceRenderWatching(dock, data) {
  dock.hidden = false;
  const collapsed = acceptancePref('collapsed') === '1';
  dock.classList.toggle('acceptance-collapsed', collapsed);
  const p = data.progress;
  if (collapsed) {
    const pill = button('Kabul ' + p.done + '/' + p.total + ' · Atölye izliyor', () => {
      acceptancePref('collapsed', null);
      acceptanceRender();
    });
    pill.className = 'acceptance-pill';
    dock.replaceChildren(pill);
    return;
  }
  const head = element('div', '', 'acceptance-head');
  head.append(element('strong', 'Kabul · Atölye izliyor'));
  head.append(button('▾', () => { acceptancePref('collapsed', '1'); acceptanceRender(); }));
  const body = element('div', '', 'acceptance-body');
  body.append(element('p', 'Şimdilik sana sorulacak adım yok. ' + p.counts.auto + ' adımı Atölye kendisi doğruladı; ' +
    data.watching.length + ' adımı izliyor: gerçek işte yaşanınca ya da doğrulanınca Meczup sohbette haber verir.',
    'acceptance-meta'));
  const list = element('details', '', 'acceptance-watching');
  list.append(element('summary', 'İzlenenler'));
  const ul = element('ul');
  for (const w of data.watching) {
    const li = element('li', w.group + ' · ' + w.line + ' ');
    li.append(button('Şimdi sor', async () => { await acceptanceCall({action: 'goto', step: w.id}); acceptanceRender(); }));
    ul.append(li);
  }
  list.append(ul);
  body.append(list);
  dock.replaceChildren(head, body);
}

async function acceptanceCopy(text, host) {
  try { await navigator.clipboard.writeText(text); notify('Panoya kopyalandı.'); }
  catch { host.append(element('pre', text, 'acceptance-copy')); }
}

async function acceptanceRenderEnd(dock, session) {
  dock.hidden = false;
  dock.classList.remove('acceptance-collapsed');
  const head = element('div', '', 'acceptance-head');
  head.append(element('strong', 'Kabul tamamlandı'));
  head.append(button('Kapat', acceptanceHide));
  const body = element('div', '', 'acceptance-body');
  dock.replaceChildren(head, body);
  await acceptanceResults(body, session);
}

// Rapor + hata taslakları (bitiş ekranında ve Yönetim bölümünde aynı).
async function acceptanceResults(host, session) {
  const [{markdown, progress}, {items, note}] = await Promise.all([
    api('/api/kabul', {action: 'report', session}),
    api('/api/kabul', {action: 'drafts', session})
  ]);
  acceptanceGithub = await api('/api/github-taslak').catch(() => ({connected: false}));
  const c = progress.counts;
  host.append(element('p', c.yes + ' evet · ' + c.no + ' hayır · ' + c.skip + ' atlandı · ' + c.later + ' sonraya · '
    + progress.total + ' adım', 'acceptance-meta'));
  host.append(studioButton('Raporu kopyala', () => acceptanceCopy(markdown, host)));
  if (!items.length) {
    host.append(element('p', 'Hata taslağı yok: “Hayır” denen adım olmadı.', 'sub'));
    return;
  }
  host.append(element('p', note, 'sub'));
  const list = element('ul', '', 'acceptance-drafts');
  for (const item of items) {
    const row = element('li', '', 'studio-record');
    row.append(element('strong', item.title),
      element('span', ({approved: ' · onaylandı', dismissed: ' · kapatıldı'})[item.state] || '', 'sub'));
    const preview = element('details');
    preview.append(element('summary', 'Taslağı oku'), element('pre', item.body));
    const actions = element('div', '', 'studio-actions');
    if (item.state !== 'approved') {
      actions.append(studioButton('Onayla ve kopyala', async () => {
        const done = await api('/api/kabul', {action: 'draft_approve', step: item.step, session});
        await acceptanceCopy('# ' + done.title + '\n\n' + done.body, row);
        row.querySelector('span').textContent = ' · onaylandı';
      }));
    } else {
      actions.append(studioButton('Yeniden kopyala', () => acceptanceCopy('# ' + item.title + '\n\n' + item.body, row)));
    }
    if (acceptanceGithub?.connected && item.state !== 'dismissed') {  // D14(f): tek dokunuş = sahibin onayı
      actions.append(studioButton('GitHub’a gönder', async () => {
        const sent = await api('/api/github-taslak', {action: 'send', kind: 'kabul', step: item.step, session});
        row.querySelector('span').textContent = ' · GitHub #' + sent.number;
      }));
    }
    if (item.state !== 'dismissed') {
      actions.append(studioButton('Kapat', async () => {
        await api('/api/kabul', {action: 'draft_dismiss', step: item.step, session});
        row.querySelector('span').textContent = ' · kapatıldı';
      }));
    }
    row.append(preview, actions);
    list.append(row);
  }
  host.append(list);
}

async function acceptanceBegin() {
  acceptancePref('collapsed', null);
  await acceptanceCall({action: 'start'});
  acceptanceRender();
  if (typeof refreshToday === 'function') refreshToday(true);
}

// ------------------------------------------------------------------ Bugün kartı (yalnız duraklatılmış oturum)

function acceptanceTodayCard(item, refresh) {
  const card = element('article', '', 'acceptance-card');  // .flow-card değil: Flow kartı sayımlarına girmez
  card.append(element('span', 'Atölye → sen', 'flow-card-from'));
  card.append(element('strong', 'Kabul sihirbazı · ' + item.version + ' · ' + item.done + '/' + item.total + ' adım · duraklatıldı', 'flow-card-head'));
  card.append(element('p', (item.ask ? item.ask + ' adım senin bakışını bekliyor.' : 'Şimdilik sana sorulacak adım yok.')
      + (item.auto ? ' ' + item.auto + ' adımı Atölye kendisi doğruladı.' : '')
      + (item.watching ? ' ' + item.watching + ' adımı izliyorum; gerçek işte yaşanınca sorarım.' : '')
      + (item.no ? ' ' + item.no + ' adımda sorun not edildi.' : '') + (item.later ? ' ' + item.later + ' adım sonraya bırakıldı.' : ''),
    'flow-card-note'));
  const row = element('div', '', 'flow-card-actions');
  row.append(studioButton('Sürdür', async () => { await acceptanceBegin(); refresh(); }));
  card.append(row);
  return card;
}

// ------------------------------------------------------------------ Yönetim bölümü

function renderAcceptanceSection() {
  const wrap = companyDetails('Kabul sihirbazı');
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const load = async () => {
    const data = await acceptanceLoad();
    if (!wrap.isConnected) return;
    const s = data.session;
    wrap.querySelector('summary').textContent = 'Kabul sihirbazı' + (s ? ' · ' + data.progress.done + '/' + data.total : '');
    host.replaceChildren(element('p', 'Kabul listesi, ' + data.total + ' adım: Atölye doğrulayabildiğini kendisi doğrular, '
      + 'ekran mantığı tek bakışa iner, gerçek işte yaşananlar olunca sorulur; sana bağlantılar ve yargı kalır. '
      + 'Her cevaba sürüm, cihaz ve zaman kendiliğinden eklenir; yarım kalırsa kaldığı yerden sürer.', 'sub'));
    const actions = element('div', '', 'studio-actions');
    actions.append(studioButton(s ? 'Sürdür' : 'Başla', acceptanceBegin));
    if (s) {
      const again = studioButton('Baştan başla', async () => {
        // M8: sayfa içi onay (Android kabuğunda window.confirm görünmediği için bu düğme cihazda hiç çalışmıyordu)
        if (!await askInline('Yarım oturum kapatılıp (silinmez) yeni bir oturum açılsın mı?', again, 'Baştan başla', 'Vazgeç')) return;
        await acceptanceCall({action: 'restart'});
        acceptanceRender();
        await load();
      });
      actions.append(again);
    }
    host.append(actions);
    if (s) {
      const list = element('ol', '', 'acceptance-steps');
      for (const step of data.steps) {
        const mark = {yes: '✓', no: '✗', skip: '–', later: '⏳'}[step.answer] || '·';
        const item = element('li');
        item.append(button(mark + ' ' + step.group + ' · ' + step.do, async () => {
          await acceptanceCall({action: 'goto', step: step.id});
          acceptancePref('collapsed', null);
          acceptanceRender();
        }));
        list.append(item);
      }
      const all = element('details');
      all.append(element('summary', 'Bütün adımlar (dokununca o adıma gider)'), list);
      host.append(all);
    }
    const target = s ? s.id : (data.last_done && data.last_done.id);
    if (target) {
      const results = element('div');
      host.append(results);
      await acceptanceResults(results, target);
    }
  };
  wrap.addEventListener('toggle', () => { if (wrap.open) load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error'))); });
  return wrap;
}

// ------------------------------------------------------------------ açılış: açık oturum varsa panel gelir
// (M7: yeni sürümde oturumu sunucu açılışta kendisi açar; yarım oturum kaldığı adımdan sürer)

setInterval(() => {
  if (acceptanceUi.checked || isPhone || !token || !document.body.classList.contains('desk-ready')) return;
  acceptanceUi.checked = true;
  acceptanceLoad().then(() => acceptanceRender()).catch(() => { acceptanceUi.checked = false; });
}, 1500);
