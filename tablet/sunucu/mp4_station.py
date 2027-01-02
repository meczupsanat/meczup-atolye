"""S8 MP4 istasyonu: tablet işi kuyruğa koyar, eşli bilgisayar açıkken alır ve işler.

Bilgisayar hiçbir zaman tablete bağlantı açmaz; tablete o sorar (Tailscale ya da HTTPS).
Bilgisayar kapalıyken iş kuyrukta süresiz bekler. Eşleştirme kısa süreli bir kodla bir kez
yapılır; eşleştirme, kuyruğa düşen işlerin dosyalarının o bilgisayara aktarımına onaydır.
İstasyon anahtarı yalnız bu kuyruğa erişir: sahip, telefon, yayın ya da onay yetkisi yoktur.
Bilgisayardan gelen her çıktı insan incelemesi bekleyen teslimdir.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import project_center
import workspace_tools as studio

# Araç → bilgisayarda gereken yetenek. Tablette yerel araç yoksa bu adımlar istasyona gider.
TOOL_NEEDS = {
    'render_video': ('ffmpeg',),
    'audio_convert': ('ffmpeg',),
    'ocr': ('tesseract',),
    'local_transcription': ('ffmpeg', 'whisper'),
    'music_process': ('ffmpeg',),
    # GEL-026-D4: yalnız istasyonun araçları (istasyon_isleri kuyruğa koyar)
    'dikey_kesit': ('ffmpeg',),
    'bosluk_sikilastir': ('ffmpeg',),
    'comfyui_gorsel': ('comfyui',),
}
BOARD_NEEDS = ('ffmpeg',)
CHUNK = 512 * 1024
LIMIT = 256 * 1024 * 1024
LEASE_MINUTES = 3
CODE_MINUTES = 15
CODE_ATTEMPTS = 5
MAX_REQUEUES = 20      # bilgisayar iş ortasında kapanırsa iş sıraya döner (deneme sayılmaz)
MAX_FAILURES = 2       # bilgisayarın açıkça bildirdiği hata
STAGING = 'mp4-istasyon-gecici'
# ADR-082: bilgisayar yokken bu araçları açık tablet ekranı yapar (``web/ekran-istasyonu.js``); aynı kuyruk, aynı teslim.
EKRAN = {'id': 'ekran', 'name': 'tablet ekranı'}
EKRAN_ARACLARI = ('music_process', 'dikey_kesit', 'bosluk_sikilastir', 'hazir_video', 'ses_cikar')
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
TAILSCALE_NET = ('100.64.0.0', 10)


def initialize(db):
    db.executescript('''
        CREATE TABLE IF NOT EXISTS mp4_stations(
          id TEXT PRIMARY KEY, name TEXT NOT NULL, platform TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
          capabilities TEXT NOT NULL, created TEXT NOT NULL, last_seen TEXT NOT NULL, revoked INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS mp4_station_codes(
          id INTEGER PRIMARY KEY CHECK(id=1), code_hash TEXT NOT NULL, expires TEXT NOT NULL,
          attempts INTEGER NOT NULL, used INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS mp4_station_jobs(
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, work TEXT NOT NULL, ref TEXT NOT NULL, label TEXT NOT NULL,
          spec TEXT NOT NULL, needs TEXT NOT NULL, state TEXT NOT NULL, station TEXT NOT NULL, claim TEXT NOT NULL,
          lease_until TEXT NOT NULL, requeues INTEGER NOT NULL, failures INTEGER NOT NULL, error TEXT NOT NULL,
          result TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS mp4_station_jobs_state ON mp4_station_jobs(state, created);
        CREATE INDEX IF NOT EXISTS mp4_station_jobs_ref ON mp4_station_jobs(ref, state);
        CREATE TABLE IF NOT EXISTS mp4_station_uploads(
          id TEXT PRIMARY KEY, job TEXT NOT NULL, name TEXT NOT NULL, size INTEGER NOT NULL,
          sha256 TEXT NOT NULL, received INTEGER NOT NULL, asset TEXT NOT NULL);''')


def _now():
    return datetime.now(timezone.utc)


def _hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def _caps(row):
    try:
        caps = json.loads(row['capabilities'] or '{}')
    except ValueError:
        caps = {}
    return caps if isinstance(caps, dict) else {}


def stations(db):
    return [dict(r) for r in db.execute('SELECT * FROM mp4_stations WHERE revoked=0 ORDER BY last_seen DESC')]


def can_do(db, needs):
    """Eşli (geri çekilmemiş) bir bilgisayar bu yeteneklerin hepsini son bildiriminde taşıyor mu?"""
    return any(all(_caps(s).get(n) for n in needs) for s in stations(db))


def tool_routes(db, tool, locally_available):
    """Zincir adımı tablette yapılamıyorsa ve eşli bilgisayar yapabiliyorsa istasyona gider."""
    needs = TOOL_NEEDS.get(tool)
    return bool(needs) and not locally_available and can_do(db, needs)


def planner_capabilities(db, caps):
    """Planlayıcıya: tablette olmayan ama eşli bilgisayarda olan araçlar da kullanılabilir (istasyonda)."""
    out = []
    for cap in caps:
        needs = TOOL_NEEDS.get(cap['id'])
        if not cap['available'] and needs and can_do(db, needs):
            cap = {**cap, 'available': True, 'execution': 'station'}
        out.append(cap)
    return out


# ---------------------------------------------------------------- eşleştirme

def new_code(db, addresses):
    code = ''.join(secrets.choice(ALPHABET) for _ in range(8))
    expires = (_now() + timedelta(minutes=CODE_MINUTES)).isoformat()
    db.execute('INSERT OR REPLACE INTO mp4_station_codes VALUES(1,?,?,0,0)', (_hash(code), expires))
    return {'code': code[:4] + '-' + code[4:], 'expires': expires, 'addresses': addresses}


def _clean_code(value):
    return re.sub('[^A-Z0-9]', '', str(value or '').upper())[:16]


def pair(db, data):
    code = _clean_code(data.get('code'))
    row = db.execute('SELECT * FROM mp4_station_codes WHERE id=1').fetchone()
    if not row or row['used'] or row['expires'] <= studio.stamp() or row['attempts'] >= CODE_ATTEMPTS:
        raise PermissionError('Eşleştirme kodu geçersiz ya da süresi doldu; Atölye’de yeni kod al.')
    if len(code) != 8 or not hmac.compare_digest(_hash(code), row['code_hash']):
        db.execute('UPDATE mp4_station_codes SET attempts=attempts+1 WHERE id=1')
        db.commit()  # yanlış deneme sayısı hata yanıtına rağmen kalıcı olmalı
        raise PermissionError('Eşleştirme kodu yanlış.')
    token = secrets.token_urlsafe(32)
    identity = studio.identifier()
    name = studio.field(data, 'name', 60, False) or 'Bilgisayar'
    platform = studio.field(data, 'platform', 16, False) or 'bilinmiyor'
    caps = _capabilities(data.get('capabilities'))
    db.execute('UPDATE mp4_station_codes SET used=1 WHERE id=1')
    db.execute('INSERT INTO mp4_stations VALUES(?,?,?,?,?,?,?,0)',
               (identity, name, platform, _hash(token), json.dumps(caps), studio.stamp(), studio.stamp()))
    return {'token': token, 'station': identity, 'name': name}


def _capabilities(value):
    value = value if isinstance(value, dict) else {}
    return {k: bool(value.get(k)) for k in ('ffmpeg', 'tesseract', 'whisper', 'comfyui')}


def authenticate(db, token):
    if not isinstance(token, str) or not 32 <= len(token) <= 128:
        raise PermissionError('İstasyon anahtarı gerekli.')
    row = db.execute('SELECT * FROM mp4_stations WHERE token_hash=? AND revoked=0', (_hash(token),)).fetchone()
    if not row:
        raise PermissionError('Bu bilgisayarın eşleşmesi kaldırılmış; Atölye’de yeniden eşle.')
    return dict(row)


def revoke(db, station):
    row = db.execute('SELECT * FROM mp4_stations WHERE id=? AND revoked=0', (station,)).fetchone()
    if not row:
        raise ValueError('Eşli bilgisayar bulunamadı.')
    db.execute('UPDATE mp4_stations SET revoked=1 WHERE id=?', (station,))
    db.execute("UPDATE mp4_station_jobs SET state='queued',station='',claim='',lease_until='',updated=? "
               "WHERE station=? AND state='claimed'", (studio.stamp(), station))
    return {'revoked': True}


# ---------------------------------------------------------------- kuyruğa alma

def _file(db, root, work, identity, limit=LIMIT):
    rec = project_center.asset(db, root, work, identity, limit)
    return {'id': rec['id'], 'name': rec['name'], 'size': rec['size'], 'sha256': rec['sha256'],
            'mtime_ns': (root / rec['id']).stat().st_mtime_ns}


def _insert(db, kind, work, ref, label, spec, needs):
    identity = studio.identifier()
    db.execute("INSERT INTO mp4_station_jobs VALUES(?,?,?,?,?,?,?,'queued','','','',0,0,'','',?,?)",
               (identity, kind, work, ref, label, json.dumps(spec, ensure_ascii=False), json.dumps(list(needs)),
                studio.stamp(), studio.stamp()))
    return identity


def enqueue_storyboard(db, root, work, board):
    """Tablet 2.5D sahneyi yalnız WebM kaydedebildiyse MP4'ü eşli bilgisayar doğrudan sahnelerden üretir."""
    ref = f"board:{board['id']}"
    version = board['version']
    if board.get('rendered_mp4_asset'):
        return None
    current = db.execute("SELECT * FROM mp4_station_jobs WHERE ref=? AND state IN ('queued','claimed') ORDER BY created DESC LIMIT 1",
                         (ref,)).fetchone()
    if current and json.loads(current['spec'])['board']['version'] == version:
        return current['id']
    if current:
        _cancel(db, current, 'Sahne planı değişti; yeni sürüm sıraya alındı.')
    files = []
    import cinecode_studio
    import flow_requests
    if flow_requests.pending_count(board):
        return None  # S26: Flow klipleri gelince plan sürümü değişir, iş o zaman sıraya girer
    if cinecode_studio.has_space(board):
        # S15: 3B mekân WebGL ister; bilgisayar tarayıcıda gerçek zamanlı alınan kaydı MP4'e çevirir.
        if not board.get('rendered_webm_asset'):
            return None
        files.append(_file(db, root, work, board['rendered_webm_asset'], cinecode_studio.MAX_VIDEO_BYTES))
    else:
        for scene in board['scenes']:
            limit = cinecode_studio.MAX_VIDEO_BYTES if scene.get('source_kind') == 'flow_clip' else cinecode_studio.MAX_IMAGE_BYTES
            files.append(_file(db, root, work, scene['asset'], limit))
            for layer in scene.get('layers') or []:  # S26-b: ses katmanları da bilgisayara gider
                files.append(_file(db, root, work, layer['asset'], cinecode_studio.MAX_WAV_BYTES))
        if board.get('audio_asset'):
            files.append(_file(db, root, work, board['audio_asset'], cinecode_studio.MAX_WAV_BYTES))
    unique = {f['id']: f for f in files}
    keep = ('id', 'title', 'aspect', 'fps', 'audio_asset', 'audio_sha256', 'loudness_profile', 'scenes',
            'style_frames_approved', 'approved_frame_indices', 'style_note', 'version', 'rendered_webm_asset')
    import kelime_altyazi  # C10b: ses zarfı istasyona gitmez, kelime zamanları burada hesaplanır
    board = {**board, 'scenes': [{**s, 'altyazi': kelime_altyazi.satirlar(board, s)} for s in board['scenes']]}
    spec = {'board': {k: board.get(k) for k in keep}, 'files': list(unique.values()),
            'room': 'Kurgu', 'agent': 'Video Kurgucusu'}
    label = (f"3B kayıt → MP4 · {board['title']} · s{version}" if cinecode_studio.has_space(board)
             else f"2.5D MP4 · {board['title']} · s{version}")
    return _insert(db, 'storyboard', work, ref, label, spec, BOARD_NEEDS)


