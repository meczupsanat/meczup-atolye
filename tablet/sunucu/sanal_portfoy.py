"""L18 (K15, soru 6) · Tek sanal portföy (sahip, 16 Aralık 2026: "A").

Eskiden iki ayrı portföy vardı ve ikisi de bir esere bağlıydı: Finans odasındaki (yalnız Coinbase kripto, eser seçiliyken
görünür) ve eser kartındaki (fiyat ve CSV ekstre elle). Meczup'un "ÖNERİ →" satırları hiçbirine yansımıyordu; karne
yalnız yön isabetini ölçüyordu. Şimdi tek portföy, esere bağlı değil; gerçek para ve gerçek emir yok.

Refleks (şablon değil):

* **Başlangıç davranışı.** Meczup'un her önerisi kayda geçtiği anda sanal işleme döner: "artır" → başlangıç
  parasının güvene göre bir payı (düşük %5, orta %10, yüksek %20) kadar alış; "azalt" → pozisyonun yarısı
  (güven yüksekse tamamı) satış; "koru" → işlem yok. Fiyat Atölye'nin kendi tuttuğu serinin son değeri (Finans
  masası); alışta fiyat kayması yukarı, satışta aşağı, her işlemde komisyon. Yalnız alınıp satılabilen varlıklar
  (kripto, altın, petrol, endeksler; TL olanlar USD/TRY ile çevrilir); faiz, VIX ve dolar endeksi işlem görmez.
* **Ölçme.** Getiri iki kıyasla: ilk işlemin gününde aynı parayla "al ve tut" (işlem görebilen varlıklara eşit bölünüp hiç
  dokunulmamış) ve "hiç işlem yapmamak" (%0). Komisyon ve kayma ayrıca toplanır; yoksa Meczup olduğundan iyi görünür.
* **Kendini değiştirme.** Portföy satırı her sabahki piyasa özetinin istemine girer; Meczup kendi stratejisinin
  sonucunu görerek önerir. Al-sata geçiş kararı için kanıt budur (karar sahibin).
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import workspace_tools as studio

START_CENTS = 1_000_000            # 10.000 USD
COMMISSION_BPS = 10                # %0,10
SLIPPAGE_BPS = 10                  # %0,10
SIZE = {'düşük': Decimal('0.05'), 'orta': Decimal('0.10'), 'yüksek': Decimal('0.20')}
USD_KEYS = ('BTC', 'ETH', 'ALTIN', 'BRENT', 'SP500', 'NASDAQ')
TRY_KEYS = ('GRAMALTIN', 'BIST100')
TRADABLE = USD_KEYS + TRY_KEYS


def initialize(db):
    # executescript kullanılmaz: açık işlemi (BEGIN IMMEDIATE, SAVEPOINT) yarıda kaydeder.
    for statement in (
        'CREATE TABLE IF NOT EXISTS sanal_portfoy_hesap('
        'id INTEGER PRIMARY KEY CHECK(id=1), start_cents INTEGER NOT NULL, '
        'commission_bps INTEGER NOT NULL, slippage_bps INTEGER NOT NULL)',
        'CREATE TABLE IF NOT EXISTS sanal_portfoy_islem('
        'id TEXT PRIMARY KEY, created TEXT NOT NULL, day TEXT NOT NULL, instrument TEXT NOT NULL, '
        'side TEXT NOT NULL, units TEXT NOT NULL, price_usd TEXT NOT NULL, value_cents INTEGER NOT NULL, '
        "cost_cents INTEGER NOT NULL, source TEXT NOT NULL, forecast TEXT NOT NULL DEFAULT '', "
        "note TEXT NOT NULL DEFAULT '')",
        'CREATE INDEX IF NOT EXISTS sanal_portfoy_islem_day ON sanal_portfoy_islem(day, created)',
    ):
        db.execute(statement)
    db.execute('INSERT OR IGNORE INTO sanal_portfoy_hesap VALUES(1,?,?,?)', (START_CENTS, COMMISSION_BPS, SLIPPAGE_BPS))


def _account(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='sanal_portfoy_hesap'").fetchone():
        initialize(db)
    return dict(db.execute('SELECT * FROM sanal_portfoy_hesap').fetchone())


def _last(db, key, day=None):
    """(gün, değer) — gün verilirse o güne kadarki son değer, yoksa en son."""
    if day:
        row = db.execute('SELECT day,value FROM finance_series WHERE instrument=? AND day<=? ORDER BY day DESC LIMIT 1',
                         (key, day)).fetchone()
    else:
        row = db.execute('SELECT day,value FROM finance_series WHERE instrument=? ORDER BY day DESC LIMIT 1',
                         (key,)).fetchone()
    return (row['day'], Decimal(str(row['value']))) if row else (None, None)


def price_usd(db, key, day=None):
    """Varlığın USD fiyatı (TL olanlar USD/TRY ile). Kayıt yoksa None."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='finance_series'").fetchone():
        return None, None
    seen, value = _last(db, key, day)
    if value is None or value <= 0:
        return None, None
    if key in TRY_KEYS:
        _, usdtry = _last(db, 'USDTRY', day)
        if not usdtry:
            return None, None
        value = value / usdtry
    return seen, value


