// 6v (4 Aralık 2026): müziği Atölye Suno'da kendisi üretir. Kartlar yalnız dikkat isteyen anlar içindir:
// kredi freni / kalanı aşan iş (onay), Suno'da elle yapılacak iş (söz birebir), soru, hata, tamam + Geri al.

async function sunoAction(body, refresh) {
  const result = await api('/api/suno', body);
  if (result.notice) notify(result.notice);
  if (refresh) await refresh();
  return result;
}

async function sunoCopy(text) {
  if (typeof flowCopy === 'function') return flowCopy(text);
  await navigator.clipboard.writeText(text);
}

function sunoCard(job, refresh, {showWork = false} = {}) {
  const card = element('article', '', 'flow-card suno-card');
  card.dataset.card = 'suno-isi';  // M23
  card.dataset.sunoJob = job.id;
  card.append(element('span', 'Müzik Atölyesi → Meczup', 'flow-card-from'));
  card.append(element('strong', 'Suno · ' + job.kind_label + (job.title ? ' · ' + job.title : ''), 'flow-card-head'));
  if (showWork && job.work_title) card.append(element('span', job.work_title, 'flow-card-work'));
  card.append(element('p', job.state_label + (job.note ? ' · ' + job.note : ''), 'flow-card-note'));
  const row = element('div', '', 'flow-card-actions');
  if (job.state === 'onay') {
    row.append(studioButton(job.reason === 'fren' ? 'Bu ay devam et' : 'Onayla ve üret',
      () => sunoAction({action:'approve', id:job.id}, refresh)));
    row.append(studioButton('İptal', () => sunoAction({action:'cancel', id:job.id}, refresh)));
  } else if (job.state === 'soru') {
    for (const option of job.params?.options || []) {
      row.append(studioButton(option.label, () => sunoAction({action:'answer', id:job.id, choice:option.id}, refresh)));
    }
    row.append(studioButton('İptal', () => sunoAction({action:'cancel', id:job.id}, refresh)));
  } else if (job.state === 'elle') {
    if (job.lyrics) {
      const pre = element('pre', job.lyrics, 'suno-lyrics');
      card.append(pre);
      row.append(studioButton('Sözleri kopyala', async () => { await sunoCopy(job.lyrics); notify('Sözler kopyalandı (birebir).'); }));
    }
    if (job.style) row.append(studioButton('Tarzı kopyala', async () => { await sunoCopy(job.style); notify('Tarz kopyalandı.'); }));
    row.append(studioLink('Suno’yu aç', 'https://suno.com/create'));
    row.append(studioButton('Tamam', () => sunoAction({action:'seen', id:job.id}, refresh)));
  } else if (job.state === 'baglanti') {
    // S9: bağlantı (OAuth) ana cihazda; telefon yalnız söyler.
    if (isPhone) card.append(element('p', 'Suno’yu ana cihazda bağla (Müzik paneli).', 'flow-card-note'));
    else row.append(studioButton('Suno’yu bağla', () => connectMcpPreset('suno_official', refresh)));
  } else if (job.state === 'secim' || job.state === 'tamam') {
    // Suno indirme hakkı sınırlı: sürümleri Suno'da dinle, yalnız seçtiğini indir (aynı şarkı yeniden sayılmaz).
    (job.clips || []).forEach((clip, index) => {
      if (clip.downloaded) return;
      if (clip.listen) row.append(studioLink('Sürüm ' + (index + 1) + '’i Suno’da dinle', clip.listen));
      if (clip.id) row.append(studioButton('Sürüm ' + (index + 1) + '’i indir',
        () => sunoAction({action:'choose', id:job.id, clip:clip.id}, refresh)));
    });
  }
  if (job.state === 'secim') {
    row.append(studioButton('Şimdilik değil', () => sunoAction({action:'seen', id:job.id}, refresh)));
  } else if (job.state === 'tamam') {
    if (!isPhone) for (const out of job.assets || []) row.append(studioButton(out.name, () => downloadWorkAsset(out.asset, out.name)));
    row.append(studioButton('Geri al', () => sunoAction({action:'undo', id:job.id}, refresh)));
    row.append(studioButton('Tamam', () => sunoAction({action:'seen', id:job.id}, refresh)));
  } else if (job.state === 'hata') {
    row.append(studioButton('Tamam', () => sunoAction({action:'seen', id:job.id}, refresh)));
  }
  if (row.childElementCount) card.append(row);
  return card;
}

