"""Fresh bounded authority to inspect interrupted tracks on the same video.

Recovery never creates another video or caption. A public retry is separately
selected, is possible only under an originally public grant, and consumes a new
explicit decision. Unknown earlier writes are never reset to caption 'pending'.
"""
import hmac
import json
from datetime import datetime, timedelta, timezone

import episode_package as episodes
import personal_runtime
import project_center as projects
import workspace_tools as studio
import youtube_languages as languages
import youtube_test


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS episode_youtube_recovery_previews(
            id TEXT PRIMARY KEY,payload TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS episode_youtube_recoveries(
            id TEXT PRIMARY KEY,publication TEXT NOT NULL,contract TEXT NOT NULL,created TEXT NOT NULL);
    ''')


def allows_public(db, publication):
    row = db.execute('SELECT contract FROM episode_youtube_recoveries WHERE publication=? ORDER BY rowid DESC LIMIT 1', (publication,)).fetchone()
    return json.loads(row[0])['resume_public'] if row else True


DELIBERATE = ('paused', 'cancelled', 'cancelled_uncertain')


def _states(db, publication):
    return {row[0] for table in ('episode_youtube_tracks', 'episode_youtube_visibility')
            for row in db.execute(f'SELECT state FROM {table} WHERE publication=?', (publication,))}


def manual_needed(db, publication):
    """M17-c3: elle kurtarma yalnız kasıtlı duruşta (yedekten dönüş duraklatması, sahibin "durdur"u) ya da
    kendiliğinden kurtarma bir kez denenip yine takıldıysa gerekir; ilk takılmayı işçi kendisi kurtarır."""
    if not eligible(db, publication):
        return False
    return bool(_states(db, publication) & set(DELIBERATE)) or bool(
        db.execute('SELECT 1 FROM episode_youtube_recoveries WHERE publication=?', (publication,)).fetchone())


def automatic(db, root):
    """M17-c3 (sahip, 8 Aralık: takılan işi Meczup kendisi kurtarır): sağlayıcıda takılan (blocked) gizli
    video/dil işlemi bir kez kendiliğinden aynı videoda yeniden kontrol edilir. Yeni video ya da altyazı POST
    edilmez; özgün karar kamuya açmaksa o karar sürer (izler doğrulanmadan kamuya açılmaz). Kasıtlı duruşa
    (yedekten dönüş, sahibin durdurması) dokunulmaz; ikinci takılmada elle seçenek görünür."""
    done = []
    for row in db.execute("SELECT id,work FROM publication WHERE mode='youtube_private' AND status='Özel video yüklendi'").fetchall():
        publication, work = row[0], row[1]
        states = _states(db, publication)
        if 'blocked' not in states or states & set(DELIBERATE):
            continue
        if db.execute('SELECT 1 FROM episode_youtube_recoveries WHERE publication=?', (publication,)).fetchone():
            continue
        if db.execute('SELECT 1 FROM episode_youtube_revocations WHERE publication=?', (publication,)).fetchone():
            continue
        grant = languages.publication_grant(db, publication) or {}
        try:
            payload = normalized(db, {'work': work, 'publication': publication,
                                      'resume_public': grant.get('visibility') == 'public'}, root)
        except ValueError:
            continue
        payload['id'] = studio.identifier()
        done.append(_apply(db, payload))
    return done


def eligible(db, publication):
    return bool(db.execute("SELECT 1 FROM episode_youtube_tracks WHERE publication=? AND state IN ('blocked','paused','cancelled','cancelled_uncertain')", (publication,)).fetchone() or
                db.execute("SELECT 1 FROM episode_youtube_visibility WHERE publication=? AND state IN ('blocked','paused','cancelled','cancelled_uncertain')", (publication,)).fetchone())


def normalized(db, data, root):
    work = studio.field(data, 'work', 32)
    publication = studio.field(data, 'publication', 32)
    resume_public = data.get('resume_public', False)
    if type(resume_public) is not bool:
        raise ValueError('Kamuya açmayı sürdürme kararını kontrol et.')
    row = db.execute("SELECT * FROM publication WHERE id=? AND work=? AND mode='youtube_private' AND status='Özel video yüklendi'", (publication, work)).fetchone()
    if not row or not eligible(db, publication):
        raise ValueError('Bu eserin durmuş gizli video/dil işlemini seç.')
    binding = db.execute('SELECT package FROM episode_publication_bindings WHERE publication=?', (publication,)).fetchone()
    if not binding:
        raise ValueError('Yüklemenin bölüm paket bağı bulunamadı.')
    package = episodes.require_package(db, root, work, binding[0])
    grant = languages.publication_grant(db, publication)
    if not grant or languages.grant(package, binding[0], grant.get('visibility')) != grant:
        raise ValueError('Özgün dil kapsamı değişti; yeni dosyalarla kurtarma yapılmaz.')
    if resume_public and grant.get('visibility') != 'public':
        raise ValueError('Gizli karara kamuya yayın yetkisi eklenemez.')
    tracks = [dict(value) for value in db.execute('SELECT * FROM episode_youtube_tracks WHERE publication=? ORDER BY language', (publication,))]
    video = youtube_test.video_id(row['result'])
    if len(tracks) != len(grant['tracks']):
        raise ValueError('Bütün özgün dil kayıtları bulunmalı.')
    for track in tracks:
        content = json.loads(track['contract'])
        if track['lease'] and track['expires'] > studio.stamp():
            raise ValueError('Devam eden dil okumasının bitmesini bekle.')
        if content['account'] != row['account'] or content['package'] != binding[0] or track['video'] != video:
            raise ValueError('Yüklemenin kanal, video veya paket kimliği değişti.')
        if projects.asset(db, root, work, content['asset'], 256*1024)['sha256'] != content['sha256']:
            raise ValueError('Özgün altyazı dosyası değişti.')
    visibility = db.execute('SELECT * FROM episode_youtube_visibility WHERE publication=?', (publication,)).fetchone()
    if visibility and visibility['lease'] and visibility['expires'] > studio.stamp():
        raise ValueError('Devam eden görünürlük işleminin bitmesini bekle.')
    return {'work': work, 'publication': publication, 'package': binding[0], 'video': video, 'account': row['account'],
            'tracks': tracks, 'visibility': dict(visibility) if visibility else None, 'resume_public': resume_public,
            'revoked': bool(db.execute('SELECT 1 FROM episode_youtube_revocations WHERE publication=?', (publication,)).fetchone()),
            'notice': 'Aynı video ve aynı SRT ad/kimlikleri için dil başına en çok 13 yeni durum kontrolü (50 API birimi/sorgu), ayrıca kanal/video okumaları. Yeni video veya altyazı POST edilmez. Bulunmayan/başarısız iz platformda incelenmeli. ' +
                ('Bütün izler doğrulanırsa aynı videoyu kamuya açmak için en çok bir yeni PUT (50 birim) yapılabilir; önceki belirsiz sonuç okunur.' if resume_public else 'Bu yeni kararda kamuya açma kapalıdır; yalnız mevcut izler kontrol edilir.')}


def preview(db, data, root, secret):
    payload = normalized(db, data, root)
    payload['id'] = studio.field(data, 'request_id', 32)
    db.execute('INSERT OR REPLACE INTO episode_youtube_recovery_previews VALUES(?,?,?)', (payload['id'], episodes.canonical(payload), studio.stamp()))
    return {**payload, 'approval': personal_runtime.signature(secret, payload)}


def approve(db, data, root, secret):
    saved = db.execute('SELECT * FROM episode_youtube_recovery_previews WHERE id=?', (studio.field(data, 'preview', 32),)).fetchone()
    if not saved or datetime.fromisoformat(saved['created']) < datetime.now(timezone.utc)-timedelta(minutes=15):
        raise ValueError('Durmuş işlem kapsamını yeniden önizle.')
    payload = json.loads(saved['payload'])
    if data.get('work') != payload['work'] or data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval', '')), personal_runtime.signature(secret, payload)):
        raise ValueError('Aynı video için listelenen yeni kontrol kapsamını onayla.')
    if db.execute('SELECT 1 FROM episode_youtube_recoveries WHERE id=?', (payload['id'],)).fetchone():
        return {'id': payload['id'], 'publication': payload['publication'], 'replayed': True}
    if normalized(db, payload, root) != {key: value for key, value in payload.items() if key != 'id'}:
        raise ValueError('Dil/görünürlük durumu veya kaynak kapsamı değişti; yeniden önizle.')
    return _apply(db, payload)


def _apply(db, payload):
    publication = payload['publication']
    db.execute('INSERT INTO episode_youtube_recoveries VALUES(?,?,?,?)', (payload['id'], publication, episodes.canonical(payload), studio.stamp()))
    db.execute('DELETE FROM episode_youtube_revocations WHERE publication=?', (publication,))
    # Even a never-started pending track is checked read-only after cancellation.
    # We cannot prove an unknown previous POST absent by resetting its state.
    db.execute("UPDATE episode_youtube_tracks SET state='uncertain',checks=0,next_check=?,lease='',expires='',error='Yeni kapsam yalnız mevcut izi kontrol eder; yeni POST yok.' WHERE publication=? AND state!='ready'", (studio.stamp(), publication))
    db.execute("UPDATE episode_youtube_visibility SET state=?,next_check=?,lease='',expires='',error='' WHERE publication=? AND state!='public'",
               ('pending' if payload['resume_public'] else 'paused', studio.stamp(), publication))
    import company_ops
    company_ops.event(db, payload['work'], publication, 'YouTube aynı video kurtarma kapsamı', payload['notice'])
    return {'id': payload['id'], 'publication': publication, 'resume_public': payload['resume_public'], 'notice': payload['notice']}
