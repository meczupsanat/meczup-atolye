"""USD sanal portföyü ve Coinbase Exchange fiyatı."""
import json
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from oauth_refresh import NoRedirect
import workspace_tools as studio

START_CASH = 1_000_000


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS paper_trades (
            id TEXT PRIMARY KEY, work TEXT NOT NULL REFERENCES works(id), symbol TEXT NOT NULL,
            side TEXT NOT NULL, quantity INTEGER NOT NULL, cents INTEGER NOT NULL,
            price TEXT NOT NULL, observed TEXT NOT NULL, created TEXT NOT NULL
        )
    """)
    db.execute('CREATE INDEX IF NOT EXISTS paper_trades_work ON paper_trades(work, created)')


def symbol_from(data):
    symbol = studio.field(data, 'symbol', 20).upper()
    if not re.fullmatch(r'[A-Z0-9]{2,12}-USD', symbol):
        raise ValueError('USD paritesini BTC-USD biçiminde gir.')
    return symbol


def quote(symbol):
    request = Request(f'https://api.exchange.coinbase.com/products/{symbol}/ticker',
                      headers={'User-Agent':'MeczupAtolye/1.0'})
    try:
        with build_opener(NoRedirect()).open(request, timeout=10) as response:
            item = json.loads(response.read(65536))
        prices = {key:Decimal(item[key]) for key in ('price', 'bid', 'ask')}
        if any(not value.is_finite() or not Decimal('0.00000001') <= value <= 10**9
               for value in prices.values()):
            raise ValueError()
        observed = datetime.fromisoformat(item['time'].replace('Z','+00:00'))
        age = (datetime.now(timezone.utc) - observed).total_seconds()
        return {'symbol':symbol, 'observed':observed.isoformat(), 'fresh':-60 <= age <= 300,
                **{key:format(value,'f') for key,value in prices.items()}}
    except HTTPError as exc:
        raise RuntimeError(f'Coinbase fiyatı alınamadı (HTTP {exc.code}).') from None
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation):
        raise RuntimeError('Coinbase fiyatı okunamadı.') from None


def portfolio(db, work):
    studio.work_row(db, work)
    cash = db.execute("""SELECT COALESCE(SUM(CASE WHEN side='Alış' THEN -cents ELSE cents END),0)
                       FROM paper_trades WHERE work=?""", (work,)).fetchone()[0] + START_CASH
    positions = studio.rows(db.execute("""
        SELECT symbol, SUM(CASE WHEN side='Alış' THEN quantity ELSE -quantity END) AS quantity
        FROM paper_trades WHERE work=? GROUP BY symbol HAVING SUM(CASE WHEN side='Alış' THEN quantity ELSE -quantity END)>0 ORDER BY symbol
    """, (work,)))
    trades = studio.rows(db.execute('SELECT * FROM paper_trades WHERE work=? ORDER BY created DESC LIMIT 50', (work,)))
    return {'cash':cash, 'positions':positions, 'trades':trades}


def trade(database, data):
    work = studio.field(data, 'work', 32)
    with database() as db:
        studio.scope(db, {'work':work, 'room':'finance'})
    symbol = symbol_from(data)
    side = data.get('side')
    raw = studio.field(data, 'quantity', 20).replace(',','.')
    request_id = studio.field(data, 'id', 32)
    if side not in ('Alış','Satış') or not re.fullmatch(r'[a-f0-9]{32}', request_id):
        raise ValueError('Sanal işlem bilgilerini kontrol et.')
    if not re.fullmatch(r'\d{1,6}(\.\d{1,8})?', raw) or Decimal(raw) <= 0:
        raise ValueError('En çok sekiz ondalıklı pozitif adet gir.')
    quantity = int(Decimal(raw) * 10**8)
    with database() as db:
        if db.execute('SELECT 1 FROM paper_trades WHERE id=? AND work=?', (request_id, work)).fetchone():
            return {'id':request_id}
    market = quote(symbol)
    if not market['fresh']:
        raise ValueError('Güncel fiyat alınamadı. Daha sonra yeniden dene.')
    price = market['ask' if side == 'Alış' else 'bid']
    cents = int((Decimal(price) * quantity / 10**6).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    if cents <= 0:
        raise ValueError('İşlem tutarı en az bir sent olmalı.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        studio.scope(db, {'work':work, 'room':'finance'})
        previous = db.execute('SELECT work FROM paper_trades WHERE id=?', (request_id,)).fetchone()
        if previous:
            if previous['work'] != work:
                raise ValueError('Yeni bir işlem aç.')
            return {'id':request_id}
        book = portfolio(db, work)
        available = next((row['quantity'] for row in book['positions'] if row['symbol'] == symbol), 0)
        if (side == 'Alış' and cents > book['cash']) or (side == 'Satış' and quantity > available):
            raise ValueError('Sanal bakiye veya adet yetersiz.')
        db.execute('INSERT INTO paper_trades VALUES (?,?,?,?,?,?,?,?,?)',
                   (request_id, work, symbol, side, quantity, cents, price, market['observed'], studio.stamp()))
    return {'id':request_id}
