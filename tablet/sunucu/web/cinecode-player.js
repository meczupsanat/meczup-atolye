'use strict';
// MatePad-native 2.5D Painted-Frame + Flow Clip Studio Player, 6-Frame Contact Sheet,
// Audio-Envelope (Zarf) Reactive Amber Lamp, and FFmpeg-Free Offline Sound .webm Recorder.

async function fetchAssetBlob(assetId, expectedMime = '') {
  const resp = await fetch(queryPath('/api/eser-indir', {id: assetId}), {
    headers: {Authorization: 'Bearer ' + token}
  });
  if (!resp.ok) throw new Error('Sahne medya dosyası yüklenemedi (' + assetId.slice(0, 8) + ').');
  const raw = await resp.blob();
  return expectedMime ? new Blob([raw], {type: expectedMime}) : raw;
}

async function fetchAssetBlobUrl(assetId, expectedMime = '') {
  return URL.createObjectURL(await fetchAssetBlob(assetId, expectedMime));
}

// S26: Flow klibi kırparak sığdırılır (en-boy bozulmaz); bugüne kadar esnetiliyordu.
function drawCinecodeCover(ctx, canvas, media) {
  const vw = media.videoWidth || media.naturalWidth || canvas.width;
  const vh = media.videoHeight || media.naturalHeight || canvas.height;
  const k = Math.max(canvas.width / vw, canvas.height / vh);
  const sw = canvas.width / k;
  const sh = canvas.height / k;
  ctx.drawImage(media, (vw - sw) / 2, (vh - sh) / 2, sw, sh, 0, 0, canvas.width, canvas.height);
}

function cinecodeEase(t) {
  return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
}

