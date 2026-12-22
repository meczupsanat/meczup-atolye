"""Persistent, safe-only local routines and source event archive. No paid dispatch."""
import hashlib
import html as _html
import ipaddress
import re
import json
import socket
import http.client
from email.utils import parsedate_to_datetime
import urllib.request
from datetime import datetime,timedelta,timezone
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

import workspace_tools as studio
import opportunities

SAFE={'file_check','delivery_notice','deadline','daily_summary','weekly_plan'}
SOURCE_NOTICE='Kaynak olayı'  # M6: eski kaynak başına bildirim türü (artık yazılmaz)
READ_RETRY=timedelta(minutes=10)  # M6: modele ulaşılamadıysa aynı kaynak en erken 10 dakika sonra yeniden okunur


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS studio_settings(id INTEGER PRIMARY KEY,enabled INTEGER NOT NULL,quiet_start INTEGER NOT NULL,quiet_end INTEGER NOT NULL,hide_private INTEGER NOT NULL,daily INTEGER NOT NULL,weekly INTEGER NOT NULL,offset_minutes INTEGER NOT NULL DEFAULT 180);
      INSERT OR IGNORE INTO studio_settings(id,enabled,quiet_start,quiet_end,hide_private,daily,weekly) VALUES(1,0,22,8,1,0,0);
      CREATE TABLE IF NOT EXISTS source_feeds(id TEXT PRIMARY KEY,name TEXT NOT NULL,url TEXT NOT NULL,kind TEXT NOT NULL,region TEXT NOT NULL,enabled INTEGER NOT NULL,next_due TEXT NOT NULL,last_success TEXT,error TEXT);
      CREATE TABLE IF NOT EXISTS source_events(id TEXT PRIMARY KEY,feed TEXT NOT NULL,event_key TEXT NOT NULL,revision INTEGER NOT NULL,published TEXT NOT NULL,seen TEXT NOT NULL,updated TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL,body TEXT NOT NULL,kind TEXT NOT NULL,work TEXT NOT NULL,room TEXT NOT NULL,opportunity TEXT,source_hash TEXT NOT NULL,UNIQUE(feed,event_key));
      CREATE TABLE IF NOT EXISTS studio_jobs(id TEXT PRIMARY KEY,dedupe TEXT NOT NULL UNIQUE,kind TEXT NOT NULL,work TEXT NOT NULL,payload TEXT NOT NULL,state TEXT NOT NULL,attempt INTEGER NOT NULL,max_attempts INTEGER NOT NULL,next_run TEXT NOT NULL,owner TEXT NOT NULL,error TEXT NOT NULL,result TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS studio_notices(id TEXT PRIMARY KEY,dedupe TEXT NOT NULL UNIQUE,work TEXT NOT NULL,event TEXT NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,created TEXT NOT NULL,snooze_until TEXT NOT NULL,read INTEGER NOT NULL,private INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS source_event_reads(event TEXT PRIMARY KEY,tried TEXT NOT NULL,reviewed INTEGER NOT NULL,keep INTEGER NOT NULL,note TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS source_rejections(key TEXT PRIMARY KEY,title TEXT NOT NULL,url TEXT NOT NULL,note TEXT NOT NULL,rejected TEXT NOT NULL);
    ''')
    if 'publisher' not in {row[1] for row in db.execute('PRAGMA table_info(source_events)')}:
        db.execute("ALTER TABLE source_events ADD COLUMN publisher TEXT NOT NULL DEFAULT ''")
    # M6: kaynak başına "Kaynak olayı" bildirimi artık yazılmıyor (kaynaklar tek satırda özetlenir); birikmişler kapanır.
    db.execute('UPDATE studio_notices SET read=1 WHERE kind=? AND read=0',(SOURCE_NOTICE,))
    db.execute("UPDATE studio_jobs SET state='Kuyrukta',error='Kesinti sonrası güvenli adımdan devam edilecek.' WHERE state='Çalışıyor'")
    columns={row[1] for row in db.execute('PRAGMA table_info(studio_settings)')}
    for name,default in (('focus_start',9),('focus_end',12)):
        if name not in columns:db.execute('ALTER TABLE studio_settings ADD COLUMN '+name+' INTEGER NOT NULL DEFAULT '+str(default))


def instant(value=None):
    parsed=datetime.fromisoformat(value) if value else datetime.now(timezone.utc)
    if parsed.tzinfo is None:raise ValueError('Saat dilimi içeren zaman gerekli.')
    return parsed.astimezone(timezone.utc).isoformat(timespec='microseconds')


def muted(db,now):
    settings=db.execute('SELECT * FROM studio_settings WHERE id=1').fetchone();hour=datetime.fromisoformat(now).astimezone(timezone(timedelta(minutes=settings['offset_minutes']))).hour;a,b=settings['quiet_start'],settings['quiet_end']
    return a<=hour<b if a<b else hour>=a or hour<b if a!=b else False


def notice(db,dedupe,work,event,kind,title,body,now=None):
    identity=studio.identifier();now=instant(now)
    db.execute('INSERT INTO studio_notices VALUES (?,?,?,?,?,?,?,?,?,0,1) ON CONFLICT(dedupe) DO UPDATE SET title=excluded.title,body=excluded.body',
               (identity,dedupe,work,event,kind,title[:160],body[:3000],now,''))
    return db.execute('SELECT id FROM studio_notices WHERE dedupe=?',(dedupe,)).fetchone()[0]


def enqueue(db,dedupe,kind,work,payload,when=None):
    if kind not in SAFE:raise ValueError('Otomasyon yalnız güvenli yerel işlemleri çalıştırır; harcama/yayın/emir yok.')
    if work:studio.work_row(db,work)
    identity=studio.identifier();now=instant()
    db.execute("INSERT INTO studio_jobs VALUES (?,?,?,?,?,'Kuyrukta',0,3,?,'Atölye yerel servis','','',?) ON CONFLICT(dedupe) DO NOTHING",(identity,dedupe,kind,work,json.dumps(payload,ensure_ascii=False),instant(when) if when else now,now))
    return db.execute('SELECT id FROM studio_jobs WHERE dedupe=?',(dedupe,)).fetchone()[0]


_TAG=re.compile(r'<[^>]*>')


def plain_text(value):
    """M5: RSS başlık/özetindeki HTML (Google News `<a href=…>…</a>&nbsp;<font>…`) düz metne iner.
    Etiketler atılır, varlıklar (&amp; &nbsp; &#39;) çözülür, boşluk tekleşir. İki kez kaçırılmış metin de çözülür."""
    text=str(value or '')
    for _ in range(2):
        text=_html.unescape(_TAG.sub(' ',text))
    import canary  # GEL-026-D3: dış metin iç satırları (gizli kayıt, İHTİYAÇ, E-POSTA…) tetikleyemez
    return canary.neutralize(' '.join(_TAG.sub(' ',text).split()))


_PUBLISHER_TAIL=re.compile(r'\s+[-–—|]\s+([^-–—|]{2,60})$')


def _iso_published(value):
    """L11 (Ö23): RSS tarihi (RFC 822: "Mon, 14 Dec 2026 18:00:00 GMT") ya da Atom (ISO 8601) tek biçime
    (YYYY-AA-GG) iner. Okunamazsa ham metin kalır; tarih bekleyen yerler önce doğrular."""
    text=str(value or '').strip()
    if not text:return ''
    try:return datetime.fromisoformat(text.replace('Z','+00:00')).date().isoformat()
    except ValueError:pass
    try:return parsedate_to_datetime(text).date().isoformat()
    except (TypeError,ValueError,IndexError):return text[:100]


def split_publisher(title,body='',publisher=''):
    """L11 (Ö20, Ö21): haber başlığının sonundaki yayıncı (" - Reuters") başlıktan ayrılır. Google Haberler
    özeti başlık + yayıncıdan ibaretse özet boşalır; yayıncı adı başlığın ya da özetin parçası sayılmaz."""
    title=str(title or '').strip();body=str(body or '').strip();publisher=str(publisher or '').strip()
    tail=_PUBLISHER_TAIL.search(title)
    if tail and (not publisher or tail.group(1).strip().lower()==publisher.lower()):
        publisher=publisher or tail.group(1).strip();title=title[:tail.start()].strip()
    if body and title and body.lower().startswith(title.lower()):
        rest=body[len(title):].strip(' -–—|·')
        if not rest or rest.lower()==publisher.lower():body=''
    if body and publisher and body.lower().endswith(' '+publisher.lower()):body=body[:-len(publisher)-1].rstrip(' -–—|·')
    return title,body,publisher


def parse_feed(raw):
    if len(raw)>512000 or b'<!DOCTYPE' in raw.upper():raise ValueError('Kaynak XML boyutu/biçimi desteklenmiyor.')
    try:root=ET.fromstring(raw)
    except ET.ParseError:raise ValueError('RSS/Atom kaynağı okunamadı.') from None
    entries=root.findall('.//item') or root.findall('{http://www.w3.org/2005/Atom}entry');result=[]
    def text(entry,names):
        for name in names:
            element=entry.find(name)
            if element is not None:return (element.text or '').strip()
        return ''
    for item in entries[:50]:
        atom='{http://www.w3.org/2005/Atom}';link=text(item,('link',))
        if not link:
            node=item.find(atom+'link');link=node.get('href','') if node is not None else ''
        if not link.startswith('https://'):continue
        title,body,publisher=split_publisher(plain_text(text(item,('title',atom+'title'))),
                                             plain_text(text(item,('description',atom+'summary',atom+'content'))),
                                             plain_text(text(item,('source',atom+'source'))))
        result.append({'key':text(item,('guid',atom+'id')) or link,'title':title[:160],'url':link,
                       'published':_iso_published(text(item,('pubDate',atom+'published',atom+'updated'))),
                       'body':body[:3000],'publisher':publisher[:80]})
    return result


def fetch_feed(url):
    parsed=urlsplit(url)
    if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password:raise ValueError('Kaynak HTTPS ve kimliksiz olmalı.')
    if parsed.port not in (None,443):raise ValueError('Kaynak yalnız standart HTTPS portunu kullanmalı.')
    addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
    for info in addresses:
        if not ipaddress.ip_address(info[4][0]).is_global:raise ValueError('Özel/yerel ağa kaynak isteği gönderilmez.')
    if not addresses:raise ValueError('Kaynak adresi çözümlenemedi.')
    connection=http.client.HTTPSConnection(parsed.hostname,443,timeout=12)
    # Pin the checked public address, retaining TLS hostname verification.
    connection._create_connection=lambda address,timeout,source_address=None:socket.create_connection((addresses[0][4][0],443),timeout,source_address)
    try:
        connection.request('GET',(parsed.path or '/')+('?' + parsed.query if parsed.query else ''),headers={'User-Agent':'MeczupAtolye/1.0'})
        response=connection.getresponse()
        if response.status!=200:raise ValueError('Kaynak HTTP '+str(response.status)+'; yönlendirme otomatik izlenmez.')
        return response.read(512001)
    except http.client.HTTPException:raise ValueError('Kaynak HTTP yanıtı okunamadı.') from None
    finally:connection.close()


def _title_key(title):
    words=re.findall(r'\w+',str(title or '').lower())
    return ' '.join(words)


def source_keys(item):
    """L11 (K8): bir haberin kimliği: adresi ve sade başlığı. Başka sorguyla, başka oda için gelse de aynı haber."""
    keys=[]
    url=str(item.get('url') or '').strip()
    if url:keys.append('u:'+hashlib.sha256(url.encode()).hexdigest()[:32])
    title=_title_key(split_publisher(item.get('title',''))[0])
    if len(title)>=12:keys.append('t:'+hashlib.sha256(title.encode()).hexdigest()[:32])
    return keys


def is_rejected(db,item):
    keys=source_keys(item)
    if not keys:return False
    return bool(db.execute(f"SELECT 1 FROM source_rejections WHERE key IN ({','.join('?'*len(keys))})",keys).fetchone())


def reject(db,item,note='',now=None):
    """L11 (K8): Meczup'un elediği haber kaydedilmez; yalnız 'elendi' izi kalır ki hiçbir tarama onu yeniden
    kaydetmesin, yeniden modele götürmesin. Bugün'deki kaynak sayısı bu izi de sayar."""
    now=instant(now)
    for key in source_keys(item):
        db.execute('INSERT INTO source_rejections VALUES(?,?,?,?,?) ON CONFLICT(key) DO NOTHING',
                   (key,str(item.get('title') or '')[:160],str(item.get('url') or '')[:2000],str(note or '')[:320],now))


def known(db,item):
    """Bu haber (adresi ya da başlığıyla) zaten kayıtlı mı?"""
    url=str(item.get('url') or '').strip()
    if url and db.execute('SELECT 1 FROM source_events WHERE url=?',(url,)).fetchone():return True
    title=split_publisher(item.get('title',''))[0]
    return bool(title) and len(_title_key(title))>=12 and bool(db.execute(
        'SELECT 1 FROM source_events WHERE title=? COLLATE NOCASE',(title[:160],)).fetchone())


def fresh(db,items):
    """Ne kayıtlı ne elenmiş haberler (radarın Meczup'a götüreceği yeniler)."""
    return [item for item in items if not known(db,item) and not is_rejected(db,item)]


def ingest(db,feed,items,work='',room='analysis',now=None,screen=True):
    """screen: Meczup'un elediği ve başka kaynaktan zaten kayıtlı haber yeniden kaydedilmez (L11). Sahibin elle
    kaydettiği olay (manual_event) eleğe takılmaz."""
    now=instant(now)
    if work:studio.scope(db,{'work':work,'room':room})
    saved=[]
    for item in items:
        if screen and is_rejected(db,item):continue
        url=studio.https_link({'url':item['url']})
        key=str(item['key'])[:500];title,body,publisher=split_publisher(item['title'],item.get('body',''),item.get('publisher',''))
        title=title[:160];body=body[:3000];publisher=publisher[:80];published=_iso_published(item.get('published',''))[:100]
        digest=hashlib.sha256(json.dumps([title,url,body,published],ensure_ascii=False).encode()).hexdigest()
        old=db.execute('SELECT * FROM source_events WHERE feed=? AND event_key=?',(feed['id'],key)).fetchone()
        if screen and not old and known(db,{'url':url,'title':title}):continue  # aynı haber başka odadan/sorgudan
        identity=old['id'] if old else studio.identifier();revision=old['revision']+(old['source_hash']!=digest) if old else 1
        db.execute('INSERT INTO source_events(id,feed,event_key,revision,published,seen,updated,title,url,body,kind,work,room,opportunity,source_hash,publisher) '
                   'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(feed,event_key) DO UPDATE SET revision=excluded.revision,updated=excluded.updated,title=excluded.title,url=excluded.url,body=excluded.body,published=excluded.published,source_hash=excluded.source_hash,publisher=excluded.publisher',
                   (identity,feed['id'],key,revision,published,old['seen'] if old else now,now,title,url,body,feed['kind'],work,room,old['opportunity'] if old else None,digest,publisher))
        saved.append(identity)  # M6: kaynak başına bildirim yok; Bugün'de tek satır (`sources_line`)
    return saved


def scan(database,identity,work='',room='analysis',now=None):
    now=instant(now)
    with database() as db:
        feed=db.execute('SELECT * FROM source_feeds WHERE id=?',(identity,)).fetchone()
        if not feed:raise ValueError('Kaynak bulunamadı.')
        feed=dict(feed)
    try:items=parse_feed(fetch_feed(feed['url']));error=None
    except (ValueError,OSError,RuntimeError) as exc:items=[];error=str(exc)[:500]
    with database() as db:
        db.execute('BEGIN IMMEDIATE');events=ingest(db,feed,items,work,room,now) if not error else []
        db.execute('UPDATE source_feeds SET last_success=COALESCE(?,last_success),error=?,next_due=? WHERE id=?',(now if not error else None,error,(datetime.fromisoformat(now)+timedelta(minutes=30)).isoformat(),identity))
    return {'events':events,'error':error,'kept_previous':bool(error)}


def execute_job(db,job,root,now):
    payload=json.loads(job['payload']);kind=job['kind'];work=job['work']
    if kind=='file_check':
        import project_center
        f=project_center.asset(db,root,work,payload['asset']);return {'asset':f['id'],'sha256':f['sha256'],'bytes':f['size'],'read':'Özet ve dosya boyutu; içerik yorumu yapılmadı.'}
    if kind in ('daily_summary','weekly_plan'):
        count=db.execute("SELECT COUNT(*) FROM company_jobs WHERE state IN ('Açık','Onay bekliyor','Düzeltme istendi')").fetchone()[0]
        text=f'{count} açık/karar bekleyen ekip işi. Önce bekleyen teslimleri incele; yeni taahhüt eklenmedi.'
        queue=studio.rows(db.execute("SELECT j.title,j.state,j.due,w.title AS work_title FROM company_jobs j JOIN works w ON w.id=j.work WHERE j.state IN ('Açık','Onay bekliyor','Düzeltme istendi') ORDER BY CASE j.state WHEN 'Onay bekliyor' THEN 0 WHEN 'Düzeltme istendi' THEN 1 ELSE 2 END,j.due IS NULL,j.due LIMIT 8"))
        if queue:text+='\n'+'\n'.join((r['work_title']+' · '+r['title']+' · '+r['state']+(' · '+r['due'] if r['due'] else '')) for r in queue)
    else:text=str(payload.get('note','Güncel teslimi ve sonraki işlemi incele.'))[:2000]
    identity=notice(db,job['dedupe'],work,payload.get('event',''),kind,payload.get('title',kind),text,now)
    return {'notice':identity,'muted':muted(db,now),'effect':'Yalnız uygulama içi kayıt'}


def cycle(database,root,now=None):
    now=instant(now)
    with database() as db:
        db.execute('BEGIN IMMEDIATE');settings=db.execute('SELECT * FROM studio_settings WHERE id=1').fetchone()
        if not settings['enabled']:return {'enabled':False}
        date=datetime.fromisoformat(now);local=date.astimezone(timezone(timedelta(minutes=settings['offset_minutes'])))
        if settings['daily'] and local.hour>=8:enqueue(db,'summary:'+local.date().isoformat(),'daily_summary','',{},now)
        if settings['weekly'] and local.hour>=8:enqueue(db,'weekly:'+str(local.isocalendar()[:2]),'weekly_plan','',{},now)
        for opp in opportunities.upcoming_alerts(db,local.date().isoformat()):
            days_left=opp['days_left']
            label='Son gün!' if days_left==0 else f'{days_left} gün kaldı'
            enqueue(db,f"opp-due:{opp['id']}:{days_left}d",'deadline',opp['work'] or '',{
                'title':f"Son başvuru ({label}): {opp['title'][:110]}",
                'note':' · '.join(p for p in (f"Son tarih: {opp['due']}",opp['ai_policy'] and f"AI: {opp['ai_policy']}",opp['fee'] and f"Ücret: {opp['fee']}",opp['url']) if p),
            },now)
        rows=studio.rows(db.execute("SELECT * FROM studio_jobs WHERE state='Kuyrukta' AND next_run<=? ORDER BY next_run LIMIT 10",(now,)))
        for job in rows:
            db.execute("UPDATE studio_jobs SET state='Çalışıyor',attempt=attempt+1 WHERE id=? AND state='Kuyrukta'",(job['id'],))
            try:result=execute_job(db,job,root,now)
            except (ValueError,OSError,KeyError) as exc:
                attempt=job['attempt']+1;state='Hata' if attempt>=job['max_attempts'] else 'Kuyrukta'
                db.execute('UPDATE studio_jobs SET state=?,error=?,next_run=? WHERE id=?',(state,str(exc)[:500],(date+timedelta(seconds=60*2**attempt)).isoformat(),job['id']))
            else:db.execute("UPDATE studio_jobs SET state='Tamamlandı',result=?,error='' WHERE id=?",(json.dumps(result,ensure_ascii=False),job['id']))
    return {'enabled':True,'processed':len(rows)}


def change(db,data):
    action=data.get('action')
    if action=='manual_event':
        identity=data.get('feed') or 'manual-events'
        return {'events':ingest(db,{'id':identity,'kind':studio.field(data,'kind',50)},[{
            'key':studio.field(data,'url',2000),'url':studio.field(data,'url',2000),'title':studio.field(data,'title',160),
            'published':studio.field(data,'published',100,False),'body':studio.field(data,'body',3000,False)}],
            studio.field(data,'work',32,False),studio.field(data,'room',40,False) or 'analysis',screen=False)}
    if action=='settings':
        start,end=data.get('quiet_start',22),data.get('quiet_end',8)
        if type(start) is not int or type(end) is not int or not 0<=start<=23 or not 0<=end<=23:raise ValueError('Sessiz saatleri 0–23 gir.')
        offset=data.get('offset_minutes',180)
        if type(offset) is not int or not -720<=offset<=840:raise ValueError('Saat dilimi farkı geçersiz.')
        focus_start,focus_end=data.get('focus_start',9),data.get('focus_end',12)
        if type(focus_start) is not int or type(focus_end) is not int or not 0<=focus_start<=23 or not 0<=focus_end<=23:raise ValueError('Odak saatlerini 0–23 gir.')
        db.execute('UPDATE studio_settings SET enabled=?,quiet_start=?,quiet_end=?,hide_private=?,daily=?,weekly=?,offset_minutes=?,focus_start=?,focus_end=? WHERE id=1',(int(data.get('enabled') is True),start,end,int(data.get('hide_private') is not False),int(data.get('daily') is True),int(data.get('weekly') is True),offset,focus_start,focus_end));return {'ok':True}
    if action=='feed':
        url=studio.https_link(data);identity=data.get('id') or studio.identifier()
        kind=studio.field(data,'kind',50)
        if kind not in ('Resmi veri','Eğilim','Kendi kanal ölçümü','Topluluk sinyali','Editör önerisi','Takvim'):raise ValueError('Sinyal türünü seç.')
        db.execute('INSERT INTO source_feeds VALUES (?,?,?,?,?,?,?,NULL,NULL) ON CONFLICT(id) DO UPDATE SET name=excluded.name,url=excluded.url,kind=excluded.kind,region=excluded.region,enabled=excluded.enabled',
                   (identity,studio.field(data,'name',100),url,kind,studio.field(data,'region',60,False),int(data.get('enabled') is True),studio.stamp()));return {'id':identity}
    if action=='enqueue':return {'id':enqueue(db,studio.field(data,'dedupe',180),studio.field(data,'kind',60),studio.field(data,'work',32,False),data.get('payload',{}),data.get('when'))}
    if action=='job':
        state={'pause':'Duraklatıldı','resume':'Kuyrukta','cancel':'İptal','retry':'Kuyrukta'}.get(data.get('command'))
        if not state:raise ValueError('Kuyruk işlemini seç.')
        if not db.execute("UPDATE studio_jobs SET state=?,error='' WHERE id=? AND state!='Tamamlandı'",(state,studio.field(data,'id',32))).rowcount:raise ValueError('Tamamlanan veya bulunamayan iş değiştirilemez.')
        return {'ok':True}
    if action=='notice':
        identity=studio.field(data,'id',32);until=data.get('snooze_until','')
        if until:datetime.fromisoformat(until)
        db.execute('UPDATE studio_notices SET read=?,snooze_until=? WHERE id=?',(int(data.get('read') is True),until,identity));return {'ok':True}
    if action=='opportunity':
        event=db.execute('SELECT * FROM source_events WHERE id=?',(studio.field(data,'id',32),)).fetchone()
        if not event:raise ValueError('Kaynak olayı bulunamadı.')
        work=studio.field(data,'work',32);wrow=studio.work_row(db,work);allowed=json.loads(wrow['rooms'])
        room=studio.field(data,'room',40,False)
        if room:studio.scope(db,{'work':work,'room':room})
        else:room='analysis' if 'analysis' in allowed else (event['room'] if event['room'] in allowed else allowed[0])
        read_row=db.execute('SELECT * FROM source_event_reads WHERE event=?',(event['id'],)).fetchone()
        reason=studio.field(data,'reason',700,False) or (
            f"Meczup okuması: {read_row['note']}" if read_row and read_row['note']
            else f"{event['kind']} kaynağından seçildi: {event['title'][:140]}")
        proposed=studio.field(data,'proposed',700,False) or f"Kaynağı {wrow['title']} eseri için incele ve uygun ilk adımı çıkar."
        try:source_date=datetime.fromisoformat(event['published'].replace('Z','+00:00')).date().isoformat()
        except ValueError:
            try:source_date=parsedate_to_datetime(event['published']).date().isoformat()
            except (ValueError,TypeError,OverflowError):source_date=''
        if event['opportunity']:
            existing=db.execute('SELECT * FROM opportunities WHERE id=?',(event['opportunity'],)).fetchone()
            if existing and existing['work'] and existing['work']!=work:raise ValueError('Bu olay zaten başka esere bağlandı; mevcut fırsatı aç veya ayrı bir öneri oluştur.')
            if existing:db.execute('UPDATE opportunities SET title=?,url=? WHERE id=?',(event['title'],event['url'],existing['id']))
        scope=event['kind']+' · '+(event['published'] if source_date else 'Kaynak tarihi bilinmiyor; ilk görülme '+event['seen'])
        payload={'action':'save','title':event['title'],'url':event['url'],'checked':studio.stamp()[:10],'source_date':source_date or event['seen'][:10],'due':studio.field(data,'due',10,False),'note':event['body'][:1550]+(' [Kesit; asıl kaynağı incele.]' if len(event['body'])>1550 else ''),'work':work,'room':room,
                 'reason':reason,'proposed':proposed,'signal_scope':scope}
        opportunities.change(db,payload);identity=db.execute('SELECT id FROM opportunities WHERE title=? AND url=?',(event['title'],event['url'])).fetchone()[0]
        db.execute('UPDATE source_events SET opportunity=?,work=?,room=? WHERE id=?',(identity,work,room,event['id']))
        db.execute('UPDATE studio_notices SET work=? WHERE event=?',(work,event['id']))
        return {'opportunity':identity}
    raise ValueError('Otomasyon işlemini seç.')


def needs_read(db,event,now=None):
    """M6: Meczup bu kaynağı okumalı mı? Okuduysa (model cevap verdi) bir daha okumaz; modele ulaşılamadıysa
    10 dakika bekler (M2b plan beklemesiyle aynı aralık). Önceden süzgecin elediği kaynak her turda (dakikada bir) yeniden modele gidiyordu."""
    row=db.execute('SELECT * FROM source_event_reads WHERE event=?',(event,)).fetchone()
    if not row:return True
    if row['reviewed']:return False
    return datetime.fromisoformat(row['tried'])+READ_RETRY<=datetime.fromisoformat(instant(now))


def record_read(db,event,reviewed,keep,note='',now=None):
    """M6: Meczup'un kaynak okuması. reviewed: model gerçekten cevap verdi; keep: Meczup işine yarar dedi."""
    db.execute('INSERT INTO source_event_reads VALUES(?,?,?,?,?) ON CONFLICT(event) DO UPDATE SET tried=excluded.tried,'
               'reviewed=MAX(reviewed,excluded.reviewed),keep=CASE WHEN reviewed=1 THEN keep ELSE excluded.keep END,'
               'note=CASE WHEN reviewed=1 THEN note ELSE excluded.note END',
               (event,instant(now),int(bool(reviewed)),int(bool(reviewed and keep)),str(note or '')[:320]))


_UNITS={1:'bir',2:'iki',3:'üç',4:'dört',5:'beş',6:'altı',7:'yedi',8:'sekiz',9:'dokuz'}
_TENS={1:'on',2:'yirmi',3:'otuz',4:'kırk',5:'elli',6:'altmış',7:'yetmiş',8:'seksen',9:'doksan'}


def _last_word(n):
    if n==0:return 'sıfır'
    if n%10:return _UNITS[n%10]
    if n%100:return _TENS[n%100//10]
    if n%1000:return 'yüz'
    if n%1000000:return 'bin'
    return 'milyon'


def number_with(n,accusative=False):
    """M6: sayıya iyelik eki (3'ü, 6'sı), istenirse belirtme eki de (3'ünü, 6'sını); ünlü uyumuyla."""
    word=_last_word(n);vowel=next(c for c in reversed(word) if c in 'aıoueiöü')
    v={'a':'ı','ı':'ı','o':'u','u':'u','e':'i','i':'i','ö':'ü','ü':'ü'}[vowel]
    suffix=('s' if word[-1] in 'aıoueiöü' else '')+v+('n'+v if accusative else '')
    return f"{n}'{suffix}"


def source_counts(db,now=None):
    """M6: bu hafta (Türkiye saatiyle Pazartesi başlar) gelen kaynak, Meczup'un okuduğu ve işine yarar dediği.
    L11 (K8): Meczup'un radarda elediği haberler kaydedilmez ama okunmuş sayılır (gelen ve okunan)."""
    import model_learning
    start=model_learning._week_start(datetime.fromisoformat(instant(now))).isoformat(timespec='microseconds')
    row=db.execute('SELECT COUNT(*) AS n,SUM(COALESCE(r.reviewed,0)) AS rd,SUM(COALESCE(r.keep,0)) AS k FROM source_events e '
                   'LEFT JOIN source_event_reads r ON r.event=e.id WHERE e.seen>=?',(start,)).fetchone()
    # Bir haber adres ve başlık olarak iki iz bırakır; adres izi sayılır.
    dropped=db.execute("SELECT COUNT(*) FROM source_rejections WHERE key LIKE 'u:%' AND rejected>=?",(start,)).fetchone()[0]
    return {'new':(row['n'] or 0)+dropped,'read':(row['rd'] or 0)+dropped,'useful':row['k'] or 0}


def sources_line(db,now=None):
    """M6: kaynak başına kart yerine tek satır. Hiç kaynak yoksa boş."""
    c=source_counts(db,now)
    if not c['new']:return ''
    head=f"Bu hafta {c['new']} yeni kaynak"
    if not c['read']:return head+' · Meczup henüz okumadı.'
    read='hepsini' if c['read']==c['new'] else number_with(c['read'],True)
    useful=('hiçbiri işine yaramıyor' if not c['useful'] else
            ('hepsi işine yarar' if c['useful']==c['read'] else number_with(c['useful'])+' işine yarar'))
    return f"{head} · Meczup {read} okudu, {useful}."


_MONTHS=('Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık')


def date_label(value):
    """L11 (Ö20): kaynak tarihi Türkçe ("14 Aralık 2026"); okunamazsa boş."""
    iso=_iso_published(value)
    try:d=datetime.fromisoformat(iso).date()
    except ValueError:return ''
    return f"{d.day} {_MONTHS[d.month-1]} {d.year}"


def _cards(db,events):
    """L11 (Ö20): aynı haber tek kart (bulan odalar kartta yazar); başlık yayıncısız, yayıncı ayrı, tarih Türkçe.
    Meczup'un elediği eski kayıtlar kart olmaz."""
    import room_files
    cards,by_key=[],{}
    for ev in events:
        ev['reviewed']=bool(ev['reviewed'])
        ev['useful']=bool(ev['reviewed'] and ev['useful'])
        if is_rejected(db,ev):continue
        title,body,publisher=split_publisher(ev['title'],ev['body'],ev.get('publisher',''))
        host=(urlsplit(ev['url']).hostname or '').removeprefix('www.')
        ev.update(title=title,body=body,publisher=publisher or ('' if host=='news.google.com' else host),
                  published_label=date_label(ev['published']),
                  # Sahibin elle ya da kendi RSS'iyle getirdiği kaynak her zaman fırsata bağlanabilir.
                  own=not str(ev['feed']).startswith(('radar:','room:','agenda:')))
        room=room_files.ROOM_NAMES.get(ev['room'],ev['room']) if ev['room'] else ''
        key=ev['url'] or _title_key(title)
        same=by_key.get(key) or by_key.get(_title_key(title))
        if same:
            if room and room not in same['rooms']:same['rooms'].append(room)
            same['useful']=same['useful'] or ev['useful']
            continue
        ev['rooms']=[room] if room else []
        by_key[key]=by_key[_title_key(title)]=ev;cards.append(ev)
    cards.sort(key=lambda e:not e['useful'])
    return cards


def listing(db,now=None):
    import rutin_listesi
    now=instant(now);settings=dict(db.execute('SELECT * FROM studio_settings WHERE id=1').fetchone())
    events=studio.rows(db.execute(
        'SELECT e.*, COALESCE(r.reviewed,0) AS reviewed, COALESCE(r.keep,0) AS useful, '
        "COALESCE(r.note,'') AS meczup_note FROM source_events e "
        'LEFT JOIN source_event_reads r ON r.event=e.id '
        'ORDER BY COALESCE(r.keep,0) DESC, e.updated DESC LIMIT 100'))
    events=_cards(db,events)
    return {'settings':settings,'muted':muted(db,now),'service':'Atölye açıkken kendiliğinden çalışır.','routines':rutin_listesi.rows(db,settings),
            'sources_line':sources_line(db,now),
            'feeds':studio.rows(db.execute('SELECT * FROM source_feeds')),'events':events,
            'jobs':studio.rows(db.execute('SELECT * FROM studio_jobs ORDER BY created DESC LIMIT 100')),
            'notices':studio.rows(db.execute('SELECT * FROM studio_notices WHERE read=0 AND snooze_until<=? AND kind!=? ORDER BY created DESC LIMIT 100',(now,SOURCE_NOTICE)))}
