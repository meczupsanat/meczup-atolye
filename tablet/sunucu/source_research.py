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
      CREATE TABLE IF NOT EXISTS research_findings(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        topic TEXT NOT NULL,source_url TEXT NOT NULL,source_sha256 TEXT NOT NULL,
        source_says TEXT NOT NULL,commentary TEXT NOT NULL,
        verification TEXT NOT NULL,is_legal INTEGER NOT NULL,created TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS research_findings_work ON research_findings(work,created);
      CREATE TABLE IF NOT EXISTS trend_project_pitches(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,room TEXT NOT NULL,agent TEXT NOT NULL,
        signal_key TEXT NOT NULL,title TEXT NOT NULL,trend_signal TEXT NOT NULL,
        source_urls TEXT NOT NULL,source_says TEXT NOT NULL,commentary TEXT NOT NULL,
        pros TEXT NOT NULL,cons TEXT NOT NULL,estimated_cost_micros INTEGER NOT NULL,
        option_a TEXT NOT NULL,option_b TEXT NOT NULL,recommendation TEXT NOT NULL,
        state TEXT NOT NULL,job TEXT NOT NULL,decision_note TEXT NOT NULL,
        created TEXT NOT NULL,decided TEXT NOT NULL,
        UNIQUE(work,signal_key));
      CREATE INDEX IF NOT EXISTS trend_pitches_work ON trend_project_pitches(work,state,created);
    ''')
    kopyalari_kapat(db)


def kopyalari_kapat(db):
    """ADR-068: eski sürümde onaylanan öneri, odanın yürüttüğü işin yanında kimsenin yürütmediği bir kopya daha açıyordu; o eserde öneriyle
    birlikte başlamış iş varsa el değmemiş kopya kapanır. Kayıt silinmez."""
    if not all(db.execute("SELECT 1 FROM sqlite_master WHERE name=?",(t,)).fetchone() for t in ('hierarchy_chains','autonomous_goal_steps','company_jobs','company_deliveries')):
        return
    db.execute("""UPDATE company_jobs SET state='Geri alındı' WHERE state='Açık' AND id IN (
        SELECT p.job FROM trend_project_pitches p WHERE p.state='approved' AND p.job!='' AND EXISTS(
            SELECT 1 FROM hierarchy_chains c WHERE c.work=p.work AND ABS(julianday(c.created)-julianday(p.decided))<0.004))
        AND NOT EXISTS(SELECT 1 FROM autonomous_goal_steps s WHERE s.job=company_jobs.id)
        AND NOT EXISTS(SELECT 1 FROM company_deliveries d WHERE d.job=company_jobs.id)""")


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
    if raw[:1024].lstrip().startswith(b'%PDF'):
        # Yol haritası 36: PDF baytlarını bozuk metin diye kaydetme; metin katmanını oku.
        import project_center
        text=project_center.pdf_text(raw,max_chars=48000)
        if len(text.strip())<30:raise ValueError('PDF’te okunabilir metin katmanı yok (taranmış olabilir).')
    else:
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


def record_finding(db,data):
    """Honest researcher record: strictly separates 'Kaynak ne diyor' from 'Benim yorumum'."""
    work,room,agent=studio.scope(db,{**data,'room':data.get('room') or 'Tasarı','agent':data.get('agent') or 'Araştırmacı'})
    topic=studio.field(data,'topic',160)
    verification=studio.field(data,'verification',24,False) or 'dogrulandi'
    if verification not in ('dogrulandi','dogrulanamadi'):
        raise ValueError('Doğrulama durumu dogrulandi veya dogrulanamadi olmalı.')
    url=studio.https_link({'url':data.get('source_url','')}) if data.get('source_url') else ''
    if verification=='dogrulandi' and not url:
        raise ValueError('Doğrulanmış bulguda kaynak URL zorunludur; kaynak yoksa dogrulanamadi olarak kaydet.')
    source_says=studio.field(data,'source_says',2500,verification=='dogrulandi')
    if verification=='dogrulanamadi' and not source_says:
        source_says='Doğrulanamadı: açık ve erişilebilir kaynak bulunamadı.'
    commentary=studio.field(data,'commentary',2500)
    is_legal=bool(data.get('is_legal'))
    if is_legal and 'Bu hukuki tavsiye değildir.' not in commentary:
        commentary=commentary.rstrip()+'\nBu hukuki tavsiye değildir.'
    source_sha256=studio.field(data,'source_sha256',64,False)
    if url and not source_sha256:
        snap=db.execute('SELECT sha256 FROM research_snapshots WHERE work=? AND url=? ORDER BY read_at DESC LIMIT 1',(work,url)).fetchone()
        if snap:source_sha256=snap[0]
    identity=studio.identifier()
    db.execute('INSERT INTO research_findings VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
        (identity,work,room,agent,topic,url,source_sha256,source_says,commentary,verification,int(is_legal),studio.stamp()))
    return {'id':identity,'work':work,'room':room,'agent':agent,'topic':topic,'source_url':url,
            'source_sha256':source_sha256,'source_says':source_says,'commentary':commentary,
            'verification':verification,'is_legal':is_legal}


def list_findings(db,work):
    studio.work_row(db,work)
    return [{**dict(r),'is_legal':bool(r['is_legal'])} for r in db.execute(
        'SELECT * FROM research_findings WHERE work=? ORDER BY created DESC LIMIT 100',(work,))]


def _collect_signal_docs(db,work):
    docs=[]
    for row in db.execute('SELECT id,url,content,read_at FROM research_snapshots WHERE work=? ORDER BY read_at DESC LIMIT 30',(work,)):
        docs.append({'kind':'snapshot','url':row['url'],'title':row['url'],'text':row['content'][:3000],'date':row['read_at']})
    for row in db.execute('SELECT id,url,title,evidence,created FROM inspiration_sources WHERE work=? ORDER BY created DESC LIMIT 40',(work,)):
        docs.append({'kind':'inspiration','url':row['url'],'title':row['title'],'text':(row['title']+' '+row['evidence'])[:2000],'date':row['created']})
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='opportunities'").fetchone():
        for row in db.execute("SELECT id,url,title,note,checked FROM opportunities WHERE work IN (?,'') AND archived=0 ORDER BY checked DESC LIMIT 40",(work,)):
            docs.append({'kind':'opportunity','url':row['url'],'title':row['title'],'text':(row['title']+' '+row['note'])[:2000],'date':row['checked']})
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='source_events'").fetchone():
        for row in db.execute("SELECT id,url,title,body,updated FROM source_events WHERE work IN (?,'') ORDER BY updated DESC LIMIT 40",(work,)):
            docs.append({'kind':'rss_event','url':row['url'],'title':row['title'],'text':(row['title']+' '+row['body'])[:2000],'date':row['updated']})
    return docs


TREND_TEXT_BUDGET=12000  # yol haritası 36: belge başına 500 harf yerine toplam bütçe paylaştırılır


def _text_share(docs):
    """İlk 10 kaynağın her birine düşen metin payı: az kaynakta daha çok, en az 1200 harf."""
    return max(1200,TREND_TEXT_BUDGET//max(1,min(10,len(docs))))


def synthesize_trends(db,work,*,room='Tasarı',agent='Araştırmacı',limit=6,model_call=None):
    """Synthesize multi-source trend signals into owner-reviewed Tasarı project/experiment pitches."""
    studio.scope(db,{'work':work,'room':room,'agent':agent})
    docs=_collect_signal_docs(db,work)
    if not docs:
        return {'work':work,'created':0,'items':list_pitches(db,work),
                'notice':'Henüz taranmış kaynak veya fırsat kaydı yok; önce açık kaynak veya RSS ekle.'}
    created=0
    if callable(model_call):
        try:
            prompt=(
                "Sen Meczup Atölye'nin Dürüst Araştırmacısı ve Tasarı Odası uzmanısın. "
                "Aşağıdaki kayıtlı kaynakları incele; hiçbir olgu uydurmadan en fazla 3 uygulanabilir "
                "Tasarı / Deney önerisi çıkar. YALNIZ JSON döndür: "
                '{"pitches":[{"title":"başlık","theme":"tema","urls":["url"],'
                '"source_says":"Kaynakta gerçekten yazan olgu","commentary":"Uzman yorumu ve neden uygun olduğu",'
                '"option_a":"Önerilen en küçük anlamlı deney","option_b":"Alternatif / bekleme seçeneği"}]}\n'
                + json.dumps([{'url':d['url'],'title':d['title'][:120],'text':d['text'][:_text_share(docs)]} for d in docs[:10]], ensure_ascii=False)
            )
            raw_ans=model_call(prompt)
            cleaned=str(raw_ans or '').strip().removeprefix('```json').removesuffix('```').strip()
            parsed=json.loads(cleaned)
            known_urls={d['url'] for d in docs if d.get('url')}
            for item in (parsed.get('pitches') or [])[:limit]:
                urls=[u for u in (item.get('urls') or []) if u in known_urls] or [docs[0]['url']]
                theme=str(item.get('theme') or item.get('title') or 'tasari')[:80]
                key=hashlib.sha256((work+':ai:'+theme+':'+'|'.join(sorted(urls))).encode()).hexdigest()[:32]
                if db.execute('SELECT 1 FROM trend_project_pitches WHERE work=? AND signal_key=?',(work,key)).fetchone():
                    continue
                raw_title=str(item.get('title') or theme)[:120]
                if not raw_title.startswith('Trend önerisi:'):
                    raw_title=f"Trend önerisi: {raw_title}"
                db.execute('INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (studio.identifier(),work,room,agent,key,raw_title[:140],
                     theme,json.dumps(urls,ensure_ascii=False),str(item.get('source_says') or '')[:2500],
                     str(item.get('commentary') or '')[:1500],
                     json.dumps(['Kaynak kanıtına bağlı Tasarı Odası sentezi.'],ensure_ascii=False),
                     json.dumps(['Canlı izleyici sonucu deney sonrası ölçülür.'],ensure_ascii=False),
                     0,str(item.get('option_a') or 'Dar kapsamlı deney başlat.')[:400],
                     str(item.get('option_b') or 'Arşivde beklet.')[:400],
                     'A' if len(urls)>=2 else 'B','pending','','',studio.stamp(),''))
                created+=1
            if created:
                return {'work':work,'created':created,'items':list_pitches(db,work),
                        'notice':'Tasarı Odası kaynaklardan yeni proje önerileri derledi ve Meczup onayına sundu.'}
        except Exception:
            pass
    buckets={}
    for doc in docs:
        tokens={t for t in work_context.terms(doc['text']) if not t.startswith('@') and len(t)>=4}
        for token in tokens:
            entry=buckets.setdefault(token,{'docs':[],'urls':set()})
            if doc['url'] not in entry['urls']:
                entry['urls'].add(doc['url']);entry['docs'].append(doc)
    ranked=sorted(buckets.items(),key=lambda pair:(len(pair[1]['urls']),pair[0]),reverse=True)
    selected=[]
    used_urls=set()
    for token,info in ranked:
        if len(selected)>=limit:break
        if len(info['urls'])<2 and len(docs)>=2:continue
        if info['urls']<=used_urls and len(selected)>0:continue
        selected.append((token,info));used_urls|=info['urls']
    if not selected:
        for token,info in ranked[:min(limit,2)]:
            selected.append((token,info))
    for token,info in selected:
        urls=sorted(u for u in info['urls'] if u)
        key=hashlib.sha256((work+':'+token+':'+'|'.join(urls)).encode()).hexdigest()[:32]
        if db.execute('SELECT 1 FROM trend_project_pitches WHERE work=? AND signal_key=?',(work,key)).fetchone():
            continue
        snippets=' | '.join((d['title'][:90]+': '+d['text'][:160].replace('\n',' ')) for d in info['docs'][:3])
        multi=len(urls)>=2
        source_says=f"{len(urls)} kaynakta '{token}' teması geçiyor: {snippets}"
        commentary=('Birden fazla kaynakta tekrarlanan sinyal; küçük, düşük maliyetli bir deney/içerik taslağı olarak sınanabilir.'
                    if multi else 'Tek kaynaklı gözlem; yeni proje başlatmadan önce ikinci bir kaynakla teyit edilmeli.')
        pros=['Mevcut Atölye kaynaklarıyla düşük maliyetle sınanabilir.',
              'Kaynak bağlantıları ve tarihleri kayıtlı; uydurma veri yok.']
        cons=['Canlı talep ve izleyici karşılığı henüz ölçülmedi.' if multi else 'Tek kaynaklı sinyal — doğrulama eksik.',
              'Dış platform/harcama gerekirse ayrıca izin ve bütçe gerekir.']
        title=f"Trend önerisi: {token}"
        db.execute('INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (studio.identifier(),work,room,agent,key,title,token,json.dumps(urls,ensure_ascii=False),
             source_says[:2500],commentary,json.dumps(pros,ensure_ascii=False),json.dumps(cons,ensure_ascii=False),
             0,f"'{token}' için dar kapsamlı araştırma ve deneme brifi aç.",
             'Şimdilik arşivle, yeni kaynak geldikçe yeniden değerlendir.',
             'A' if multi else 'B','pending','','',studio.stamp(),''))
        created+=1
    return {'work':work,'created':created,'items':list_pitches(db,work),
            'notice':'Öneriler yalnız kaynaklı taslaktır; siz onaylamadan görev açılmaz, harcama veya yayın yapılmaz.'}


def list_pitches(db,work):
    studio.work_row(db,work)
    items=[]
    for row in db.execute('SELECT * FROM trend_project_pitches WHERE work=? ORDER BY CASE WHEN state=\'pending\' THEN 0 ELSE 1 END, created DESC LIMIT 50',(work,)):
        item=dict(row)
        item['source_urls']=json.loads(item['source_urls'])
        item['pros']=json.loads(item['pros'])
        item['cons']=json.loads(item['cons'])
        items.append(item)
    return items


def list_all_pending_pitches(db,limit=40):
    items=[]
    for row in db.execute(
        "SELECT p.*, w.title AS work_title FROM trend_project_pitches p "
        "LEFT JOIN works w ON w.id=p.work "
        "WHERE p.state='pending' ORDER BY p.created DESC LIMIT ?",
        (limit,),
    ):
        item=dict(row)
        item['source_urls']=json.loads(item['source_urls'])
        item['pros']=json.loads(item['pros'])
        item['cons']=json.loads(item['cons'])
        items.append(item)
    return items


def get_pitch(db,pitch_id):
    row=db.execute(
        "SELECT p.*, w.title AS work_title FROM trend_project_pitches p "
        "LEFT JOIN works w ON w.id=p.work WHERE p.id=?",
        (pitch_id,),
    ).fetchone()
    if not row:
        return None
    item=dict(row)
    item['source_urls']=json.loads(item['source_urls'])
    item['pros']=json.loads(item['pros'])
    item['cons']=json.loads(item['cons'])
    return item


def _new_research_work(db,row):
    """M24: eserden bağımsız öneri onaylanınca açılan araştırma eseri (adı önerinin başlığından, 0 token)."""
    import re
    title=re.sub(r'^(Bağımsız öneri \([^)]*\)|Trend önerisi)\s*:\s*','',str(row['title'] or '')).strip()
    title=(title or 'Bağımsız araştırma')[:70].rstrip()
    room=row['room'] if row['room'] in studio.ROOMS else 'Tasarı'
    identity=studio.identifier()
    db.execute('INSERT INTO works VALUES(?,?,?,?,?)',(identity,title,'Araştırma',json.dumps([room]),studio.stamp()))
    return identity


def decide_pitch(db,data):
    """Owner explicitly approves, defers, or rejects a synthesized project pitch."""
    work=studio.field(data,'work',32,False)
    if work:studio.work_row(db,work)
    pitch_id=studio.field(data,'id',32)
    row=db.execute('SELECT * FROM trend_project_pitches WHERE id=? AND work=?',(pitch_id,work)).fetchone()
    if not row:raise ValueError('Bu eserin trend önerisini seç.')
    decision=studio.field(data,'decision',24)
    if decision not in ('approved','deferred','rejected'):
        raise ValueError('Karar approved, deferred veya rejected olmalı.')
    note=studio.field(data,'note',500,False)
    job_id=row['job']
    if decision=='approved' and data.get('create_job') is True:
        if data.get('confirmed') is not True:
            raise ValueError('Trend önerisinden yeni oda işi açmayı açıkça onayla.')
        if not work:
            # M24 (sahip, 6 Aralık: seçenek b): bulgu hiçbir eserin adını taşımıyordu; onaylanınca kendi
            # araştırma eseri açılır, iş oraya bağlanır (ilgisiz esere iş açılmaz).
            work=_new_research_work(db,row)
            db.execute('UPDATE trend_project_pitches SET work=? WHERE id=?',(work,pitch_id))
        if not job_id and data.get('launch_chain') is not True:  # ADR-068: işi oda yürütecekse ikinci bir kayıt açılmaz
            import company_ops
            w_row=studio.work_row(db,work)
            target_room=row['room'] if row['room'] in studio.ROOMS else 'Tasarı'
            w_rooms=json.loads(w_row['rooms'])
            if target_room not in w_rooms:
                w_rooms.append(target_room)
                db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(w_rooms),work))
            allowed_agents=studio.ROOMS.get(target_room,())
            target_agent=row['agent'] if row['agent'] in allowed_agents else (allowed_agents[0] if allowed_agents else 'Araştırmacı')
            urls=json.loads(row['source_urls'])
            brief=(f"Kaynak ne diyor: {row['source_says']}\n\nYorum: {row['commentary']}\n\n"
                   f"Kaynaklar: {', '.join(urls)}")[:1800]
            job_id=company_ops.make_job(db,{
                'work':work,'room':target_room,'agent':target_agent,
                'title':row['title'][:120],'brief':brief,
                'review_criteria':'Kaynak bağlantıları ve gerçekçi maliyet/risk kontrol edilmeli.',
                'route':'meczup','explicit_room':True})
    db.execute('UPDATE trend_project_pitches SET state=?,job=?,decision_note=?,decided=? WHERE id=?',
        (decision,job_id,note,studio.stamp(),pitch_id))
    updated=db.execute('SELECT * FROM trend_project_pitches WHERE id=?',(pitch_id,)).fetchone()
    item=dict(updated)
    item['source_urls']=json.loads(item['source_urls']);item['pros']=json.loads(item['pros']);item['cons']=json.loads(item['cons'])
    return item


def measurement_suggestions(db,work):
    studio.work_row(db,work)
    rows=[dict(r) for r in db.execute('SELECT * FROM youtube_measurements WHERE work=? ORDER BY checked DESC LIMIT 30',(work,))]
    out=[]
    for r in rows[:5]:
        metrics=json.loads(r['metrics'])
        views=metrics.get('views',0);avg=metrics.get('averageViewDuration',0);likes=metrics.get('likes',0)
        if isinstance(views,(int,float)) and views==0:
            hypothesis='İzlenme sıfır görünüyor; önce görünürlük, başlık ve dağıtım saatini kontrol et.'
        elif isinstance(avg,(int,float)) and 0<avg<30:
            hypothesis=f'Ortalama izlenme süresi kısa ({avg} sn); ilk 3 saniyelik görsel kancayı ve giriş hızını test et.'
        elif isinstance(views,(int,float)) and views>0 and isinstance(likes,(int,float)) and likes/max(views,1)>=0.05:
            hypothesis=f'Beğeni oranı güçlü ({likes}/{views}); aynı temadan yeni bir kısa dikey kesit varyantı dene.'
        else:
            hypothesis='Aynı eserden farklı giriş süresiyle kısa bir varyantı karşılaştır.'
        out.append({'source':{k:r[k] for k in ('video','start','end','checked')},
                    'observed_metrics':metrics,
                    'hypothesis':hypothesis,
                    'measurement':'Aynı süreli ölçüm döneminde yalnız erişilebilir kanal metriklerini karşılaştır.',
                    'state':'proposal','automatic_task_created':False})
    return out

