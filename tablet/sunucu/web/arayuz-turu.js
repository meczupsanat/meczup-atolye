// Yol haritası 19: arayüz turu.
// Masa her yeni sürümde bir kez, sahip bir süre dokunmadığında pencereleri görünmeyen bir çerçevede
// kendisi açar. Boş, yarım, yavaş ya da hata veren pencereyi Hata kaydına yazdırır.
// Tur kipinde (?tur=1) hiçbir şey kaydedilmez: POST istekleri hem burada hem sunucuda reddedilir,
// tarayıcı depolamasına yazılmaz, sahip dokunuşu ve hata bildirimi gönderilmez.
// Bu dosya öteki betiklerden önce yüklenir; kip bayrağı onlar çalışmadan hazır olur.
const arayuzTuruKipi = (() => {
  try { return new URLSearchParams(location.search).get('tur') === '1' && window.parent !== window; }
  catch { return false; }
})();
const ARAYUZ_TURU_ENGEL = 'Arayüz turunda kayıt yapılmaz.';

if (arayuzTuruKipi) {
  // Turun açtığı pencereler sahibin pencere düzenini, oturum anahtarını ya da ayarlarını değiştirmesin.
  for (const name of ['setItem', 'removeItem', 'clear']) {
    try { Storage.prototype[name] = function () {}; } catch {}
  }
}