def enqueue_operation(db, root, run, position, operation, job, parallel):
    """Tablette yapılamayan zincir adımını istasyona verir; adım 'station' durumunda bekler."""
    import remote_tools
    args = json.loads(operation['args'])
    if 'asset_from' in args:
        source = args.pop('asset_from')
        if type(source) is not int or source >= operation['ordinal']:
            raise ValueError('Önceki araç çıktısını seç.')
        earlier = db.execute("SELECT result FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=? AND state='done'",
                             (run['id'], position, source)).fetchone()
        outputs = json.loads(earlier[0]).get('outputs', []) if earlier else []
        if not outputs:
            raise ValueError('Önceki araç somut dosya üretmedi.')
        args['asset'] = outputs[0]['asset']
        args['sha256'] = outputs[0]['sha256']
    ids = remote_tools.inputs(args)
    if not 1 <= len(ids) <= 12:
        raise ValueError('İstasyona gidecek adımın kaynak dosyaları belirsiz.')
    files = [_file(db, root, run['work'], i) for i in sorted(ids)]
    ref = f"op:{run['id']}:{position}:{operation['ordinal']}"
    import local_studio_tools
    label = f"{local_studio_tools.NAMES.get(operation['tool'], operation['tool'])} · {job['room']}"
    spec = {'tool': operation['tool'], 'args': args, 'files': files, 'room': job['room'], 'agent': job['agent'],
            'run': run['id'], 'position': position, 'ordinal': operation['ordinal'], 'parallel': bool(parallel)}
    identity = _insert(db, 'tool', run['work'], ref, label, spec, TOOL_NEEDS[operation['tool']])
    db.execute("UPDATE personal_tool_operations SET state='station',error='' WHERE run=? AND position=? AND ordinal=?",
               (run['id'], position, operation['ordinal']))
    note = 'Bilgisayar istasyonu bekleniyor: ' + label
    if parallel:
        db.execute('UPDATE personal_runs SET error=? WHERE id=?', (note, run['id']))
    else:
        db.execute("UPDATE personal_runs SET state='remote_waiting',owner='',lease_until='',error=? WHERE id=?", (note, run['id']))
    return identity


