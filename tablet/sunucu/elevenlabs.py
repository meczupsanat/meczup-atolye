"""S26-b: ElevenLabs insan dışı efekt (foley, whoosh, kapı) — yalnız sahip aboneliği aldıysa.

- Anahtar şifreli kasada (``platform_credentials``); telefona ve depoya gitmez.
- Kredi freni (Suno kuralıyla aynı, 4 Aralık): aylık kredinin %80'inde durur ve sorar; sahip "bu ay devam"
  derse o ay sürer. Krediyi aşacak iş hiç başlamaz (ek ücret çıkmasın).
- Efekt: ``POST /v1/sound-generation`` (süre verilince saniye başı 40 kredi); çıktı PCM 24 kHz → WAV.
"""
import json
import re
import struct
import time
import urllib.error
import urllib.request

API = 'https://api.elevenlabs.io'
CREDITS_PER_SECOND = 40
BRAKE = 0.80
STARTER_NOTE = 'ElevenLabs Starter ~6 $/ay: 30.000 kredi (≈12 dk efekt), ticari lisans; Free plan ticari değil.'


class NeedsKey(Exception):
    pass


class Brake(Exception):
    pass


def _store(data_dir):
    from platform_credentials import PlatformCredentialFile
    return PlatformCredentialFile(data_dir, 'elevenlabs')


def key(data_dir):
    if data_dir is None:
        return ''
    try:
        record = _store(data_dir).read()
    except (ValueError, OSError):
        return ''
    return str((record or {}).get('api_key') or '')


def _request(path, api_key, body=None, timeout=60, raw=False):
    request = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'xi-api-key': api_key, 'Content-Type': 'application/json',
                                              'Accept': 'audio/*' if raw else 'application/json'},
                                     method='POST' if body is not None else 'GET')
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(64 * 1024 * 1024)
    return data if raw else json.loads(data.decode('utf-8'))


def subscription(api_key, requester=None):
    data = (requester or _request)('/v1/user/subscription', api_key)
    used, limit = int(data.get('character_count') or 0), int(data.get('character_limit') or 0)
    return {'used': used, 'limit': limit, 'tier': str(data.get('tier') or ''),
            'ratio': (used / limit) if limit else 1.0}


def connect(data_dir, api_key, requester=None):
    api_key = str(api_key or '').strip()
    if not re.fullmatch(r'[A-Za-z0-9_\-]{20,200}', api_key):
        raise ValueError('ElevenLabs API anahtarı geçersiz görünüyor.')
    try:
        info = subscription(api_key, requester)
    except urllib.error.HTTPError as exc:
        raise ValueError(f'ElevenLabs anahtarı doğrulanamadı (HTTP {exc.code}).') from None
    except OSError:
        raise ValueError('ElevenLabs’e ulaşılamadı; bağlantıyı denetle.') from None
    _store(data_dir).save({'api_key': api_key, 'saved': time.time()})
    return info


def forget(data_dir):
    try:
        _store(data_dir).path.unlink(missing_ok=True)
    except OSError:
        pass
    return {'ok': True}


def _wav(pcm, rate=24000):
    head = b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, rate, rate * 2, 2, 16)
    return head + b'data' + struct.pack('<I', len(pcm)) + pcm


def sound_effect(data_dir, text, seconds, *, allow_over_brake=False, requester=None):
    """Efekt WAV'ı (24 kHz mono). Anahtar yoksa NeedsKey; fren/kredi yetmezse Brake."""
    api_key = key(data_dir)
    if not api_key:
        raise NeedsKey('ElevenLabs bağlı değil.')
    seconds = max(0.5, min(30.0, float(seconds or 2.0)))
    info = subscription(api_key, requester)
    need = int(seconds * CREDITS_PER_SECOND + 0.999)
    if info['limit'] and info['used'] + need > info['limit']:
        raise Brake(f"ElevenLabs aylık kredisi bu efekte yetmiyor ({info['used']}/{info['limit']}); ek ücret çıkmasın diye durdum.")
    if info['ratio'] >= BRAKE and not allow_over_brake:
        raise Brake(f"ElevenLabs aylık kredisinin %{int(info['ratio'] * 100)}’i kullanıldı; %80 freninde durdum.")
    pcm = (requester or _request)('/v1/sound-generation?output_format=pcm_24000', api_key,
                                  {'text': str(text)[:450], 'duration_seconds': round(seconds, 1),
                                   'prompt_influence': 0.5}, 120, True)
    if not pcm or len(pcm) < 200:
        raise RuntimeError('ElevenLabs boş ses döndürdü.')
    return _wav(bytes(pcm)), need
