'use strict';
// L17 (Ö34): FFmpeg olmayan cihazda (tablet) Flow sahneleri tamamlanan klibi açık Atölye ekranı kendisi kaydeder.
// Oynatıcının kayıt yolu aynıdır (cinecode-player.js); burada yalnız görünmeden, kendiliğinden çalıştırılır.
const kendiKurgu = (() => {
  const IDLE_MS = 5000;  // sahip dokunurken kayıt başlamaz (kare düşmesin)
  let busy = false;
  let lastTouch = 0;
  for (const type of ['pointerdown', 'keydown', 'wheel']) {
    document.addEventListener(type, () => { lastTouch = Date.now(); }, {capture: true, passive: true});
  }

  async function run() {
    if (busy || isPhone || !token || document.hidden || Date.now() - lastTouch < IDLE_MS) return false;
    if (typeof MediaRecorder === 'undefined' || !HTMLCanvasElement.prototype.captureStream) return false;
    busy = true;
    try {
      const {record} = await api('/api/kendi-kurgu');
      if (!record) return false;
      const scope = {work: record.work, storyboard: record.board};
      if (!(await api('/api/cinecode-islem', {...scope, action: 'record_take'})).taken) return false;
      const host = element('div', '', 'kendi-kurgu-host');
      host.setAttribute('aria-hidden', 'true');
      host.inert = true;
      document.body.append(host);
      let studio = null;
      try {
        studio = await mountCinecodeLiveStudio({id: record.work}, {id: record.board}, host, null, true);
        await studio.record();
        return true;
      } catch (error) {
        await api('/api/cinecode-islem', {...scope, action: 'record_drop', reason: error.message || String(error),
          retry: Boolean(error.hidden)});
        return false;
      } finally {
        if (studio) studio.close(); else host.remove();
      }
    } finally {
      busy = false;
    }
  }

  // Arayüz turunun görünmeyen çerçevesi kayıt yapmaz.
  if (!arayuzTuruKipi) degisinceCalistir(run, {yedek: 15000, enAz: 4000});
  return {run};
})();

// Sohbetteki sonucun altında klip: dokununca ekranın üstünde açılır ve oynar (sohbet çerçevesi video için dar).
function resultVideo(film) {
  const box = element('div', '', 'result-video');
  let screen = null, url = '';
  const close = () => {
    if (!screen) return;
    screen.remove();
    URL.revokeObjectURL(url);
    screen = null;
    toggle.textContent = 'Klibi izle';
    box.append(toggle);
    document.removeEventListener('keydown', onKey);
    if (toggle.isConnected) toggle.focus();
  };
  const onKey = event => { if (event.key === 'Escape') close(); };
  const toggle = studioButton('Klibi izle', async () => {
    if (screen) { close(); return; }
    url = await fetchAssetBlobUrl(film.asset, /\.webm$/i.test(film.name) ? 'video/webm' : 'video/mp4');
    const video = document.createElement('video');
    video.controls = true;
    video.playsInline = true;
    video.src = url;
    video.setAttribute('aria-label', film.name);
    screen = element('div', '', 'result-video-screen');
    screen.setAttribute('role', 'dialog');
    screen.setAttribute('aria-modal', 'true');
    screen.setAttribute('aria-label', 'Klip');
    screen.addEventListener('click', event => { if (event.target === screen) close(); });
    toggle.textContent = 'Kapat';
    screen.append(video, toggle);
    document.body.append(screen);
    document.addEventListener('keydown', onKey);
    toggle.focus();
    video.play().catch(() => {});
  });
  box.append(toggle);
  return box;
}

// C8 (ADR-046): Ressam'ın çizimi açık ekranda yapılır. Sunucuda sıradaki kare varsa çizilir, JPEG geri yollanır.
let cizimSuruyor = false;
async function siradakiniCiz() {
  if (cizimSuruyor || document.hidden || !token) return;
  cizimSuruyor = true;
  try {
    for (let n = 0; n < 6; n++) {
      const {istek} = await api('/api/cizim');
      if (!istek) break;
      try {
        const {ciz} = await import('/cizim.js');
        let img = null;
        if (istek.kare.gorsel) img = await createImageBitmap(await fetchAssetBlob(istek.kare.gorsel.asset));
        const blob = await ciz(istek.kare, img);
        const cevap = await fetch(queryPath('/api/cizim-sonuc', {id: istek.id, no: istek.no}),
          {method: 'POST', headers: {Authorization: 'Bearer ' + token, 'Content-Type': 'application/octet-stream'}, body: blob});
        if (!cevap.ok) throw new Error((await cevap.json().catch(() => ({}))).error || 'Çizim kaydedilemedi.');
      } catch (hata) {
        await api('/api/cizim', {id: istek.id, neden: String(hata?.message || hata).slice(0, 200)});
        break;  // aynı kare hemen değil, sonraki turda yeniden denenir
      }
    }
  } finally {
    cizimSuruyor = false;
  }
}
document.addEventListener('DOMContentLoaded', () => {
  if (typeof isPhone === 'undefined' || !isPhone) degisinceCalistir(siradakiniCiz, {yedek: 20000});
});

// Sohbetteki sonucun çizimleri: dokununca dosya iner.
function resultImages(files) {
  const box = element('div', '', 'result-images');
  for (const file of files) {
    const open = button('', () => studioAction(open, () => downloadWorkAsset(file.asset, file.name)));
    open.setAttribute('aria-label', file.name + ' dosyasını indir');
    const img = element('img');
    img.alt = file.name;
    workThumb(file.asset).then(url => { if (url) img.src = url; });
    open.append(img);
    box.append(open);
  }
  return box;
}