def enqueue_music(db, root, op, args, ids):
    """6v: Müzik odasının FFmpeg işi (tablette FFmpeg yok) istasyona; bilgisayar açıkken alır."""
    import music_room
    files = [_file(db, root, op['work'], i) for i in sorted(set(ids))]
    spec = {'tool': 'music_process', 'args': args, 'files': files, 'room': music_room.ROOM, 'agent': music_room.AGENT,
            'op': op['id']}
    return _insert(db, 'music', op['work'], 'music:' + op['id'], f"Müzik odası · {op['label'][:80]}", spec, TOOL_NEEDS['music_process'])


# ---------------------------------------------------------------- geçerlilik ve süpürme

def _valid(db, job):
    """İş hâlâ anlamlı mı? (sahne planı değişmedi / zincir adımı hâlâ istasyonu bekliyor)."""
    spec = json.loads(job['spec'])
    if job['kind'] == 'storyboard':
        board = db.execute('SELECT version,rendered_mp4_asset FROM cinecode_storyboards WHERE id=? AND work=?',
                           (spec['board']['id'], job['work'])).fetchone()
        if not board:
            return 'Sahne planı silindi.'
        if board['version'] != spec['board']['version']:
            return 'Sahne planı değişti; yeni kayıt yeni iş açar.'
        if board['rendered_mp4_asset']:
            return 'Bu sahne planının MP4’ü zaten var.'
        return ''
    if job['kind'] == 'd4':
        import istasyon_isleri
        return istasyon_isleri.valid(db, job, spec)
    if job['kind'] == 'music':
        row = db.execute('SELECT state,station_job FROM music_ops WHERE id=?', (spec['op'],)).fetchone()
        return '' if row and row['state'] == 'istasyon' and row['station_job'] == job['id'] else 'Müzik işi artık istasyonu beklemiyor.'
    op = db.execute('SELECT state FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=?',
                    (spec['run'], spec['position'], spec['ordinal'])).fetchone()
    if not op or op['state'] != 'station':
        return 'Zincir adımı artık istasyonu beklemiyor.'
    run = db.execute('SELECT r.state,g.state AS goal_state,g.deadline FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal WHERE r.id=?',
                     (spec['run'],)).fetchone()
    if not run or run['goal_state'] != 'running' or run['deadline'] <= studio.stamp():
        return 'Hedef durdu, iptal edildi ya da süresi doldu.'
    return ''