def _positions(db):
    units = {}
    for row in db.execute('SELECT instrument, side, units FROM sanal_portfoy_islem'):
        sign = 1 if row['side'] == 'al' else -1
        units[row['instrument']] = units.get(row['instrument'], Decimal(0)) + sign * Decimal(row['units'])
    return {k: v for k, v in units.items() if v > 0}


def _cash(db):
    acc = _account(db)
    cash = acc['start_cents']
    for row in db.execute('SELECT side, value_cents, cost_cents FROM sanal_portfoy_islem'):
        cash += (-row['value_cents'] if row['side'] == 'al' else row['value_cents']) - row['cost_cents']
    return cash


def _cents(value):
    return int((value * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _trade(db, key, side, units, *, source, forecast='', note='', now=None):
    acc = _account(db)
    day, price = price_usd(db, key)
    if price is None:
        raise ValueError('Bu varlığın kayıtlı fiyatı yok; Finans masası veriyi çekince işlem olur.')
    slip = Decimal(acc['slippage_bps']) / 10000
    fill = price * (1 + slip) if side == 'al' else price * (1 - slip)
    # Tutar orta fiyattan; kayma ve komisyon ayrı maliyet (nakitten bir kez düşer, toplamı ölçülür).
    value = _cents(units * price)
    cost = _cents(units * price * slip) + _cents(units * fill * Decimal(acc['commission_bps']) / 10000)
    if value <= 0:
        raise ValueError('İşlem tutarı bir sentten küçük.')
    if side == 'al' and value + cost > _cash(db):
        raise ValueError('Sanal nakit yetmiyor.')
    if side == 'sat' and units > _positions(db).get(key, Decimal(0)):
        raise ValueError('Satılacak kadar pozisyon yok.')
    identity = studio.identifier()
    db.execute('INSERT INTO sanal_portfoy_islem VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, studio.stamp(), day, key, side, format(units.normalize(), 'f'), format(fill, 'f'),
                value, cost, source, forecast, note[:300]))
    return {'id': identity, 'instrument': key, 'side': side, 'units': units, 'price': fill, 'value_cents': value,
            'cost_cents': cost, 'day': day}


def on_recommendation(db, item, forecast_id=''):
    """Kayda geçen ÖNERİ → sanal işlem. Döner: işlem ya da {'skipped': neden}."""
    if item.get('kind') != 'öneri':
        return {'skipped': 'öngörü (işlem değil)'}
    key = item.get('instrument')
    if key not in TRADABLE:
        return {'skipped': 'bu varlık alınıp satılamaz'}
    if item.get('direction') == 'flat':
        return {'skipped': 'koru: işlem yok'}
    acc = _account(db)
    _, price = price_usd(db, key)
    if price is None:
        return {'skipped': 'kayıtlı fiyat yok'}
    # Aynı gün aynı görüş hem raporda hem sohbette geçebilir: sanal işlem bir kez olur.
    side = 'al' if item.get('direction') == 'up' else 'sat'
    if db.execute("SELECT 1 FROM sanal_portfoy_islem WHERE source='meczup' AND instrument=? AND side=? "
                  'AND substr(created,1,10)=substr(?,1,10)', (key, side, studio.stamp())).fetchone():
        return {'skipped': 'bugün aynı yönde işlem yapıldı'}
    confidence = item.get('confidence') or 'düşük'
    try:
        if item.get('direction') == 'up':
            budget = min(Decimal(acc['start_cents']) / 100 * SIZE.get(confidence, SIZE['düşük']),
                         Decimal(_cash(db)) / 100 * Decimal('0.99'))
            if budget < 1:
                return {'skipped': 'sanal nakit kalmadı'}
            units = (budget / (price * (1 + Decimal(acc['slippage_bps']) / 10000)
                               * (1 + Decimal(acc['commission_bps']) / 10000))).quantize(Decimal('0.00000001'))
            return _trade(db, key, 'al', units, source='meczup', forecast=forecast_id, note=item.get('rationale', ''))
        held = _positions(db).get(key, Decimal(0))
        if held <= 0:
            return {'skipped': 'azaltılacak pozisyon yok'}
        units = held if confidence == 'yüksek' else (held / 2).quantize(Decimal('0.00000001'))
        return _trade(db, key, 'sat', units, source='meczup', forecast=forecast_id, note=item.get('rationale', ''))
    except ValueError as exc:
        return {'skipped': str(exc)}


def cancel(db, forecast_ids):
    """Aynı gün geri çekilen önerinin sanal işlemi de geri alınır. Daha eskisi kalır: sonucu görülmüş işlem silinirse
    getiri olduğundan iyi görünür. Sonraki bir işlem ona dayanıyorsa (nakit ya da pozisyon eksiye düşecekse) da kalır. Döner: geri alınan işlem sayısı."""
    _account(db)
    done = 0
    for forecast in forecast_ids:
        rows = db.execute("SELECT * FROM sanal_portfoy_islem WHERE forecast=? AND forecast!='' "
                          'AND substr(created,1,10)=substr(?,1,10)', (forecast, studio.stamp())).fetchall()
        for row in rows:
            db.execute('SAVEPOINT sanal_geri')
            db.execute('DELETE FROM sanal_portfoy_islem WHERE id=?', (row['id'],))
            if _replays(db):
                done += 1
            else:
                db.execute('ROLLBACK TO sanal_geri')
            db.execute('RELEASE sanal_geri')
    return done


def _replays(db):
    """Kalan işlemler sırayla oynatılınca nakit de pozisyon da eksiye düşmüyor mu?"""
    cash, units = _account(db)['start_cents'], {}
    for row in db.execute('SELECT * FROM sanal_portfoy_islem ORDER BY created, rowid'):
        sign = 1 if row['side'] == 'al' else -1
        cash -= sign * row['value_cents'] + row['cost_cents']
        units[row['instrument']] = units.get(row['instrument'], Decimal(0)) + sign * Decimal(row['units'])
        if cash < 0 or units[row['instrument']] < 0:
            return False
    return True


def owner_trade(db, text_symbol, side, quantity):
    """Sahibin kendi sanal işlemi (sohbet ya da masa): 'al'/'sat', adet."""
    import finance_desk
    raw = str(text_symbol or '').upper().removesuffix('-USD')
    key = finance_desk.resolve_instrument(raw) or (raw if raw in TRADABLE else None)
    if key not in TRADABLE:
        raise ValueError('Bu varlık sanal portföyde alınıp satılamaz (kripto, altın, petrol ve endeksler olur).')
    try:
        units = Decimal(str(quantity).replace(',', '.'))
    except Exception:
        raise ValueError('Adedi anlayamadım.') from None
    if not units.is_finite() or units <= 0 or units > 10**9:
        raise ValueError('Adedi anlayamadım.')
    if side not in ('al', 'sat'):
        raise ValueError('İşlem yönü al ya da sat olmalı.')
    return _trade(db, key, side, units, source='sahip')


def _benchmark_cents(db, acc):
    """Al ve tut: para ilk işlemin gününde, o günün fiyatlarıyla, işlem görebilen varlıklara eşit bölünüp tutulsaydı
    bugün kaç sent. Aynı başlangıç, aynı komisyon ve kayma; ilk işlemden önce kıyas yok."""
    first = db.execute('SELECT day FROM sanal_portfoy_islem ORDER BY created, rowid LIMIT 1').fetchone()
    if not first:
        return None
    picks = []
    for key in TRADABLE:
        _, start_usd = price_usd(db, key, first['day'])
        _, now_usd = price_usd(db, key)
        if start_usd and now_usd:
            picks.append((start_usd, now_usd))
    if not picks:
        return None
    share = Decimal(acc['start_cents']) / len(picks)
    entry = (1 + Decimal(acc['slippage_bps']) / 10000) * (1 + Decimal(acc['commission_bps']) / 10000)
    return int(sum(share / entry / s * n for s, n in picks))


def _pct(cents, start):
    return float(((Decimal(cents) / Decimal(start)) - 1) * 100) if start else 0.0


def state(db):
    """Masada ve rapor isteminde: değer, getiri, kıyaslar, maliyet, pozisyonlar, son işlemler."""
    import finance_desk
    acc = _account(db)
    cash = _cash(db)
    positions = []
    total = Decimal(cash)
    for key, units in sorted(_positions(db).items()):
        _, price = price_usd(db, key)
        value = _cents(units * price) if price else 0
        total += value
        positions.append({'instrument': key, 'label': finance_desk.BY_KEY[key][1],
                          'units': format(units.normalize(), 'f'), 'value_cents': value})
    total = int(total)
    costs = db.execute('SELECT COALESCE(SUM(cost_cents),0) FROM sanal_portfoy_islem').fetchone()[0]
    counts = {r['source']: r['n'] for r in db.execute('SELECT source, COUNT(*) AS n FROM sanal_portfoy_islem GROUP BY source')}
    trades = [dict(r) for r in db.execute('SELECT * FROM sanal_portfoy_islem ORDER BY created DESC, rowid DESC LIMIT 20')]
    for trade in trades:
        trade['label'] = finance_desk.BY_KEY[trade['instrument']][1]
    bench = _benchmark_cents(db, acc)
    first_day = db.execute('SELECT MIN(day) FROM sanal_portfoy_islem').fetchone()[0]
    return {
        'started': first_day or '', 'start_cents': acc['start_cents'], 'cash_cents': cash, 'total_cents': total,
        'return_pct': round(_pct(total, acc['start_cents']), 2),
        'hold_pct': round(_pct(bench, acc['start_cents']), 2) if bench is not None else None,
        'none_pct': 0.0, 'cost_cents': costs, 'meczup_trades': counts.get('meczup', 0),
        'owner_trades': counts.get('sahip', 0), 'positions': positions, 'trades': trades,
        'commission_bps': acc['commission_bps'], 'slippage_bps': acc['slippage_bps'],
    }


def _signed(value):
    """3.2 → "+%3,2", -9.6 → "−%9,6": işaret yüzdenin önünde."""
    return ('+' if value > 0 else '−' if value < 0 else '') + '%' + f'{abs(value):.1f}'.replace('.', ',')


def line(db):
    """Tek satır: "Sanal portföy %+1,2 · al ve tut %+0,8 · hiç işlem %0 · maliyet 3,10 $ (12 işlem)"."""
    s = state(db)
    n = s['meczup_trades'] + s['owner_trades']
    if not n:
        return 'Sanal portföy: henüz işlem yok (Meczup’un ilk önerisiyle başlar).'
    hold = f" · al ve tut {_signed(s['hold_pct'])}" if s['hold_pct'] is not None else ''
    return (f"Sanal portföy {_signed(s['return_pct'])}{hold} · hiç işlem %0 · maliyet "
            f"{s['cost_cents'] / 100:.2f} $".replace('.', ',') + f' ({n} işlem)')
