'use strict';
// ADR-082: bilgisayar (FFmpeg) isteyen ses ve video işini açık tablet ekranı yapar. Kuyruk ve teslim bilgisayar istasyonuyla aynıdır
// (mp4_station.py); burada yalnız işin kendisi var. Ses işleri arka planda hesaplanır, video kaydı gerçek zamanlıdır: ekran görünür
// kalmalı, sahip dokununca ya da ekran kapanınca iş bırakılır ve sonra baştan alınır.
const ekranIstasyonu = (() => {
  const HZ = 48000, BOSTA_MS = 5000, EN_UZUN_SN = 15 * 60, PARCA = 384 * 1024;
  let mesgul = false, sonDokunus = 0;
  for (const tur of ['pointerdown', 'keydown', 'wheel']) {
    document.addEventListener(tur, () => { sonDokunus = Date.now(); }, {capture: true, passive: true});
  }
  const birak = neden => Object.assign(new Error(neden), {birak: true});
  const db = x => Math.pow(10, x / 20);

  // ------------------------------------------------------------------ ses

  async function coz(asset, hz = HZ) {
    const ham = await (await fetchAssetBlob(asset)).arrayBuffer();
    const ses = await new OfflineAudioContext(2, 1, hz).decodeAudioData(ham);
    if (ses.duration > EN_UZUN_SN) throw new Error('Kayıt 15 dakikadan uzun; tablette işlenemiyor.');
    return ses;
  }

  function wav(kanallar, hz) {
    const n = kanallar[0].length, k = kanallar.length, v = new DataView(new ArrayBuffer(44 + n * k * 2));
    const yaz = (at, s) => [...s].forEach((c, i) => v.setUint8(at + i, c.charCodeAt(0)));
    yaz(0, 'RIFF'); v.setUint32(4, 36 + n * k * 2, true); yaz(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true);
    v.setUint16(22, k, true); v.setUint32(24, hz, true); v.setUint32(28, hz * k * 2, true); v.setUint16(32, k * 2, true); v.setUint16(34, 16, true);
    yaz(36, 'data'); v.setUint32(40, n * k * 2, true);
    for (let i = 0, at = 44; i < n; i++) for (let c = 0; c < k; c++, at += 2) {
      const s = Math.max(-1, Math.min(1, kanallar[c][i]));
      v.setInt16(at, s < 0 ? s * 32768 : s * 32767, true);
    }
    return new Blob([v.buffer], {type: 'audio/wav'});
  }
  const kanallari = ses => Array.from({length: ses.numberOfChannels}, (_, c) => ses.getChannelData(c));

  // Sunucudaki FFmpeg hazır ayarlarının karşılığı (music_room.EQ_PRESETS).
  const EQ = {
    sicaklik: [['peaking', 220, 1, 2.5], ['peaking', 3500, 1, -1]],
    netlik: [['highpass', 80, .7, 0], ['peaking', 3000, 1.2, 2.5], ['peaking', 300, 1, -2]],
    parlaklik: [['peaking', 9000, .8, 3]], bas_kes: [['highpass', 90, .7, 0]],
    yumusat: [['peaking', 4500, 1, -3], ['lowpass', 15000, .7, 0]],
  };

  // ITU-R BS.1770: K ağırlıklı, kapılı bütün ses yüksekliği (LUFS).
  async function yukseklik(ses) {
    const ctx = new OfflineAudioContext(ses.numberOfChannels, ses.length, ses.sampleRate), src = ctx.createBufferSource();
    const raf = ctx.createBiquadFilter(), kes = ctx.createBiquadFilter();
    raf.type = 'highshelf'; raf.frequency.value = 1681; raf.gain.value = 4; kes.type = 'highpass'; kes.frequency.value = 38; kes.Q.value = .5;
    src.buffer = ses; src.connect(raf).connect(kes).connect(ctx.destination); src.start();
    const k = kanallari(await ctx.startRendering()), adim = Math.round(ses.sampleRate * .1), guc = [];
    for (let at = 0; at + adim <= ses.length; at += adim) {
      let t = 0;
      for (const c of k) { let s = 0; for (let i = at; i < at + adim; i++) s += c[i] * c[i]; t += s / adim; }
      guc.push(t);
    }
    const blok = guc.length < 4 ? guc : guc.slice(3).map((_, i) => (guc[i] + guc[i + 1] + guc[i + 2] + guc[i + 3]) / 4);
    const lufs = x => -.691 + 10 * Math.log10(Math.max(x, 1e-12)), ort = a => a.reduce((x, y) => x + y, 0) / Math.max(1, a.length);
    const duyulan = blok.filter(x => lufs(x) > -70);
    const esik = lufs(ort(duyulan)) - 10;
    return duyulan.length ? lufs(ort(duyulan.filter(x => lufs(x) > esik))) : -70;
  }

  async function muzik(args) {
    const islem = ad => args.ops.find(o => o.op === ad);
    const ana = await coz(args.asset), kes = islem('kes'), bas = kes ? kes.start : 0;
    const sure = Math.min(ana.duration, kes ? kes.end : ana.duration) - bas;
    if (sure <= 0) throw new Error('Kesme aralığı şarkının süresini aşıyor.');
    const ctx = new OfflineAudioContext(2, Math.ceil(sure * HZ), HZ);
    const cal = (ses, hedef, kazanc, at = 0) => {
      const s = ctx.createBufferSource(), g = ctx.createGain();
      s.buffer = ses; g.gain.value = kazanc; s.connect(g).connect(hedef); s.start(0, at);
      return g;
    };
    const son = ctx.createGain(), altta = ctx.createGain();
    altta.connect(son); son.connect(ctx.destination);
    let uc = ctx.createGain();
    cal(ana, uc, 1, bas);
    for (const o of args.ops.filter(x => x.op === 'eq')) for (const [tur, hz, q, kazanc] of EQ[o.preset]) {
      const f = ctx.createBiquadFilter();
      f.type = tur; f.frequency.value = hz; f.Q.value = q; f.gain.value = kazanc;
      uc = uc.connect(f);
    }
    if (islem('sikistir')) {
      const c = ctx.createDynamicsCompressor();
      c.threshold.value = -18; c.ratio.value = 3; c.attack.value = .02; c.release.value = .25;
      uc = uc.connect(c);
    }
    const denge = ctx.createGain();
    denge.gain.value = args.ops.filter(o => o.op === 'denge').reduce((x, o) => x * db(o.db), 1);
    uc.connect(denge).connect(altta);
    for (const s of args.stems || []) cal(await coz(s.asset), altta, db(s.gain));
    if (args.speech) {  // konuşma sürerken şarkı kısılır
      const soz = await coz(args.speech.asset), k = kanallari(soz), adim = Math.round(HZ * .02), egri = new Float32Array(Math.max(2, Math.ceil(sure / .02)));
      for (let i = 0, g = 1; i < egri.length; i++) {
        let t = 0;
        for (const c of k) for (let j = i * adim; j < (i + 1) * adim && j < c.length; j++) t = Math.max(t, Math.abs(c[j]));
        const hedef = t > .03 ? Math.pow(t / .03, -7 / 8) : 1;
        g += (hedef - g) * (hedef < g ? .63 : .05);
        egri[i] = g;
      }
      altta.gain.setValueCurveAtTime(egri, 0, sure);
      cal(soz, son, 1);
    }
    const gecis = islem('gecis');
    if (gecis) {
      if (gecis.in) { son.gain.setValueAtTime(0, 0); son.gain.linearRampToValueAtTime(1, Math.min(gecis.in, sure)); }
      if (gecis.out) { const b = Math.max(gecis.in || 0, sure - gecis.out); son.gain.setValueAtTime(1, b); son.gain.linearRampToValueAtTime(0, sure); }
    }
    let ses = await ctx.startRendering();
    const hedef = islem('lufs'), kanal = kanallari(ses);
    let tepe = 1e-9;
    for (const c of kanal) for (let i = 0; i < c.length; i++) tepe = Math.max(tepe, Math.abs(c[i]));
    const kazanc = hedef ? Math.min(db(hedef.target - await yukseklik(ses)), db(-1.5) / tepe) : Math.min(1, 1 / tepe);
    if (Math.abs(kazanc - 1) > 1e-4) for (const c of kanal) for (let i = 0; i < c.length; i++) c[i] *= kazanc;
    const kucult = islem('kucult');
    if (!kucult) return [[args.name, wav(kanal, HZ)]];
    const hz = [44100, 32000, 24000, 16000].find(h => sure * h * 2 < 19 * 1024 * 1024) || 16000;  // Suno en çok 20 MB alır; tek kanal yeter
    return [[args.name.replace(/\.mp3$/i, '.wav'), wav([await tekKanal(ses, hz)], hz)]];
  }

  async function tekKanal(ses, hz) {
    const ctx = new OfflineAudioContext(1, Math.max(1, Math.ceil(ses.duration * hz)), hz), s = ctx.createBufferSource();
    s.buffer = ses; s.connect(ctx.destination); s.start();
    return (await ctx.startRendering()).getChannelData(0);
  }

  async function sesCikar(args) {
    let ses;
    try { ses = await coz(args.asset); } catch (_e) { throw new Error('Videonun sesi bu cihazda açılamadı ya da videoda ses yok.'); }
    const dosya = wav([await tekKanal(ses, args.hz)], args.hz);
    if (dosya.size > args.sinir) throw new Error('Video altı dakikadan uzun; sözü bir seferde dinleyemiyorum. Kısa bir bölümünü ya da altyazı dosyasını (SRT) ver.');
    return [['ses.wav', dosya]];
  }

  function sessizlikler(kanal, hz) {
    const adim = Math.round(hz * .01), esik = db(-45), n = Math.ceil(kanal[0].length / adim), out = [];
    for (let i = 0, bas = -1; i <= n; i++) {
      const sessiz = i < n && kanal.every(c => { for (let j = i * adim; j < (i + 1) * adim && j < c.length; j++) if (Math.abs(c[j]) > esik) return false; return true; });
      if (sessiz && bas < 0) bas = i;
      if (!sessiz && bas >= 0) { if ((i - bas) * 10 >= 2500) out.push([bas * 10, Math.min(i * 10, Math.round(kanal[0].length * 1000 / hz))]); bas = -1; }
    }
    return out;
  }

  async function bosluk(args, adlar) {
    const ara = args.gap_ms ?? 700, onayli = args.cuts || {}, pay = 600, parcalar = [], yer = [], bulgu = [];
    let at = 0, cok = 1;
    for (const [no, r] of args.recordings.entries()) {
      const ses = await coz(r.asset), uzun = Math.round(ses.duration * 1000);
      let kanal = kanallari(ses);
      cok = Math.max(cok, Math.min(2, kanal.length));
      for (const [a, b] of sessizlikler(kanal, HZ)) bulgu.push({asset: r.asset, name: adlar[r.asset], start_ms: a, end_ms: b, where: a <= 50 ? 'baş' : b >= uzun - 50 ? 'son' : 'iç'});
      const kes = (onayli[r.asset] || []).filter(([a, b]) => b - a > pay).map(([a, b]) => [a + pay / 2, b - pay / 2].map(ms => Math.round(ms * HZ / 1000)));
      if (kes.length) kanal = kanal.map(c => {
        const kalan = [];
        let p = 0;
        for (const [a, b] of kes.sort((x, y) => x[0] - y[0])) { kalan.push(c.subarray(p, a)); p = b; }
        kalan.push(c.subarray(p));
        const yeni = new Float32Array(kalan.reduce((t, x) => t + x.length, 0));
        kalan.reduce((t, x) => { yeni.set(x, t); return t + x.length; }, 0);
        return yeni;
      });
      const ms = Math.round(kanal[0].length * 1000 / HZ);
      yer.push({asset: r.asset, name: adlar[r.asset], start_ms: at, end_ms: at + ms, shortened: kes.length});
      at += ms + (no < args.recordings.length - 1 ? ara : 0);
      parcalar.push(kanal);
    }
    const bos = Math.round(ara * HZ / 1000), n = parcalar.reduce((t, p) => t + p[0].length, 0) + bos * (parcalar.length - 1);
    const out = Array.from({length: cok}, (_, c) => {
      const k = new Float32Array(n);
      parcalar.reduce((t, p) => { k.set(p[Math.min(c, p.length - 1)], t); return t + p[0].length + bos; }, 0);
      return k;
    });
    const varMi = Object.keys(onayli).length > 0;
    const rapor = {gap_ms: ara, layout: yer, inner_silences: bulgu, approved_cuts: varMi, rule: varMi
      ? 'Sahibin onayladığı kayıt içi sessizlikler kısaltıldı; geri kalan içerik aynen.' : 'Kayıtların içine dokunulmadı; yalnız aralarındaki boşluk hedefe getirildi.'};
    return [[varMi ? 'kayitlar-birlesik-onayli.wav' : 'kayitlar-birlesik.wav', wav(out, HZ)], ['bosluk-raporu.json', new Blob([JSON.stringify(rapor, null, 2)])]];
  }

  // ------------------------------------------------------------------ video

  // En çok iki satır; sığmazsa punto küçülür. Kutu: production_quality.caption_layout.
  function altyaziYaz(c, en, boy, kutu, metin) {
    const genis = en * kutu.max_width;
    let punto = Math.round(boy * kutu.size), satirlar;
    for (;; punto *= .92) {
      c.font = `600 ${punto}px Georgia,serif`;
      satirlar = [''];
      for (const k of metin.split(/\s+/)) {
        const dene = (satirlar.at(-1) + ' ' + k).trim();
        if (c.measureText(dene).width > genis && satirlar.at(-1)) satirlar.push(k); else satirlar[satirlar.length - 1] = dene;
      }
      if (punto < 12 || satirlar.length <= 2 && satirlar.every(s => c.measureText(s).width <= genis)) break;
    }
    const ara = punto * 1.25, alt = boy * kutu.box[3], ust = alt - ara * satirlar.length - punto * .5, g = Math.max(...satirlar.map(s => c.measureText(s).width)) + punto;
    c.save();
    c.fillStyle = 'rgba(8,12,22,.66)'; c.fillRect((en - g) / 2, ust, g, alt - ust);
    c.fillStyle = '#f7ebd2'; c.textAlign = 'center'; c.textBaseline = 'alphabetic';
    satirlar.forEach((s, i) => c.fillText(s, en / 2, ust + punto * 1.1 + i * ara));
    c.restore();
  }

  const olay = (v, ad, sure = 20000) => new Promise((tamam, olmadi) => {
    const saat = setTimeout(() => olmadi(new Error('Video bu cihazda açılamadı.')), sure);
    v.addEventListener(ad, () => { clearTimeout(saat); tamam(); }, {once: true});
    v.addEventListener('error', () => { clearTimeout(saat); olmadi(new Error('Video bu cihazda açılamadı.')); }, {once: true});
  });

  // Videoyu [bas, son) aralığında oynatıp tuvale çizer, sesiyle birlikte yeniden kaydeder. Döner: {blob, uzanti, ms}.
  async function kaydet({asset, bas = 0, son = 0, dikey = false, satirlar = [], kutu, sinir = EN_UZUN_SN * 1000, kare}) {
    if (typeof MediaRecorder === 'undefined' || !HTMLCanvasElement.prototype.captureStream) throw new Error('Bu cihaz video kaydedemiyor.');
    const url = URL.createObjectURL(await fetchAssetBlob(asset, 'video/mp4'));
    const v = document.createElement('video'), ctx = new AudioContext();
    let kayit = null;
    try {
      v.playsInline = true; v.preload = 'auto';
      const acildi = olay(v, 'loadeddata');
      v.src = url;
      await acildi;
      if (!v.videoWidth) throw new Error('Video bu cihazda açılamadı: görüntüsü okunamıyor.');
      if (!Number.isFinite(v.duration)) {  // tarayıcının kaydettiği WebM süresini yazmaz: sona sarınca öğrenilir
        const ogrenildi = olay(v, 'durationchange');
        v.currentTime = 1e7;
        await ogrenildi;
      }
      const uzun = v.duration * 1000, bitis = Math.min(uzun, son || uzun);
      if (bitis - bas < 500) throw new Error('İstenen aralık videonun süresini aşıyor.');
      if (bitis - bas > sinir) throw new Error('Video on dakikadan uzun; bir bölümünü söylersen onu yaparım.');
      const W = v.videoWidth, H = v.videoHeight, kirp = dikey && W * 16 > H * 9;
      const kaynak = kirp ? [(W - H * 9 / 16) / 2, 0, H * 9 / 16, H] : [0, 0, W, H];
      const oran = Math.min(1, (kare || 1920) / Math.max(dikey ? 1920 : W, dikey ? 1920 : H)), cift = x => Math.round(x / 2) * 2;
      const tuval = document.createElement('canvas');
      [tuval.width, tuval.height] = dikey ? [cift(1080 * oran), cift(1920 * oran)] : [cift(W * oran), cift(H * oran)];
      const c = tuval.getContext('2d', {alpha: false}), en = tuval.width, boy = tuval.height;
      const sigdir = kirp || !dikey ? [0, 0, en, boy] : (() => { const k = Math.min(en / W, boy / H); return [(en - W * k) / 2, (boy - H * k) / 2, W * k, H * k]; })();
      const ciz = () => {
        c.fillStyle = '#000'; c.fillRect(0, 0, en, boy);
        c.drawImage(v, ...kaynak, ...sigdir);
        const t = v.currentTime * 1000, soz = satirlar.find(s => t >= s[0] && t < s[1]);
        if (soz) altyaziYaz(c, en, boy, kutu, soz[2]);
      };
      await ctx.resume().catch(() => {});
      const sesli = !v.captureStream || v.captureStream().getAudioTracks().length > 0;
      const akis = tuval.captureStream(30);
      if (sesli) {
        if (ctx.state !== 'running') throw birak('Ses için ekrana bir kez dokunulması gerekiyor.');
        const cikis = ctx.createMediaStreamDestination();
        ctx.createMediaElementSource(v).connect(cikis);  // hoparlöre verilmez
        akis.addTrack(cikis.stream.getAudioTracks()[0]);
      } else v.muted = true;
      if (v.currentTime !== bas / 1000) { const sarildi = olay(v, 'seeked'); v.currentTime = bas / 1000; await sarildi; }
      ciz();
      const tur = cinecodeRecordingMime(sesli), parcalar = [];
      kayit = new MediaRecorder(akis, {...(tur ? {mimeType: tur} : {}), videoBitsPerSecond: Math.round(Math.max(2.5e6, en * boy * 3))});
      kayit.ondataavailable = e => { if (e.data?.size) parcalar.push(e.data); };
      const durdu = new Promise((tamam, olmadi) => { kayit.onstop = tamam; kayit.onerror = e => olmadi(e.error || new Error('Video kaydı kesildi.')); });
      const basladi = Date.now();
      kayit.start(500);
      await v.play();
      let kareler = 0, sonAn = -1, takildi = Date.now();
      await new Promise((tamam, olmadi) => {
        const nabiz = setInterval(() => { if (document.hidden) bitir(olmadi, birak('Ekran kapandı.')); else if (sonDokunus > basladi) bitir(olmadi, birak('Ekrana dokunuldu.')); }, 300);
        const bitir = (f, x) => { clearInterval(nabiz); f(x); };
        const adim = () => {
          if (v.currentTime !== sonAn) { sonAn = v.currentTime; takildi = Date.now(); kareler++; ciz(); }
          if (v.ended || v.currentTime * 1000 >= bitis) return bitir(tamam);
          if (Date.now() - takildi > 15000) return bitir(olmadi, new Error('Video oynarken takıldı.'));
          if (!document.hidden) requestAnimationFrame(adim);
        };
        adim();
      });
      v.pause(); kayit.stop();
      await durdu;
      const ms = Math.round(bitis - bas);
      if (kareler / (ms / 1000) < 15 && Math.max(en, boy) > 1300 && !kare) throw Object.assign(new Error('yavaş'), {yavas: true});
      const mp4 = tur.startsWith('video/mp4'), blob = new Blob(parcalar, {type: mp4 ? 'video/mp4' : 'video/webm'});
      if (blob.size < 1024) throw new Error('Kayıt boş çıktı; cihazın video kodlayıcısı bu boyutu desteklemiyor.');
      return {blob, uzanti: mp4 ? 'mp4' : 'webm', ms, en, boy, sesli};
    } finally {
      if (kayit && kayit.state !== 'inactive') { try { kayit.stop(); } catch (_e) {} }
      v.pause(); v.removeAttribute('src'); v.load();
      URL.revokeObjectURL(url);
      ctx.close().catch(() => {});
    }
  }
  // Cihaz büyük kareye yetişemezse aynı kayıt küçük kareyle alınır.
  const kayitAl = istek => kaydet(istek).catch(e => { if (e.yavas) return kaydet({...istek, kare: 1280}); throw e; });

  function srtOku(metin) {
    const ms = t => { const [s, d, k] = t.trim().replace('.', ',').split(':'), [sn, m] = k.split(','); return ((+s * 60 + +d) * 60 + +sn) * 1000 + +m.padEnd(3, '0').slice(0, 3); };
    return metin.replace(/^\ufeff/, '').replace(/\r\n/g, '\n').split(/\n\n+/).flatMap(b => {
      const s = b.trim().split('\n'), i = s.findIndex(x => x.includes('-->'));
      if (i < 0) return [];
      const [a, c] = s[i].split('-->').map(ms), soz = s.slice(i + 1).join(' ').trim();
      return soz && c > a ? [[a, c, soz]] : [];
    });
  }

  async function dikeyKesit(args) {
    const satirlar = args.srt ? srtOku(await (await fetchAssetBlob(args.srt)).text()) : [], out = [], rapor = [];
    for (const k of args.clips) {
      const r = await kayitAl({asset: args.asset, bas: k.start_ms, son: k.end_ms, dikey: true, satirlar, kutu: args.kutu});
      const ad = `dikey-kesit-${k.no}.${r.uzanti}`;
      out.push([ad, r.blob]);
      rapor.push({no: k.no, start_ms: k.start_ms, end_ms: k.end_ms, file: ad, captions: satirlar.some(s => s[1] > k.start_ms && s[0] < k.end_ms), duration_ms: r.ms});
    }
    out.push(['dikey-kesitler.json', new Blob([JSON.stringify({crop: 'orta 9:16', where: 'tablet ekranı', clips: rapor}, null, 2)])]);
    return out;
  }

  async function hazirVideo(args) {
    const r = await kayitAl({asset: args.asset, bas: args.bas, son: args.son, dikey: args.dikey, satirlar: args.satirlar, kutu: args.kutu, sinir: args.sinir_ms});
    const ek = [...(args.satirlar.length ? ['altyazılı'] : []), ...(args.dil ? [args.dil] : []), ...(args.dikey ? ['dikey'] : [])].join(' ');
    return [[args.name.replace(/\.[a-z0-9]{2,4}$/i, '').slice(0, 90) + ' - ' + (ek || 'kopya') + '.' + r.uzanti, r.blob]];
  }

  // ------------------------------------------------------------------ iş

  const ISLER = {music_process: a => muzik(a), ses_cikar: a => sesCikar(a), bosluk_sikilastir: (a, adlar) => bosluk(a, adlar), dikey_kesit: a => dikeyKesit(a), hazir_video: a => hazirVideo(a)};
  const VIDEO = new Set(['dikey_kesit', 'hazir_video']);

  async function gonder(is, ad, blob) {
    const ham = new Uint8Array(await blob.arrayBuffer());
    const ozet = [...new Uint8Array(await crypto.subtle.digest('SHA-256', ham))].map(x => x.toString(16).padStart(2, '0')).join('');
    const {upload} = await api('/api/ekran-istasyonu', {...is, action: 'upload_start', name: ad.replaceAll('/', '-'), size: ham.length, sha256: ozet});
    for (let at = 0; at < ham.length; at += PARCA) {
      let s = '';
      const p = ham.subarray(at, at + PARCA);
      for (let i = 0; i < p.length; i += 8192) s += String.fromCharCode(...p.subarray(i, i + 8192));
      await api('/api/ekran-istasyonu', {...is, action: 'upload_chunk', upload, offset: at, data: btoa(s)});
    }
    return upload;
  }

  async function calis() {
    if (mesgul || isPhone || !token || document.hidden || Date.now() - sonDokunus < BOSTA_MS) return false;
    mesgul = true;
    let nabiz = 0;
    try {
      for (let i = 0; kendiKurgu.mesgul; i++) {  // o da aynı anda sırasını sorar: kaydı varsa iş onundur
        if (i > 20) return false;
        await new Promise(r => setTimeout(r, 150));
      }
      const is = await api('/api/ekran-istasyonu', {action: 'claim'});
      if (!is.job) return false;
      const kimlik = {job: is.job, claim: is.claim}, {spec} = is;
      nabiz = setInterval(() => api('/api/ekran-istasyonu', {...kimlik, action: 'heartbeat'}).catch(() => {}), 45000);
      try {
        const cikti = await ISLER[spec.tool]({...spec.args, kutu: spec.args.kutu || spec.kutu}, Object.fromEntries(spec.files.map(f => [f.id, f.name])));
        const uploads = [];
        for (const [ad, blob] of cikti) uploads.push(await gonder(kimlik, ad, blob));
        await api('/api/ekran-istasyonu', {...kimlik, action: 'finish', uploads});
        return true;
      } catch (hata) {
        await api('/api/ekran-istasyonu', {...kimlik, action: hata.birak ? 'birak' : 'fail', error: String(hata?.message || hata).slice(0, 600)}).catch(() => {});
        return false;
      }
    } finally {
      clearInterval(nabiz);
      mesgul = false;
    }
  }

  if (!arayuzTuruKipi) degisinceCalistir(calis, {yedek: 15000, enAz: 4000});
  return {calis, isler: ISLER, get mesgul() { return mesgul; }};
})();