function musicOpCard(op, refresh, {showWork = false} = {}) {
  const card = element('article', '', 'flow-card suno-card music-op-card');
  card.dataset.card = 'muzik-odasi-isi';  // M23
  card.append(element('span', 'Müzik Atölyesi (Ses Prodüktörü) → Meczup', 'flow-card-from'));
  card.append(element('strong', 'Müzik odası · ' + op.label, 'flow-card-head'));
  if (showWork && op.work_title) card.append(element('span', op.work_title, 'flow-card-work'));
  card.append(element('p', op.state_label + (op.note ? ' · ' + op.note : ''), 'flow-card-note'));
  const row = element('div', '', 'flow-card-actions');
  if (!isPhone) for (const out of op.outputs || []) row.append(studioButton(out.name, () => downloadWorkAsset(out.asset, out.name)));
  if (op.undo) row.append(studioButton('Geri al', async () => { const r = await api('/api/muzik-odasi', {action:'undo', id:op.id}); notify(r.notice); await refresh(); }));
  if (['tamam', 'hata', 'soru'].includes(op.state)) row.append(studioButton('Tamam', async () => { await api('/api/muzik-odasi', {action:'seen', id:op.id}); await refresh(); }));
  if (row.childElementCount) card.append(row);
  return card;
}

function sunoSection(items, refresh, options = {}, music = []) {
  if ((!items || !items.length) && (!music || !music.length)) return null;
  const host = element('section', '', 'flow-section suno-section');
  for (const job of items || []) host.append(sunoCard(job, refresh, options));
  for (const op of music || []) host.append(musicOpCard(op, refresh, options));
  return host;
}

async function sunoPanel(work, host) {
  // Müzik paneli: bağlantı, yetenek haritası, kredi ve bu eserin Suno işleri.
  const refresh = async () => sunoPanel(work, host);
  const data = await api(queryPath('/api/suno', {work:work.id}));
  host.replaceChildren();
  if (data.connected) {
    host.append(element('p', 'Suno bağlı · ' + data.tools + ' araç · ' + data.capabilities, 'suno-caps'));
    if (data.skipped?.length) host.append(element('small', 'Şeması desteklenmeyen araçlar: '
      + data.skipped.map(s => s.name + ' (' + s.reason + ')').join(', ')));
    host.append(studioButton('Bağlantıyı kaldır', async () => {
      await api('/api/mcp-araclari', {action:'forget', server:data.server}); await refresh();
    }));
  } else {
    host.append(studioButton(data.known ? 'Suno’yu yeniden bağla' : 'Suno’yu bağla', () => connectMcpPreset('suno_official', refresh)));
  }
  const c = data.credits || {};
  const line = element('p', 'Bu ay Suno kredisi: ' + c.used + ' / ' + c.total + ' kullanıldı'
    + (c.source === 'yerel' ? ' (Suno kredi aracı yok: Atölye kendi harcamasını sayıyor)' : '')
    + (c.continued ? ' · %80 freni bu ay kaldırıldı' : '')
    + (data.downloads ? ' · indirme ' + data.downloads.used + ' / ' + data.downloads.limit : ''), 'suno-credits');
  host.append(line);
  if (c.source !== 'suno') {
    const input = studioControl('input', {type:'number', min:10, max:100000, value:c.total, 'aria-label':'Aylık Suno kredisi'});
    input.addEventListener('change', () => sunoAction({action:'monthly', value:Number(input.value)}, refresh));
    host.append(studioField('Aylık Suno kredisi', input));
  }
  if (data.studio) {
    host.append(element('p', data.studio.text, 'suno-studio'),
      studioButton('Şimdilik değil', () => sunoAction({action:'dismiss_studio'}, refresh)));
  }
  for (const job of data.jobs || []) host.append(sunoCard(job, refresh));
  for (const op of data.music_ops || []) host.append(musicOpCard(op, refresh));
}
