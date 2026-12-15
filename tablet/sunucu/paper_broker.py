"""Provider-neutral paper orders and statement reconciliation. No live broker I/O."""
import csv
import hashlib
import io
import json
import re
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP

import workspace_tools as studio


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS paper_broker_orders(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,fingerprint TEXT NOT NULL,
        symbol TEXT NOT NULL,currency TEXT NOT NULL,side TEXT NOT NULL,
        quantity TEXT NOT NULL,price TEXT NOT NULL,fee_cents INTEGER NOT NULL,
        value_cents INTEGER NOT NULL,strategy_version INTEGER,source TEXT NOT NULL,
        observed TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS paper_broker_accounts(
        work TEXT NOT NULL,currency TEXT NOT NULL,capital_cents INTEGER NOT NULL,
        PRIMARY KEY(work,currency));
      CREATE TABLE IF NOT EXISTS paper_reconciliations(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,sha256 TEXT NOT NULL,content TEXT NOT NULL,
        created TEXT NOT NULL,UNIQUE(work,sha256));
    ''')


def number(raw):
    try:
        value=Decimal(str(raw).replace(',','.'))
        if not value.is_finite() or not Decimal('0')<value<=Decimal('1000000000'):raise ValueError()
        return value
    except (ValueError,InvalidOperation):raise ValueError('Pozitif sonlu adet/fiyat gerekli.') from None


def account(db,work,currency):
    capital=db.execute('SELECT capital_cents FROM paper_broker_accounts WHERE work=? AND currency=?',(work,currency)).fetchone()
    rows=db.execute('SELECT * FROM paper_broker_orders WHERE work=? AND currency=? ORDER BY created,id',(work,currency)).fetchall()
    cash=capital[0] if capital else 0;positions={}
    for row in rows:
        amount=Decimal(row['quantity']);sign=1 if row['side']=='buy' else -1
        positions[row['symbol']]=positions.get(row['symbol'],Decimal(0))+sign*amount
        cash+=(-sign*row['value_cents'])-row['fee_cents']
    return {'cash_cents':cash,'currency':currency,'positions':{s:str(q) for s,q in positions.items() if q}}


def execute(db,data):
    if not db.in_transaction:db.execute('BEGIN IMMEDIATE')
    work=studio.field(data,'work',32);studio.scope(db,{'work':work,'room':'finance'})
    currency=studio.field(data,'currency',3)
    if currency not in ('TRY','USD','EUR','GBP'):raise ValueError('Destekli para birimini seç.')
    if data.get('action')=='fund':
        capital=data.get('capital_cents')
        if type(capital) is not int or not 0<capital<=10**12 or data.get('confirmed') is not True:raise ValueError('Sanal başlangıç bakiyesini onayla.')
        if db.execute('SELECT 1 FROM paper_broker_orders WHERE work=? AND currency=?',(work,currency)).fetchone():raise ValueError('İşlem geçmişi olan simülasyonun başlangıç bakiyesi değişmez.')
        db.execute('INSERT OR REPLACE INTO paper_broker_accounts VALUES(?,?,?)',(work,currency,capital))
        return account(db,work,currency)
    identity=studio.field(data,'request_id',32)
    if not re.fullmatch('[a-f0-9]{32}',identity):raise ValueError('Tekil sanal işlem kimliği gerekli.')
    symbol=studio.field(data,'symbol',30).upper()
    if not re.fullmatch('[A-Z0-9._/-]{1,30}',symbol):raise ValueError('Varlık simgesi geçersiz.')
    side=data.get('side')
    if side not in ('buy','sell') or data.get('confirmed') is not True:raise ValueError('Sanal işlem yönünü onayla.')
    quantity=number(data.get('quantity'));price=number(data.get('price'))
    fee=data.get('fee_cents',0)
    if type(fee) is not int or not 0<=fee<=10**9:raise ValueError('Komisyon geçersiz.')
    observed=studio.field(data,'observed',50);stamp=datetime.fromisoformat(observed)
    source=studio.field(data,'source',1000)
    strategy=data.get('strategy_version')
    if strategy is not None and not db.execute('SELECT 1 FROM strategy_versions WHERE work=? AND version=?',(work,strategy)).fetchone():raise ValueError('Strateji bu esere ait değil.')
    fingerprint=hashlib.sha256(json.dumps([work,currency,symbol,side,str(quantity),str(price),fee,observed,source,strategy]).encode()).hexdigest()
    old=db.execute('SELECT fingerprint FROM paper_broker_orders WHERE id=?',(identity,)).fetchone()
    if old:
        if old[0]!=fingerprint:raise ValueError('Sanal işlem kimliği farklı emirle kullanıldı.')
        return {'id':identity,'replayed':True,'account':account(db,work,currency)}
    if stamp.tzinfo is None or abs((datetime.now(timezone.utc)-stamp).total_seconds())>300:raise ValueError('Sanal işlem için beş dakika içinde gözlenmiş kaynak fiyatı gerekli.')
    value=int((quantity*price*100).quantize(Decimal(1),rounding=ROUND_HALF_UP))
    if value<=0:raise ValueError('İşlem değeri en az bir para birimi alt birimi olmalı.')
    book=account(db,work,currency)
    if (side=='buy' and value+fee>book['cash_cents']) or (side=='sell' and quantity>Decimal(book['positions'].get(symbol,'0'))):
        raise ValueError('Sanal bakiye veya pozisyon yetersiz.')
    db.execute('INSERT INTO paper_broker_orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (identity,work,fingerprint,symbol,currency,side,str(quantity),str(price),fee,value,strategy,source,observed,studio.stamp()))
    return {'id':identity,'mode':'paper_only','account':account(db,work,currency)}


def reconcile(db,work,raw):
    studio.scope(db,{'work':work,'room':'finance'})
    if not isinstance(raw,str) or not 1<=len(raw.encode())<=1024*1024:raise ValueError('CSV ekstre boyutu geçersiz.')
    digest=hashlib.sha256(raw.encode()).hexdigest()
    old=db.execute('SELECT content FROM paper_reconciliations WHERE work=? AND sha256=?',(work,digest)).fetchone()
    if old:return json.loads(old[0])
    records=list(csv.DictReader(io.StringIO(raw)))
    if len(records)>10000:raise ValueError('Ekstre satır sınırı aşıldı.')
    if not records or not {'id','symbol','currency','side','quantity','price','fee_cents'}<=set(records[0]):raise ValueError('Ekstre kolonları eksik.')
    findings=[];seen=set()
    for index,row in enumerate(records,2):
        if row.get('id') in seen:findings.append({'line':index,'kind':'duplicate','id':row.get('id')})
        seen.add(row.get('id'))
        saved=db.execute('SELECT * FROM paper_broker_orders WHERE id=? AND work=?',(row.get('id'),work)).fetchone()
        if not saved:findings.append({'line':index,'kind':'unmatched','id':row.get('id')});continue
        mismatch=[k for k in ('symbol','currency','side','quantity','price','fee_cents') if str(saved[k])!=str(row.get(k,''))]
        if mismatch:findings.append({'line':index,'kind':'mismatch','fields':mismatch,'id':saved['id']})
    for row in db.execute('SELECT id FROM paper_broker_orders WHERE work=?',(work,)):
        if row[0] not in seen:findings.append({'kind':'missing_in_statement','id':row[0]})
    result={'rows':len(records),'findings':findings,'sha256':digest,'orders_changed':False,'mode':'paper_reconciliation'}
    db.execute('INSERT INTO paper_reconciliations VALUES(?,?,?,?,?)',(studio.identifier(),work,digest,json.dumps(result),studio.stamp()))
    return result
