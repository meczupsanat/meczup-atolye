"""Save an explicitly requested Lyria clip to the local work."""
import base64
import binascii
import json
import sqlite3
import threading
import urllib.error
import urllib.request

import company_ops
import model_usage
import workspace_tools as studio


MODEL = 'lyria-3-clip-preview'
ENDPOINT = 'https://generativelanguage.googleapis.com/v1beta/interactions'
RESPONSE_LIMIT = 12 * 1024 * 1024
RUNNING = threading.Lock()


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
        if not audio or not (audio.startswith(b'ID3') or (len(audio) >= 2 and audio[0] == 255 and audio[1] & 224 == 224)):
            raise ValueError()
        return audio
    except (ValueError, binascii.Error, StopIteration, KeyError, AttributeError, TypeError):
        raise RuntimeError('Lyria geçerli bir MP3 döndürmedi. Kullanım durumunu sağlayıcıdan kontrol et.') from None


def generate(database, root, data, key):
    if data.get('consent') is not True:
        raise ValueError('Lyria’ya gönderilecek metni onayla.')
    if not key:
        raise ValueError('Önce Gemini API anahtarını bağla.')
    prompt = studio.field(data, 'prompt', 3500)
    name = studio.field(data, 'name', 150)
    if not name.lower().endswith('.mp3'):
        name += '.mp3'
    if '/' in name or chr(92) in name or any(ord(char) < 32 for char in name):
        raise ValueError('Dosya adını kontrol et.')
    with database() as db:
        work, _, _ = studio.scope(db, {**data, 'room': 'Müzisyen', 'agent': ''})
    if not RUNNING.acquire(blocking=False):
        raise ValueError('Bir Lyria isteği zaten çalışıyor.')
    try:
        with model_usage.reserve(database, work, '', 'Müzik taslağı', MODEL, model_usage.LYRIA_CLIP) as identity:
            audio = render(key, prompt)
            model_usage.finish(database, identity, model_usage.LYRIA_CLIP)
        asset = studio.identifier()
        root.mkdir(parents=True, exist_ok=True)
        target = root / asset
        try:
            with target.open('xb') as handle:
                handle.write(audio)
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                studio.scope(db, {'work': work, 'room': 'Müzisyen'})
                db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                           (asset, work, name, len(audio), None, studio.stamp()))
                company_ops.event(db, work, asset, 'Lyria taslağı kaydedildi', name)
        except (OSError, sqlite3.Error, ValueError):
            target.unlink(missing_ok=True)
            raise
        return {'id': asset, 'name': name}
    finally:
        RUNNING.release()