def _cancel(db, job, reason):
    db.execute("UPDATE mp4_station_jobs SET state='cancelled',error=?,claim='',lease_until='',updated=? WHERE id=?",
               (reason[:300], studio.stamp(), job['id']))
    if job['kind'] == 'tool':
        # Adım istasyonu beklemeye devam etmesin: hedef sürünce normal yoldan yeniden yönlenir.
        spec = json.loads(job['spec'])
        db.execute("UPDATE personal_tool_operations SET state='pending' WHERE run=? AND position=? AND ordinal=? AND state='station'",
                   (spec['run'], spec['position'], spec['ordinal']))


def sweep(db):
    now = studio.stamp()
    for job in db.execute("SELECT * FROM mp4_station_jobs WHERE state='claimed' AND lease_until<=?", (now,)).fetchall():
        if job['requeues'] + 1 >= MAX_REQUEUES:
            _fail(db, job, 'Bilgisayar işi defalarca yarıda bıraktı.')
        else:
            db.execute("UPDATE mp4_station_jobs SET state='queued',station='',claim='',lease_until='',requeues=requeues+1,updated=? WHERE id=?",
                       (now, job['id']))
    for job in db.execute("SELECT * FROM mp4_station_jobs WHERE state IN ('queued','claimed')").fetchall():
        reason = _valid(db, job)
        if reason:
            _cancel(db, job, reason)
    staging_cleanup = db.execute("SELECT u.id FROM mp4_station_uploads u JOIN mp4_station_jobs j ON j.id=u.job "
                                 "WHERE j.state IN ('done','failed','cancelled') LIMIT 64").fetchall()
    return [r[0] for r in staging_cleanup]


def cleanup(db, root):
    staging = root.parent / STAGING
    for identity in sweep(db):
        (staging / identity).unlink(missing_ok=True)
        db.execute('DELETE FROM mp4_station_uploads WHERE id=?', (identity,))


# ---------------------------------------------------------------- istasyon istekleri

def _lease():
    return (_now() + timedelta(minutes=LEASE_MINUTES)).isoformat()


def _job_for(db, station, data):
    job = db.execute('SELECT * FROM mp4_station_jobs WHERE id=?', (studio.field(data, 'job', 32),)).fetchone()
    if not job or job['state'] != 'claimed' or job['station'] != station['id'] or \
            not hmac.compare_digest(job['claim'], str(data.get('claim') or '')):
        raise ValueError('İstasyon kirası geçersiz; iş başka bilgisayara geçmiş ya da geri alınmış olabilir.')
    if job['lease_until'] <= studio.stamp():
        raise ValueError('İstasyon kirasının süresi doldu.')
    reason = _valid(db, job)
    if reason:
        _cancel(db, job, reason)
        raise ValueError(reason)
    return job


def request(db, root, token, data):
    """Bilgisayardaki istasyonun tek giriş noktası (`/api/mp4-istasyon`)."""
    if not db.in_transaction:
        db.execute('BEGIN IMMEDIATE')
    action = data.get('action')
    if action == 'pair':
        return pair(db, data)
    return _istasyon(db, root, authenticate(db, token), action, data)


def ekran(db, root, data):
    """Açık tablet ekranı: sahibin kendi oturumu; eşleştirme ve ağ kapısı yoktur. FFmpeg'li bilgisayar eşliyse onun yapabildiği iş onundur."""
    if not db.in_transaction:
        db.execute('BEGIN IMMEDIATE')
    action = data.get('action')
    if action == 'claim':
        db.execute("UPDATE mp4_station_jobs SET state='queued',station='',claim='',lease_until='' WHERE state='claimed' AND station='ekran' AND lease_until<=?",
                   (studio.stamp(),))
    elif action == 'birak':  # ekran kapandı, sahip dokundu: deneme sayılmaz
        job = _job_for(db, EKRAN, data)
        db.execute("UPDATE mp4_station_jobs SET state='queued',station='',claim='',lease_until='',updated=? WHERE id=?", (studio.stamp(), job['id']))
        return {'ok': True}
    elif action == 'hello':
        raise ValueError('İstasyon işlemi geçersiz.')
    return _istasyon(db, root, EKRAN, action, data)


