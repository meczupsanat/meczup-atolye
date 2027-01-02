"""Save an explicitly requested Lyria clip to the local work."""
import base64
import binascii
import json
import hashlib
import hmac
import os
import re
import shutil
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

import company_ops
import model_usage
import workspace_tools as studio
import room_files
import durable_files


MODEL = 'lyria-3-clip-preview'
ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/interactions'
RESPONSE_LIMIT = 12 * 1024 * 1024
RUNNING = threading.Lock()
PRICE_SOURCE = 'https://aistudio.google.com/docs/pricing#lyria-3'
PRICE_CHECKED = '2026-11-14'


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS music_requests (
        id TEXT PRIMARY KEY, work TEXT NOT NULL, name TEXT NOT NULL, prompt TEXT NOT NULL,
        model TEXT NOT NULL, estimate INTEGER, source TEXT NOT NULL, checked TEXT NOT NULL,
        state TEXT NOT NULL, asset TEXT NOT NULL UNIQUE, usage TEXT,
        error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, approved TEXT
    )""")
    db.execute("""UPDATE music_requests SET state='Belirsiz',
        error='Sunucu üretim sırasında kapandı. Sağlayıcıya yeniden istek gönderilmedi.'
        WHERE state='Çalışıyor'""")


def signature(row, secret):
    values = [row[key] for key in ('id', 'work', 'name', 'prompt', 'model', 'estimate', 'source', 'checked')]
    return hmac.new(secret.encode(), json.dumps(values, ensure_ascii=False).encode(), hashlib.sha256).hexdigest()


def parameters(data):
    work = studio.field(data, 'work', 32)
    prompt = studio.field(data, 'prompt', 3500)
    name = studio.field(data, 'name', 150)
    if not name.lower().endswith('.mp3'):
        name += '.mp3'
    if '/' in name or chr(92) in name or any(ord(char) < 32 for char in name):
        raise ValueError('Dosya adını kontrol et.')
    return work, name, prompt


def preview(db, data, secret):
    work, name, prompt = parameters(data)
    studio.scope(db, {'work': work, 'room': 'Müzisyen'})
    identity, asset = studio.identifier(), studio.identifier()
    db.execute("""INSERT INTO music_requests
        (id,work,name,prompt,model,estimate,source,checked,state,asset,created)
        VALUES (?,?,?,?,?,?,?,?,'Önizlendi',?,?)""",
        (identity, work, name, prompt, MODEL, model_usage.LYRIA_CLIP, PRICE_SOURCE, PRICE_CHECKED, asset, studio.stamp()))
    row = db.execute('SELECT * FROM music_requests WHERE id=?', (identity,)).fetchone()
    return {'request_id': identity, 'prompt': prompt, 'tool': 'Google Lyria', 'model': MODEL,
            'seconds': 30, 'estimate': row['estimate'], 'currency': 'USD',
            'source': row['source'], 'checked': row['checked'], 'approval': signature(row, secret)}


def request_row(db, identity):
    if not re.fullmatch(r'[a-f0-9]{32}', identity):
        raise ValueError('Geçerli bir üretim isteği seç.')
    row = db.execute('SELECT * FROM music_requests WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Müzik isteği bulunamadı.')
    return row


def status(db, root, identity):
    row = request_row(db, identity)
    asset = db.execute('SELECT 1 FROM assets WHERE id=?', (row['asset'],)).fetchone()
    return {key: row[key] for key in ('id', 'work', 'name', 'model', 'state', 'error', 'created')} | {
        'asset': row['asset'] if asset else None,
        'recoverable': row['state'] != 'Çalışıyor' and (root / row['asset']).is_file(),
    }


def listing(db, root, work=None):
    rows = db.execute('SELECT id FROM music_requests WHERE work=? ORDER BY created DESC LIMIT 30', (work,)) if work else db.execute(
        "SELECT id FROM music_requests WHERE state!='Önizlendi' AND (state!='Tamamlandı' OR error!='') ORDER BY created DESC LIMIT 30")
    return [status(db, root, row['id']) for row in rows.fetchall()]


def bildir(db, root):
    """ADR-063: sonucu gelmeyen müzik isteğini Meczup sohbette söyler (istek başına bir kez, 0 token). Diske inmiş olan kendiliğinden kaydedilir."""
    import chain_voice
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec='microseconds')
    for row in db.execute("SELECT id,name,state,error,asset FROM music_requests WHERE state IN ('Belirsiz','Başlatılamadı') AND created>=?", (since,)).fetchall():
        if (root / row['asset']).is_file():
            continue
        name = row['name'].removesuffix('.mp3')
        if row['state'] == 'Belirsiz':
            text = (f'“{name}” müziği gelmedi: {row["error"].rstrip(".")}. Kendim yeniden istemedim, ücreti yazılmış olabilir; '
                    'yeniden istemeden önce Google hesabındaki kullanıma bak.')
        else:
            text = f'“{name}” müziğini başlatamadım: {row["error"].rstrip(".")}. Ücret yazılmadı.'
        chain_voice.post(db, 'muzik:' + row['id'] + row['state'], text)


def recover(database, root, identity):
    with database() as db:
        row = dict(request_row(db, identity))
    if row['state'] in ('Önizlendi', 'Çalışıyor'):
        raise ValueError('Bu istek henüz kurtarmaya hazır değil.')
    target = root / row['asset']
    size = target.stat().st_size
    with target.open('rb') as stream:
        header = stream.read(3)
    if not 0 < size <= RESPONSE_LIMIT or not valid_audio(header):
        raise ValueError('Kaydedilmiş geçerli bir MP3 bulunamadı. Sağlayıcı kullanımını kontrol et.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        studio.work_row(db, row['work'])
        existing = db.execute('SELECT * FROM assets WHERE id=?', (row['asset'],)).fetchone()
        if existing and (existing['work'], existing['name'], existing['size'], existing['url']) != (row['work'], row['name'], size, None):
            raise ValueError('Çıktı kaydıyla dosya eşleşmiyor.')
        if not existing:
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                       (row['asset'], row['work'], row['name'], size, None, studio.stamp()))
            company_ops.event(db, row['work'], row['asset'], 'Lyria taslağı kaydedildi', row['name'])
        db.execute("UPDATE music_requests SET state='Tamamlandı',error='' WHERE id=?", (identity,))
        db.execute("""UPDATE model_usage SET state='Tamamlandı',micros=?,note=?
            WHERE id=? AND state IN ('Çalışıyor','Belirsiz')""",
            (row['estimate'], 'Yayımlanan tarifeden tahmin; sağlayıcı harcamasıyla mutabakat yapılmadı.', row['usage']))
    try:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            old, _ = room_files.organize(db, root, {'work': row['work'], 'asset': row['asset'],
                'room': 'Müzisyen', 'agent': '', 'category': 'Taslaklar'})
        if old:
            old.unlink(missing_ok=True)
    except (OSError, sqlite3.Error, ValueError) as exc:
        with database() as db:
            db.execute('UPDATE music_requests SET error=? WHERE id=?',
                       ('Dosya kaydedildi; oda dosyalaması bekliyor: ' + str(exc)[:500], identity))
    with database() as db:
        return status(db, root, identity)


def recover_all(database, root):
    with database() as db:
        ids = [row['id'] for row in db.execute("SELECT id FROM music_requests WHERE state NOT IN ('Önizlendi','Çalışıyor')")]
    for identity in ids:
        try:
            with database() as db:
                row = request_row(db, identity)
            if (root / row['asset']).is_file() and (row['state'] != 'Tamamlandı' or row['error']):
                recover(database, root, identity)
        except (OSError, sqlite3.Error, ValueError):
            pass  # Keep the request and immutable output for explicit local recovery.


def valid_audio(audio):
    return audio.startswith(b'ID3') or (len(audio) >= 2 and audio[0] == 255 and audio[1] & 224 == 224)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def render(key, prompt):
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps({'model': MODEL, 'input': prompt, 'store': False}).encode(),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': key})
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=150) as response:
            raw = response.read(RESPONSE_LIMIT + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'Lyria isteği kabul edilmedi (HTTP {exc.code}). Model erişimini ve kotayı kontrol et.') from None
    except OSError:
        raise RuntimeError('Lyria’dan yanıt alınamadı. Tekrar denemeden önce sağlayıcı kullanımını kontrol et.') from None
    try:
        if len(raw) > RESPONSE_LIMIT:
            raise ValueError()
        result = json.loads(raw)
        outputs = result.get('outputs', [])
        for step in result.get('steps', []):
            if step.get('type') == 'model_output':
                outputs = [*outputs, *step.get('content', [])]
        audio = next(part['data'] for part in outputs if part.get('type') == 'audio'
                     and part.get('mime_type') in ('audio/mpeg', 'audio/mp3'))
        audio = base64.b64decode(audio, validate=True)
        if not audio or not valid_audio(audio):
            raise ValueError()
        return audio
    except (ValueError, binascii.Error, StopIteration, KeyError, AttributeError, TypeError):
        raise RuntimeError('Lyria geçerli bir MP3 döndürmedi. Kullanım durumunu sağlayıcıdan kontrol et.') from None


def generate(database, root, data, key, secret):
    if data.get('consent') is not True:
        raise ValueError('Lyria’ya gönderilecek metni onayla.')
    work, name, prompt = parameters(data)
    identity = studio.field(data, 'request_id', 32)
    with database() as db:
        row = dict(request_row(db, identity))
        if (work, name, prompt) != (row['work'], row['name'], row['prompt']) or not hmac.compare_digest(
                studio.field(data, 'approval', 64), signature(row, secret)):
            raise ValueError('Üretim içeriği veya onayı değişti. Yeniden önizle.')
        if row['state'] != 'Önizlendi':
            return status(db, root, identity)
    if not key:
        raise ValueError('Önce Gemini API anahtarını bağla.')
    root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < RESPONSE_LIMIT * 2 + 8 * 1024 * 1024:
        raise ValueError('Üretim çıktısı için yeterli boş alan yok.')
    if not RUNNING.acquire(blocking=False):
        with database() as db:
            if request_row(db, identity)['state'] != 'Önizlendi':
                return status(db, root, identity)
        raise ValueError('Bir Lyria isteği zaten çalışıyor. Mevcut isteğin durumunu kontrol et.')
    try:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            if request_row(db, identity)['state'] != 'Önizlendi':
                return status(db, root, identity)
            studio.scope(db, {'work': work, 'room': 'Müzisyen'})
            if row['model'] != MODEL or row['estimate'] != model_usage.LYRIA_CLIP:
                raise ValueError('Model veya tarife değişti. Yeniden önizle.')
            db.execute("UPDATE music_requests SET state='Çalışıyor',approved=? WHERE id=?", (studio.stamp(), identity))
        target = root / row['asset']
        temporary = root / ('.' + row['asset'] + '.part')
        called = False
        try:
            with model_usage.reserve(database, work, identity, 'Müzik taslağı', row['model'], row['estimate']) as usage:
                with database() as db:
                    db.execute('UPDATE music_requests SET usage=? WHERE id=?', (usage, identity))
                called = True
                audio = render(key, prompt)
                if not valid_audio(audio) or not 0 < len(audio) <= RESPONSE_LIMIT:
                    raise RuntimeError('Lyria geçerli bir MP3 döndürmedi.')
                with temporary.open('xb') as handle:
                    handle.write(audio)
                    handle.flush()
                    os.fsync(handle.fileno())
                temporary.replace(target)
                durable_files.sync_parent(target)
            with database() as db:
                db.execute("UPDATE music_requests SET state='Kayıt bekliyor' WHERE id=?", (identity,))
            return recover(database, root, identity)
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as exc:
            with database() as db:
                db.execute('UPDATE music_requests SET state=?,error=? WHERE id=?',
                           ('Kayıt bekliyor' if target.is_file() else 'Belirsiz' if called else 'Başlatılamadı', str(exc)[:1000], identity))
                bildir(db, root)
                return status(db, root, identity)
        finally:
            temporary.unlink(missing_ok=True)
    finally:
        RUNNING.release()
