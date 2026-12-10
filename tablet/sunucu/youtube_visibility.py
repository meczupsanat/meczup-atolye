"""Publish only the exact, explicitly granted episode after all language tracks.

Unknown PUT outcomes are read back. No second upload or blind publication retry.
"""
import json
from datetime import datetime,timedelta,timezone

import episode_package as episodes
import workspace_tools as studio
import youtube_languages
import youtube_test


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS episode_youtube_visibility(
        publication TEXT PRIMARY KEY,state TEXT NOT NULL,video TEXT NOT NULL,
        error TEXT NOT NULL,next_check TEXT NOT NULL,lease TEXT NOT NULL,
        expires TEXT NOT NULL,observed TEXT NOT NULL)''')
    db.execute('''CREATE TABLE IF NOT EXISTS episode_youtube_revocations(
        publication TEXT PRIMARY KEY,created TEXT NOT NULL)''')
    db.execute("UPDATE episode_youtube_visibility SET state='uncertain' WHERE state='publishing'")
    db.execute("UPDATE episode_youtube_visibility SET lease='',expires=''")


def cancelled(db,publication):
    return bool(db.execute('SELECT 1 FROM episode_youtube_revocations WHERE publication=?',(publication,)).fetchone())


def cancel(db,work,release):
    row=db.execute('SELECT work FROM episode_releases WHERE id=?',(release,)).fetchone()
    if not row or row[0]!=work:raise ValueError('Bu eserin bölüm yayın kararını seç.')
    for linked in db.execute("SELECT e.publication FROM episode_release_entries e JOIN publication p ON p.id=e.publication WHERE e.release=? AND p.mode='youtube_private'",(release,)):
        key=linked[0]
        import episode_feedback
        episode_feedback.cancel(db,key)
        studio.publication_action(db,{'id':key,'action':'cancel'})
        db.execute('INSERT OR IGNORE INTO episode_youtube_revocations VALUES(?,?)',(key,studio.stamp()))
        db.execute("UPDATE episode_youtube_visibility SET state=CASE WHEN state='publishing' THEN 'cancelled_uncertain' ELSE 'cancelled' END,error='Yeni dış işlem durduruldu; başlamış isteğin sonucu platformda kontrol edilmeli.',lease='',expires='' WHERE publication=? AND state!='public'",(key,))
        db.execute("UPDATE episode_youtube_tracks SET state=CASE WHEN state='uploading' THEN 'cancelled_uncertain' ELSE 'cancelled' END,error='Yeni dil aktarımı durduruldu; başlamış istek geri alınmış sayılmaz.',lease='',expires='' WHERE publication=? AND state!='ready'",(key,))


def status(db,publication):
    row=db.execute('SELECT state,video,error,observed FROM episode_youtube_visibility WHERE publication=?',(publication,)).fetchone()
    return dict(row) if row else None


def queue(db):
    for row in db.execute("SELECT * FROM publication WHERE mode='youtube_private' AND status='Özel video yüklendi' AND due<=?",(studio.stamp(),)):
        grant=youtube_languages.publication_grant(db,row['id'])
        import youtube_recovery
        if not grant or grant.get('visibility')!='public' or cancelled(db,row['id']) or not youtube_recovery.allows_public(db,row['id']):continue
        tracks=youtube_languages.listing(db,row['id'])
        if len(tracks)!=len(grant['tracks']) or any(track['state']!='ready' for track in tracks):continue
        video=youtube_test.video_id(row['result'])
        db.execute("INSERT OR IGNORE INTO episode_youtube_visibility VALUES(?,'pending',?,'',?,'','','')",(row['id'],video,studio.stamp()))


def guard(db,root,publication):
    import youtube_recovery
    if not youtube_recovery.allows_public(db,publication):raise ValueError('Yeni kontrol kapsamı kamuya açmayı içermiyor.')
    if cancelled(db,publication):raise ValueError('Bölümün dış dil/yayın işlemleri durduruldu.')
    row=db.execute('SELECT * FROM publication WHERE id=?',(publication,)).fetchone()
    grant=youtube_languages.publication_grant(db,publication)
    if row and row['due']>studio.stamp():raise ValueError('Onaylanan yayın zamanı henüz gelmedi.')
    if not row or row['status']!='Özel video yüklendi' or not grant or grant.get('visibility')!='public':
        raise ValueError('Tam bölüm için kamuya açma kararı bulunamadı.')
    tracks=[dict(item) for item in db.execute('SELECT * FROM episode_youtube_tracks WHERE publication=?',(publication,))]
    if len(tracks)!=len(grant['tracks']) or any(item['state']!='ready' for item in tracks):raise ValueError('Bütün dil izleri hazır değil.')
    for item in tracks:youtube_languages.require_current(db,root,item)
    return dict(row),grant,tracks


def cycle(database,root,youtube,stop=None):
    with database() as db:
        db.execute('BEGIN IMMEDIATE');queue(db)
        row=db.execute("SELECT * FROM episode_youtube_visibility WHERE state IN ('pending','uncertain','publishing') AND next_check<=? AND (lease='' OR expires<=?) ORDER BY next_check LIMIT 1",(studio.stamp(),studio.stamp())).fetchone()
        if not row:return {'kind':'idle'}
        item=dict(row)
        if item['state']=='publishing':item['state']='uncertain'
        lease=studio.identifier();expires=(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()
        db.execute('UPDATE episode_youtube_visibility SET state=?,lease=?,expires=? WHERE publication=?',(item['state'],lease,expires,item['publication']))
    state=item['state'];error='';observed={};intent=False
    try:
        if stop and stop.is_set():return {'kind':'stopped'}
        with database() as db:entry,grant,tracks=guard(db,root,item['publication'])
        metadata=youtube.episode_metadata(entry['account'],item['video'])
        if metadata.get('snippet',{}).get('defaultLanguage')!=grant['default_language'] or any(metadata.get('localizations',{}).get(tag)!=value for tag,value in grant['localizations'].items()):
            raise ValueError('Yayın öncesi uzak dil metadata alanları değişti.')
        remote=youtube.language_tracks(entry['account'],item['video'])
        for track in tracks:
            expected=json.loads(track['contract'])
            found=[r for r in remote if r['id']==track['remote_id'] and r['snippet']['language']==track['language'] and r['snippet']['name']==expected['name'] and r['snippet']['status']=='serving']
            if len(found)!=1:raise ValueError('Yayın öncesi bir dil izinin uzak kimliği veya serving durumu değişti.')
        privacy=metadata.get('status',{}).get('privacyStatus')
        if privacy=='public':
            observed=metadata;state='public'
        elif item['state']=='uncertain':
            state='blocked';error='Önceki görünürlük isteği belirsiz. Video hâlâ gizli; ikinci PUT yapılmadı. Platformu incele.'
        elif privacy!='private' or metadata.get('status',{}).get('publishAt'):
            raise ValueError('Uzak görünürlük/zamanlama bu kamuya açma kapsamıyla eşleşmiyor.')
        else:
            with database() as db:
                db.execute('BEGIN IMMEDIATE');guard(db,root,item['publication'])
                intent=bool(db.execute("UPDATE episode_youtube_visibility SET state='publishing' WHERE publication=? AND lease=? AND state='pending'",(item['publication'],lease)).rowcount)
            if not intent:raise ValueError('Kamuya açma kararı veya kirası değişti.')
            if stop and stop.is_set():raise RuntimeError('Görünürlük isteği durduruldu; sonucu okunmalı.')
            observed=youtube.publish_public(entry['account'],item['video'],metadata.get('etag'))
            if observed.get('status',{}).get('privacyStatus')!='public':raise RuntimeError('Uzak kamuya yayın sonucu doğrulanamadı.')
            state='public'
    except (ValueError,OSError,RuntimeError,KeyError,TypeError) as exc:
        state='uncertain' if intent else 'blocked';error=str(exc)[:600]
    finally:
        with database() as db:
            next_check=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat()
            changed=db.execute("UPDATE episode_youtube_visibility SET state=?,error=?,observed=?,next_check=?,lease='',expires='' WHERE publication=? AND lease=?",
                (state,error,episodes.canonical(observed),next_check,item['publication'],lease)).rowcount
            if changed and state=='public':
                db.execute("UPDATE publication SET status='Yayımlandı',result=? WHERE id=? AND status='Özel video yüklendi'",
                    ('https://www.youtube.com/watch?v='+item['video'],item['publication']))
    return {'kind':state,'publication':item['publication'],'error':error}
