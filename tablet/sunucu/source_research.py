"""Permission-scoped public-source reading and import, with evidence provenance."""
from datetime import datetime,timezone
import hashlib
from html.parser import HTMLParser
import json
import re
from urllib.parse import urlsplit

import inspiration_atlas
import studio_automation
import workspace_tools as studio
import work_context


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS research_snapshots(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,url TEXT NOT NULL,sha256 TEXT NOT NULL,
        content TEXT NOT NULL,read_at TEXT NOT NULL,state TEXT NOT NULL,
        UNIQUE(work,url,sha256));
      CREATE TABLE IF NOT EXISTS bulletin_imports(
        work TEXT NOT NULL,event_key TEXT NOT NULL,digest TEXT NOT NULL,source TEXT NOT NULL,
        created TEXT NOT NULL,PRIMARY KEY(work,event_key));
    ''')


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript','template'):self.hidden+=1
        if tag in ('p','div','article','section','h1','h2','h3','li','br'):self.parts.append('\n')
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','template') and self.hidden:self.hidden-=1
    def handle_data(self,value):
        if not self.hidden:self.parts.append(value)


def read_source(db,work,url,*,confirmed=False,fetcher=None):
    studio.scope(db,{'work':work,'room':'Tasarı','agent':'Araştırmacı'})
    url=inspiration_atlas._url({'url':url})
    if confirmed is not True:raise ValueError('Bu açık kaynağı okumayı onayla.')
    host=(urlsplit(url).hostname or '').lower()
    if host in ('youtube.com','www.youtube.com','youtu.be'):
        raise ValueError('Video izlenmiş sayılmaz. İzinli transkript dosyasını veya erişilebilir metin kaynağını ekle.')
    raw=(fetcher or studio_automation.fetch_feed)(url)
    if not isinstance(raw,bytes) or len(raw)>512000:raise ValueError('Kaynak okuma sınırı aşıldı.')
    text=raw.decode('utf-8',errors='replace')
    if '<html' in text[:3000].lower() or '<!doctype' in text[:3000].lower():
        parser=PlainText();parser.feed(text);text=''.join(parser.parts)
    text='\n'.join(' '.join(line.split()) for line in text.splitlines() if line.strip())[:48000]
    if len(text.strip())<30:raise ValueError('Kaynakta incelenebilir metin bulunamadı.')
    digest=hashlib.sha256(raw).hexdigest()
    old=db.execute('SELECT * FROM research_snapshots WHERE work=? AND url=? AND sha256=?',(work,url,digest)).fetchone()
    if old:return {**dict(old),'replayed':True}
    identity=studio.identifier();read_at=studio.stamp()
    db.execute('INSERT INTO research_snapshots VALUES(?,?,?,?,?,?,?)',
        (identity,work,url,digest,text,read_at,'text_read'))
    return {'id':identity,'work':work,'url':url,'sha256':digest,'content':text,
            'read_at':read_at,'state':'text_read','replayed':False}


def proposals(db,work,snapshot):
    studio.scope(db,{'work':work,'room':'Tasarı','agent':'Araştırmacı'})
    row=db.execute('SELECT * FROM research_snapshots WHERE id=? AND work=?',(snapshot,work)).fetchone()
    if not row:raise ValueError('Kaynak bu eserde okunmamış.')
    existing=[dict(r) for r in db.execute('SELECT id,idea FROM inspiration_atoms WHERE work=?',(work,))]
    candidates=[]
    for index,line in enumerate(row['content'].splitlines(),1):
        if len(line)<50:continue
        words=work_context.terms(line)
        similar=[]
        for atom in existing:
            other=work_context.terms(atom['idea']);union=words|other
            score=len(words&other)/len(union) if union else 0
            if score>=0.25:similar.append({'atom':atom['id'],'score':round(score,3)})
        candidates.append({'locator':'line:'+str(index),'observation':line[:1000],
            'source_sha256':row['sha256'],'similar_atoms':similar,
            'state':'observation_candidate','notice':'Kaynak kesiti. Ürün fikri veya uygulanmış özellik kararı değildir.'})
        if len(candidates)==12:break
    return {'source':row['url'],'read_at':row['read_at'],'items':candidates}


def import_bulletin(db,work,items,*,confirmed=False):
    """User-selected ChatGPT/other bulletin content, never a hidden account link."""
    studio.scope(db,{'work':work,'room':'Tasarı','agent':'Araştırmacı'})
    if confirmed is not True or not isinstance(items,list) or not 1<=len(items)<=100:
        raise ValueError('1–100 seçili bülten kaydını içe aktarmayı onayla.')
    result=[]
    for item in items:
        if not isinstance(item,dict):raise ValueError('Bülten kaydı nesne olmalı.')
        url=inspiration_atlas._url(item)
        key=hashlib.sha256(url.encode()).hexdigest()
        payload={k:studio.field(item,k,limit,k!='evidence') for k,limit in (('title',180),('evidence',2000))}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
        old=db.execute('SELECT * FROM bulletin_imports WHERE work=? AND event_key=?',(work,key)).fetchone()
        if old:
            result.append({'id':old['source'],'duplicate':True,'changed':old['digest']!=digest});continue
        source=inspiration_atlas.source(db,{'work':work,'url':url,'kind':item.get('kind','article'),
            'title':payload['title'],'access_state':'user_excerpt' if payload['evidence'] else 'link_only',
            'evidence':payload['evidence']})
        db.execute('INSERT INTO bulletin_imports VALUES(?,?,?,?,?)',(work,key,digest,source['id'],studio.stamp()))
        result.append(source)
    return {'items':result,'created':sum(not r.get('duplicate') for r in result),
            'notice':'Seçili kayıtlar alındı. Başvuru, harcama veya yayın başlatılmadı.'}


def measurement_suggestions(db,work):
    studio.work_row(db,work)
    rows=[dict(r) for r in db.execute('SELECT * FROM youtube_measurements WHERE work=? ORDER BY checked DESC LIMIT 30',(work,))]
    return [{'source':{k:r[k] for k in ('video','start','end','checked')},
             'observed_metrics':json.loads(r['metrics']),
             'hypothesis':'Aynı eserden farklı giriş süresiyle kısa bir varyantı karşılaştır.',
             'measurement':'Aynı süreli ölçüm döneminde yalnız erişilebilir kanal metriklerini karşılaştır.',
             'state':'proposal','automatic_task_created':False} for r in rows[:5]]
