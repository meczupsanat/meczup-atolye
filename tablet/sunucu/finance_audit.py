"""Source-bound research, reproducible strategy versions and document matching."""
import hashlib
import json
from decimal import Decimal,InvalidOperation

import workspace_tools as studio
import project_center
import studio_automation


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS financial_assessments(id TEXT PRIMARY KEY,event TEXT NOT NULL,work TEXT NOT NULL,revision INTEGER NOT NULL,affected TEXT NOT NULL,analysis TEXT NOT NULL,counter TEXT NOT NULL,fresh_until TEXT NOT NULL,source_hash TEXT NOT NULL,created TEXT NOT NULL,UNIQUE(event,work,revision));
      CREATE TABLE IF NOT EXISTS strategy_versions(work TEXT NOT NULL,version INTEGER NOT NULL,title TEXT NOT NULL,rules TEXT NOT NULL,counter TEXT NOT NULL,invalidates TEXT NOT NULL,created TEXT NOT NULL,PRIMARY KEY(work,version));
      CREATE TABLE IF NOT EXISTS strategy_audits(id TEXT PRIMARY KEY,work TEXT NOT NULL,strategy_version INTEGER NOT NULL,asset TEXT NOT NULL,data_sha256 TEXT NOT NULL,settings TEXT NOT NULL,result TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS accounting_documents(id TEXT PRIMARY KEY,work TEXT NOT NULL,asset TEXT NOT NULL,digest TEXT NOT NULL,currency TEXT NOT NULL,cents INTEGER NOT NULL,counterparty TEXT NOT NULL,subject TEXT NOT NULL,note TEXT NOT NULL,created TEXT NOT NULL);
    ''')


def amount(value):
    try:
        number=Decimal(str(value))*100
        if not number.is_finite() or number!=number.to_integral_value() or not 0<number<=10**12:raise ValueError()
        return int(number)
    except (ValueError,InvalidOperation):raise ValueError('Geçerli, en çok iki ondalıklı tutar gir.') from None


def execute(db,data,root):
    work=studio.field(data,'work',32);action=data.get('action')
    if action in ('assessment','strategy','backtest'):studio.scope(db,{'work':work,'room':'finance'})
    else:studio.scope(db,{'work':work,'room':'ledger'})
    if action=='assessment':
        event=db.execute('SELECT * FROM source_events WHERE id=?',(studio.field(data,'event',32),)).fetchone()
        if not event or event['kind']!='Resmi veri':raise ValueError('Kaynağı kayıtlı resmi piyasa olayını seç.')
        affected=studio.field(data,'affected',700);analysis=studio.field(data,'analysis',3000);counter=studio.field(data,'counter',1800)
        fresh=studio_automation.instant(studio.field(data,'fresh_until',50))
        identity=studio.identifier()
        db.execute('INSERT INTO financial_assessments VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(event,work,revision) DO NOTHING',(identity,event['id'],work,event['revision'],affected,analysis,counter,fresh,event['source_hash'],studio.stamp()))
        row=db.execute('SELECT * FROM financial_assessments WHERE event=? AND work=? AND revision=?',(event['id'],work,event['revision'])).fetchone()
        studio_automation.notice(db,'finance:'+row['id'],work,event['id'],'Finans değerlendirmesi',event['title'],affected+' · '+analysis)
        return dict(row)
    if action=='strategy':
        current=db.execute('SELECT MAX(version) FROM strategy_versions WHERE work=?',(work,)).fetchone()[0] or 0
        if type(data.get('version')) is not int or data['version']!=current:raise ValueError('Strateji sürümü değişti.')
        rules={'fast':data.get('fast'),'slow':data.get('slow'),'commission_bps':data.get('commission_bps',10),'slippage_bps':data.get('slippage_bps',10)}
        if any(type(v) is not int for v in rules.values()) or not 2<=rules['fast']<rules['slow']<=250 or not all(0<=rules[k]<=1000 for k in ('commission_bps','slippage_bps')):raise ValueError('Strateji pencereleri/maliyetlerini kontrol et.')
        db.execute('INSERT INTO strategy_versions VALUES (?,?,?,?,?,?,?)',(work,current+1,studio.field(data,'title',120),json.dumps(rules),studio.field(data,'counter',1800),studio.field(data,'invalidates',1800),studio.stamp()))
        return {'version':current+1,'rules':rules,'mode':'Yalnız tarihsel simülasyon; broker/emir yok.'}
    if action=='backtest':
        version=data.get('version');strategy=db.execute('SELECT * FROM strategy_versions WHERE work=? AND version=?',(work,version)).fetchone() if type(version) is int else None
        if not strategy:raise ValueError('Kayıtlı strateji sürümünü seç.')
        source=project_center.asset(db,root,work,data.get('asset'),1024*1024);rules=json.loads(strategy['rules'])
        result=studio.backtest(db,{'work':work,'room':'finance','asset':source['id'],'fast':rules['fast'],'slow':rules['slow'],'cost':rules['commission_bps'],'slippage':rules['slippage_bps'],'holdout':data.get('holdout',True)},root)
        identity=studio.identifier();db.execute('INSERT INTO strategy_audits VALUES (?,?,?,?,?,?,?,?)',(identity,work,version,source['id'],source['sha256'],strategy['rules'],json.dumps(result),studio.stamp()))
        return {'id':identity,'strategy_version':version,'data_sha256':source['sha256'],'result':result,'scope':'Tarihsel/sanal; canlı emir ve barındırılan robot değildir.'}
    if action=='expense':
        source=project_center.asset(db,root,work,data.get('asset'));currency=studio.field(data,'currency',3)
        if currency not in ('TRY','USD','EUR'):raise ValueError('Para birimini seç.')
        cents=amount(data.get('amount'));counterparty=studio.field(data,'counterparty',160);subject=studio.field(data,'subject',200)
        duplicate=db.execute('SELECT id FROM accounting_documents WHERE work=? AND (digest=? OR (currency=? AND cents=? AND counterparty=? AND subject=?))',(work,source['sha256'],currency,cents,counterparty,subject)).fetchone()
        if duplicate and data.get('confirmed_duplicate') is not True:return {'duplicate':duplicate['id'],'requires_review':True,'note':'Belge/tutar karşılığı var; ikinci gider otomatik yazılmadı.'}
        note=studio.field(data,'note',1200)
        identity=studio.identifier();db.execute('INSERT INTO accounting_documents VALUES (?,?,?,?,?,?,?,?,?,?)',(identity,work,source['id'],source['sha256'],currency,cents,counterparty,subject,note,studio.stamp()))
        return {'id':identity,'cents':cents,'currency':currency,'source_sha256':source['sha256'],'effect':'Yerel gider/belge kaydı; banka/para hareketi yapılmadı.'}
    if action=='usage':
        subject=studio.field(data,'subject',100)
        fields=[studio.field(data,key,100,False) for key in ('unit','estimate','reserved','provider_report','confirmed','currency')]
        if not fields[0] or not fields[-1]:raise ValueError('Birim/kota ve para birimini belirt.')
        identity=studio.identifier();db.execute('INSERT INTO usage_records VALUES (?,?,?,?,?,?,?,?,?,?,?)',(identity,work,subject,*fields,studio.field(data,'source',500,False),studio.stamp()))
        return {'id':identity,'note':'Tahmin, rezervasyon ve teyitli harcama ayrı alanlardır; bilinmeyen tutar sıfır sayılmaz.'}
    raise ValueError('Finans/muhasebe işlemini seç.')


def listing(db,work):
    studio.work_row(db,work)
    assessments=studio.rows(db.execute('SELECT a.*,e.title,e.url,e.published,e.source_hash AS current_source_hash FROM financial_assessments a JOIN source_events e ON e.id=a.event WHERE a.work=? ORDER BY a.created DESC',(work,)))
    for row in assessments:row['stale']=row['fresh_until']<=studio.stamp() or row['source_hash']!=row['current_source_hash']
    return {'assessments':assessments,
            'strategies':studio.rows(db.execute('SELECT * FROM strategy_versions WHERE work=? ORDER BY version DESC',(work,))),
            'backtests':studio.rows(db.execute('SELECT * FROM strategy_audits WHERE work=? ORDER BY created DESC',(work,))),
            'documents':studio.rows(db.execute('SELECT * FROM accounting_documents WHERE work=? ORDER BY created DESC',(work,))),
            'live_execution':'Bu sürümde yok; broker deneme hesabı ve ayrı canlı yetki gerekir.',
            'markets':[
                {'market':'Fed / makro','path':'Resmi RSS olayı → kaynaklı değerlendirme','state':'Testte doğrulandı'},
                {'market':'TCMB / EVDS','path':'Resmi açıklama RSS veya kullanıcı CSV; EVDS anahtarı/lisansı ayrıca','state':'Kullanıcı işlemi gerekiyor'},
                {'market':'Kripto','path':'Mevcut Coinbase fiyat/sanal portföy + CSV','state':'Testte doğrulandı'},
                {'market':'BIST / yabancı hisse / metal / döviz / faiz','path':'Tarihli kullanıcı CSV; sağlayıcı gecikme/lisansı kaydedilmeli','state':'Kullanıcı işlemi gerekiyor'},
                {'market':'TradingView / broker','path':'Yetkili alarm sözleşmesi ve sahte broker; canlı emir yok','state':'Sağlayıcı erişimi yok'}]}
