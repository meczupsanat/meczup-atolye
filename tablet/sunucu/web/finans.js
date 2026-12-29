// S10 (SON_HAL 6y): Finans masası — günlük piyasa özeti, tarihli öngörü/öneri defteri ve isabet karnesi.
// Al-sat yok. Kart Bugün'de (telefonda Onay'da): Makro Analist → Finans → Meczup.
// L18 (Ö48): rapor ve masa tablette geniş pencerede (`showFinanceDesk`); Bugün'ün dar sütununda ve oda sohbetinde açılmaz.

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
    const heading = /^(\*\*|#+\s*)?(Gece → sabah|Gündem ve sebep-sonuç|Temel görünüm|Teknik görünüm|Dünden ders)(?![a-zçğıöşü])/i.test(line);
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
  if (phone) {
    const more = element('details', '', 'finance-card-more');
    more.append(element('summary', 'Raporu oku'));
    more.append(financeReportBody(item.body, item.forecast_items || []));
    card.append(more);
  }
  const row = element('div', '', 'flow-card-actions');
  if (!phone) row.append(studioButton('Raporu oku', () => showFinanceDesk()));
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
  row.append(element('small', 'Kaynak: ' + ({rapor: 'günlük rapor', sohbet: 'Finans sohbeti', meczup: 'Meczup sohbeti',
      zincir: 'Finans işinin teslimi', 'Araştırmacı bulgusu': 'Araştırmacı’nın bulgusu'}[item.source] || item.source)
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

function financeNumber(value, digits = 2) {
  return Number(value).toLocaleString(ekranYereli(), {minimumFractionDigits: digits, maximumFractionDigits: digits});
}

function financeSigned(value, digits = 2) {
  return value === null || value === undefined ? '—' : (value > 0 ? '+' : value < 0 ? '−' : '') + financeNumber(Math.abs(value), digits);
}

// "+%3,20", "−%9,63": işaret yüzdenin önünde.
const financeSignedPercent = value => financeSigned(value).replace(/^([+−]?)(?=\d)/, '$1%');

function financeDeskLine() {
  // Finans odası sohbetinin üstünde tek satır: son rapor ve karne; masa geniş pencerede açılır.
  const row = element('div', '', 'finance-desk-line');
  const text = element('span', 'Piyasa masası', 'sub');
  row.append(text, studioButton('Finans masası', () => showFinanceDesk()));
  api('/api/finans-masasi').then(data => {
    text.textContent = data.report ? 'Piyasa · ' + ekranMetni(data.report.day + ' · ' + data.karne_line)
      : 'İlk rapor her sabah 08:00’den sonra kendiliğinden gelir · ' + data.karne_line;
  }).catch(error => { text.textContent = error.message; });
  return row;
}

async function showFinanceDesk() {
  const panel = studioSection('Finans masası');
  const host = element('div', '', 'finance-desk');
  panel.append(host);
  await financeDesk(host);
}

function financePortfolio(p) {
  // L18 (soru 6): tek sanal portföy; Meczup'un önerileri kendiliğinden işleme döner, getirisi iki kıyasla ölçülür.
  const box = element('section', '', 'finance-portfolio');
  box.append(element('strong', 'Sanal portföy', 'finance-headline'));
  const count = p.meczup_trades + p.owner_trades;
  if (!count) {
    box.append(element('p', 'Henüz işlem yok. Meczup’un ilk “artır” önerisiyle ' + financeNumber(p.start_cents / 100, 0)
      + ' $ sanal parayla başlar. Gerçek para ve gerçek emir yok.', 'sub'));
    return box;
  }
  const table = element('table', '', 'finance-table finance-compare');
  const rows = [['Meczup’un portföyü', financeSignedPercent(p.return_pct)],
    ['Al ve tut (hepsine eşit, dokunmadan)', financeSignedPercent(p.hold_pct)],
    ['Hiç işlem yapmamak', '%' + financeNumber(0)]];
  for (const [name, value] of rows) {
    const tr = element('tr');
    tr.append(element('td', name), element('td', value));
    table.append(tr);
  }
  box.append(table);
  box.append(element('p', 'Değer ' + financeNumber(p.total_cents / 100) + ' $ · nakit ' + financeNumber(p.cash_cents / 100)
    + ' $ · komisyon ve kayma ' + financeNumber(p.cost_cents / 100) + ' $ · ' + p.started + ' tarihinden beri ' + count + ' işlem'
    + (p.owner_trades ? ' (' + p.owner_trades + ' tanesi senin)' : ''), 'sub'));
  const held = element('ul', '', 'finance-forecasts');
  for (const item of p.positions) held.append(element('li', item.label + ' · ' + financeNumber(item.value_cents / 100) + ' $', 'finance-forecast'));
  if (p.positions.length) box.append(held);
  const trades = companyDetails('Son sanal işlemler (' + p.trades.length + ')');
  const list = element('ul', '', 'finance-forecasts');
  for (const t of p.trades) {
    const row = element('li', '', 'finance-forecast');
    row.append(element('span', t.day + ' · ' + t.label + ' · ' + (t.side === 'al' ? 'alış' : 'satış') + ' · '
      + financeNumber(t.value_cents / 100) + ' $ · ' + (t.source === 'sahip' ? 'sen' : 'Meczup')));
    if (t.note) row.append(element('small', t.note));
    list.append(row);
  }
  trades.append(list);
  box.append(trades);
  return box;
}

function financeStrategyText(test) {
  const r = test.result;
  return test.label + ' · ' + test.fast + '/' + test.slow + ' gün · strateji %' + financeSigned(r.net) + ' · al ve tut %'
    + financeSigned(r.benchmark) + ' · en büyük düşüş %' + financeNumber(r.drawdown) + ' · ' + r.trades + ' işlem (son '
    + r.evaluated_bars + ' kayıt)';
}

function financeStrategy(strategy, refresh) {
  // L18 (K15): deneme Atölye'nin tuttuğu günlük seriyle; CSV gerekmez.
  const box = companyDetails('Strateji denemesi');
  box.append(element('p', 'Kısa ortalama uzun ortalamanın üstündeyken alımda kalan basit strateji, Atölye’nin kayıtlı günlük fiyatlarında denenir; sonuç yalnız son %30’dan. Komisyon %0,10 ve kayma %0,10 düşülür. Varsayımsaldır.', 'sub'));
  if (!strategy.options.length) {
    box.append(element('p', 'Henüz yeterli kayıt yok (araç başına en az 60 gün).'));
    return box;
  }
  const pick = studioSelect(strategy.options.map(o => [o.key, o.label + ' · ' + o.days + ' gün']));
  const fast = studioControl('input', {type: 'number', min: 2, max: 249, value: 10, required: true});
  const slow = studioControl('input', {type: 'number', min: 3, max: 250, value: 30, required: true});
  const run = studioForm('Geçmişte dene', () => financeAction({action: 'strategy', instrument: pick.value,
    fast: Number(fast.value), slow: Number(slow.value)}, refresh));
  run.form.classList.add('finance-strategy-form');
  run.form.append(studioField('Araç', pick), studioField('Kısa ortalama (gün)', fast), studioField('Uzun ortalama (gün)', slow), run.action);
  box.append(run.form);
  const list = element('ul', '', 'finance-forecasts');
  for (const test of strategy.tests) list.append(element('li', financeStrategyText(test), 'finance-forecast'));
  box.append(list);
  return box;
}

async function financeDesk(host) {
  // Geniş pencere: solda rapor, sağda sanal portföy; altta araç tablosu, öngörüler, karne, deneme, kaynaklar.
  const opened = new Set([...host.querySelectorAll('details[open] > summary')].map(s => s.textContent.replace(/ \(\d+\)$/, '')));
  const refresh = async () => financeDesk(host);
  let data;
  try {
    data = await api('/api/finans-masasi');
  } catch (error) {
    host.replaceChildren(element('p', error.message, 'studio-error'));
    return;
  }
  host.replaceChildren();
  const body = element('div', '', 'finance-desk-body');
  const left = element('div', '', 'finance-col');
  const right = element('div', '', 'finance-col');
  const market = element('div', '', 'finance-wide');
  body.append(element('p', (data.report ? 'Piyasa · ' + data.report.day : 'İlk rapor her sabah 08:00’den sonra kendiliğinden gelir')
    + ' · ' + data.karne_line + ' · ' + data.scope, 'sub finance-wide'));
  if (data.last_error) left.append(element('p', data.last_error, 'studio-error'));
  if (data.report) {
    left.append(element('strong', data.report.headline, 'finance-headline'));
    if (data.report.note) left.append(element('p', data.report.note, 'sub'));
    left.append(financeReportBody(data.report.body, (data.report.forecasts || []).map(f => f.text + (f.rationale ? ' · ' + f.rationale : ''))));
  }
  if (data.portfolio) right.append(financePortfolio(data.portfolio));
  if (data.snapshot?.length) {
    const table = element('table', '', 'finance-table');
    const head = element('tr');
    for (const h of ['Araç', 'Son', '1 gün', '1 hafta', '1 ay', 'RSI', 'Eğilim']) head.append(element('th', h));
    table.append(head);
    for (const s of data.snapshot) {
      const rate = s.class === 'faiz';
      const change = v => v === null || v === undefined ? '—' : rate ? financeSigned(v) + ' puan' : financeSignedPercent(v);
      const tr = element('tr');
      for (const cell of [s.label, s.last.toLocaleString(ekranYereli(), {maximumFractionDigits: s.last < 10 ? 4 : 2}),
        change(s.d1), change(s.w1), change(s.m1), s.rsi14 === null || s.rsi14 === undefined ? '—' : financeNumber(s.rsi14, 1), s.trend]) tr.append(element('td', String(cell)));
      table.append(tr);
    }
    const wrap = element('div', '', 'finance-table-wrap');
    wrap.append(table);
    market.append(wrap, element('p', 'RSI: son 14 günün hızı, 0–100; 70’in üstü aşırı alım, 30’un altı aşırı satım sayılır. PAXG: bir ons altına karşılık çıkarılan dijital varlık; altın fiyatı buradan okunur.', 'sub'));
  }
  const open = companyDetails('Açık öngörüler (' + data.open.length + ')');
  const openList = element('ul', '', 'finance-forecasts');
  for (const item of data.open) openList.append(financeForecastRow(item, refresh));
  if (!data.open.length) openList.append(element('li', 'Açık öngörü yok. Günlük raporda ya da sohbette Meczup öngörü verince buraya düşer.'));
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
  const boxes = element('div', '', 'finance-wide');
  boxes.append(open, done, karne, ...(data.strategy ? [financeStrategy(data.strategy, refresh)] : []), sources);
  for (const box of boxes.children) {
    if (opened.has(box.querySelector('summary').textContent.replace(/ \(\d+\)$/, ''))) box.open = true;
  }
  body.append(left, right, market, boxes);
  host.append(body);
}
