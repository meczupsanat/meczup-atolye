// S10 (SON_HAL 6y): Finans masası — günlük piyasa özeti, tarihli öngörü/öneri defteri ve isabet karnesi.
// Al-sat yok. Kart Bugün'de (telefonda Onay'da): Makro Analist → Finans → Meczup. Masa Finans odası sohbetinin üstünde.

async function financeAction(body, refresh) {
  const result = await api('/api/finans-masasi', body);
  if (result.notice) notify(result.notice);
  if (refresh) await refresh();
  return result;
}

function financePercent(rate) {
  return rate === null || rate === undefined ? '—' : '%' + Math.round(rate * 100);
}

function financeReportBody(text, recorded = []) {
  // Rapor metni: BAŞLIK satırı kartın başlığında; ham ÖNGÖRÜ/ÖNERİ satırları yerine yalnız kayda geçenler listelenir.
  const box = element('div', '', 'finance-report-body');
  const lines = element('ul', '', 'finance-report-lines');
  for (const item of recorded) lines.append(element('li', item));
  for (const raw of String(text || '').split('\n')) {
    const line = raw.trim();
    if (!line || /^\**\s*BA[SŞ]LIK\s*\**\s*:/i.test(line)) continue;
    if (/^[\s\-*•]*\**\s*(ÖNGÖRÜ|ÖNERİ|ONGORU|ONERI)\s*\**\s*(→|->|=>|:)/i.test(line)) {
      continue;
    }
    const heading = /^(\*\*|#+\s*)?(Gündem ve sebep-sonuç|Temel görünüm|Teknik görünüm|Dünden ders)\b/i.test(line);
    box.append(element(heading ? 'strong' : 'p', line.replace(/^#+\s*/, '').replace(/\*\*/g, ''), heading ? 'finance-report-head' : ''));
  }
  if (lines.childElementCount) box.append(element('strong', 'Öngörü ve öneriler (tarihli kayıt)', 'finance-report-head'), lines);
  return box;
}

function financeCard(item, refresh, {phone = false} = {}) {
  // Bugün / telefon Onay kartı: kimden · ne · karne; Tamam ve Geri al.
  const card = element('article', '', 'flow-card finance-card');
  card.dataset.financeReport = item.id;
  card.dataset.card = 'finans-raporu';  // M23
  card.append(element('span', 'Finans (Makro Analist) → Meczup', 'flow-card-from'));
  card.append(element('strong', 'Günlük piyasa özeti · ' + item.day + ' · ' + item.headline, 'flow-card-head'));
  card.append(element('p', (item.forecasts ? item.forecasts + ' öngörü/öneri tarihli kayda geçti · ' : '') + item.karne_line
    + (item.note ? ' · ' + item.note : ''), 'flow-card-note'));
  const more = element('details', '', 'finance-card-more');
  more.append(element('summary', 'Raporu oku'));
  more.append(financeReportBody(item.body, item.forecast_items || []));
  card.append(more);
  const row = element('div', '', 'flow-card-actions');
  if (!phone && typeof showConversation === 'function') {
    row.append(studioButton('Finans masası', () => showConversation('finance')));
  }
  row.append(studioButton('Tamam', () => financeAction({action: 'seen', id: item.id}, refresh)));
  row.append(studioButton('Geri al', () => financeAction({action: 'undo', id: item.id}, refresh)));
  card.append(row);
  return card;
}

function financeForecastRow(item, refresh) {
  const row = element('li', '', 'finance-forecast finance-' + item.state);
  row.append(element('strong', item.text));
  row.append(element('span', ' · ' + item.detail + (item.result ? ' · ' + item.result : '')
    + (item.state === 'withdrawn' ? ' · geri çekildi' : item.state === 'void' ? ' · veri gelmedi (sayılmadı)' : '')));
  if (item.rationale) row.append(element('small', item.rationale));
  row.append(element('small', 'Kaynak: ' + ({rapor: 'günlük rapor', sohbet: 'Finans sohbeti', meczup: 'Meczup sohbeti'}[item.source] || item.source)
    + ' · ' + item.agent + ' · ' + String(item.created || '').slice(0, 10)));
  if (item.withdrawable) row.append(studioButton('Geri çek', () => financeAction({action: 'withdraw', id: item.id}, refresh)));
  return row;
}

function financeKarne(card) {
  const box = element('div', '', 'finance-karne');
  box.append(element('p', card.verdict, 'finance-verdict finance-' + card.level));
  const parts = ['Sonuçlanan ' + card.settled, 'isabet ' + financePercent(card.rate),
    'temel çizgi ' + financePercent(card.naive_rate), 'açık ' + card.open];
  if (card.withdrawn) parts.push('geri çekilen ' + card.withdrawn);
  if (card.void) parts.push('verisi gelmeyen ' + card.void);
  box.append(element('p', parts.join(' · ')));
  const groups = [['Ufuk', card.by_horizon, k => k + ' gün'], ['Sınıf', card.by_class, k => k],
    ['Güven', card.by_confidence, k => k], ['Kaynak', card.by_source, k => k]];
  for (const [label, data, name] of groups) {
    const keys = Object.keys(data || {});
    if (!keys.length) continue;
    box.append(element('p', label + ': ' + keys.map(k => name(k) + ' ' + financePercent(data[k].rate) + ' (' + data[k].n + ')').join(' · '), 'sub'));
  }
  box.append(element('small', card.rule));
  return box;
}

async function financeDesk(host) {
  // Finans odası sohbetinin üstünde: son rapor, açık öngörüler, karne, kaynaklar.
  const refresh = async () => financeDesk(host);
  let data;
  try {
    data = await api('/api/finans-masasi');
  } catch (error) {
    host.replaceChildren(element('p', error.message, 'studio-error'));
    return;
  }
  host.replaceChildren();
  const summary = element('summary', data.report
    ? 'Piyasa · ' + data.report.day + ' · ' + data.karne_line
    : 'Piyasa masası · ilk rapor her sabah 08:00’den sonra kendiliğinden gelir · ' + data.karne_line);
  host.append(summary);
  const body = element('div', '', 'finance-desk-body');
  body.append(element('p', data.scope, 'sub'));
  if (data.last_error) body.append(element('p', data.last_error, 'studio-error'));
  if (data.report) {
    body.append(element('strong', data.report.headline, 'finance-headline'));
    if (data.report.note) body.append(element('p', data.report.note, 'sub'));
    body.append(financeReportBody(data.report.body, (data.report.forecasts || []).map(f => f.text + (f.rationale ? ' · ' + f.rationale : ''))));
  }
  if (data.snapshot?.length) {
    const table = element('table', '', 'finance-table');
    const head = element('tr');
    for (const h of ['Araç', 'Son', '1 gün', '1 hafta', '1 ay', 'RSI', 'Eğilim']) head.append(element('th', h));
    table.append(head);
    for (const s of data.snapshot) {
      const rate = s.class === 'faiz';
      const change = v => v === null || v === undefined ? '—' : (v > 0 ? '+' : '') + v.toFixed(2).replace('.', ',') + (rate ? ' p' : '%');
      const tr = element('tr');
      for (const cell of [s.label, s.last.toLocaleString(ekranYereli(), {maximumFractionDigits: s.last < 10 ? 4 : 2}),
        change(s.d1), change(s.w1), change(s.m1), s.rsi14 ?? '—', s.trend]) tr.append(element('td', String(cell)));
      table.append(tr);
    }
    const wrap = element('div', '', 'finance-table-wrap');
    wrap.append(table);
    body.append(wrap);
  }
  const open = companyDetails('Açık öngörüler (' + data.open.length + ')');
  const openList = element('ul', '', 'finance-forecasts');
  for (const item of data.open) openList.append(financeForecastRow(item, refresh));
  if (!data.open.length) openList.append(element('li', 'Açık öngörü yok. Raporda ya da bu sohbette “ÖNGÖRÜ →” satırıyla kayda geçer.'));
  open.append(openList);
  const done = companyDetails('Sonuçlananlar');
  const doneList = element('ul', '', 'finance-forecasts');
  for (const item of data.done) doneList.append(financeForecastRow(item, refresh));
  if (!data.done.length) doneList.append(element('li', 'Henüz vadesi gelen öngörü yok.'));
  done.append(doneList);
  const karne = companyDetails('İsabet karnesi');
  karne.append(financeKarne(data.karne));
  const sources = companyDetails('Veri kaynakları');
  for (const text of Object.values(data.sources || {})) sources.append(element('p', text));
  sources.append(element('p', data.unavailable, 'sub'));
  body.append(open, done, karne, sources);
  host.append(body);
}
