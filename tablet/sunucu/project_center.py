"""Versioned project records shared by daily work, deliveries and export packages."""
import difflib
import hashlib
import html
import io
import json
import os
import re
import threading
import time
from datetime import datetime,timezone,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile,ZIP_DEFLATED

import document_word
import workspace_tools as studio
import durable_files

RIGHTS=('Kendi eserim','İzinli','İzinli örnek','Kontrol gerekiyor')
PROGRESS={}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS project_profiles(work TEXT PRIMARY KEY,parent TEXT,series TEXT NOT NULL,kind TEXT NOT NULL,preferences TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS project_profile_versions(work TEXT NOT NULL,version INTEGER NOT NULL,content TEXT NOT NULL,created TEXT NOT NULL,PRIMARY KEY(work,version));
      CREATE TABLE IF NOT EXISTS upload_requests(id TEXT PRIMARY KEY,work TEXT NOT NULL,name TEXT NOT NULL,size INTEGER NOT NULL,digest TEXT NOT NULL,asset TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS package_file_origins (
        asset TEXT NOT NULL, package_sha256 TEXT NOT NULL, source_asset TEXT NOT NULL,
        source_title TEXT NOT NULL, role TEXT NOT NULL, rights TEXT NOT NULL, notes TEXT NOT NULL,
        PRIMARY KEY(asset,package_sha256,source_asset)
      );
      CREATE TABLE IF NOT EXISTS file_labels(asset TEXT PRIMARY KEY,role TEXT NOT NULL,rights TEXT NOT NULL,notes TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS delivery_bundles(job TEXT NOT NULL,version INTEGER NOT NULL,content TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(job,version));
      CREATE TABLE IF NOT EXISTS asset_comments(id TEXT PRIMARY KEY,work TEXT NOT NULL,asset TEXT NOT NULL,digest TEXT NOT NULL,at_ms INTEGER,note TEXT NOT NULL,job TEXT,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS document_versions(work TEXT NOT NULL,version INTEGER NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,source TEXT NOT NULL,author TEXT NOT NULL,state TEXT NOT NULL,review TEXT NOT NULL,files TEXT NOT NULL,created TEXT NOT NULL,PRIMARY KEY(work,version));
      CREATE TABLE IF NOT EXISTS sharing_receipts(id TEXT PRIMARY KEY,work TEXT NOT NULL,purpose TEXT NOT NULL,files TEXT NOT NULL,expires TEXT NOT NULL,revoked INTEGER NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS usage_records(id TEXT PRIMARY KEY,work TEXT NOT NULL,subject TEXT NOT NULL,unit TEXT NOT NULL,estimate TEXT NOT NULL,reserved TEXT NOT NULL,provider_report TEXT NOT NULL,confirmed TEXT NOT NULL,currency TEXT NOT NULL,source TEXT NOT NULL,created TEXT NOT NULL);
    ''')
    if 'word_styles' not in {column[1] for column in db.execute('PRAGMA table_info(document_versions)')}:
        db.execute("ALTER TABLE document_versions ADD COLUMN word_styles BLOB NOT NULL DEFAULT X''")


def asset(db,root,work,identity,limit=64*1024*1024):
    if not isinstance(identity,str) or not re.fullmatch('[a-f0-9]{32}',identity):raise ValueError('Yerel dosya kimliği geçersiz.')
    row=db.execute('SELECT * FROM assets WHERE id=? AND work=? AND url IS NULL',(identity,work)).fetchone()
    if not row:raise ValueError('Dosya bu esere ait değil.')
    path=root/identity
    if path.is_symlink() or path.stat().st_size!=row['size'] or row['size']>limit:raise ValueError('Dosya boyutu/erişimi geçersiz veya sınır aşıldı.')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return {**dict(row),'sha256':digest.hexdigest()}


def save_file(db,root,work,name,content,room='Kurgu',agent='Video Kurgucusu'):
    import room_files
    identity=studio.identifier();path=root/identity
    root.mkdir(parents=True,exist_ok=True)
    try:
        with path.open('xb') as stream:stream.write(content);stream.flush();os.fsync(stream.fileno())
        durable_files.sync_parent(path)
        db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',(identity,work,name,len(content),None,studio.stamp()))
        room_files.stage_pool_asset(db,root,work,identity,name)
        allowed=json.loads(studio.work_row(db,work)['rooms'])
        if room in allowed:
            db.execute('INSERT INTO room_files VALUES (?,?,?,?)',(identity,room,agent,'Taslaklar'))
            room_files.materialize(root,identity,name,(room,agent,'Taslaklar'))
    except Exception:path.unlink(missing_ok=True);raise
    import kutuphane
    kutuphane.safe_tag(db,identity,name=name,room=room,agent=agent,work=work)  # GEL-026-B6: 4 eksenli etiket
    return {'asset':identity,'name':name,'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)}


def bundle(db,job,version):
    row=db.execute('SELECT content,digest FROM delivery_bundles WHERE job=? AND version=?',(job,version)).fetchone()
    return {**json.loads(row[0]),'manifest_sha256':row[1]} if row else None


def bundle_save(db,data,root):
    job=db.execute('SELECT * FROM company_jobs WHERE id=?',(studio.field(data,'job',32),)).fetchone()
    if not job:raise ValueError('Teslim görevi bulunamadı.')
    studio.scope(db,dict(job));version=data.get('version')
    current=db.execute('SELECT * FROM company_deliveries WHERE job=? ORDER BY version DESC LIMIT 1',(job['id'],)).fetchone()
    if type(version) is not int or not current or current['version']!=version or job['state']!='Onay bekliyor':raise ValueError('Yalnız güncel, henüz onaysız teslim paketi düzenlenebilir.')
    entries=data.get('files',[])
    if not isinstance(entries,list) or not 1<=len(entries)<=32:raise ValueError('Paket 1–32 dosya içermeli.')
    files=[];seen=set()
    for item in entries:
        if not isinstance(item,dict):raise ValueError('Paket dosyasını kontrol et.')
        record=asset(db,root,job['work'],item.get('asset'),256*1024*1024);role=item.get('role');rights=item.get('rights')
        if record['id'] in seen or role not in ('Ana çıktı','Ek','Kaynak','Altyazı','Kapak') or rights not in RIGHTS:raise ValueError('Dosya rolü/hak durumu geçersiz veya yinelenmiş.')
        seen.add(record['id']);files.append({'asset':record['id'],'name':record['name'],'sha256':record['sha256'],'bytes':record['size'],'role':role,'rights':rights})
    main=[f for f in files if f['role']=='Ana çıktı']
    if len(main)!=1 or main[0]['asset']!=current['asset'] or main[0]['sha256']!=current['digest']:raise ValueError('Paketin ana çıktısı bu teslimin aynı dosya/sürümü olmalı.')
    content={'job':job['id'],'version':version,'work':job['work'],'files':files};raw=json.dumps(content,sort_keys=True,ensure_ascii=False)
    digest=hashlib.sha256(raw.encode()).hexdigest()
    old=bundle(db,job['id'],version)
    if db.execute('SELECT 1 FROM delivery_reviews WHERE job=? AND version=?',(job['id'],version)).fetchone() and (not old or old['manifest_sha256']!=digest):
        raise ValueError('Bu sürümün bağımsız denetimi tamamlandı; paket değişikliği için düzeltme iste ve yeni sürüm sun.')
    db.execute('INSERT INTO delivery_bundles VALUES (?,?,?,?) ON CONFLICT(job,version) DO UPDATE SET content=excluded.content,digest=excluded.digest',(job['id'],version,raw,digest))
    return {'bundle':{**content,'manifest_sha256':digest}}


def verify_bundle(db,root,job,version,external=False):
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='personal_stage_deliveries'").fetchone():
        linked=db.execute('SELECT run,position FROM personal_stage_deliveries WHERE job=? AND version=?',(job,version)).fetchone()
        if linked:
            require_operation_preferences(db,linked['run'],linked['position'])
            import promotion_production
            promotion_production.require_run(db,root,linked['run'])
    result=bundle(db,job,version)
    if not result:return None
    for item in result['files']:
        actual=asset(db,root,result['work'],item['asset'],256*1024*1024)
        if actual['sha256']!=item['sha256']:raise ValueError('Teslim ekinin içeriği değişmiş; yeniden incele.')
        if external and item['rights']=='Kontrol gerekiyor':raise ValueError('Dış yayın/paylaşım için paket haklarını önce doğrula.')
    return result


def share(db,data,root):
    work=studio.field(data,'work',32);studio.work_row(db,work)
    if data.get('revoke'):
        if not db.execute('UPDATE sharing_receipts SET revoked=1 WHERE id=? AND work=?',(data['revoke'],work)).rowcount:raise ValueError('Paylaşım kararı bulunamadı.')
        return {'revoked':True}
    if data.get('confirmed') is not True or data.get('purpose') not in ('Döküm','Ekip paylaşımı'):raise ValueError('Seçili dosyaların paylaşım amacını ayrıca onayla.')
    ids=data.get('assets')
    if not isinstance(ids,list) or not 1<=len(ids)<=12 or len(set(ids))!=len(ids):raise ValueError('Paylaşılacak tekil dosyaları seç.')
    files=[asset(db,root,work,i) for i in ids];hours=data.get('hours',1)
    if type(hours) is not int or not 1<=hours<=24:raise ValueError('Paylaşım kararı en çok 24 saat olabilir.')
    identity=studio.identifier();expires=(datetime.now(timezone.utc)+timedelta(hours=hours)).isoformat()
    db.execute('INSERT INTO sharing_receipts VALUES (?,?,?,?,?,0,?)',(identity,work,data['purpose'],json.dumps([{'asset':f['id'],'sha256':f['sha256'],'name':f['name']} for f in files]),expires,studio.stamp()))
    return {'id':identity,'expires':expires,'note':'Yalnız bu dosyalar/amaca izin; üretim, klonlama veya yayın yetkisi değildir.'}


def require_share(db,work,identity,purpose,files):
    row=db.execute('SELECT * FROM sharing_receipts WHERE id=? AND work=?',(identity,work)).fetchone()
    expected=[{'asset':f['id'],'sha256':f['sha256'],'name':f['name']} for f in files]
    if not row or row['revoked'] or row['expires']<=studio.stamp() or row['purpose']!=purpose or json.loads(row['files'])!=expected:raise ValueError('Dosya paylaşımı izni eksik, süresi dolmuş veya seçilen sürüm değişmiş.')


def document(db,data,root, *, word_styles=None):
    work=studio.field(data,'work',32);studio.scope(db,{'work':work,'room':'Redaktör','agent':'Editör'})
    current=db.execute('SELECT * FROM document_versions WHERE work=? ORDER BY version DESC LIMIT 1',(work,)).fetchone();version=current['version'] if current else 0
    if type(data.get('version')) is not int or data['version']!=version:raise ValueError('Metin sürümü değişti; yeniden aç.')
    if data.get('approve'):
        reviewer=studio.field(data,'reviewer',100);note=studio.field(data,'note',1200)
        if not current or current['state']!='Düzenleme' or reviewer==current['author']:raise ValueError('Güncel metni ayrı bir inceleyici değerlendirmeli.')
        db.execute("UPDATE document_versions SET state='Redaksiyon onaylı',review=? WHERE work=? AND version=?",(json.dumps({'reviewer':reviewer,'note':note,'rights':studio.field(data,'rights',500)},ensure_ascii=False),work,version))
        return {'version':version,'state':'Redaksiyon onaylı'}
    title = studio.field(data, 'title', 120)
    author = studio.field(data, 'author', 100)
    studio.field(data, 'body', document_word.TEXT_LIMIT)
    body = data['body'].replace('\r\n', '\n').replace('\r', '\n')
    source = data.get('source')
    if source is None:
        source = json.loads(current['source']) if current else {}
    if word_styles is None:
        word_styles = document_word.revised_styles(current['body'], current['word_styles'], body) if current else b''
    files = []
    try:
        files.append(save_file(db, root, work, f'metin-v{version+1}.docx', document_word.export(body, word_styles), 'Redaktör', 'Editör'))
        page = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'
                + html.escape(title) + '</title><h1>' + html.escape(title)
                + '</h1><pre style="white-space:pre-wrap">\n' + document_word.preview(body, word_styles) + '</pre>').encode()
        files.append(save_file(db, root, work, f'inceleme-v{version+1}.html', page, 'Redaktör', 'Editör'))
        previous_lines = current['body'].splitlines() if current else []
        diff = '\n'.join(difflib.unified_diff(previous_lines, body.splitlines(), fromfile=f'v{version}', tofile=f'v{version+1}', lineterm=''))
        db.execute('''INSERT INTO document_versions
            (work,version,title,body,source,author,state,review,files,created,word_styles)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)''',
            (work, version+1, title, body, json.dumps(source, ensure_ascii=False), author, 'Düzenleme',
             '', json.dumps(files), studio.stamp(), word_styles))
    except Exception:
        for f in files:(root/f['asset']).unlink(missing_ok=True)
        raise
    return {'version':version+1,'files':files,'diff':diff,'source':source}


# D14(b): taranmış PDF artık "elle metin" istemez — Atölye sayfaları Gemini'nin ücretsiz katmanıyla okur.
# Okuma ağda ve uzun olduğu için veritabanı işleminin DIŞINDA yapılır (atolye.scanned_pdf_text); sonuç
# (dosya özeti, sayfa aralığı) anahtarıyla buraya bırakılır, içe aktarma onu kullanır.
PDF_CHUNK = 20                      # bir okumada en çok sayfa (çıktı sınırı için); aralık sınırsız
PDF_TEXT_LIMIT = 600000             # 40 bölümlük taslak sığsın
SCANNED = {}                        # (sha256, start, end) -> {'text', 'model'}


def pdf_range(data, count):
    start = data.get('page_start', 1)
    end = data.get('page_end', count)
    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= count:
        raise ValueError(f'Geçerli PDF sayfa aralığı seç (1–{count}).')
    return start, end


def pdf_text_layer(path, start, end, progress=lambda p: None):
    from pypdf import PdfReader
    reader = PdfReader(path)
    parts = []
    for i in range(start - 1, end):
        progress(round((i - start + 2) / (end - start + 1) * 90))
        parts.append(reader.pages[i].extract_text() or '')
    return parts


def pdf_text(source, max_chars=6000, max_pages=40):
    """PDF'in metin katmanı (yol haritası 36): dosya yolu ya da bayt alır, çıkmazsa boş döner.
    Taranmış (yalnız görüntü) PDF'te metin katmanı yoktur; o durumda da boş döner."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(source) if isinstance(source, (bytes, bytearray)) else source)
        if reader.is_encrypted:
            return ''
        parts, used = [], 0
        for page in reader.pages[:max_pages]:
            text = ' '.join((page.extract_text() or '').split())
            if text:
                parts.append(text)
                used += len(text) + 1
            if used >= max_chars:
                break
        return '\n'.join(parts)[:max_chars]
    except Exception:
        return ''


def pdf_chunks(path, start, end):
    """Seçili aralığın 20'şer sayfalık alt PDF'leri (Gemini'ye satır içi gider)."""
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(path)
    for first in range(start, end + 1, PDF_CHUNK):
        last = min(end, first + PDF_CHUNK - 1)
        writer = PdfWriter()
        for i in range(first - 1, last):
            writer.add_page(reader.pages[i])
        buffer = io.BytesIO()
        writer.write(buffer)
        yield first, last, buffer.getvalue()


def import_document(db,data,root):
    work=studio.field(data,'work',32);studio.scope(db,{'work':work,'room':'Redaktör','agent':'Editör'})
    identity=studio.field(data,'request_id',32);record=asset(db,root,work,data.get('asset'),16*1024*1024)
    event=threading.Event();PROGRESS[identity]={'work':work,'percent':0,'phase':'Okunuyor','event':event}
    def progress(percent):
        PROGRESS[identity]['percent']=percent
        if event.is_set():raise ValueError('İçe aktarma iptal edildi; kaynak korunuyor.')
    try:
        path = root / record['id']
        suffix = Path(record['name']).suffix.lower()
        partial, pages, word_styles = False, [], b''
        if suffix in ('.txt', '.md', '.csv', '.srt', '.vtt'):
            progress(20)
            try:
                text = path.read_bytes().decode('utf-8-sig')
            except UnicodeDecodeError:
                raise ValueError('Metin dosyası geçerli UTF-8 değil.') from None
            text = text.replace('\r\n', '\n').replace('\r', '\n')
            partial = len(text) > document_word.TEXT_LIMIT
            text = text[:document_word.TEXT_LIMIT]
            pages = [f'karakter 0–{len(text)}']
        elif suffix == '.docx':
            text, word_styles, partial = document_word.read(path)
            pages = ['DOCX paragraf metni ve desteklenen şiir biçimi']
        elif suffix=='.pdf':
            try:from pypdf import PdfReader
            except ImportError:raise ValueError('PDF metni okuyucu bu cihazda yok; metin/DOCX olarak içe aktar.') from None
            count=len(PdfReader(path).pages);start,end=pdf_range(data,count);pages=list(range(start,end+1))
            scanned=SCANNED.pop((record['sha256'],start,end),None)
            if scanned:text,ocr=scanned['text'],{'model':scanned['model'],'pages':[start,end]}
            else:text,ocr='\n'.join(pdf_text_layer(path,start,end,progress)),False
            partial=start!=1 or end!=count or len(text)>PDF_TEXT_LIMIT;text=text[:PDF_TEXT_LIMIT]
            if not text.strip():raise ValueError('PDF metin katmanı yok ve sayfalar okunamadı; Gemini anahtarını ekleyip yeniden dene.')
        else:raise ValueError('Metin, DOCX veya metin katmanlı PDF seç.')
        progress(95)
        result=document(db,{**data,'body':text,'source':{'asset':record['id'],'sha256':record['sha256'],'read_area':pages,'partial':partial,'ocr':ocr if suffix=='.pdf' else False}},root,word_styles=word_styles)
        PROGRESS[identity].update(percent=100,phase='Tamamlandı');return result
    except Exception:
        PROGRESS[identity].update(phase='İptal edildi' if event.is_set() else 'Hata');raise
    finally:PROGRESS[identity].pop('event',None)


def profile(db,data):
    work=studio.field(data,'work',32);studio.work_row(db,work);parent=studio.field(data,'parent',32,False)
    if parent:
        studio.work_row(db,parent);seen={work};next_=parent
        while next_:
            if next_ in seen:raise ValueError('Eser/seri ağacında döngü olamaz.')
            seen.add(next_);row=db.execute('SELECT parent FROM project_profiles WHERE work=?',(next_,)).fetchone();next_=row[0] if row else None
    preferences=studio.field(data,'preferences',2000,False)
    db.execute('INSERT INTO project_profiles VALUES (?,?,?,?,?) ON CONFLICT(work) DO UPDATE SET parent=excluded.parent,series=excluded.series,kind=excluded.kind,preferences=excluded.preferences',(work,parent or None,studio.field(data,'series',120,False),studio.field(data,'kind',80,False),preferences))
    snapshot=json.dumps(dict(db.execute('SELECT * FROM project_profiles WHERE work=?',(work,)).fetchone()),ensure_ascii=False,sort_keys=True)
    old=db.execute('SELECT * FROM project_profile_versions WHERE work=? ORDER BY version DESC LIMIT 1',(work,)).fetchone()
    if not old or old['content']!=snapshot:db.execute('INSERT INTO project_profile_versions VALUES (?,?,?,?)',(work,old['version']+1 if old else 1,snapshot,studio.stamp()))
    return {'ok':True}


def creative_preferences(db,work):
    """Existing owner-entered work preferences, with their actual profile version."""
    studio.work_row(db,work)
    row=db.execute('SELECT preferences FROM project_profiles WHERE work=?',(work,)).fetchone()
    version=db.execute('SELECT MAX(version) FROM project_profile_versions WHERE work=?',(work,)).fetchone()[0] or 0
    value={'work':work,'version':version,'preferences':row[0] if row else ''}
    return {**value,'sha256':hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()}


def require_preferences(db,work,expected):
    # Older saved operations did not pin preferences. Do not fabricate evidence.
    if expected is not None and expected!=creative_preferences(db,work):
        raise ValueError('Eser tercihleri değişti. Eski plan/teslimle devam edilemez; güncel tercihlerle düzeltme veya yeni çalışma hazırla.')


def require_operation_preferences(db,run,position=None):
    row=db.execute('SELECT work FROM personal_runs WHERE id=?',(run,)).fetchone()
    if not row:raise ValueError('Çalışma bulunamadı.')
    sql='SELECT args,state FROM personal_tool_operations WHERE run=?'
    args=[run]
    if position is not None:sql+=' AND position=?';args.append(position)
    for operation in db.execute(sql,args):
        values=json.loads(operation['args'])
        require_preferences(db,row['work'],values.get('_creative_preferences'))
        if '_episode_plan_sha256' in values:
            import episode_package
            episode_package.require_plan(db,row['work'],values['_episode_plan_sha256'])
        if operation['state']!='done' and values.get('provider')=='gemini' and values.get('tariff_fingerprint') is not None:
            import model_usage
            if values['tariff_fingerprint']!=model_usage.rate_fingerprint(values['model']):raise ValueError('Model tarifesi değişti. Güncel maliyeti yeniden önizle.')


def comment(db,data,root):
    work=studio.field(data,'work',32)
    studio.work_row(db,work)
    identity=studio.field(data,'asset',32)
    archived=db.execute('SELECT asset FROM kurgu_webm_archive WHERE asset=? AND work=?',
                        (identity,work)).fetchone()
    if archived:
        # Existing project comments had a 64 MB read limit. KURGU-04 permits
        # 128 MB WebM. Only VERIFIED archived videos get the higher limit and
        # require intact audio, source revisions and exact stored video digest.
        import kurgu_webm_archive
        verified=kurgu_webm_archive.integrity(db,root,{'work':work,'asset':identity})
        record=asset(db,root,work,identity,128*1024*1024)
        if record['sha256']!=verified['video']['sha256']:
            raise ValueError('WebM dosyası yorum sırasında değişti.')
        if type(data.get('make_task',False)) is not bool:
            raise ValueError('Kurgu görevine dönüştürme seçimi geçersiz.')
    else:
        record=asset(db,root,work,identity)
    note=studio.field(data,'note',1800)
    at=data.get('at_ms')
    if at is not None and (type(at) is not int or not 0<=at<=86400000):
        raise ValueError('Yorum zaman kodu geçersiz.')
    if archived and (at is None or at>verified['source']['duration_ms']):
        raise ValueError('Yorum zaman kodu videonun onaylı kaynak süresini aşıyor.')
    if archived and data.get('make_task') is True and data.get('room')!='Kurgu':
        raise ValueError('Kaynak videodan iş açılacaksa yalnız Kurgu odasına yönlendir.')
    identity=studio.identifier();job=None
    if data.get('make_task'):
        import company_ops
        room=studio.field(data,'room',30)
        job=company_ops.make_job(db,{'work':work,'room':room,'route':'room',
          'title':'Sürüme bağlı yorum',
          'brief':note+'\nKaynak '+record['id']+' SHA-256 '+record['sha256']+' · '+str(at)+' ms'})
    db.execute('INSERT INTO asset_comments VALUES (?,?,?,?,?,?,?,?)',
      (identity,work,record['id'],record['sha256'],at,note,job,studio.stamp()))
    return {'id':identity,'job':job,'source_sha256':record['sha256'],
            'review_type':'WebM zaman kodlu insan gözlemi' if archived else 'Dosya yorumu'}


def _yazilar(db,work):
    """K5: Meczup'un bu eser için getirdiği sonuçların metni (silinen iş hariç); sohbette aramaya gerek kalmaz."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='chain_results'").fetchone():return []
    import anlama
    rows=db.execute("""SELECT r.run,r.text,r.created,c.state FROM chain_results r JOIN hierarchy_chains c ON c.run=r.run AND c.revision_round=r.round
        WHERE c.work=? AND c.state!='removed' AND r.text!='' ORDER BY r.created DESC LIMIT 12""",(work,)).fetchall()
    return [{'run':r['run'],'ad':anlama.is_adi(db,r['run']),'metin':r['text'],'created':r['created'],'durum':'onayladın' if r['state']=='approved' else 'kararını bekliyor' if r['state']=='awaiting_owner_approval' else 'üzerinde çalışılıyor'} for r in rows]


def hub(db,work,root):
    import work_reporting, bilgi_kasasi
    record=dict(studio.work_row(db,work));files=studio.rows(db.execute('SELECT a.*,l.role,l.rights,l.notes FROM assets a LEFT JOIN file_labels l ON l.asset=a.id WHERE a.work=? ORDER BY a.created DESC',(work,)))
    origins = {}
    for origin in studio.rows(db.execute('''SELECT p.* FROM package_file_origins p
        JOIN assets a ON a.id=p.asset WHERE a.work=? ORDER BY p.package_sha256,p.source_asset''', (work,))):
        origins.setdefault(origin.pop('asset'), []).append(origin)
    for f in files:
        f['package_origins'] = origins.get(f['id'], [])
        f['internal']=bool(bilgi_kasasi._INTERNAL.match(f['name'] or ''))  # L20 (Ö36): sahibin listesinde görünmez
        f['versions']=studio.rows(db.execute('SELECT job,version,digest FROM company_deliveries WHERE asset=?',(f['id'],)))
        try:f['sha256']=(f['versions'][0]['digest'] if f['versions'] else asset(db,root,work,f['id'])['sha256'] if f['size']<=8*1024*1024 else None) if not f['url'] else None
        except (OSError,ValueError):f['sha256']=None;f['error']='Yerel dosya eksik/değişmiş; kaynaktan geri al veya yedekle karşılaştır.'
        f['read_status']='Özet kayıtlı' if f['sha256'] else 'İçerik bu görünümde okunmadı'
    documents=studio.rows(db.execute('''SELECT work,version,title,body,source,author,state,review,files,created
        FROM document_versions WHERE work=? ORDER BY version DESC''',(work,)))
    for doc in documents:doc['files']=json.loads(doc['files']);doc['source']=json.loads(doc['source'])
    jobs=studio.rows(db.execute('SELECT * FROM company_jobs WHERE work=? ORDER BY created DESC',(work,)))
    pending=next((j for j in jobs if j['state'] in ('Onay bekliyor','Açık','Düzeltme istendi')),None)
    return {'yazilar':_yazilar(db,work),'transcriptions':studio.rows(db.execute('SELECT id,state,model,error,raw_asset,result,created FROM audio_adapter_requests WHERE work=? ORDER BY created DESC',(work,))),
            'measurements':work_reporting.measurements(db,work),'profile_versions':studio.rows(db.execute('SELECT * FROM project_profile_versions WHERE work=? ORDER BY version DESC',(work,))),'work':record,'files':files,'documents':documents,'comments':studio.rows(db.execute('SELECT * FROM asset_comments WHERE work=? ORDER BY created DESC',(work,))),
            'jobs':jobs,'profile':dict(db.execute('SELECT * FROM project_profiles WHERE work=?',(work,)).fetchone() or {}),
            'sharing':studio.rows(db.execute('SELECT id,purpose,expires,revoked FROM sharing_receipts WHERE work=?',(work,))),
            'usage':studio.rows(db.execute('SELECT * FROM usage_records WHERE work=? ORDER BY created DESC',(work,))),
            'next':{'action':'Kararını bekliyor' if pending and pending['state']=='Onay bekliyor' else 'Yürüyor' if pending else 'Meczup’a bu eser için ne istediğini yaz.','job':pending['id'] if pending else None}}


def package(db,data,root):
    work=studio.field(data,'work',32);project=studio.work_row(db,work)
    ids=data.get('assets')
    if not isinstance(ids,list) or not 1<=len(ids)<=30 or len(set(ids))!=len(ids):raise ValueError('Paketteki 1–30 tekil dosyayı seç.')
    files=[asset(db,root,work,i) for i in ids]
    if sum(f['size'] for f in files)>128*1024*1024:raise ValueError('Yerel paket sınırı 128 MB.')
    if data.get('sharing'):
        require_share(db,work,studio.field(data,'sharing',32),'Ekip paylaşımı',files)
    metadata={key:studio.field(data,key,2000,False) for key in ('title','description','credits','rights','platform','country','timezone')}
    pinned=None
    if data.get('job'):
        job=db.execute('SELECT * FROM company_jobs WHERE id=? AND work=?',(data['job'],work)).fetchone()
        version=data.get('version');current=db.execute('SELECT * FROM company_deliveries WHERE job=? ORDER BY version DESC LIMIT 1',(data['job'],)).fetchone()
        if type(version) is not int or not job or not current or current['version']!=version or job['state'] not in ('Onaylandı','Devredildi') or current['asset'] not in ids:raise ValueError('Paketin güncel onaylı ana teslimini seç.')
        import company_ops
        company_ops.publication_source(db,{'work':work,'company_job':job['id'],'company_version':version,'asset':current['asset']},root)
        attached=verify_bundle(db,root,job['id'],version,external=True)
        if attached and not {f['asset'] for f in attached['files']}<=set(ids):raise ValueError('Onaylı teslim paketinin bütün eklerini seç; eksik paket yayın hazırlığına gidemez.')
        pinned={'job':job['id'],'version':version,'asset':current['asset'],'sha256':current['digest']}
    manifest={'schema':1,'kind':'project-package','work_title':project['title'],'work_kind':project['kind'],'metadata':metadata,'delivery':pinned,
              'creative_preferences':creative_preferences(db,work),
              'files':[{'asset':f['id'],'name':f['name'],'bytes':f['size'],'sha256':f['sha256'],
                        'classification':dict(db.execute('SELECT role,rights,notes FROM file_labels WHERE asset=?',(f['id'],)).fetchone() or {})} for f in files],
              'effect':'Yerel dışa aktarım; yayın veya dış paylaşım kararı değildir.'}
    output=io.BytesIO()
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
        for f in files:z.write(root/f['id'],'files/'+f['id'])
    return save_file(db,root,work,'eser-paketi.zip',output.getvalue())


def import_package(db,data,root):
    work=studio.field(data,'work',32);studio.work_row(db,work);record=asset(db,root,work,data.get('asset'),128*1024*1024)
    with ZipFile(root/record['id']) as z:
        if len(z.infolist())>31 or sum(i.file_size for i in z.infolist())>128*1024*1024 or z.getinfo('manifest.json').file_size>1000000:raise ValueError('Paket boyutu/üye sınırı aşıldı.')
        manifest=json.loads(z.read('manifest.json'))
        if not isinstance(manifest,dict) or manifest.get('schema')!=1 or manifest.get('kind')!='project-package':raise ValueError('Geçerli eser paketi seç.')
        files=manifest.get('files',[])
        if not isinstance(files,list) or any(not isinstance(f,dict) or not isinstance(f.get('asset'),str) or not isinstance(f.get('name'),str) or not f['name'] or len(f['name'])>200 or '/' in f['name'] or '\\' in f['name'] for f in files):raise ValueError('Paket dosya bilgileri geçersiz.')
        if len({f['asset'] for f in files}) != len(files):
            raise ValueError('Paket kaynak dosya kimlikleri tekil olmalı.')
        if not 1<=len(files)<=30 or len(z.namelist())!=len(set(z.namelist())) or set(z.namelist())!={'manifest.json',*('files/'+f['asset'] for f in files)}:raise ValueError('Paket dosya kümesi uyuşmuyor.')
        content=[]
        for f in files:
            if not re.fullmatch('[a-f0-9]{32}',f['asset']):raise ValueError('Paket dosya kimliği geçersiz.')
            raw=z.read('files/'+f['asset'])
            if len(raw)!=f['bytes'] or hashlib.sha256(raw).hexdigest()!=f['sha256']:raise ValueError('Paket özeti uyuşmuyor.')
            content.append((f,raw))
    mapping={};owned=[]
    try:
        for f,raw in content:
            existing=db.execute('SELECT id FROM assets WHERE work=? AND url IS NULL AND name=? AND size=?',(work,f['name'],len(raw))).fetchall()
            match=next((r['id'] for r in existing if asset(db,root,work,r['id'])['sha256']==f['sha256']),None)
            saved={'asset':match} if match else save_file(db,root,work,Path(f['name']).name,raw)
            if not match:owned.append(root/saved['asset'])
            mapping[f['asset']]=saved['asset']
            labels = f.get('classification')
            labels = labels if isinstance(labels, dict) else {}
            db.execute('''INSERT INTO package_file_origins
                (asset,package_sha256,source_asset,source_title,role,rights,notes)
                VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING''',
                (saved['asset'], record['sha256'], f['asset'], _origin_text(manifest, 'work_title', 120),
                 _origin_text(labels, 'role', 60), _origin_text(labels, 'rights', 40),
                 _origin_text(labels, 'notes', 1200)))
    except Exception:
        for path in owned:path.unlink(missing_ok=True)
        raise
    return {'mapping':mapping,'origin':manifest,'note':'İçe aktarılan paket eski cihazın onay/yayın yetkisini taşımaz.'}


def _origin_text(record, key, limit):
    value = record.get(key)
    return value[:limit] if isinstance(value, str) else ''


def execute(db,data,root):
    action=data.get('action');work=studio.field(data,'work',32);studio.work_row(db,work)
    if action=='profile':return profile(db,data)
    if action=='bundle':return bundle_save(db,data,root)
    if action=='share':return share(db,data,root)
    if action=='document':return document(db,data,root)
    if action=='import_document':return import_document(db,data,root)
    if action=='comment':return comment(db,data,root)
    if action=='package':return package(db,data,root)
    if action=='import_package':return import_package(db,data,root)
    if action=='measurement_opportunity':
        import studio_automation
        studio.scope(db,{'work':work,'room':'analysis'})
        measurement=db.execute('SELECT * FROM youtube_measurements WHERE work=? AND account=? AND video=? AND start=? AND end=?',
                               (work,data.get('account'),data.get('video'),data.get('start'),data.get('end'))).fetchone()
        if not measurement:raise ValueError('Bu eserin kayıtlı kanal ölçümünü seç.')
        content=dict(measurement);key=hashlib.sha256(json.dumps(content,sort_keys=True).encode()).hexdigest()
        event=studio_automation.ingest(db,{'id':'own-youtube-measurements','kind':'Kendi kanal ölçümü'},[{
            'key':key,'title':content['title'][:120]+' · sonraki deneme','url':'https://www.youtube.com/watch?v='+content['video'],
            'published':content['end'],'body':'Ölçüm (öneri değildir): '+content['metrics']+' · kontrol '+content['checked']}],work,'analysis')[0]
        return studio_automation.change(db,{'action':'opportunity','id':event,'work':work,'room':'analysis',
            'reason':studio.field(data,'reason',700),'proposed':studio.field(data,'proposed',700),'due':data.get('due','')})
    if action=='scene':
        studio.scope(db,{'work':work,'room':'Kurgu','agent':'Video Kurgucusu'})
        source=asset(db,root,work,data.get('asset'));start=data.get('start_ms');end=data.get('end_ms')
        if type(start) is not int or type(end) is not int or not 0<=start<end<=86400000:raise ValueError('Sahne kaynak aralığını milisaniye olarak gir.')
        content={'schema':1,'source':{'asset':source['id'],'sha256':source['sha256'],'name':source['name']},'start_ms':start,'end_ms':end,
                 **{key:studio.field(data,key,2000,False) for key in ('speaker','reference','prompt','variant','notes','review')}}
        return save_file(db,root,work,'sahne-karti.json',json.dumps(content,ensure_ascii=False,indent=2).encode())
    if action=='label':
        f=asset(db,root,work,data.get('asset'));rights=studio.field(data,'rights',40)
        if rights not in RIGHTS:raise ValueError('Hak durumunu seç.')
        db.execute('INSERT INTO file_labels VALUES (?,?,?,?) ON CONFLICT(asset) DO UPDATE SET role=excluded.role,rights=excluded.rights,notes=excluded.notes',(f['id'],studio.field(data,'role',60),rights,studio.field(data,'note',1200,False)))
        return {'ok':True}
    if action=='compare':
        left=asset(db,root,work,data.get('left'),100000);right=asset(db,root,work,data.get('right'),100000)
        return {'left':left,'right':right,'diff':'\n'.join(difflib.unified_diff((root/left['id']).read_text().splitlines(),(root/right['id']).read_text().splitlines(),fromfile=left['name'],tofile=right['name']))}
    raise ValueError('Proje işlemini seç.')