const arayuzTuru = (() => {
  const KEY = 'meczup-arayuz-turu';
  const IDLE_MS = 90000;
  const SKIP = new Set(['open-today', 'open-settings']);  // kenar çubuğu düğmeleri; pencere açmaz
  let lastTouch = Date.now();
  let running = false;
  let finished = false;  // bu sürümün turu yapıldı; sayfa açık kaldıkça bir daha bakılmaz
  for (const type of ['pointerdown', 'keydown', 'wheel']) {
    document.addEventListener(type, () => { lastTouch = Date.now(); }, {capture: true, passive: true});
  }
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  async function until(test, limit, step = 200) {
    const start = Date.now();
    while (Date.now() - start < limit) {
      try { if (test()) return true; } catch {}
      await wait(step);
    }
    return false;
  }

  function ready() {
    return typeof connected !== 'undefined' && connected && typeof token !== 'undefined' && token &&
      typeof isPhone !== 'undefined' && !isPhone && document.visibilityState === 'visible' &&
      !document.getElementById('desk-dialog')?.open && Date.now() - lastTouch >= IDLE_MS;
  }

  function visiblePanel(d) {
    return [...(d.getElementById('desk-content')?.children || [])].find(node => !node.hidden) || null;
  }

  // Pencerede başlıktan ve düğmelerden başka bir şey var mı?
  function hasContent(panel) {
    if (panel.querySelector('input, select, textarea, img, canvas, video, audio, iframe, table, li')) return true;
    const copy = panel.cloneNode(true);
    for (const node of copy.querySelectorAll('h1, h2, h3, button, .studio-load-failed')) node.remove();
    return copy.textContent.replace(/\s+/g, ' ').trim().length >= 3;
  }

  async function settle(d, limit = 15000, quiet = 1500) {
    const content = d.getElementById('desk-content');
    const start = Date.now();
    let last = Date.now();
    const observer = new d.defaultView.MutationObserver(() => { last = Date.now(); });
    observer.observe(content, {childList: true, subtree: true, characterData: true, attributes: true});
    const calm = await until(() => Date.now() - last >= quiet, limit, 150);
    observer.disconnect();
    return {calm, ms: Math.max(0, last - start)};
  }

  async function check(w, d, name, open) {
    const errors = [];
    const onError = event => errors.push(String(event.message || event.error?.message || 'Ekran hatası'));
    const onRejection = event => {
      const message = String(event.reason?.message || event.reason || '');
      if (!message.includes(ARAYUZ_TURU_ENGEL)) errors.push(message || 'Yakalanmamış hata');
    };
    w.addEventListener('error', onError);
    w.addEventListener('unhandledrejection', onRejection);
    const dialog = d.getElementById('desk-dialog');
    const notice = d.getElementById('notice');
    if (notice) notice.hidden = true;
    const started = Date.now();
    try {
      try { await Promise.race([open(), wait(15000)]); }
      catch (error) {
        const message = String(error?.message || error);
        if (message.includes(ARAYUZ_TURU_ENGEL)) return {window: name, status: 'atlandi', ms: Date.now() - started};
        errors.push(message);
      }
      const opened = await until(() => dialog.open && visiblePanel(d), 5000);
      if (!opened) {
        const said = notice && !notice.hidden ? notice.textContent.trim() : '';
        if (said.includes(ARAYUZ_TURU_ENGEL)) return {window: name, status: 'atlandi', ms: Date.now() - started};
        return {window: name, status: errors.length ? 'hata' : 'acilmadi', detail: errors[0] || said,
                ms: Date.now() - started};
      }
      const {calm, ms} = await settle(d);
      const total = Date.now() - started;
      const panel = visiblePanel(d);
      const failed = panel?.querySelector('.studio-load-failed')?.textContent?.trim() || '';
      if (failed.includes(ARAYUZ_TURU_ENGEL)) return {window: name, status: 'atlandi', ms: total};
      if (errors.length) return {window: name, status: 'hata', detail: errors[0], ms: total};
      if (failed) {
        return {window: name, status: /bir kısmı/.test(failed) ? 'yarim' : 'yuklenemedi',
                detail: failed.replace(/^[^:]*:\s*/, ''), ms: total};
      }
      if (!panel || !hasContent(panel)) return {window: name, status: 'bos', ms: total};
      if (calm && ms > 10000) return {window: name, status: 'yavas', detail: `${Math.round(ms / 1000)} saniyede doldu`, ms};
      return {window: name, status: 'tamam', ms: total};
    } finally {
      w.removeEventListener('error', onError);
      w.removeEventListener('unhandledrejection', onRejection);
      if (dialog.open) dialog.close();
      await wait(300);
    }
  }

  async function tour(version) {
    const frame = document.createElement('iframe');
    frame.src = '/?tur=1';
    frame.title = 'Arayüz turu';
    frame.setAttribute('aria-hidden', 'true');
    frame.tabIndex = -1;
    frame.inert = true;
    frame.style.cssText = 'position:fixed;left:-20000px;top:0;width:1280px;height:800px;border:0;pointer-events:none';
    document.body.append(frame);
    const results = [];
    try {
      const loaded = await until(() => {
        const d = frame.contentDocument;
        return d && d.body?.classList.contains('desk-ready') && d.getElementById('connection')?.textContent === 'Bağlı';
      }, 30000, 300);
      if (!loaded) return null;
      const w = frame.contentWindow, d = frame.contentDocument;
      await wait(1500);
      const buttons = [...d.querySelectorAll('button[id^="open-"]')]
        .filter(button => !SKIP.has(button.id) && !button.hidden && !button.closest('[hidden]') && !button.disabled);
      for (const button of buttons) {
        const name = (button.getAttribute('aria-label') || button.textContent || button.id).replace(/\s+/g, ' ').trim();
        results.push(await check(w, d, name, async () => button.click()));
      }
      if (typeof w.showProjectCenter === 'function') {
        try {
          const works = (await api('/api/eserler')).works || [];
          if (works[0]?.id) results.push(await check(w, d, 'Eser Merkezi', () => w.showProjectCenter(works[0].id)));
        } catch {}
      }
    } finally {
      frame.remove();
    }
    return results.length ? results : null;
  }

  async function run(force = false) {
    if (running || arayuzTuruKipi) return null;
    running = true;
    try {
      const version = String((await api('/api/atolye')).appVersion || '');
      if (!version) return null;
      let done = '';
      try { done = localStorage.getItem(KEY) || ''; } catch {}
      if (!force && done === version) { finished = true; return null; }
      finished = true;
      try { localStorage.setItem(KEY, version); } catch {}  // yarıda kalırsa aynı sürümde tekrar denemez
      const results = await tour(version);
      if (!results) return null;
      return await api('/api/arayuz-turu', {version, results});
    } catch {
      return null;
    } finally {
      running = false;
    }
  }

  if (!arayuzTuruKipi) {
    setInterval(() => { if (!finished && !running && ready()) run(); }, 30000);
  }
  return {run, ready};
})();
