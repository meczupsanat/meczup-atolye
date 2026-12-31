'use strict';
// S20 hata kaydı (otomatik) + S21 Sonraki tur kutusu.
// Hata kaydına yazılan metinler, eser içerikleri ve alan değerleri girmez; yalnız düğme/sekme
// adları (son 15 adım), ekran başlığı, ileti ve yığın gider. Sunucu ayrıca ayıklar.

const atelierSteps = [];
const atelierErrorSeen = new Map();

function atelierScreenName() {
  const panel = document.querySelector('#desk-content .studio-panel');
  if (panel && panel.dataset.panelTitle && document.getElementById('desk-dialog')?.open)
    return panel.dataset.panelTitle.slice(0, 60);
  const heading = [...document.querySelectorAll('#desk-content h2, #desk-content h1, main h2')]
    .find(node => node.offsetParent !== null);
  return (heading && heading.textContent.trim().slice(0, 60)) || (isPhone ? 'Telefon' : 'Atölye');
}

document.addEventListener('click', event => {
  const target = event.target && event.target.closest &&
    event.target.closest('button, summary, a, [role="tab"], [data-tab]');
  if (!target) return;
  const label = (target.getAttribute('aria-label') || target.dataset.tab || target.textContent || '')
    .replace(/\s+/g, ' ').trim().slice(0, 40);
  atelierSteps.push(target.tagName.toLowerCase() + ': ' + (label || '—') + ' @ ' + atelierScreenName());
  if (atelierSteps.length > 15) atelierSteps.shift();
}, true);

