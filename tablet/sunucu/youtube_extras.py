"""Explicitly approved YouTube lifecycle extensions:
- Scheduled publishAt (pre-uploaded private video unlocked at exact future UTC time)
- Thumbnail (JPEG/PNG <= 2 MB) & Playlist/Series attachment (idempotent)
- Failed/missing subtitle track repair with a new reviewed SRT file (without re-uploading video)
- Measurement resume after backup restore or cancellation (preserving already-ready periods)

Personal Meczup Atölye only. Every external operation requires a signed preview,
SHA-verified local files, and explicit confirmation; backup restore pauses pending ops.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import re

import company_ops
import episode_package as episodes
import personal_runtime
import project_center as projects
import workspace_tools as studio
import youtube_analytics
import youtube_languages as languages
import youtube_test

MAX_THUMBNAIL_BYTES = 2 * 1024 * 1024
MAX_CAPTION_BYTES = 256 * 1024
REPAIRABLE_STATES = ('blocked', 'paused', 'cancelled', 'cancelled_uncertain')


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS episode_youtube_extra_previews(
            id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            payload TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS episode_youtube_schedules(
            publication TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            video TEXT NOT NULL,
            account TEXT NOT NULL,
            publish_at TEXT NOT NULL,
            state TEXT NOT NULL,
            observed TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '',
            updated TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS episode_youtube_extras(
            id TEXT PRIMARY KEY,
            publication TEXT NOT NULL,
            work TEXT NOT NULL,
            video TEXT NOT NULL,
            account TEXT NOT NULL,
            thumbnail_asset TEXT NOT NULL DEFAULT '',
            thumbnail_sha256 TEXT NOT NULL DEFAULT '',
            playlist_id TEXT NOT NULL DEFAULT '',
            state TEXT NOT NULL,
            result TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '',
            updated TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS episode_youtube_extras_pub ON episode_youtube_extras(publication, updated);
        CREATE TABLE IF NOT EXISTS episode_youtube_caption_repairs(
            id TEXT PRIMARY KEY,
            publication TEXT NOT NULL,
            work TEXT NOT NULL,
            video TEXT NOT NULL,
            language TEXT NOT NULL,
            asset TEXT NOT NULL,
            sha256 TEXT NOT NULL,
            track_name TEXT NOT NULL,
            state TEXT NOT NULL,
            remote_id TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '',
            updated TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS episode_feedback_resumes(
            id TEXT PRIMARY KEY,
            publication TEXT NOT NULL,
            work TEXT NOT NULL,
            periods TEXT NOT NULL,
            created TEXT NOT NULL
        );
    ''')


def _private_publication(db, work, publication):
    row = db.execute(
        "SELECT * FROM publication WHERE id=? AND work=? AND mode='youtube_private' AND status='Özel video yüklendi'",
        (publication, work),
    ).fetchone()
    if not row:
        raise ValueError('Bu eserin özel yüklenmiş YouTube videosunu seç.')
    video = youtube_test.video_id(row['result'])
    return dict(row), video


def _save_preview(db, kind, payload, secret):
    db.execute('INSERT OR REPLACE INTO episode_youtube_extra_previews VALUES(?,?,?,?)',
               (payload['id'], kind, episodes.canonical(payload), studio.stamp()))
    return {**payload, 'approval': personal_runtime.signature(secret, payload)}


def _verify_preview(db, kind, data, secret):
    saved = db.execute('SELECT * FROM episode_youtube_extra_previews WHERE id=? AND kind=?',
                       (studio.field(data, 'preview', 32), kind)).fetchone()
    if not saved or datetime.fromisoformat(saved['created']) < datetime.now(timezone.utc) - timedelta(minutes=15):
        raise ValueError('İşlem önizlemesinin süresi doldu; yeniden önizle.')
    payload = json.loads(saved['payload'])
    if (data.get('work') != payload['work'] or data.get('confirmed') is not True or
            not hmac.compare_digest(str(data.get('approval', '')), personal_runtime.signature(secret, payload))):
        raise ValueError('Listelenen işlem kapsamı için açık onay gerekli.')
    return payload


# ---------------------------------------------------------------------------
# 1. Pre-uploaded YouTube Scheduled publishAt
# ---------------------------------------------------------------------------

def preview_schedule(db, root, data, secret):
    work = studio.field(data, 'work', 32)
    publication = studio.field(data, 'publication', 32)
    row, video = _private_publication(db, work, publication)
    try:
        dt = datetime.fromisoformat(studio.field(data, 'publish_at', 50).replace('Z', '+00:00'))
        if dt.tzinfo is None or dt <= datetime.now(timezone.utc) + timedelta(minutes=1):
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError('Zamanlı yayın (publishAt) için gelecekte, saat dilimli bir tarih seç.') from None
    publish_at = dt.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
    grant = languages.publication_grant(db, publication)
    if grant:
        tracks = languages.listing(db, publication)
        if len(tracks) != len(grant['tracks']) or any(t['state'] != 'ready' for t in tracks):
            raise ValueError('Zamanlı yayın öncesi bütün dil altyazıları serving (ready) olmalı.')
    payload = {
        'id': studio.field(data, 'request_id', 32),
        'work': work, 'publication': publication, 'video': video, 'account': row['account'],
        'publish_at': publish_at,
        'notice': f'Aynı gizli YouTube videosu ({video}) için kesin zamanlı açılış (publishAt={publish_at}) ayarlanacak (50 API birimi). Video şu an kamuya açılmaz; YouTube belirlenen UTC saatinde açar.',
    }
    return _save_preview(db, 'schedule', payload, secret)


def apply_schedule(db, root, data, secret, youtube):
    payload = _verify_preview(db, 'schedule', data, secret)
    row, video = _private_publication(db, payload['work'], payload['publication'])
    if row['account'] != payload['account'] or video != payload['video']:
        raise ValueError('Video veya kanal kimliği önizlemeden sonra değişti.')
    existing = db.execute('SELECT * FROM episode_youtube_schedules WHERE publication=?', (payload['publication'],)).fetchone()
    if existing and existing['state'] == 'scheduled' and existing['publish_at'] == payload['publish_at']:
        return {**dict(existing), 'replayed': True}
    metadata = youtube.episode_metadata(row['account'], video)
    observed = youtube.schedule_publish(row['account'], video, metadata.get('etag'), payload['publish_at'])
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO episode_youtube_schedules VALUES(?,?,?,?,?,?,?,?,?)',
               (payload['publication'], payload['work'], video, row['account'], payload['publish_at'],
                'scheduled', episodes.canonical(observed), '', now))
    company_ops.event(db, payload['work'], payload['publication'], 'YouTube zamanlı yayın (publishAt)',
                      f"{video} · {payload['publish_at']}")
    return {'publication': payload['publication'], 'video': video, 'publish_at': payload['publish_at'],
            'state': 'scheduled', 'observed': observed}


# ---------------------------------------------------------------------------
# 2. Thumbnail (<=2 MB JPEG/PNG) & Playlist/Series Attachment
# ---------------------------------------------------------------------------

def _mime_for_image(name):
    lower = name.lower()
    if lower.endswith('.png'):
        return 'image/png'
    if lower.endswith(('.jpg', '.jpeg')):
        return 'image/jpeg'
    raise ValueError('YouTube küçük resmi .jpg, .jpeg veya .png olmalı.')


def preview_extras(db, root, data, secret):
    work = studio.field(data, 'work', 32)
    publication = studio.field(data, 'publication', 32)
    row = db.execute(
        "SELECT * FROM publication WHERE id=? AND work=? AND mode='youtube_private' AND status IN ('Özel video yüklendi','Yayımlandı')",
        (publication, work),
    ).fetchone()
    if not row:
        raise ValueError('Bu eserin yüklenmiş YouTube videosunu seç.')
    video = youtube_test.video_id(row['result'])
    thumb_id = studio.field(data, 'thumbnail_asset', 32, False)
    playlist_id = studio.field(data, 'playlist_id', 80, False)
    if not thumb_id and not playlist_id:
        raise ValueError('En az bir küçük resim dosyası veya oynatma listesi (PL...) seç.')
    thumb_sha = ''
    thumb_mime = ''
    if thumb_id:
        rec = projects.asset(db, root, work, thumb_id, MAX_THUMBNAIL_BYTES)
        thumb_sha = rec['sha256']
        thumb_mime = _mime_for_image(rec['name'])
    if playlist_id and not re.fullmatch(r'PL[A-Za-z0-9_-]{10,64}', playlist_id):
        raise ValueError('Geçerli bir YouTube oynatma listesi kimliği (PL...) gir.')
    payload = {
        'id': studio.field(data, 'request_id', 32),
        'work': work, 'publication': publication, 'video': video, 'account': row['account'],
        'thumbnail_asset': thumb_id, 'thumbnail_sha256': thumb_sha, 'thumbnail_mime': thumb_mime,
        'playlist_id': playlist_id,
        'notice': 'Aynı YouTube videosuna seçilen küçük resim (50 API birimi) ve/veya seri oynatma listesi kaydı (50 API birimi, yineleme korumalı) uygulanır.',
    }
    return _save_preview(db, 'extras', payload, secret)


def apply_extras(db, root, data, secret, youtube):
    payload = _verify_preview(db, 'extras', data, secret)
    existing = db.execute('SELECT * FROM episode_youtube_extras WHERE id=?', (payload['id'],)).fetchone()
    if existing and existing['state'] == 'completed':
        return {**dict(existing), 'result': json.loads(existing['result']), 'replayed': True}
    result = {}
    if payload['thumbnail_asset']:
        rec = projects.asset(db, root, payload['work'], payload['thumbnail_asset'], MAX_THUMBNAIL_BYTES)
        if rec['sha256'] != payload['thumbnail_sha256']:
            raise ValueError('Küçük resim dosyası önizlemeden sonra değişti.')
        content = (root / rec['id']).read_bytes()
        result['thumbnail'] = youtube.set_thumbnail(payload['account'], payload['video'], content, payload['thumbnail_mime'])
    if payload['playlist_id']:
        result['playlist'] = youtube.add_to_playlist(payload['account'], payload['video'], payload['playlist_id'])
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO episode_youtube_extras VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (payload['id'], payload['publication'], payload['work'], payload['video'], payload['account'],
                payload['thumbnail_asset'], payload['thumbnail_sha256'], payload['playlist_id'],
                'completed', episodes.canonical(result), '', now))
    company_ops.event(db, payload['work'], payload['publication'], 'YouTube kapak/seri güncellemesi',
                      f"{payload['video']} · kapak={bool(payload['thumbnail_asset'])} · liste={payload['playlist_id'] or '-'}")
    return {'id': payload['id'], 'publication': payload['publication'], 'video': payload['video'],
            'state': 'completed', 'result': result}


# ---------------------------------------------------------------------------
# 3. Failed/Missing Subtitle Repair With New Reviewed SRT
# ---------------------------------------------------------------------------

def preview_caption_repair(db, root, data, secret):
    work = studio.field(data, 'work', 32)
    publication = studio.field(data, 'publication', 32)
    language = studio.field(data, 'language', 20)
    asset_id = studio.field(data, 'asset', 32)
    row, video = _private_publication(db, work, publication)
    track = db.execute('SELECT * FROM episode_youtube_tracks WHERE publication=? AND language=?',
                       (publication, language)).fetchone()
    if not track or track['state'] not in REPAIRABLE_STATES:
        raise ValueError('Yalnız durmuş veya başarısız altyazı izi yeni SRT dosyasıyla onarılabilir.')
    rec = projects.asset(db, root, work, asset_id, MAX_CAPTION_BYTES)
    if not rec['name'].lower().endswith('.srt'):
        raise ValueError('Onarım dosyası .srt uzantılı olmalı.')
    repair_id = studio.field(data, 'request_id', 32)
    track_name = f"Meczup-fix-{repair_id[:8]}-{rec['sha256'][:8]}-{language}"
    payload = {
        'id': repair_id, 'work': work, 'publication': publication, 'video': video, 'account': row['account'],
        'language': language, 'asset': rec['id'], 'sha256': rec['sha256'], 'track_name': track_name,
        'previous_state': track['state'],
        'notice': f'Yalnız başarısız/eksik {language} altyazı izi yeni incelenmiş SRT dosyasıyla onarılır (400 API birimi). Video tekrar yüklenmez, hazır olan diğer diller etkilenmez.',
    }
    return _save_preview(db, 'caption_repair', payload, secret)


def apply_caption_repair(db, root, data, secret, youtube):
    payload = _verify_preview(db, 'caption_repair', data, secret)
    existing = db.execute('SELECT * FROM episode_youtube_caption_repairs WHERE id=?', (payload['id'],)).fetchone()
    if existing and existing['state'] in ('checking', 'ready'):
        return {**dict(existing), 'replayed': True}
    row, video = _private_publication(db, payload['work'], payload['publication'])
    if row['account'] != payload['account'] or video != payload['video']:
        raise ValueError('Video veya hesap kimliği değişti.')
    rec = projects.asset(db, root, payload['work'], payload['asset'], MAX_CAPTION_BYTES)
    if rec['sha256'] != payload['sha256']:
        raise ValueError('Onarım SRT dosyası önizlemeden sonra değişti.')
    content = (root / rec['id']).read_bytes()
    if hashlib.sha256(content).hexdigest() != payload['sha256']:
        raise ValueError('Onarım SRT dosya özeti eşleşmiyor.')
    # Check remote tracks first so a previously accepted upload is never duplicated!
    remote_tracks = youtube.language_tracks(payload['account'], video)
    found = [t for t in remote_tracks if t['snippet']['name'] == payload['track_name'] and t['snippet']['language'] == payload['language']]
    if found:
        remote_id = found[0]['id']
        state = 'ready' if found[0]['snippet']['status'] == 'serving' else 'checking'
    else:
        uploaded = youtube.caption_upload(payload['account'], video, payload['language'], payload['track_name'], content)
        remote_id = uploaded['id']
        state = 'ready' if uploaded.get('snippet', {}).get('status') == 'serving' else 'checking'
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO episode_youtube_caption_repairs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (payload['id'], payload['publication'], payload['work'], video, payload['language'],
                payload['asset'], payload['sha256'], payload['track_name'], state, remote_id, '', now))
    track_row = db.execute('SELECT contract FROM episode_youtube_tracks WHERE publication=? AND language=?',
                           (payload['publication'], payload['language'])).fetchone()
    updated_contract = json.loads(track_row['contract'])
    updated_contract['asset'] = payload['asset']
    updated_contract['sha256'] = payload['sha256']
    updated_contract['name'] = payload['track_name']
    db.execute('''UPDATE episode_youtube_tracks
        SET contract=?,state=?,remote_id=?,checks=0,next_check=?,error='',lease='',expires=''
        WHERE publication=? AND language=?''',
        (episodes.canonical(updated_contract), state, remote_id, now, payload['publication'], payload['language']))
    company_ops.event(db, payload['work'], payload['publication'], 'YouTube altyazı onarımı',
                      f"{payload['language']} · {remote_id} · {state}")
    return {'id': payload['id'], 'publication': payload['publication'], 'language': payload['language'],
            'remote_id': remote_id, 'state': state, 'track_name': payload['track_name']}


# ---------------------------------------------------------------------------
# 4. Measurement Resume After Cancel / Backup Restore
# ---------------------------------------------------------------------------

def preview_feedback_resume(db, data, secret):
    work = studio.field(data, 'work', 32)
    publication = studio.field(data, 'publication', 32)
    fb = db.execute('SELECT * FROM episode_feedback WHERE publication=? AND work=?', (publication, work)).fetchone()
    if not fb or fb['state'] not in ('paused', 'cancelled'):
        raise ValueError('Yalnız duraklatılmış veya iptal edilmiş ölçüm kapsamı yeni kararla sürdürülebilir.')
    pub = db.execute('SELECT * FROM publication WHERE id=? AND work=?', (publication, work)).fetchone()
    if not pub or pub['status'] != 'Yayımlandı':
        raise ValueError('Ölçümü sürdürmek için video kamuya yayımlanmış olmalı.')
    proof = db.execute("SELECT video FROM episode_youtube_visibility WHERE publication=? AND state='public'", (publication,)).fetchone()
    if not proof:
        raise ValueError('Aynı video için kamuya yayın gözlemi bulunamadı.')
    remaining = [r['days'] for r in db.execute(
        "SELECT days FROM episode_feedback_checks WHERE publication=? AND state!='ready' ORDER BY days", (publication,))]
    if not remaining:
        raise ValueError('Sürdürülecek bekleyen ölçüm dönemi kalmadı.')
    payload = {
        'id': studio.field(data, 'request_id', 32),
        'work': work, 'publication': publication, 'video': proof['video'],
        'periods': remaining, 'previous_state': fb['state'],
        'notice': f"Durmuş/iptal edilmiş ölçüm yalnız kalan {', '.join(str(d) for d in remaining)} günlük dönemler için yeni kapsamla sürdürülür; hazır olan önceki dönem kanıtları korunur.",
    }
    return _save_preview(db, 'feedback_resume', payload, secret)


def approve_feedback_resume(db, data, secret):
    payload = _verify_preview(db, 'feedback_resume', data, secret)
    existing = db.execute('SELECT * FROM episode_feedback_resumes WHERE id=?', (payload['id'],)).fetchone()
    if existing:
        return {**dict(existing), 'periods': json.loads(existing['periods']), 'replayed': True}
    fb = db.execute('SELECT * FROM episode_feedback WHERE publication=? AND work=?',
                    (payload['publication'], payload['work'])).fetchone()
    if not fb or fb['state'] not in ('paused', 'cancelled'):
        raise ValueError('Ölçüm durumu önizlemeden sonra değişti.')
    return _resume_feedback(db, payload, fb, 'Ölçüm kapsamı yeni kararla sürdürüldü')


def automatic_feedback_resume(db):
    """M17-c3 (sahip, 8 Aralık): yedekten dönüşte duraklatılan ölçüm kendiliğinden sürer. Ölçüm yalnız okuma
    yapar (dışarıya yazma, harcama yok) ve özgün karar ölçmekti; sahibin "durdur" dediği (cancelled) ölçüm
    kendiliğinden sürmez, "Elle seçenekler" altında kalır."""
    done = []
    for fb in db.execute("SELECT * FROM episode_feedback WHERE state='paused'").fetchall():
        pub = db.execute('SELECT status FROM publication WHERE id=? AND work=?', (fb['publication'], fb['work'])).fetchone()
        proof = db.execute("SELECT video FROM episode_youtube_visibility WHERE publication=? AND state='public'", (fb['publication'],)).fetchone()
        remaining = [r['days'] for r in db.execute(
            "SELECT days FROM episode_feedback_checks WHERE publication=? AND state!='ready' ORDER BY days", (fb['publication'],))]
        if not pub or pub['status'] != 'Yayımlandı' or not proof or not remaining:
            continue
        payload = {'id': studio.identifier(), 'work': fb['work'], 'publication': fb['publication'], 'video': proof['video'],
                   'periods': remaining, 'previous_state': 'paused'}
        done.append(_resume_feedback(db, payload, fb, 'Ölçüm yedekten dönüşten sonra kendiliğinden sürdü'))
    return done


def _resume_feedback(db, payload, fb, title):
    observed = fb['observed_public'] or studio.stamp()
    for days in payload['periods']:
        _, _, due = youtube_analytics.window(observed, days)
        db.execute('''UPDATE episode_feedback_checks
            SET state='pending',attempts=0,next_check=?,lease='',expires='',error=''
            WHERE publication=? AND days=? AND state!='ready' ''', (due, payload['publication'], days))
    db.execute("UPDATE episode_feedback SET state='collecting' WHERE publication=?", (payload['publication'],))
    now = studio.stamp()
    db.execute('INSERT INTO episode_feedback_resumes VALUES(?,?,?,?,?)',
               (payload['id'], payload['publication'], payload['work'], json.dumps(payload['periods']), now))
    company_ops.event(db, payload['work'], payload['publication'], title, f"Kalan dönemler: {payload['periods']}")
    return {'id': payload['id'], 'publication': payload['publication'], 'periods': payload['periods'], 'state': 'collecting'}


def status(db, work):
    studio.work_row(db, work)
    eligible = []
    for pub in db.execute(
        "SELECT id,status,account,result,due,created FROM publication "
        "WHERE work=? AND mode='youtube_private' AND status IN ('Özel video yüklendi','Yayımlandı') "
        "ORDER BY created DESC LIMIT 30",
        (work,),
    ):
        try:
            video = youtube_test.video_id(pub['result'])
        except ValueError:
            video = ''
        repairable = [
            dict(r) for r in db.execute(
                "SELECT language,state,error FROM episode_youtube_tracks "
                "WHERE publication=? AND state IN ('blocked','paused','cancelled','cancelled_uncertain') "
                "ORDER BY language",
                (pub['id'],),
            )
        ]
        fb = db.execute(
            'SELECT state FROM episode_feedback WHERE publication=? AND work=?',
            (pub['id'], work),
        ).fetchone()
        resumable = []
        # M17-c3: duraklatılan (yedekten dönüş) ölçüm kendiliğinden sürer; elle yalnız sahibin durdurduğu kalır.
        if fb and fb['state'] == 'cancelled' and pub['status'] == 'Yayımlandı':
            resumable = [
                r['days'] for r in db.execute(
                    "SELECT days FROM episode_feedback_checks WHERE publication=? AND state!='ready' ORDER BY days",
                    (pub['id'],),
                )
            ]
        eligible.append({
            'id': pub['id'],
            'status': pub['status'],
            'account': pub['account'],
            'video': video,
            'due': pub['due'],
            'created': pub['created'],
            'can_schedule': pub['status'] == 'Özel video yüklendi' and bool(video),
            'repairable_languages': repairable,
            'feedback_state': fb['state'] if fb else '',
            'resumable_periods': resumable,
        })
    return {
        'eligible_publications': eligible,
        'schedules': [dict(r) for r in db.execute('SELECT * FROM episode_youtube_schedules WHERE work=? ORDER BY updated DESC LIMIT 30', (work,))],
        'extras': [{**dict(r), 'result': json.loads(r['result']) if r['result'] else {}}
                   for r in db.execute('SELECT * FROM episode_youtube_extras WHERE work=? ORDER BY updated DESC LIMIT 30', (work,))],
        'caption_repairs': [dict(r) for r in db.execute('SELECT * FROM episode_youtube_caption_repairs WHERE work=? ORDER BY updated DESC LIMIT 30', (work,))],
        'feedback_resumes': [{**dict(r), 'periods': json.loads(r['periods'])}
                             for r in db.execute('SELECT * FROM episode_feedback_resumes WHERE work=? ORDER BY created DESC LIMIT 30', (work,))],
    }
