// S26 (4 Aralık 2026): "Flow'da üret" kartı. Google Flow'un API'si yok; kart bir onay değil, sahibin işidir:
// istemi kopyala → Flow'da üret → klibi getir. Klip istendiği sahneye kendiliğinden yerleşir; tek dokunuşla geri alınır.

async function flowUploadClip(request, file) {
  if (!file || !file.size || file.size > 128 * 1024 * 1024) {
    throw new Error('Flow klibi 1 bayt ile 128 MB arasında olmalı.');
  }
  const response = await fetch(queryPath('/api/eser-dosya', {work:request.work, name:file.name, flow_request:request.id,
    request_id:newRequestId()}), {
    method:'POST', headers:{Authorization:'Bearer ' + token, 'Content-Type':'application/octet-stream',
      ...(isPhone ? {'X-Meczup-Device':'phone'} : {})}, body:file
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Klip yüklenemedi.');
  return result;
}

async function flowCopy(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (_e) {
    const area = element('textarea');
    area.value = text;
    document.body.append(area);
    area.select();
    try { document.execCommand('copy'); } finally { area.remove(); }
  }
}

// C10a: aynı kişinin önceki sahnedeki karesi. Yeni düğme yok: kare, istem kopyalanınca bir kez cihaza iner.
const flowKareIndi = new Set();
function flowExamples(request) {
  const box = element('div', '', 'flow-card-examples');
  for (const one of request.ornekler) {
    const from = one.sahne ? one.sahne + ' klibinden' : 'senin görselinden';
    const note = element('span', `${one.ad}: ${from}. Bu kareyi Flow’a istemle birlikte ekle.`);
    const img = element('img');
    img.alt = `${one.ad} örnek kare`;
    workThumb(one.asset).then(url => {
      if (url) { img.src = url; box.append(img, note); return; }
      note.textContent = `${one.ad}: örnek karesi tablette, bu kartta.`;  // telefon eser dosyasını indiremez
      box.append(note);
    });
  }
  return box;
}

async function flowTakeExamples(request) {
  if (typeof isPhone !== 'undefined' && isPhone) return false;
  const fresh = (request.ornekler || []).filter(one => !flowKareIndi.has(one.asset));
  for (const one of fresh) {
    await downloadWorkAsset(one.asset, `ornek-${one.ad}.jpg`.replace(/[^\p{L}\p{N}.-]+/gu, '-'));
    flowKareIndi.add(one.asset);
  }
  return fresh.length > 0;
}

function flowRequestCard(request, refresh, {showWork = false} = {}) {
  const card = element('article', '', 'flow-card');
  card.dataset.flowRequest = request.id;
  card.dataset.card = 'flow-sahnesi';  // M23
  card.setAttribute('aria-label', request.headline);
  card.append(element('span', 'Görsel ve Kurgu → Meczup', 'flow-card-from'));
  card.append(element('strong', request.headline, 'flow-card-head'));
  if (showWork && request.work_title) card.append(element('span', request.work_title, 'flow-card-work'));
  const lines = (request.checks && request.checks.lines) || [];
  if (request.state === 'yerlesti' || request.state === 'geldi') {
    card.classList.add('flow-card-done');
    card.append(element('p', [request.state_label, ...lines].join(' · '), 'flow-card-note'));
    card.append(studioButton('Geri al', async () => {
      const result = await api('/api/flow-istek', {action:'undo', id:request.id});
      notify(result.notice);
      await refresh();
    }));
    return card;
  }
  if (request.state === 'uyumsuz') {
    card.classList.add('flow-card-warn');
    card.append(element('p', lines.join(' '), 'flow-card-note'));
    card.append(studioButton('Yine de yerleştir (kırpılır)', async () => {
      const result = await api('/api/flow-istek', {action:'force', id:request.id, asset:request.asset});
      notify(result.notice);
      await refresh();
    }), studioButton('Klibi çıkar', async () => {
      await api('/api/flow-istek', {action:'undo', id:request.id});
      await refresh();
    }));
  }
  const prompt = element('textarea', '', 'flow-card-prompt');
  prompt.readOnly = true;
  prompt.value = request.prompt;
  prompt.rows = 4;
  prompt.setAttribute('aria-label', request.label + ' için Flow istemi');
  const file = element('input');
  file.type = 'file';
  file.accept = 'video/mp4,video/webm,.mp4,.webm';
  file.hidden = true;
  file.addEventListener('change', async () => {
    const picked = file.files[0];
    file.value = '';
    if (!picked) return;
    try {
      const result = await flowUploadClip(request, picked);
      notify(result.flow_notice || 'Klip esere eklendi.');
    } catch (error) {
      notify(error.message, true);
    }
    await refresh();
  });
  card.append(prompt, file);
  if (request.ornekler?.length) card.append(flowExamples(request));
  card.append(
    studioButton('İstemi kopyala', async () => {
      await flowCopy(request.prompt);
      const took = await flowTakeExamples(request);
      notify('İstem kopyalandı; Flow’a yapıştır.' + (took ? ' Örnek kare de indi, istemle birlikte ekle.' : ''));
    }),
    studioButton('Klibi getir', () => file.click()),
    studioButton('Gerek yok', async () => {
      await api('/api/flow-istek', {action:'cancel', id:request.id});
      await refresh();
    }));
  return card;
}

// Esere başka yoldan gelen klip birden çok sahneye uyuyorsa tek satır soru.
function flowUnmatchedLine(item, refresh) {
  const line = element('div', '', 'chat-select-ask flow-unmatched');
  line.setAttribute('role', 'group');
  line.setAttribute('aria-label', 'Flow klibi hangi sahneye ait?');
  line.append(element('span', `Flow klibi geldi (${item.name}): hangi sahne?`));
  for (const option of item.options) {
    line.append(studioButton(`${option.label} · ${option.aspect} · ${option.seconds} sn`, async () => {
      const result = await api('/api/flow-istek', {action:'attach', id:option.id, asset:item.asset});
      notify(result.notice);
      await refresh();
    }));
  }
  line.append(studioButton('Flow klibi değil', async () => {
    await api('/api/flow-istek', {action:'dismiss', asset:item.asset});
    await refresh();
  }));
  return line;
}

// S26-b: Atölye klip sesini dinledi; beğenmediği yeri yeniden üretti (Geri al) ya da efekt ElevenLabs bekliyor.
function flowSoundLine(item, refresh) {
  const line = element('div', '', 'flow-card flow-sound');
  line.append(element('p', item.text, 'flow-card-note'));
  if (item.undo) {
    line.append(studioButton('Geri al (Flow’un özgün sesi)', async () => {
      const result = await api('/api/flow-ses', {action:'undo', id:item.request});
      notify(result.notice);
      await refresh();
    }));
  }
  line.append(studioButton('Tamam', async () => {
    await api('/api/flow-ses', {action:'seen', id:item.request});
    await refresh();
  }));
  return line;
}

// ElevenLabs önerisi: gerekçesiyle bir kez; almak sahibin kararı. Anahtar girilince bekleyen efektler üretilir.
function flowOfferCard(offer, refresh) {
  const card = element('div', '', 'flow-card flow-offer');
  card.append(element('p', offer.text, 'flow-card-note'));
  if (isPhone) {
    // S9: anahtar telefondan girilmez (kasaya ana cihazda yazılır).
    card.append(element('p', 'Anahtarı ana cihazda bağla.', 'flow-card-note'), studioButton('Şimdilik değil', async () => {
      await api('/api/flow-ses', {action:'dismiss_offer'});
      await refresh();
    }));
    return card;
  }
  const key = element('input');
  key.type = 'password';
  key.autocomplete = 'off';
  key.placeholder = 'ElevenLabs API anahtarı';
  key.setAttribute('aria-label', 'ElevenLabs API anahtarı');
  card.append(key, studioButton('Anahtarı bağla', async () => {
    const result = await api('/api/flow-ses', {action:'eleven_connect', api_key:key.value.trim()});
    key.value = '';
    notify(result.notice);
    await refresh();
  }), studioButton('Şimdilik değil', async () => {
    await api('/api/flow-ses', {action:'dismiss_offer'});
    await refresh();
  }));
  return card;
}

function flowBrakeLine(refresh) {
  const line = element('div', '', 'flow-card flow-brake');
  line.append(element('p', 'ElevenLabs aylık kredisinin %80’i doldu; bekleyen efektleri üretmedim. Bu ay devam edeyim mi? (Krediyi aşacak efekt yine üretilmez.)', 'flow-card-note'),
    studioButton('Bu ay devam et', async () => {
      const result = await api('/api/flow-ses', {action:'continue_month'});
      notify(result.notice);
      await refresh();
    }));
  return line;
}

function flowSection(flow, refresh, options = {}) {
  const requests = (flow && flow.requests) || [];
  const unmatched = (flow && flow.unmatched) || [];
  const sound = (flow && flow.sound) || [];
  const offer = flow && flow.offer;
  const brake = flow && flow.brake;
  if (!requests.length && !unmatched.length && !sound.length && !offer && !brake) return null;
  const box = element('section', '', 'flow-cards');
  box.setAttribute('aria-label', 'Flow’da üretilecek sahneler');
  if (offer) box.append(flowOfferCard(offer, refresh));
  if (brake) box.append(flowBrakeLine(refresh));
  sound.forEach(item => box.append(flowSoundLine(item, refresh)));
  unmatched.forEach(item => box.append(flowUnmatchedLine(item, refresh)));
  requests.forEach(request => box.append(flowRequestCard(request, refresh, options)));
  return box;
}
