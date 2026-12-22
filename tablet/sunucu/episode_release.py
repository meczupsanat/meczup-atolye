"""One exact episode decision for existing platform publication executors.

Private YouTube and TikTok inbox retain their literal meanings. No ad account
authority, artificial public status or blind duplicate submission is created.
"""
import hmac
import json
from datetime import datetime,timedelta,timezone

import company_ops
import episode_package as episodes
import personal_runtime
import project_center as projects
import workspace_tools as studio

MODES={'YouTube':('manual','youtube_private'),'X':('manual','live'),
       'Instagram':('manual','instagram_reel'),'TikTok':('manual','tiktok_draft')}
EFFECTS={'manual':'Elle yayın için dosyalı devir; otomatik dış gönderim yok.',
         'youtube_private':'YouTube kanalına gizli video yükler; dil başlık/açıklamaları ve ayrı SRT izlerini ekler. Altyazı için youtube.force-ssl yetkisi ve API kotası gerekir. Kamuya açma yetkisi yok.',
         'live':'Bağlı X hesabına herkese açık gönderi oluşturur.',
         'tiktok_draft':'TikTok gelen kutusuna teslim eder. Kamuya yayın değildir.',
         'instagram_reel':'Seçilen yerel MP4 Meta hesabına aktarılır; hazır olduğunda bu hesapta Reels yayımlanır.'}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS episode_release_previews(
        id TEXT PRIMARY KEY,payload TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_releases(
        id TEXT PRIMARY KEY,work TEXT NOT NULL,package TEXT NOT NULL,
        fingerprint TEXT NOT NULL UNIQUE,contract TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS episode_release_entries(
        release TEXT NOT NULL,publication TEXT NOT NULL UNIQUE,
        snapshot TEXT NOT NULL,PRIMARY KEY(release,publication));
    ''')


def text_for(package,kind,tag,platform):
    candidates=[item['content'] for item in package['artifacts'] if item['content']['kind']==kind and item['content']['language']==tag]
    return next((item for item in candidates if item['platform']==platform),next((item for item in candidates if not item['platform']),None))


def normalized(db,data,root,accounts):
    work=studio.field(data,'work',32);key=studio.field(data,'package',32)
    package=episodes.require_package(db,root,work,key)
    raw=data.get('entries')
    if not isinstance(raw,list) or not 1<=len(raw)<=12:raise ValueError('Birlikte değerlendirilecek 1–12 yayın hedefi seç.')
    rows=[];seen=set()
    for entry in raw:
        if not isinstance(entry,dict) or set(entry)-{'platform','mode','account','asset','due','for_children','synthetic','youtube_visibility','analysis_periods'}:
            raise ValueError('Yayın hedefinin alanlarını kontrol et.')
        platform=studio.field(entry,'platform',20);mode=studio.field(entry,'mode',30)
        if platform not in package['plan']['platforms'] or mode not in MODES.get(platform,()):
            raise ValueError('Bölümün desteklenen platform/işlem biçimini seç.')
        visibility=entry.get('youtube_visibility','private')
        if visibility not in ('private','public') or ('youtube_visibility' in entry and mode!='youtube_private'):raise ValueError('YouTube görünürlük seçimini kontrol et.')
        account=studio.field(entry,'account',100)
        target=(platform,account)
        if target in seen:raise ValueError('Aynı platform/hesap bu bölüm kararında bir kez seçilebilir.')
        seen.add(target)
        source_metadata=text_for(package,'metadata',package['plan']['source_language'],platform)
        if not source_metadata:raise ValueError('Kaynak dilin başlık/açıklaması eksik.')
        title=source_metadata['title']
        parts=[]
        for tag in package['plan']['languages']:
            metadata=text_for(package,'metadata',tag,platform)
            if not metadata:raise ValueError('Bu platform için bütün dillerin incelenmiş başlık/açıklaması gerekli.')
            social=text_for(package,'social',tag,platform)
            parts.append('['+tag+'] '+(social['body'] if social and platform!='YouTube' else metadata['title']+'\n'+metadata['description']))
        body='\n\n'.join(parts)
        asset=studio.field(entry,'asset',32)
        record=projects.asset(db,root,work,asset,256*1024*1024)
        packaged={value['asset'] for value in package['plan']['sources'].values()}
        packaged.update(item['content']['file']['asset'] for item in package['artifacts'] if item['content'].get('file'))
        if asset not in packaged:raise ValueError('Yayın dosyası seçilen incelenmiş bölüm paketinde olmalı.')
        row={**entry,'work':work,'platform':platform,'mode':mode,'account':account,'asset':asset,
             'title':title,'body':body,'cadence':0}
        # Validate with the existing authoritative platform path, retaining no draft.
        db.execute('SAVEPOINT episode_release_probe')
        try:
            temporary=studio.save_publication(db,row,accounts.get('X'),accounts.get('YouTube'),accounts.get('social',{}))
            row['due']=db.execute('SELECT due FROM publication WHERE id=?',(temporary,)).fetchone()[0]
        finally:
            db.execute('ROLLBACK TO episode_release_probe');db.execute('RELEASE episode_release_probe')
        item={'entry':row,'file':record,'effect':EFFECTS[mode]}
        if mode=='youtube_private':
            import youtube_languages
            item['youtube_languages']=youtube_languages.grant(package,key,visibility)
            if visibility=='public':item['effect']='Planlanan zamanda gizli video ve dil aktarımı başlar. Bütün SRT izleri sağlayıcıda hazır olunca aynı video herkese açılır; işleme/izin gecikmeleri olabilir.'
        import episode_feedback
        analysis=episode_feedback.grant(db,row,package)
        if analysis:item['analysis']=analysis
        rows.append(item)
    return {'work':work,'package':key,'package_sha256':episodes.digest(package),'entries':rows,
            'notice':'Tek karar yalnız listelenen hesap, dosya, çok dilli metin, saat ve işlem türünü kapsar. Reklam bütçesi veya ek gönderim yetkisi vermez. Her platformun gerçek sonucu ayrı tutulur.'}


def preview(db,data,root,secret,accounts):
    payload=normalized(db,data,root,accounts);key=studio.field(data,'request_id',32)
    payload['id']=key
    db.execute('INSERT OR REPLACE INTO episode_release_previews VALUES(?,?,?)',(key,episodes.canonical(payload),studio.stamp()))
    return {**payload,'approval':personal_runtime.signature(secret,payload)}


def approve(db,data,root,secret,accounts):
    saved=db.execute('SELECT * FROM episode_release_previews WHERE id=?',(studio.field(data,'preview',32),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created'])<datetime.now(timezone.utc)-timedelta(minutes=15):raise ValueError('Bölüm yayın kapsamını yeniden önizle.')
    payload=json.loads(saved['payload'])
    if data.get('confirmed') is not True or data.get('work')!=payload['work'] or not hmac.compare_digest(str(data.get('approval','')),personal_runtime.signature(secret,payload)):
        raise ValueError('Listelenen bölüm yayın hedefleri ve dış etkileri için açık karar gerekli.')
    refreshed=normalized(db,{'work':payload['work'],'package':payload['package'],
        'entries':[{key:value for key,value in item['entry'].items() if key in ('platform','mode','account','asset','due','for_children','synthetic','youtube_visibility','analysis_periods')} for item in payload['entries']]},root,accounts)
    if refreshed!={key:value for key,value in payload.items() if key!='id'}:
        raise ValueError('Bölüm dosyası, hesap veya yayın kapsamı değişti.')
    fingerprint=episodes.digest(refreshed)
    existing=db.execute('SELECT id FROM episode_releases WHERE fingerprint=?',(fingerprint,)).fetchone()
    if existing:return status(db,root,existing[0])
    key=payload['id']
    db.execute('INSERT INTO episode_releases VALUES(?,?,?,?,?,?)',(key,payload['work'],payload['package'],fingerprint,episodes.canonical(payload),studio.stamp()))
    for item in payload['entries']:
        entry=item['entry']
        linked=company_ops.publication_source(db,entry,root)
        publication=studio.save_publication(db,entry,accounts.get('X'),accounts.get('YouTube'),accounts.get('social',{}))
        db.execute('INSERT INTO episode_publication_bindings VALUES(?,?)',(publication,payload['package']))
        if linked:db.execute('INSERT INTO company_publications VALUES(?,?,?)',(publication,*linked))
        if not studio.publication_action(db,{'id':publication,'action':'approve','confirmed':True}):raise ValueError('Yayın kapsamı planlanamadı.')
        db.execute('INSERT INTO episode_release_entries VALUES(?,?,?)',(key,publication,episodes.canonical(item)))
        import episode_feedback
        episode_feedback.register(db,publication,payload['package'],item)
    import hak_kapisi  # L17: kaynağı bilinmeyen dosya varsa gönderi cevabı bekler, cevaptan sonra kendiliğinden sürer
    hak_kapisi.hold_publications(db,[row[0] for row in db.execute('SELECT publication FROM episode_release_entries WHERE release=?',(key,))])
    company_ops.event(db,payload['work'],key,'Bölüm yayın kararı kaydedildi',str(len(payload['entries']))+' gerçek takvim kaydı; platform sonuçları ayrı izlenir.')
    return status(db,root,key)


def status(db,root,key,*,verify_sources=True):
    row=db.execute('SELECT * FROM episode_releases WHERE id=?',(key,)).fetchone()
    if not row:raise ValueError('Bölüm yayın kararı bulunamadı.')
    error='' if verify_sources else None
    if verify_sources:
        try:episodes.require_package(db,root,row['work'],row['package'])
        except (ValueError,OSError) as exc:error=str(exc)
    entries=[]
    for linked in db.execute('SELECT * FROM episode_release_entries WHERE release=? ORDER BY rowid',(key,)):
        publication=dict(db.execute('SELECT * FROM publication WHERE id=?',(linked['publication'],)).fetchone())
        saved=json.loads(linked['snapshot']);changed=any(publication.get(field)!=saved['entry'].get(field) for field in ('platform','mode','account','title','body','asset','work','due'))
        remote=db.execute('SELECT remote_id FROM publication_social WHERE publication=?',(publication['id'],)).fetchone()
        import youtube_languages,youtube_visibility,episode_feedback,youtube_recovery
        entries.append({'youtube_recovery_available':publication['status']=='Özel video yüklendi' and youtube_recovery.manual_needed(db,publication['id']),
            'youtube_originally_public':(youtube_languages.publication_grant(db,publication['id']) or {}).get('visibility')=='public',
            'analysis':episode_feedback.listing(db,publication['id']),'youtube_visibility':youtube_visibility.status(db,publication['id']),'youtube_language_tracks':youtube_languages.listing(db,publication['id']),'publication':publication['id'],'platform':publication['platform'],'account':publication['account'],
            'mode':publication['mode'],'status':publication['status'],'result':publication['result'],'due':publication['due'],
            'remote_id':remote[0] if remote else None,'edited_after_decision':changed,'effect':saved['effect']})
    return {'id':key,'work':row['work'],'package':row['package'],'created':row['created'],'source_checked':verify_sources,'source_error':error,'entries':entries,
            'notice':'Planlandı, gizli yüklendi, gelen kutusuna teslim ve kamuya yayımlandı farklı durumlardır. Belirsiz sonuç yeni toplu kararla otomatik tekrarlanmaz.'}


def execute(db,data,root,secret,accounts):
    if data.get('action') in ('recovery_preview','recovery_approve'):
        import youtube_recovery
        return (youtube_recovery.preview if data['action']=='recovery_preview' else youtube_recovery.approve)(db,data,root,secret)
    if data.get('action')=='cancel_postprocess':
        if data.get('confirmed') is not True:raise ValueError('Dış dil/yayın işlemlerini durdurmayı onayla.')
        import youtube_visibility
        work=studio.field(data,'work',32);release=studio.field(data,'release',32)
        youtube_visibility.cancel(db,work,release);return status(db,root,release)
    if data.get('action')=='preview':return preview(db,data,root,secret,accounts)
    if data.get('action')=='approve':return approve(db,data,root,secret,accounts)
    raise ValueError('Bölüm yayın işlemini seç.')