def nerede(db):
    return 'bilgisayar istasyonunda' if can_do(db, ('ffmpeg',)) else 'tabletin ekranı açıkken'


def _kim(station):
    return 'tablette' if station['id'] == 'ekran' else f"bilgisayar istasyonu ({station['name']})"


def _istasyon(db, root, station, action, data):
    if action == 'hello':
        caps = _capabilities(data.get('capabilities'))
        name = studio.field(data, 'name', 60, False) or station['name']
        platform = studio.field(data, 'platform', 16, False) or station['platform']
        db.execute('UPDATE mp4_stations SET capabilities=?,name=?,platform=?,last_seen=? WHERE id=?',
                   (json.dumps(caps), name, platform, studio.stamp(), station['id']))
        sweep(db)
        waiting = db.execute("SELECT needs FROM mp4_station_jobs WHERE state='queued'").fetchall()
        return {'waiting': sum(1 for w in waiting if all(caps.get(n) for n in json.loads(w['needs']))),
                'blocked': sum(1 for w in waiting if not all(caps.get(n) for n in json.loads(w['needs'])))}
    db.execute('UPDATE mp4_stations SET last_seen=? WHERE id=?', (studio.stamp(), station['id']))
    if action == 'claim':
        sweep(db)
        caps = {} if station is EKRAN else _caps(station)
        for job in db.execute("SELECT * FROM mp4_station_jobs WHERE state='queued' ORDER BY created").fetchall():
            if station is EKRAN and (job['kind'] not in ('music', 'd4') or json.loads(job['spec']).get('tool') not in EKRAN_ARACLARI
                                     or can_do(db, json.loads(job['needs']))):
                continue
            if station is not EKRAN and not all(caps.get(n) for n in json.loads(job['needs'])):
                continue
            claim = secrets.token_hex(16)
            db.execute("UPDATE mp4_station_jobs SET state='claimed',station=?,claim=?,lease_until=?,error='',updated=? WHERE id=?",
                       (station['id'], claim, _lease(), studio.stamp(), job['id']))
            spec = json.loads(job['spec'])
            if job['kind'] == 'tool':
                db.execute('UPDATE personal_runs SET error=? WHERE id=?',
                           ('Bilgisayar istasyonunda çalışıyor: ' + station['name'], spec['run']))
            return {'job': job['id'], 'claim': claim, 'kind': job['kind'], 'work': job['work'], 'label': job['label'],
                    'spec': spec, 'chunk': CHUNK}
        return {'job': None}
    job = _job_for(db, station, data)
    if action == 'heartbeat':
        db.execute('UPDATE mp4_station_jobs SET lease_until=?,updated=? WHERE id=?', (_lease(), studio.stamp(), job['id']))
        return {'ok': True}
    spec = json.loads(job['spec'])
    if action == 'read':
        selected = next((f for f in spec['files'] if f['id'] == data.get('asset')), None)
        if not selected:
            raise ValueError('Bu dosya işin kapsamında değil.')
        file = root / selected['id']
        stat = file.stat()
        if file.is_symlink() or stat.st_size != selected['size'] or stat.st_mtime_ns != selected['mtime_ns']:
            raise ValueError('Kaynak dosyanın sürümü değişti.')
        offset = data.get('offset', 0)
        if type(offset) is not int or not 0 <= offset <= selected['size']:
            raise ValueError('Dosya parça konumu geçersiz.')
        with file.open('rb') as stream:
            stream.seek(offset)
            chunk = stream.read(CHUNK)
        return {'offset': offset, 'data': base64.b64encode(chunk).decode(), 'total': selected['size'],
                'sha256': selected['sha256']}
    staging = root.parent / STAGING
    staging.mkdir(exist_ok=True)
    if action == 'upload_start':
        name = studio.field(data, 'name', 180)
        size = data.get('size')
        digest = studio.field(data, 'sha256', 64)
        if Path(name).name != name or not re.fullmatch('[a-f0-9]{64}', digest) or type(size) is not int or not 0 < size <= LIMIT:
            raise ValueError('Çıktı dosyasının adı, boyutu ya da özeti geçersiz.')
        if db.execute('SELECT COUNT(*) FROM mp4_station_uploads WHERE job=?', (job['id'],)).fetchone()[0] >= 8:
            raise ValueError('En çok sekiz çıktı dosyası alınır.')
        if shutil.disk_usage(staging).free < size + 32 * 1024 * 1024:
            raise ValueError('Tablette çıktıyı alacak kadar boş alan yok.')
        identity = studio.identifier()
        with (staging / identity).open('xb') as stream:
            os.chmod(stream.name, 0o600)
        db.execute("INSERT INTO mp4_station_uploads VALUES(?,?,?,?,?,0,'')", (identity, job['id'], name, size, digest))
        return {'upload': identity}
    if action == 'upload_chunk':
        upload = db.execute('SELECT * FROM mp4_station_uploads WHERE id=? AND job=?', (data.get('upload'), job['id'])).fetchone()
        if not upload:
            raise ValueError('Çıktı aktarımı bulunamadı.')
        chunk = base64.b64decode(studio.field(data, 'data', CHUNK * 4 // 3 + 8), validate=True)
        offset = data.get('offset')
        if not 0 < len(chunk) <= CHUNK or type(offset) is not int or offset < 0 or offset + len(chunk) > upload['size']:
            raise ValueError('Çıktı parçası sınırı aştı.')
        file = staging / upload['id']
        if offset < upload['received']:
            with file.open('rb') as stream:
                stream.seek(offset)
                if stream.read(len(chunk)) != chunk:
                    raise ValueError('Yinelenen çıktı parçası farklı.')
            return {'received': upload['received']}
        if offset != upload['received']:
            raise ValueError('Çıktı parçaları sıralı gelmeli.')
        with file.open('r+b') as stream:
            stream.seek(offset)
            stream.write(chunk)
            stream.flush()
            os.fsync(stream.fileno())
        db.execute('UPDATE mp4_station_uploads SET received=? WHERE id=?', (offset + len(chunk), upload['id']))
        db.execute('UPDATE mp4_station_jobs SET lease_until=? WHERE id=?', (_lease(), job['id']))
        return {'received': offset + len(chunk)}
    if action == 'fail':
        message = studio.field(data, 'error', 700, False) or 'Bilgisayar işi tamamlayamadı.'
        if job['failures'] + 1 >= MAX_FAILURES:
            _fail(db, job, message)
            return {'failed': True}
        db.execute("UPDATE mp4_station_jobs SET state='queued',station='',claim='',lease_until='',failures=failures+1,error=?,updated=? WHERE id=?",
                   (message[:700], studio.stamp(), job['id']))
        return {'requeued': True}
    if action == 'finish':
        return _finish(db, root, station, job, spec, data.get('uploads'))
    raise ValueError('İstasyon işlemi geçersiz.')


def _fail(db, job, message):
    db.execute("UPDATE mp4_station_jobs SET state='failed',error=?,claim='',lease_until='',updated=? WHERE id=?",
               (message[:700], studio.stamp(), job['id']))
    if job['kind'] == 'd4':
        import istasyon_isleri
        istasyon_isleri.failed(db, job, json.loads(job['spec']), message)
    if job['kind'] == 'music':
        import music_room
        music_room.failed(db, json.loads(job['spec'])['op'], ('' if job['station'] == 'ekran' else 'Bilgisayar istasyonu: ') + message)
    if job['kind'] == 'tool':
        spec = json.loads(job['spec'])
        error = 'Bilgisayar istasyonu: ' + message
        db.execute("UPDATE personal_tool_operations SET state='blocked',error=? WHERE run=? AND position=? AND ordinal=? AND state='station'",
                   (error[:1000], spec['run'], spec['position'], spec['ordinal']))
        db.execute("UPDATE personal_runs SET state=CASE WHEN state='remote_waiting' THEN 'blocked' ELSE state END,error=? WHERE id=?",
                   (error[:1000], spec['run']))


def _adopt(db, root, work, staged, name, size, room, agent):
    """Hazır çıktı dosyasını (kopyalamadan) esere alır; `project_center.save_file` ile aynı kayıtlar."""
    import durable_files
    import room_files
    identity = studio.identifier()
    target = root / identity
    root.mkdir(parents=True, exist_ok=True)
    os.replace(staged, target)
    target.chmod(0o600)
    durable_files.sync_parent(target)
    db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)', (identity, work, name, size, None, studio.stamp()))
    room_files.stage_pool_asset(db, root, work, identity, name)
    if room in json.loads(studio.work_row(db, work)['rooms']):
        db.execute('INSERT OR REPLACE INTO room_files VALUES (?,?,?,?)', (identity, room, agent, 'Taslaklar'))
        room_files.materialize(root, identity, name, (room, agent, 'Taslaklar'))
    return identity


def _finish(db, root, station, job, spec, chosen):
    import company_ops
    if not isinstance(chosen, list) or not 1 <= len(chosen) <= 8 or len(set(chosen)) != len(chosen):
        raise ValueError('Tekil çıktı listesi gerekli.')
    if job['kind'] == 'storyboard' and len(chosen) != 1:
        raise ValueError('Sahne planı için tek MP4 beklenir.')
    staging = root.parent / STAGING
    outputs = []
    for identity in chosen:
        upload = db.execute('SELECT * FROM mp4_station_uploads WHERE id=? AND job=?', (identity, job['id'])).fetchone()
        if not upload or upload['size'] != upload['received']:
            raise ValueError('Çıktı dosyası eksik.')
        file = staging / upload['id']
        digest = company_ops.file_digest(file)
        if digest != upload['sha256']:
            raise ValueError('Çıktı dosyasının SHA özeti eşleşmedi.')
        if job['kind'] == 'storyboard':
            _check_mp4(file, bool(spec['board'].get('audio_asset')))
        outputs.append((upload, file, digest))
    adopted = []
    if spec.get('tool') == 'ses_cikar':  # yalnız döküm için çıkarılan ses esere girmez
        import hazir_video
        hazir_video.ses_geldi(db, root, job, spec, outputs[0][1])
        outputs = []
    for upload, file, digest in outputs:
        asset = _adopt(db, root, job['work'], file, upload['name'], upload['size'], spec['room'], spec['agent'])
        db.execute('UPDATE mp4_station_uploads SET asset=? WHERE id=?', (asset, upload['id']))
        adopted.append({'asset': asset, 'name': upload['name'], 'sha256': digest, 'bytes': upload['size']})
    result = {'outputs': adopted, 'execution': 'station', 'station': station['name'],
              'quality': {'passed': False, 'findings': [_kim(station)[0].upper() + _kim(station)[1:] + ' hazırlandı; içerik incelemesi gerekli.']},
              'artistic_acceptance': 'pending'}
    if job['kind'] == 'storyboard':
        import room_files
        asset = adopted[0]['asset']
        room_files.promote_delivery(db, root, asset, spec['room'], spec['agent'])
        db.execute('UPDATE cinecode_storyboards SET rendered_mp4_asset=?,updated=? WHERE id=? AND version=?',
                   (asset, studio.stamp(), spec['board']['id'], spec['board']['version']))
        result['notice'] = f"MP4 bilgisayarda ({station['name']}) sahnelerden üretildi. Sanatsal kabul insan incelemesi bekler."
    elif job['kind'] == 'd4':
        import istasyon_isleri
        result['notice'] = istasyon_isleri.finish(db, root, job, spec, adopted, station['name'])
    elif job['kind'] == 'music':
        import music_room
        music_room.finish(db, spec['op'], adopted, where=_kim(station))
        result['notice'] = 'Müzik odası işi tablette yapıldı.' if station is EKRAN else f"Müzik odası işi bilgisayarda ({station['name']}) FFmpeg ile yapıldı."
    else:
        result['creative_preferences'] = spec['args'].get('_creative_preferences')
        db.execute("UPDATE personal_tool_operations SET state='done',result=?,error='' WHERE run=? AND position=? AND ordinal=?",
                   (json.dumps(result, ensure_ascii=False), spec['run'], spec['position'], spec['ordinal']))
        db.execute("UPDATE personal_runs SET state=CASE WHEN state='remote_waiting' THEN 'running' ELSE state END,"
                   "owner=CASE WHEN state='remote_waiting' THEN '' ELSE owner END,error='' WHERE id=?", (spec['run'],))
    db.execute("UPDATE mp4_station_jobs SET state='done',result=?,claim='',lease_until='',error='',updated=? WHERE id=?",
               (json.dumps(result, ensure_ascii=False), studio.stamp(), job['id']))
    return {'completed': True, 'result': result}


def _check_mp4(path, needs_audio):
    import media_container_probe
    try:
        info = media_container_probe.probe_mp4(path)
    except (ValueError, OSError) as exc:
        raise ValueError('Bilgisayardan gelen dosya geçerli bir MP4 değil: ' + str(exc)) from None
    kinds = {s.get('codec_type') for s in info.get('streams', [])}
    if 'video' not in kinds or (needs_audio and 'audio' not in kinds):
        raise ValueError('Bilgisayardan gelen MP4’te görüntü ya da ses izi eksik.')
    return info


# ---------------------------------------------------------------- sahip tarafı

def undo(db, data):
    """Tek dokunuşla geri al: sıradaki işi iptal eder; biten 2.5D MP4'ü sahne planından ayırır (dosya eserde kalır)."""
    job = db.execute('SELECT * FROM mp4_station_jobs WHERE id=?', (studio.field(data, 'job', 32),)).fetchone()
    if not job:
        raise ValueError('İstasyon işi bulunamadı.')
    spec = json.loads(job['spec'])
    if job['state'] in ('queued', 'claimed'):
        _cancel(db, job, 'Sahip geri aldı.')
        if job['kind'] == 'd4':
            import istasyon_isleri
            istasyon_isleri.undone(db, job, spec)
        if job['kind'] == 'music':
            db.execute("UPDATE music_ops SET state='iptal',seen=1,note='Geri alındı.',updated=? WHERE id=?",
                       (studio.stamp(), spec['op']))
        if job['kind'] == 'tool':
            error = 'Bilgisayar istasyonu işi geri alındı; "Yeniden dene" ile yeniden sıraya girer.'
            db.execute("UPDATE personal_tool_operations SET state='blocked',error=? WHERE run=? AND position=? AND ordinal=? AND state IN ('station','pending')",
                       (error, spec['run'], spec['position'], spec['ordinal']))
            db.execute('UPDATE personal_runs SET state=?,error=? WHERE id=?',
                       ('blocked', error, spec['run']))
        return {'undone': 'cancelled'}
    if job['state'] == 'done' and job['kind'] == 'storyboard':
        asset = json.loads(job['result'])['outputs'][0]['asset']
        db.execute("UPDATE cinecode_storyboards SET rendered_mp4_asset='',updated=? WHERE id=? AND rendered_mp4_asset=?",
                   (studio.stamp(), spec['board']['id'], asset))
        db.execute("UPDATE mp4_station_jobs SET state='undone',updated=? WHERE id=?", (studio.stamp(), job['id']))
        return {'undone': 'detached'}
    raise ValueError('Bu iş geri alınamaz (bitmiş zincir adımı teslim incelemesinden düzeltilir).')


def _ago(stamp):
    try:
        delta = _now() - datetime.fromisoformat(stamp)
    except ValueError:
        return ''
    minutes = int(delta.total_seconds() // 60)
    if minutes < 2:
        return 'az önce'
    if minutes < 60:
        return f'{minutes} dk önce'
    if minutes < 48 * 60:
        return f'{minutes // 60} saat önce'
    return f'{minutes // 1440} gün önce'


STATE_LABELS = {'queued': 'Sırada', 'claimed': 'Bilgisayarda işleniyor', 'done': 'Tamamlandı',
                'failed': 'Hata', 'cancelled': 'İptal', 'undone': 'Geri alındı'}


def status(db, addresses=None):
    sweep(db)
    rows = stations(db)
    jobs = [dict(r) for r in db.execute('SELECT * FROM mp4_station_jobs ORDER BY created DESC LIMIT 30')]
    waiting = [j for j in jobs if j['state'] in ('queued', 'claimed')]
    for j in jobs:
        j.pop('spec', None)
        j.pop('claim', None)
        j['state_label'] = STATE_LABELS.get(j['state'], j['state'])
        j['undoable'] = j['state'] in ('queued', 'claimed') or (j['state'] == 'done' and j['kind'] == 'storyboard')
        try:
            j['result'] = json.loads(j['result']) if j['result'] else None
        except ValueError:
            j['result'] = None
    listed = []
    for s in rows:
        caps = _caps(s)
        missing = [] if caps.get('ffmpeg') else ['FFmpeg yok']
        listed.append({'id': s['id'], 'name': s['name'], 'platform': s['platform'], 'last_seen': s['last_seen'],
                       'seen': _ago(s['last_seen']), 'capabilities': caps, 'missing': missing})
    if not rows:
        line = 'Eşli bilgisayar yok' + (f' · {len(waiting)} iş bekliyor' if waiting else '') + \
               '. MP4 gereken işler bilgisayarı eşleyince orada üretilir.'
    else:
        best = listed[0]
        line = f"Bilgisayar: {best['name']} · {best['seen'] or 'henüz görülmedi'}"
        if best['missing']:
            line += ' · ' + ', '.join(best['missing'])
        line += f' · {len(waiting)} iş sırada' if waiting else ' · sıra boş'
        if waiting and any(j['state'] == 'queued' for j in waiting):
            line += ' (bilgisayar açılınca işlenir)'
    return {'line': line, 'stations': listed, 'jobs': jobs, 'waiting': len(waiting),
            'rule': 'Bilgisayar tablete kendisi bağlanır (Tailscale); açıkken işler, kapalıyken iş sırada bekler. '
                    'Çıktılar insan incelemesi bekleyen teslim olarak gelir.',
            'addresses': addresses or []}


def board_line(db, board):
    """2.5D kartındaki tek satır."""
    if board.get('rendered_mp4_asset'):
        return ''
    job = db.execute("SELECT * FROM mp4_station_jobs WHERE ref=? ORDER BY created DESC LIMIT 1", (f"board:{board['id']}",)).fetchone()
    if not job:
        return ''
    if job['state'] == 'queued':
        return 'MP4: bilgisayar istasyonunda sırada' + ('' if stations(db) else ' (eşli bilgisayar yok)')
    if job['state'] == 'claimed':
        return 'MP4: bilgisayarda üretiliyor'
    if job['state'] == 'failed':
        return 'MP4 üretilemedi: ' + job['error']
    return ''


def brief_line(db):
    """Bugün özetine yalnız dikkat gerektiğinde: işler bir günden uzun süredir bilgisayarı bekliyorsa."""
    try:
        old = db.execute("SELECT COUNT(*) FROM mp4_station_jobs WHERE state='queued' AND created<=?",
                         ((_now() - timedelta(hours=24)).isoformat(),)).fetchone()[0]
    except Exception:
        return ''
    if not old:
        return ''
    who = stations(db)
    if not who and not db.execute("SELECT 1 FROM mp4_station_jobs WHERE state='queued' AND created<=? AND kind NOT IN ('music','d4')",
                                  ((_now() - timedelta(hours=24)).isoformat(),)).fetchone():
        return f'{old} ses ya da video işi bir günden uzun süredir bekliyor: Atölye ekranı açık ve dokunulmadan kalınca yapılır.'
    tail = f"(son görülme: {_ago(who[0]['last_seen'])})" if who else '(eşli bilgisayar yok)'
    return f'MP4 istasyonu: {old} iş bir günden uzun süredir bilgisayarı bekliyor {tail}: Ayarlar → Kurallar ve kurulum → MP4 istasyonu.'


def tailscale_ip():
    """Tailscale açıksa bu cihazın 100.x adresi (paket gönderilmez; yalnız yönlendirme sorulur)."""
    import ipaddress
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(('100.100.100.100', 53))
            ip = probe.getsockname()[0]
        except OSError:
            return ''
    try:
        return ip if ipaddress.ip_address(ip) in ipaddress.ip_network('100.64.0.0/10') else ''
    except ValueError:
        return ''