function reportAtelierError(message, stack, source) {
  try {
    if (!token || (typeof arayuzTuruKipi !== 'undefined' && arayuzTuruKipi)) return;  // turda hatayı tur kendisi toplar
    const key = String(message).slice(0, 160);
    const now = Date.now();
    const recent = [...atelierErrorSeen.values()].filter(t => now - t < 60000).length;
    if (recent >= 8 || now - (atelierErrorSeen.get(key) || 0) < 30000) return;
    atelierErrorSeen.set(key, now);
    const headers = {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'};
    if (isPhone) headers['X-Meczup-Device'] = 'phone';
    fetch('/api/hata-kaydi', {method: 'POST', headers, body: JSON.stringify({
      message: String(message || '').slice(0, 400), stack: String(stack || '').slice(0, 4000),
      source: String(source || '').slice(0, 200), screen: atelierScreenName(), steps: atelierSteps.slice(-15)
    })}).catch(() => {});
  } catch {}
}

window.addEventListener('error', event => {
  if (!event.error && !event.message) return;
  reportAtelierError(event.message || String(event.error), event.error && event.error.stack,
    (event.filename || '').split('/').pop() + ':' + (event.lineno || 0));
});
window.addEventListener('unhandledrejection', event => {
  const reason = event.reason || {};
  // Yol haritası 3: az önce açılan pencere boş kaldıysa nedeni pencerede yazsın.
  if (typeof studioPanelFailed === 'function') studioPanelFailed(null, reason, {onlyEmpty: true, withinMs: 20000});
  // Kullanıcıya gösterilen doğrulama iletileri (4xx) hata değildir.
  if (reason.status && reason.status < 500) return;
  reportAtelierError(reason.message || String(reason), reason.stack, 'promise');
});

// ------------------------------------------------------------------ S21

// Yol haritası 28: Bugün'deki "Paketi aç" Gelişim'i açar ve Sonraki tur kutusuna götürür.
async function openNextRound() {
  if (typeof showDevelopmentAudit === 'function') await showDevelopmentAudit();
  const box = [...document.querySelectorAll('details')]
    .find(node => node.querySelector('summary')?.textContent.startsWith('Sonraki tur'));
  if (!box) return null;
  box.open = true;
  box.scrollIntoView({block: 'start'});
  return box;
}

function renderNextRoundSection() {
  const wrap = companyDetails('Sonraki tur · özellik önerileri');
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const load = async () => {
    const [data, github] = await Promise.all([api('/api/sonraki-tur'),
      api('/api/github-taslak').catch(() => ({connected: false}))]);
    if (!wrap.isConnected) return;
    const fresh = data.counts.new || 0;
    wrap.querySelector('summary').textContent = 'Sonraki tur · özellik önerileri' + (fresh ? ' · ' + fresh + ' yeni' : '');
    host.replaceChildren(element('p', data.note, 'sub'));
    const list = element('ul', '', 'next-round-list');
    // Eski biçimli kayıtlar (haber ve yorumu) kapalı bir bölümde durur; her biri "Geri al" ile döner.
    const closed = element('ul', '', 'next-round-list');
    for (const item of data.items.filter(i => i.state !== 'dismissed' || i.eski)) {
      const row = element('li', '', 'studio-record');
      const room = roomNames[item.room] || item.room;
      const origin = [...new Set([item.source, room, item.agent, item.work_title].filter(Boolean))].join(' · ');
      // Yol haritası 28: ayın paketindeki öneri ve GitHub'a giden iş satırında görünür.
      const packaged = data.package && item.package === data.package ? 'Bu ayın paketinde · ' : '';
      const issue = item.issue_url ? ' · GitHub’da iş: ' + item.issue_url.replace('https://github.com/', '') : '';
      row.append(element('p', item.text),
        element('p', packaged + item.state_label + ' · ' + origin + (item.seen > 1 ? ' · ' + item.seen + ' kez' : '') + issue, 'sub'));
      const actions = element('div', '', 'studio-actions');
      const decide = (action, note) => studioButton(note, async () => {
        await api('/api/sonraki-tur', {action, id: item.id});
        await load();
      });
      if (!item.eski) {
        if (github.connected && !item.issue_url) actions.append(decide('github', 'GitHub’a iş olarak gönder'));
        if (item.state === 'new') actions.append(decide('keep', 'Sonraki tura sakla'));
        if (item.state !== 'promoted') actions.append(decide('promote', 'Son hal için öner'));
        actions.append(decide('dismiss', 'Kapat'));
      }
      if (item.state !== 'new') actions.append(decide('undo', 'Geri al'));
      row.append(actions);
      (item.eski ? closed : list).append(row);
    }
    if (!list.children.length) list.append(element('li', 'Kutuda öneri yok.', 'sub'));
    const own = studioControl('input', {maxLength: 400, placeholder: 'Kendi fikrin (sonraki tur)'});
    const add = studioForm('Kutuya ekle', async () => {
      await api('/api/sonraki-tur', {action: 'add', text: own.value});
      own.value = '';
      await load();
    });
    add.form.append(studioField('Yeni fikir', own), add.action);
    // M17-c6: kutu konuşmalardan ve teslimlerden kendisi dolar (S21 scope_brake); kendi fikrini eklemek sahibin seçimi.
    const elle = companyDetails('Elle seçenekler · kendi fikrini ekle');
    elle.append(add.form);
    const copy = studioButton('Listeyi metin olarak kopyala', async () => {
      const {text} = await api('/api/sonraki-tur?format=text');
      try { await navigator.clipboard.writeText(text); notify('Liste panoya kopyalandı.'); }
      catch { host.append(element('pre', text)); }
    });
    host.append(list, elle, copy);
    if (closed.children.length) {
      const old = companyDetails('Kapatılan eski kayıtlar · ' + closed.children.length);
      old.append(element('p', 'Bunlar öneri değil, haber ve yorumuydu.', 'sub'), closed);
      host.append(old);
    }
  };
  wrap.addEventListener('toggle', () => { if (wrap.open) load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error'))); });
  load().catch(() => {});
  return wrap;
}

// ------------------------------------------------------------------ S20

function renderErrorLogSection() {
  const wrap = companyDetails('Hata kaydı');
  const host = element('div', '', 'studio-list');
  wrap.append(host);
  const load = async () => {
    const data = await api('/api/hata-kaydi?all=1');
    const github = await api('/api/github-taslak').catch(() => ({connected:false}));
    if (!wrap.isConnected) return;
    wrap.querySelector('summary').textContent = 'Hata kaydı' + (data.open ? ' · ' + data.open + ' yeni' : '');
    // Liste yeniden çizilince sahibin açtığı taslak kapanmaz.
    const opened = new Set([...host.querySelectorAll('details[data-draft][open]')].map(box => box.dataset.draft));
    host.replaceChildren(element('p', data.note, 'sub'));
    if (data.items.every(item => item.state === 'ignored')) host.append(element('p', 'Kayıtlı hata yok.', 'sub'));
    const ignored = data.ignored ? companyDetails('Yoksayılanlar · ' + data.ignored) : null;  // yanlışlıkla yoksayılan buradan geri açılır
    for (const item of data.items) {
      const card = element('article', '', 'studio-record');
      card.append(element('strong', item.message),
        element('p', item.origin_label + ' · ' + (item.screen || '—') + ' · ' + item.version + ' · ' +
          item.count + ' kez · son ' + studioDate(item.last_seen) + ' · ' + item.state_label, 'sub'));
      const actions = element('div', '', 'studio-actions');
      // M17-c6: taslak düğmesi kalktı; bölüm açılınca özel içeriği ayıklanmış taslak kendisi yazılır (yerel, 0 token).
      const draftBox = companyDetails('GitHub hata taslağı');
      draftBox.addEventListener('toggle', () => {
        if (!draftBox.open || draftBox.querySelector('pre')) return;
        api('/api/hata-kaydi-karar', {action: 'draft', id: item.id})
          .then(draft => draftBox.append(element('pre', '# ' + draft.title + '\n\n' + draft.body)))
          .catch(err => draftBox.append(element('p', err.message, 'studio-error')));
      });
      draftBox.dataset.draft = item.id;
      draftBox.open = opened.has(String(item.id));
      card.append(draftBox);
      // D14(f): GitHub bağlıysa taslak tek dokunuşla Issues'a (bu dokunuş sahibin onayı).
      if (item.issue_url) card.append(element('p', item.issue_url, 'sub'));
      else if (github.connected && item.state !== 'ignored') actions.append(studioButton('GitHub’a gönder', async () => {
        const sent = await api('/api/github-taslak', {action: 'send', kind: 'hata', id: item.id});
        notify('GitHub’a gönderildi: #' + sent.number);
        await load();
      }));
      actions.append(studioButton(item.state === 'ignored' ? 'Yeniden aç' : 'Yoksay', async () => {
        await api('/api/hata-kaydi-karar', {action: item.state === 'ignored' ? 'reopen' : 'ignore', id: item.id});
        await load();
      }));
      card.append(actions);
      (item.state === 'ignored' ? ignored : host).append(card);
    }
    if (ignored) host.append(ignored);
    // L19 (Ö42): GitHub bağlantısı Bağlantılar'da.
    if (!github.connected) host.append(element('p', 'GitHub bağlanırsa sohbette bildirdiğin hata kendiliğinden, ötekiler tek dokunuşla gider (Ayarlar → Bağlantılar).', 'sub'));
  };
  wrap.addEventListener('toggle', () => { if (wrap.open) load().catch(err => host.replaceChildren(element('p', err.message, 'studio-error'))); });
  load().catch(() => {});
  return wrap;
}


// D14(f): sınırlı GitHub belirteci (yalnız bu depoda Issues yazma) — bir kez bağla, kalıcı (K17). L19: Bağlantılar'da.
function githubConnection(github, reload) {
  const box = element('div', '', 'studio-list');
  if (github.connected) {
    box.append(studioButton('Bağlantıyı kaldır', async () => { await api('/api/github-taslak', {action: 'forget'}); await reload(); }));
    return box;
  }
  const repo = studioControl('input', {maxLength: 140, value: 'meczupsanat/meczup-atolye'});
  const token = studioControl('input', {type: 'password', maxLength: 300, autocomplete: 'off'});
  const form = studioForm('Bağla', async () => {
    await api('/api/github-taslak', {action: 'connect', repo: repo.value, token: token.value});
    token.value = '';
    await reload();
  });
  form.form.append(element('p', 'GitHub’da bu depo için ince ayarlı bir belirteç aç: Issues yazma; depo gizliyse Actions ve Contents okuma da. Atölye kod, dal ya da PR’a dokunmaz.', 'sub'),
    studioField('Depo (sahip/ad)', repo), studioField('GitHub belirteci (github_pat_…)', token), form.action);
  box.append(form.form);
  return box;
}