function drawCinecodeScene(ctx, canvas, spec, scene, mediaEl, localT, alpha, ms) {
  ctx.save();
  ctx.globalAlpha = alpha;
  const envArr = spec.envelope || [];
  const hop = Math.max(10, spec.envelope_hop_ms || 50);
  const envIdx = envArr.length ? Math.min(envArr.length - 1, Math.max(0, Math.floor(ms / hop))) : -1;
  const env = envIdx >= 0 ? (envArr[envIdx] || 0) : 0.25;

  // S15: 3B mekân — WebGL tuvali (uc-mekan.js) çizilip buraya kopyalanır; cihaz yavaşsa ya da WebGL yoksa 2.5D çizilir.
  const space = scene.source_kind === 'space_3d' && spec._space && !spec._space.low ? spec._space : null;
  if (space && mediaEl) {
    ctx.drawImage(space.draw(scene.index, localT, env, ms), 0, 0, canvas.width, canvas.height);
  } else if (scene.source_kind === 'flow_clip' || scene.source_kind === 'flow_pending') {
    if (mediaEl && mediaEl.tagName === 'VIDEO' && mediaEl.readyState >= 2) {
      const clipDur = Math.max(0.2, mediaEl.duration || (scene.duration_ms / 1000));
      const targetSec = Math.max(0, ((ms - scene.start_ms) / 1000) % clipDur);
      if (Math.abs((mediaEl.currentTime || 0) - targetSec) > 0.3) {
        try { mediaEl.currentTime = targetSec; } catch (_e) {}
      }
      drawCinecodeCover(ctx, canvas, mediaEl);
    } else {
      ctx.fillStyle = '#101829';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.strokeStyle = '#c9963b';
      ctx.lineWidth = 3;
      ctx.strokeRect(24, 24, canvas.width - 48, canvas.height - 48);
      ctx.fillStyle = '#f3e7c9';
      ctx.font = Math.round(canvas.height * 0.042) + 'px Georgia,serif';
      ctx.textAlign = 'center';
      ctx.fillText(scene.source_kind === 'flow_pending' ? scene.asset_name : 'Flow Video Sahnesi: ' + scene.asset_name,
        canvas.width / 2, canvas.height * 0.5, canvas.width * 0.84);
    }
  } else if (mediaEl && mediaEl.complete && mediaEl.naturalWidth) {
    const p = cinecodeEase(Math.max(0, Math.min(1, localT)));
    const breathe = 1.0 + env * 0.009;
    const scale = (scene.camera.scale_from + (scene.camera.scale_to - scene.camera.scale_from) * p) * breathe;
    const w = canvas.width * scale;
    const h = canvas.height * scale;
    const ox = (canvas.width - w) / 2 + scene.camera.dx * canvas.width * p;
    const oy = (canvas.height - h) / 2 + scene.camera.dy * canvas.height * p;
    ctx.drawImage(mediaEl, ox, oy, w, h);
  }

  if (space && mediaEl) {
    // 3B atmosfer (ışık, toz, yağmur) mekânın içinde çizildi.
  } else if (scene.atmosphere === 'amber_lamp') {
    const flicker = 0.045 + 0.14 * env + 0.02 * Math.sin(localT * 14.0);
    const radius = canvas.width * (0.52 + 0.15 * env);
    const g = ctx.createRadialGradient(
      canvas.width * 0.78, canvas.height * 0.32, 20,
      canvas.width * 0.78, canvas.height * 0.32, radius
    );
    g.addColorStop(0, 'rgba(245,180,72,' + flicker.toFixed(3) + ')');
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  } else if (scene.atmosphere === 'night_dust') {
    ctx.fillStyle = 'rgba(245,220,165,' + (0.16 + 0.14 * env).toFixed(3) + ')';
    for (let k = 0; k < 18; k++) {
      const mx = (((k * 97 + localT * 110) % 100) / 100) * canvas.width;
      const my = (((k * 53 + Math.sin(localT * 4 + k) * 6 + 100) % 100) / 100) * canvas.height;
      ctx.beginPath();
      ctx.arc(mx, my, 1.5 + (k % 3), 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (scene.atmosphere === 'rain_window') {
    ctx.strokeStyle = 'rgba(195,215,240,0.24)';
    ctx.lineWidth = 1.2;
    for (let k = 0; k < 24; k++) {
      const rx = (((k * 73 + localT * 40) % 100) / 100) * canvas.width;
      const ry = (((k * 41 + localT * 260) % 100) / 100) * canvas.height;
      ctx.beginPath();
      ctx.moveTo(rx, ry);
      ctx.lineTo(rx - 4, ry + 18);
      ctx.stroke();
    }
  }

  const vig = ctx.createRadialGradient(
    canvas.width / 2, canvas.height / 2, canvas.width * 0.25,
    canvas.width / 2, canvas.height / 2, canvas.width * 0.72
  );
  vig.addColorStop(0, 'rgba(0,0,0,0)');
  vig.addColorStop(1, 'rgba(4,7,14,' + (0.52 - 0.08 * env).toFixed(3) + ')');
  ctx.fillStyle = vig;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  if (scene.lyric) {
    // GEL-026-C5: altyazı yeri sunucudan (9:16'da platform yazılarının üstünde, güvenli alanda).
    const cap = spec.caption || {box: [0.08, 0.84, 0.92, 0.94], baseline: 0.905, max_width: 0.80, size: 0.038};
    const [x0, y0, x1, y1] = cap.box;
    ctx.fillStyle = 'rgba(8,12,22,0.62)';
    ctx.fillRect(canvas.width * x0, canvas.height * y0, canvas.width * (x1 - x0), canvas.height * (y1 - y0));
    ctx.fillStyle = '#f7ebd2';
    ctx.font = Math.round(canvas.height * cap.size) + 'px Georgia,serif';
    ctx.textAlign = 'center';
    ctx.fillText(scene.lyric, canvas.width * (x0 + x1) / 2, canvas.height * cap.baseline, canvas.width * cap.max_width);
  }
  ctx.restore();
  return env;
}

function renderCinecodeAt(ctx, canvas, spec, mediaEls, ms) {
  ctx.fillStyle = '#05070d';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const idx = spec.scenes.findIndex(s => ms >= s.start_ms && ms < s.end_ms);
  const i = idx === -1 ? spec.scenes.length - 1 : idx;
  const s = spec.scenes[i];
  const local = (ms - s.start_ms) / Math.max(1, s.duration_ms);
  const env = drawCinecodeScene(ctx, canvas, spec, s, mediaEls[i], local, 1.0, ms);
  if (s.transition === 'crossfade' && i > 0 && (ms - s.start_ms) < 600) {
    const blend = 1 - (ms - s.start_ms) / 600;
    drawCinecodeScene(ctx, canvas, spec, spec.scenes[i - 1], mediaEls[i - 1], 1.0, blend, ms);
  } else if (s.transition === 'fade_black' && (ms - s.start_ms) < 450) {
    ctx.fillStyle = 'rgba(0,0,0,' + (1 - (ms - s.start_ms) / 450).toFixed(3) + ')';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
  }
  return env;
}

// L17: `auto` verilirse oynatıcı görünmeden kurulur ve {record, close} döner (kendi-kurgu.js kendisi kaydeder).
async function mountCinecodeLiveStudio(work, board, host, onUpdated, auto = null) {
  host.replaceChildren(element('p', '2.5D stüdyo sahnesi ve ses zarfı yükleniyor…', 'sub'));
  const blobUrls = [];
  let rafId = 0;
  let audioEl = null;
  const cleanup = () => {
    if (rafId) cancelAnimationFrame(rafId);
    if (audioEl) { try { audioEl.pause(); } catch (_e) {} }
    while (blobUrls.length) URL.revokeObjectURL(blobUrls.pop());
    if (spaceRef.space) { try { spaceRef.space.dispose(); } catch (_e) {} spaceRef.space = null; }
  };
  const spaceRef = {space: null};

  try {
    const spec = await api('/api/cinecode-islem', {
      work: work.id, action: 'player_spec', storyboard: board.id
    });
    let rawWavBuffer = null;
    if (spec.audio_asset) {
      const resp = await fetch(queryPath('/api/eser-indir', {id: spec.audio_asset}), {
        headers: {Authorization: 'Bearer ' + token}
      });
      if (resp.ok) {
        rawWavBuffer = await resp.arrayBuffer();
        const wavUrl = URL.createObjectURL(new Blob([rawWavBuffer], {type: 'audio/wav'}));
        blobUrls.push(wavUrl);
        audioEl = new Audio(wavUrl);
        audioEl.preload = 'auto';
      }
    }

    const mediaWarnings = [];
    const clipBlobs = new Map();
    const mediaEls = await Promise.all(spec.scenes.map(async (s, idx) => {
      if (s.source_kind === 'flow_pending' || !s.asset) return null;
      const blob = await fetchAssetBlob(s.asset, s.mime);
      const url = URL.createObjectURL(blob);
      blobUrls.push(url);
      if (s.source_kind === 'flow_clip') {
        // L17: kayıt sesi dosyanın kendisinden alınır; sayfanın güvenlik kuralı blob: adresini yeniden okutmaz (klip
        // sesi ve ses katmanları tablet kaydına bu yüzden hiç girmiyordu).
        clipBlobs.set(idx, blob);
        const v = document.createElement('video');
        v.src = url;
        v.muted = true;
        v.loop = true;
        v.volume = Math.min(1, s.clip_gain || 1);
        v.playsInline = true;
        v.preload = 'auto';
        await new Promise(res => {
          v.onloadedmetadata = () => res();
          v.onerror = () => res();
          setTimeout(res, 2500);
        });
        if (v.duration && v.duration * 1000 + 150 < s.duration_ms) {
          mediaWarnings.push(`Sahne ${idx + 1} (${s.asset_name}): Flow klibi ${(v.duration).toFixed(1)} sn, sahne ${(s.duration_ms / 1000).toFixed(1)} sn (döngü uygulanır).`);
        }
        return v;
      }
      const img = new Image();
      img.src = url;
      await new Promise(res => {
        img.onload = () => res();
        img.onerror = () => res();
        setTimeout(res, 2000);
      });
      if (s.source_kind === 'space_3d') {
        // S15: ön katmanlar (eserin kendi saydam görselleri) gerçek derinlikte düzlemlere dizilir.
        img.depthLayers = (await Promise.all((s.depth_layers || []).map(async layer => {
          const lurl = await fetchAssetBlobUrl(layer.asset, layer.mime);
          blobUrls.push(lurl);
          const li = new Image();
          li.src = lurl;
          await new Promise(res => { li.onload = () => res(); li.onerror = () => res(); setTimeout(res, 2000); });
          return li.naturalWidth ? li : null;
        }))).filter(Boolean);
      }
      return img;
    }));
    // S15: 3B mekân yalnız planda 3B sahne varsa yüklenir (kütüphane gömülü, ağ yok).
    const spaceNotes = [];
    if (spec.scenes.some(s => s.source_kind === 'space_3d')) {
      try {
        const mod = await import('/uc-mekan.js');
        spec._space = mod.createSpace(spec, mediaEls);
        spaceRef.space = spec._space;
        const slow = cinecodeSpaceSlow();
        if (slow) spec._space.low = true;
      } catch (_e) {
        spec._space = null;
        spaceNotes.push('3B mekân bu cihazda açılamadı (WebGL yok); 3B sahneler 2.5D çiziliyor.');
      }
    }

    // S26-b: sahne ses katmanları (insan sesi / efekt) canlı oynatmada sahne başlayınca çalar.
    const layerEls = await Promise.all(spec.scenes.map(async s => Promise.all((s.layers || []).map(async layer => {
      const blob = await fetchAssetBlob(layer.asset, 'audio/wav');
      const url = URL.createObjectURL(blob);
      blobUrls.push(url);
      const a = new Audio(url);
      a.volume = Math.min(1, layer.gain || 0.6);
      return {a, blob, offset: layer.offset_ms || 0, gain: layer.gain || 0.6};
    }))));
    let activeScene = -1;
    const activateScene = (i, ms, on) => {
      if (i === activeScene) return;
      activeScene = i;
      mediaEls.forEach((m, k) => {
        if (m && m.tagName === 'VIDEO') m.muted = !(on && k === i && spec.scenes[k].clip_audio === 'mix');
      });
      layerEls.forEach((list, k) => list.forEach(x => {
        x.a.pause();
        if (!on || k !== i) return;
        const at = (ms - spec.scenes[k].start_ms - x.offset) / 1000;
        if (at < 0) {
          setTimeout(() => { if (activeScene === k && playing) x.a.play().catch(() => {}); }, -at * 1000);
        } else {
          try { x.a.currentTime = at; } catch (_e) {}
          x.a.play().catch(() => {});
        }
      }));
    };

    if (!host.isConnected) { cleanup(); return; }
    host.replaceChildren();

    const wrap = element('section', '', 'cinecode-live-studio');
    const canvas = document.createElement('canvas');
    canvas.width = spec.width;
    canvas.height = spec.height;
    canvas.className = 'cinecode-live-canvas';
    const ctx = canvas.getContext('2d');

    const scrub = studioControl('input', {
      type: 'range', min: '0', max: String(spec.total_ms), value: '0', step: '40'
    });
    scrub.setAttribute('aria-label', 'Sahne zaman çubuğu');
    const clock = element('span', '0.0s / ' + (spec.total_ms / 1000).toFixed(1) + 's', 'cinecode-clock');
    const envBadge = element('span', spec.audio_asset ? 'Ses zarfı bağlı' : 'Sessiz önizleme', 'badge');

    let playing = false;
    let recording = false;
    let elapsed = 0;
    let lastTs = performance.now();

    // S15: tablet performansı ölçülür — 3B sahnede ortalama kare hızı 20'nin altındaysa bu cihazda 3B 2.5D'ye döner.
    const perfLine = element('p', '', 'sub cinecode-space-perf');
    const perf = {frames: 0, start: 0, last: 0};
    const paintPerf = () => {
      perfLine.replaceChildren();
      if (!spec._space) return;
      const slow = cinecodeSpaceSlow();
      if (slow) {
        perfLine.append(document.createTextNode('3B bu cihazda akıcı değil (ort. ' + slow.fps + ' kare/sn): burada 3B sahneler 2.5D çiziliyor. 3B kayıt için Atölye’yi bilgisayarın tarayıcısında aç. '),
          studioButton('3B’yi yine dene', () => { cinecodeSpaceSlow(null); spec._space.low = false; perf.frames = 0; paintPerf(); }));
      } else if (perf.measured) {
        perfLine.textContent = '3B akıcı (ort. ' + perf.measured + ' kare/sn).';
      }
    };
    const notePerf = (s3d, now) => {
      if (!spec._space || spec._space.low || !s3d) { perf.frames = 0; return; }
      if (!perf.frames) perf.start = now;
      perf.frames += 1;
      if (perf.frames >= 120) {
        const fps = Math.round(1000 * (perf.frames - 1) / Math.max(1, now - perf.start));
        perf.frames = 0;
        perf.measured = fps;
        // S29: kabul sihirbazı 3B kare hızını kanıt olarak kendisi okur (bir kez yeter; sonraki ölçüm üzerine yazar).
        if (typeof api === 'function') api('/api/kabul', {action: 'fps', fps, device_kind: isPhone ? 'telefon' : 'tablet'}).catch(() => {});
        if (fps < CINECODE_SPACE_MIN_FPS) { cinecodeSpaceSlow({fps, at: new Date().toISOString()}); spec._space.low = true; }
        paintPerf();
      }
    };
    const syncDraw = ms => {
      const idx = spec.scenes.findIndex(s => ms >= s.start_ms && ms < s.end_ms);
      notePerf(spec.scenes[idx]?.source_kind === 'space_3d', performance.now());
      activateScene(idx === -1 ? spec.scenes.length - 1 : idx, ms, playing && !recording);
      // S26-b: yeniden üretilen parçaların yerinde canlı oynatmada da Flow'un özgün sesi kısık.
      const live = spec.scenes[idx];
      const liveVideo = mediaEls[idx];
      if (playing && !recording && live && live.clip_audio === 'mix' && liveVideo && liveVideo.tagName === 'VIDEO') {
        const local = ms - live.start_ms;
        liveVideo.muted = (live.clip_mute || []).some(([a, b]) => local >= a && local < b);
      }
      const env = renderCinecodeAt(ctx, canvas, spec, mediaEls, ms);
      scrub.value = String(Math.round(ms));
      clock.textContent = (ms / 1000).toFixed(1) + 's / ' + (spec.total_ms / 1000).toFixed(1) + 's';
      if (spec.audio_asset) {
        envBadge.textContent = 'Amber ışık zarfı: %' + Math.round(env * 100);
      }
    };

    const tick = now => {
      if (!wrap.isConnected) { cleanup(); return; }
      if (playing && !recording) {
        if (audioEl && !audioEl.paused) {
          elapsed = audioEl.currentTime * 1000;
          if (elapsed >= spec.total_ms) {
            audioEl.currentTime = 0;
            elapsed = 0;
          }
        } else {
          elapsed = (elapsed + (now - lastTs)) % Math.max(1, spec.total_ms);
        }
        syncDraw(elapsed);
      }
      lastTs = now;
      rafId = requestAnimationFrame(tick);
    };

    const playBtn = studioButton('▶ Sesli Oynat / Duraklat', () => {
      if (recording) return;
      playing = !playing;
      activeScene = -1;
      if (!playing) layerEls.forEach(list => list.forEach(x => x.a.pause()));
      lastTs = performance.now();
      if (audioEl) {
        if (playing) {
          audioEl.currentTime = elapsed / 1000;
          audioEl.play().catch(() => {});
        } else {
          audioEl.pause();
        }
      }
      mediaEls.forEach(m => {
        if (m && m.tagName === 'VIDEO') {
          if (playing) m.play().catch(() => {}); else m.pause();
        }
      });
    });

    const rewindBtn = studioButton('⏮ Başa sar', () => {
      if (recording) return;
      elapsed = 0;
      if (audioEl) audioEl.currentTime = 0;
      syncDraw(0);
    });

    scrub.addEventListener('input', () => {
      if (recording) return;
      elapsed = Number(scrub.value) || 0;
      if (audioEl) audioEl.currentTime = elapsed / 1000;
      syncDraw(elapsed);
    });

    const sheetHost = element('div', '', 'cinecode-contact-sheet');
    // M17-c5: 6 karelik ön kontrol kolajı oynatıcı açılınca kendisi çizilir (yerel, maliyetsiz).
    const drawContactSheet = () => {
      sheetHost.replaceChildren(element('strong', '6 kare ön kontrol'));
      const ratios = [0.02, 0.2, 0.4, 0.6, 0.8, 0.94];
      for (const r of ratios) {
        const ms = Math.min(spec.total_ms - 10, Math.max(0, Math.round(spec.total_ms * r)));
        const thumb = document.createElement('canvas');
        thumb.width = 240;
        thumb.height = Math.round(240 * (spec.height / spec.width));
        const tctx = thumb.getContext('2d');
        renderCinecodeAt(tctx, thumb, spec, mediaEls, ms);
        const px = tctx.getImageData(0, 0, thumb.width, thumb.height).data;
        let lumSum = 0;
        for (let i = 0; i < px.length; i += 16) {
          lumSum += (0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]) / 255;
        }
        const avgLum = lumSum / Math.max(1, px.length / 16);
        const cell = element('figure', '', 'contact-sheet-cell');
        const note = avgLum < 0.035 ? 'Çok karanlık — ışığı aç' : avgLum > 0.82 ? 'Parlak — kontrastı koru' : 'Siluet dengeli';
        cell.append(thumb, element('figcaption', (ms / 1000).toFixed(1) + 's · ' + note));
        sheetHost.append(cell);
      }
      syncDraw(elapsed);
    };

    const recStatus = element('p', '', 'sub');
    const record = async () => {
      if (!spec.style_frames_approved) {
        throw new Error('Video kaydı öncesi en az 2 örnek sahne karesini onaylayın.');
      }
      if (spec.flow_pending) {
        throw new Error(spec.flow_pending + ' Flow sahnesi henüz gelmedi; video klipler yerleşince üretilir (Bugün → Flow’da üret).');
      }
      if (typeof MediaRecorder === 'undefined' || !canvas.captureStream) {
        throw new Error('Bu tarayıcı/WebView MediaRecorder desteklemiyor.');
      }
      playing = false;
      if (audioEl) audioEl.pause();
      recording = true;
      recBtn.disabled = true;
      recStatus.textContent = '2.5D sahne + ses gerçek zamanlı kaydediliyor…';

      let audioCtx = null;
      let activeRecorder = null;
      let wasHidden = false;
      const noteHidden = () => { if (document.hidden) wasHidden = true; };
      try {
        const stream = canvas.captureStream(spec.fps || 24);
        // S26: şarkı + (istendiyse) Flow klibinin sesi şarkının altında + sahne ses katmanları tek karışımda.
        const mixClips = spec.scenes.map((s, i) => [s, i]).filter(([s, i]) => s.clip_audio === 'mix' && clipBlobs.has(i));
        const hasLayers = spec.scenes.some(s => (s.layers || []).length);
        const withAudio = Boolean(rawWavBuffer) || mixClips.length > 0 || hasLayers;
        if (withAudio && (window.AudioContext || window.webkitAudioContext)) {
          const AC = window.AudioContext || window.webkitAudioContext;
          audioCtx = new AC();
          if (audioCtx.state === 'suspended') {
            try { await audioCtx.resume(); } catch (_e) {}
          }
          const dest = audioCtx.createMediaStreamDestination();
          const t0 = audioCtx.currentTime + 0.05;
          let scheduled = 0;
          const schedule = (buffer, at, until, gain, loop, mute = []) => {
            const src = audioCtx.createBufferSource();
            scheduled += 1;
            src.buffer = buffer;
            src.loop = loop;
            const g = audioCtx.createGain();
            g.gain.value = gain;
            // S26-b: yeniden üretilen parçaların yerinde Flow'un özgün sesi kısık.
            for (const [a, b] of mute) {
              g.gain.setValueAtTime(0, t0 + at + a / 1000);
              g.gain.setValueAtTime(gain, t0 + at + b / 1000);
            }
            src.connect(g).connect(dest);
            src.start(t0 + at);
            if (until) src.stop(t0 + until);
          };
          if (rawWavBuffer) schedule(await audioCtx.decodeAudioData(rawWavBuffer.slice(0)), 0, 0, 1, false);
          for (const [s, i] of mixClips) {
            try {
              const raw = await clipBlobs.get(i).arrayBuffer();
              schedule(await audioCtx.decodeAudioData(raw), s.start_ms / 1000, s.end_ms / 1000, s.clip_gain || 1, true, s.clip_mute || []);
            } catch (_e) { /* klibin sesi çözülemezse sahne sessiz kalır */ }
          }
          for (const [i, list] of layerEls.entries()) {
            for (const x of list) {
              try {
                const raw = await x.blob.arrayBuffer();
                schedule(await audioCtx.decodeAudioData(raw), (spec.scenes[i].start_ms + x.offset) / 1000,
                  spec.scenes[i].end_ms / 1000, x.gain, false);
              } catch (_e) {}
            }
          }
          // Hiç ses çözülemediyse boş ses izi eklenmez (kodlayıcı boş kayıt çıkarıyordu).
          if (scheduled) dest.stream.getAudioTracks().forEach(tr => stream.addTrack(tr));
        }
        // S8: cihaz MP4 (H.264 + AAC) kaydedebiliyorsa MP4; yoksa WebM (MP4'ü eşli bilgisayar üretir).
        const mime = cinecodeRecordingMime(stream.getAudioTracks().length > 0);
        const chunks = [];
        const recorder = new MediaRecorder(stream, mime ? {mimeType: mime, videoBitsPerSecond: 2_500_000} : {});
        recorder.ondataavailable = ev => { if (ev.data && ev.data.size > 0) chunks.push(ev.data); };
        const stopped = new Promise((resolve, reject) => {
          recorder.onstop = resolve;
          recorder.onerror = ev => reject(ev.error || new Error('Video kaydı kesildi. WebView kodlayıcısını kontrol et.'));
        });
        mediaEls.forEach(m => { if (m && m.tagName === 'VIDEO') { m.currentTime = 0; m.play().catch(() => {}); } });
        recorder.start(250);
        activeRecorder = recorder;
        document.addEventListener('visibilitychange', noteHidden);
        if (document.hidden) wasHidden = true;
        const startRec = performance.now();
        await new Promise((resolve, reject) => {
          const stepRec = () => {
            const cur = performance.now() - startRec;
            // Gizli sayfada kare çizilmez; donuk video yerine kayıt bırakılır, ekran dönünce baştan alınır.
            if (auto && wasHidden) { reject(Object.assign(new Error('Ekran kapandı.'), {hidden: true})); return; }
            syncDraw(Math.min(spec.total_ms - 1, cur));
            recStatus.textContent = 'Kaydediliyor: ' + (Math.min(spec.total_ms, cur) / 1000).toFixed(1) + ' / ' + (spec.total_ms / 1000).toFixed(1) + ' sn';
            if (cur >= spec.total_ms) {
              resolve();
            } else {
              requestAnimationFrame(stepRec);
            }
          };
          requestAnimationFrame(stepRec);
        });
        recorder.stop();
        await stopped;
        mediaEls.forEach(m => { if (m && m.tagName === 'VIDEO') m.pause(); });
        const blobType = mime.startsWith('video/mp4') ? 'video/mp4' : 'video/webm';
        const blob = new Blob(chunks, {type: blobType});
        if (!blob.size) throw new Error('Kayıt boş çıktı; cihaz WebView video kodlayıcısı bu çözünürlüğü desteklememiş olabilir.');
        recStatus.textContent = (blobType === 'video/mp4' ? 'MP4' : 'WebM') + ' video esere ve Kurgu Teslimler klasörüne arşivleniyor…';
        const uploadResp = await fetch(
          queryPath('/api/cinecode-webm', {work: work.id, storyboard: board.id, ...(spec.version ? {version: spec.version} : {})}),
          {
            method: 'POST',
            headers: {
              Authorization: 'Bearer ' + token,
              'Content-Type': 'application/octet-stream'
            },
            body: await blob.arrayBuffer()
          }
        );
        const saved = await uploadResp.json();
        if (!uploadResp.ok) throw new Error(saved.error || 'Video arşivlenemedi.');
        if (!auto) notify(saved.notice || 'Sesli 2.5D video esere kaydedildi.');
        recStatus.textContent = 'Tamamlandı: ' + (saved.video?.name || '25d-sahne') + (saved.station ? ' · ' + saved.station : '');
        if (onUpdated) await onUpdated(board.id);
      } finally {
        recording = false;
        recBtn.disabled = false;
        document.removeEventListener('visibilitychange', noteHidden);
        if (activeRecorder && activeRecorder.state !== 'inactive') { try { activeRecorder.stop(); } catch (_e) {} }
        if (audioCtx) { try { await audioCtx.close(); } catch (_e) {} }
      }
    };
    const recBtn = studioButton('🎬 Tablette Sesli Video Üret', record);

    const closeBtn = studioButton('Canlı stüdyoyu kapat', () => {
      cleanup();
      host.replaceChildren();
    });

    if (spec.flow_pending) {
      recBtn.disabled = true;
      recStatus.textContent = spec.flow_pending + ' Flow sahnesi bekleniyor; video klipler gelince üretilir.';
    }
    const controls = element('div', '', 'cinecode-controls');
    controls.append(playBtn, rewindBtn, scrub, clock, envBadge, recBtn, closeBtn);
    wrap.append(canvas, controls);
    for (const w of [...mediaWarnings, ...spaceNotes]) wrap.append(element('p', w, 'sub'));
    wrap.append(perfLine);
    paintPerf();
    wrap.append(recStatus, sheetHost);
    host.append(wrap);
    syncDraw(0);
    try { drawContactSheet(); } catch (_e) { sheetHost.replaceChildren(); }
    rafId = requestAnimationFrame(tick);
    return {record, close: () => { cleanup(); host.remove(); }};
  } catch (err) {
    cleanup();
    if (auto) throw err;
    host.replaceChildren(element('p', err.message, 'studio-error'));
  }
}

// S8: önce MP4 (H.264 + AAC), olmazsa WebM. Ses yoksa yalnız görüntü kodlayıcısına bakılır.
// S15: 3B performans eşiği ve cihaz başına kayıt (tek dokunuşla "3B'yi yine dene").
const CINECODE_SPACE_MIN_FPS = 20;
function cinecodeSpaceSlow(value) {
  const key = 'meczup-3b-yavas';
  try {
    if (value === undefined) return JSON.parse(localStorage.getItem(key) || 'null');
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch (_e) {}
  return null;
}

function cinecodeRecordingMime(withAudio) {
  if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') return '';
  const mp4 = withAudio ? ['video/mp4;codecs=avc1,mp4a.40.2', 'video/mp4;codecs=avc1.42E01E,mp4a.40.2']
                        : ['video/mp4;codecs=avc1', 'video/mp4;codecs=avc1.42E01E'];
  const webm = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'];
  return [...mp4, ...webm].find(m => MediaRecorder.isTypeSupported(m)) || '';
}
