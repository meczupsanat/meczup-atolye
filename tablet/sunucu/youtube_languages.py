"""Explicitly granted episode language tracks after a verified private upload.

The original video is never uploaded again. Unknown caption outcomes are checked
by a unique track name, never retried by issuing another insert automatically.
"""
import json
from datetime import datetime,timedelta,timezone

import episode_package as episodes
import project_center as projects
import workspace_tools as studio
import youtube_test


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS episode_youtube_tracks(
        publication TEXT NOT NULL,language TEXT NOT NULL,contract TEXT NOT NULL,
        video TEXT NOT NULL,state TEXT NOT NULL,remote_id TEXT NOT NULL,
        checks INTEGER NOT NULL,next_check TEXT NOT NULL,error TEXT NOT NULL,
        lease TEXT NOT NULL,expires TEXT NOT NULL,
        PRIMARY KEY(publication,language))''')
    db.execute("UPDATE episode_youtube_tracks SET state='uncertain',error='Altyazı eklenirken kesildi. Yeni ekleme yapılmadan platformdan kontrol edilecek.' WHERE state='uploading'")
    db.execute("UPDATE episode_youtube_tracks SET lease='',expires=''")


def grant(package,key,visibility=None):
    from episode_release import text_for
    source=package['plan']['source_language'];localizations={};tracks=[]
    for tag in package['plan']['languages']:
        metadata=text_for(package,'metadata',tag,'YouTube');subtitle=text_for(package,'subtitle',tag,'YouTube')
        if not metadata or not subtitle:raise ValueError('YouTube için bütün dil metadata ve SRT dosyaları incelenmiş olmalı.')
        if len(metadata['title'])>100 or len(metadata['description'].encode())>5000:raise ValueError('YouTube dil başlığı/açıklaması platform sınırını aşıyor.')
        if tag!=source:localizations[tag]={'title':metadata['title'],'description':metadata['description']}
        file=subtitle['file']
        tracks.append({'language':tag,'asset':file['asset'],'sha256':file['sha256'],
            'name':'Meczup-'+key[:8]+'-'+file['sha256'][:8]+'-'+tag})
    if visibility not in (None,'private','public'):raise ValueError('YouTube için gizli veya açık kamuya yayın seç.')
    result={'default_language':source,'localizations':localizations,'tracks':tracks,
            'caption_insert_quota_units':400*len(tracks),'maximum_caption_lists':13*len(tracks),
            'notice':'Gizli yüklemeye dil başlık/açıklamaları ve ayrı SRT izleri eklenir. Altyazı ekleme 400 API kota birimi/dil; en çok 13 durum sorgusu/dil (50 birim/sorgu) ve kanal/video okuması ayrıca kullanılır. Bu USD harcaması değildir. Kamuya açma yetkisi yok.'}
    if visibility is not None:result['visibility']=visibility
    if visibility=='public':
        result['public_update_quota_units']=50
        result['notice']='İzler serving olarak doğrulanınca aynı video açıkça kamuya açılır. Görünürlük için en çok bir PUT (50 API kota birimi) ve uzak durum okumaları kullanılır. '+result['notice'].replace('Kamuya açma yetkisi yok.','')
    return result


def publication_grant(db,publication):
    row=db.execute('SELECT snapshot FROM episode_release_entries WHERE publication=?',(publication,)).fetchone()
    return json.loads(row[0]).get('youtube_languages') if row else None


def listing(db,publication):
    return [dict(row) for row in db.execute('SELECT language,state,remote_id,checks,next_check,error FROM episode_youtube_tracks WHERE publication=? ORDER BY language',(publication,))]


def initialize_ready(db,root):
    for row in db.execute('''SELECT p.*,r.package FROM publication p
        JOIN episode_release_entries e ON e.publication=p.id JOIN episode_releases r ON r.id=e.release
        WHERE p.mode='youtube_private' AND p.status='Özel video yüklendi' '''):
        grant=publication_grant(db,row['id'])
        if not grant:continue
        import youtube_visibility
        if youtube_visibility.cancelled(db,row['id']):continue
        try:video=youtube_test.video_id(row['result'])
        except (ValueError,TypeError):continue
        for track in grant['tracks']:
            payload={'work':row['work'],'account':row['account'],'package':row['package'],**track,
                     'default_language':grant['default_language'],'localizations':grant['localizations']}
            db.execute("INSERT OR IGNORE INTO episode_youtube_tracks VALUES(?,?,?,?,'pending','',0,?,'','','')",
                       (row['id'],track['language'],episodes.canonical(payload),video,studio.stamp()))


def require_current(db,root,item):
    values=json.loads(item['contract']);package=episodes.require_package(db,root,values['work'],values['package'])
    row=db.execute('SELECT * FROM publication WHERE id=?',(item['publication'],)).fetchone()
    if not row or row['status']!='Özel video yüklendi' or row['account']!=values['account'] or youtube_test.video_id(row['result'])!=item['video']:
        raise ValueError('Bağlı özel YouTube yüklemesi veya hedef hesap değişti.')
    current=publication_grant(db,item['publication'])
    import youtube_visibility
    if youtube_visibility.cancelled(db,item['publication']):raise ValueError('Dış dil/yayın aktarımı durduruldu.')
    if not current or grant(package,values['package'],current.get('visibility'))!=current:raise ValueError('YouTube dil aktarımı kapsamı değişti.')
    actual=projects.asset(db,root,values['work'],values['asset'],256*1024)
    if actual['sha256']!=values['sha256']:raise ValueError('Aktarılacak SRT dosyası değişti.')
    return values


def cycle(database,root,youtube,stop=None):
    with database() as db:
        db.execute('BEGIN IMMEDIATE');initialize_ready(db,root)
        row=db.execute("SELECT * FROM episode_youtube_tracks WHERE state IN ('pending','checking','uncertain','uploading') AND next_check<=? AND (lease='' OR expires<=?) ORDER BY next_check,publication,language LIMIT 1",(studio.stamp(),studio.stamp())).fetchone()
        if not row:return {'kind':'idle'}
        item=dict(row)
        if item['state']=='uploading':
            item['state']='uncertain'
            db.execute("UPDATE episode_youtube_tracks SET state='uncertain' WHERE publication=? AND language=?",(item['publication'],item['language']))
        lease=studio.identifier();until=(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()
        db.execute('UPDATE episode_youtube_tracks SET lease=?,expires=? WHERE publication=? AND language=?',(lease,until,item['publication'],item['language']))
    state=item['state'];remote=item['remote_id'];error='';changed=False
    try:
        if stop and stop.is_set():return {'kind':'stopped'}
        with database() as db:values=require_current(db,root,item)
        # Ownership, default language and translated metadata are read back.
        metadata=youtube.episode_metadata(values['account'],item['video'])
        if metadata.get('status',{}).get('privacyStatus')!='private':raise ValueError('Video artık gizli değil. Önce güncel yayın kapsamını incele.')
        if metadata.get('snippet',{}).get('defaultLanguage')!=values['default_language'] or any(metadata.get('localizations',{}).get(tag)!=expected for tag,expected in values['localizations'].items()):
            raise ValueError('YouTube dil metadata kaydı beklenen başlık/açıklamalarla eşleşmiyor.')
        tracks=youtube.language_tracks(values['account'],item['video'])
        found=[track for track in tracks if track['snippet']['name']==values['name'] and track['snippet']['language']==item['language']]
        if len(found)>1:raise ValueError('Aynı tekil altyazı adı birden fazla izde bulundu. Platformda incele.')
        if found:
            track=found[0]
            if remote and remote!=track['id']:raise ValueError('Kaydedilen uzak altyazı kimliği değişti.')
            remote=track['id'];state='ready' if track['snippet']['status']=='serving' else 'blocked' if track['snippet']['status']=='failed' else 'checking'
            error='Sağlayıcı altyazıyı işleyemedi.' if state=='blocked' else ''
        elif remote:raise ValueError('Kaydedilen uzak altyazı izi artık bulunamıyor.')
        elif state=='pending':
            with database() as db:
                db.execute('BEGIN IMMEDIATE');require_current(db,root,item)
                changed=db.execute("UPDATE episode_youtube_tracks SET state='uploading' WHERE publication=? AND language=? AND lease=? AND state='pending'",(item['publication'],item['language'],lease)).rowcount
            if not changed:raise ValueError('Altyazı aktarımı yetkisi veya iş kirası değişti.')
            if stop and stop.is_set():raise RuntimeError('Aktarım durduruldu; eklemeden önce kontrol edilecek.')
            content=(root/values['asset']).read_bytes()
            import hashlib
            if hashlib.sha256(content).hexdigest()!=values['sha256']:raise ValueError('SRT dosyası aktarım anında değişti.')
            result=youtube.caption_upload(values['account'],item['video'],item['language'],values['name'],content)
            remote=result['id'];state='checking'
        else:
            state='uncertain';error='Belirsiz ekleme platformda bulunamadı. Yeni POST yapılmadı; hesabı kontrol et.'
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
        # A committed upload intent never becomes pending automatically.
        state='uncertain' if changed else 'blocked';error=str(exc)[:600]
    finally:
        with database() as db:
            checks=item['checks']+1
            if checks>=13 and state in ('checking','uncertain'):state='blocked';error='Durum sorgusu sınırına ulaşıldı. Platformdaki mevcut izi incele; yeniden ekleme yapılmadı.'
            following=(datetime.now(timezone.utc)+timedelta(minutes=5 if state=='uncertain' else 1)).isoformat()
            db.execute("UPDATE episode_youtube_tracks SET state=?,remote_id=?,checks=?,next_check=?,error=?,lease='',expires='' WHERE publication=? AND language=? AND lease=?",
                (state,remote,checks,following,error,item['publication'],item['language'],lease))
    return {'kind':state,'publication':item['publication'],'language':item['language'],'remote_id':remote,'error':error}
