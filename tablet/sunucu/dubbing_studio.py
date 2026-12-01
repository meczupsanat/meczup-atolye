"""GEL-025 (K11): Global Language Strategy & Conversational Dubbing Audio Studio.

Implements the owner's K11 global strategy cleanly:
- Poetry / Song works (Eşik / Ses ve Yankı): original Turkish voice & pure Turkish
  visual typography stay intact; global reach via carefully translated multilingual
  subtitles, titles, and descriptions (`strategy='subtitle_only'`). YouTube's
  mechanical auto-dubbing is NOT used for poetic works.
- Conversational / Analysis works (İz ve Gölge): global revenue strategy adds
  natural foreign-language dubbing tracks (`strategy='dub_and_subtitle'`) generated
  from Writing Room's approved translated script using Gemini Audio/TTS (producing
  real 16-bit PCM WAV saved as a versioned work asset) or manual audio import.
"""
from base64 import b64decode
import hashlib
import io
import json
import urllib.error
import urllib.request
import wave

import room_files
import workspace_tools as studio

GEMINI_TTS_MODEL = 'gemini-2.5-flash-preview-tts'
GEMINI_API_BASE = 'https://generativelanguage.googleapis.com/v1beta/models'
DEFAULT_VOICES = {
    'en': 'Orus',
    'de': 'Charon',
    'es': 'Puck',
    'fr': 'Aoede',
    'ar': 'Fenrir',
    'tr': 'Orus',
}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS episode_dubs(
        id TEXT PRIMARY KEY,
        work TEXT NOT NULL,
        language TEXT NOT NULL,
        strategy TEXT NOT NULL,
        source_text TEXT NOT NULL,
        voice_name TEXT NOT NULL DEFAULT 'Orus',
        provider TEXT NOT NULL DEFAULT 'gemini_tts',
        asset_id TEXT NOT NULL DEFAULT '',
        duration_ms INTEGER NOT NULL DEFAULT 0,
        state TEXT NOT NULL DEFAULT 'ready',
        error TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL
      );
      CREATE INDEX IF NOT EXISTS episode_dubs_work ON episode_dubs(work, created DESC);
    ''')


def recommended_strategy(work_row):
    """Return K11 recommended global strategy based on work type/title."""
    blob = f"{(work_row.get('title') or '')} {(work_row.get('kind') or '')}".lower().replace('i\u0307', 'i')
    if any(k in blob for k in ('iz ve gölge', 'iz ve golge', 'sohbet', 'analiz', 'belgesel', 'podcast', 'anlatı', 'bölüm')):
        return {
            'strategy': 'dub_and_subtitle',
            'label': 'Çok Dilli Dublaj + Altyazı (Global Konuşma/Analiz)',
            'reason': 'K11: İz ve Gölge gibi uzun sohbet/analiz içeriklerinde yabancı dil seslendirme (dublaj) global izlenmeyi ve geliri artırır.',
        }
    return {
        'strategy': 'subtitle_only',
        'label': 'Saf Özgün Ses/Görsel + Çok Dilli Altyazı (Şiir/Şarkı)',
        'reason': 'K11: Eşik/Ses ve Yankı gibi şiir ve şarkı işlerinde özgün Türkçe ses ve görseldeki saf Türkçe dize korunur; anlam özenli altyazıyla taşınır.',
    }


def _pcm_to_wav_bytes(pcm_bytes, sample_rate=24000, channels=1, sampwidth=2):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    duration_ms = int((len(pcm_bytes) / max(1, channels * sampwidth * sample_rate)) * 1000)
    return buf.getvalue(), duration_ms


def _gemini_tts_request(api_key, text, voice_name, model=GEMINI_TTS_MODEL):
    url = f'{GEMINI_API_BASE}/{model}:generateContent'
    payload = {
        'contents': [{'parts': [{'text': text}]}],
        'generationConfig': {
            'responseModalities': ['AUDIO'],
            'speechConfig': {
                'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice_name}}
            },
        },
    }
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'x-goog-api-key': api_key},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read(16 * 1024 * 1024).decode('utf-8'))
    parts = (((data.get('candidates') or [{}])[0]).get('content') or {}).get('parts') or []
    for p in parts:
        inline = p.get('inlineData') or {}
        if inline.get('data'):
            raw = b64decode(inline['data'])
            mime = str(inline.get('mimeType') or '')
            if raw[:4] == b'RIFF':
                with wave.open(io.BytesIO(raw), 'rb') as wf:
                    dur = int((wf.getnframes() / max(1, wf.getframerate())) * 1000)
                return raw, dur
            return _pcm_to_wav_bytes(raw, sample_rate=24000)
    raise RuntimeError('Gemini ses üretimi geçerli ses verisi döndürmedi.')


def generate_dub_track(db, root, data, *, api_key='', tts_requester=None):
    """Generate a foreign-language WAV dubbing track and archive it as a versioned work asset."""
    work = studio.field(data, 'work', 32)
    w_row = dict(studio.work_row(db, work))
    language = studio.field(data, 'language', 12).lower()
    if len(language) < 2:
        raise ValueError('Hedef dil kodunu gir (ör. en, de, es, ar).')
    script = studio.field(data, 'text', 12000)
    voice = studio.field(data, 'voice_name', 40, False) or DEFAULT_VOICES.get(language[:2], 'Orus')
    force_poetic = bool(data.get('allow_for_poetry'))

    rec = recommended_strategy(w_row)
    if rec['strategy'] == 'subtitle_only' and not force_poetic:
        raise ValueError(
            'K11 Kuralı: Bu eser şiir/şarkı olarak algılandı; özgün Türkçe ses ve çok dilli altyazı önerilir. '
            'Yine de dublaj üretmek istiyorsan açık onay kutusunu işaretle.'
        )

    if not api_key and tts_requester is None:
        raise ValueError('Dublaj ses üretimi için Gemini bağlantısını etkinleştir (veya hazır dublaj WAV dosyasını yükle).')

    wav_bytes, duration_ms = (
        tts_requester(script, language, voice)
        if tts_requester is not None
        else _gemini_tts_request(api_key, script, voice)
    )
    if not wav_bytes or len(wav_bytes) < 44:
        raise RuntimeError('Üretilen dublaj ses dosyası geçersiz.')

    asset_id = studio.identifier()
    root.mkdir(parents=True, exist_ok=True)
    (root / asset_id).write_bytes(wav_bytes)
    fname = f'Dublaj-{language}-{voice}.wav'
    now_iso = studio.stamp()
    db.execute(
        'INSERT INTO assets VALUES(?,?,?,?,?,?)',
        (asset_id, work, fname, len(wav_bytes), None, now_iso),
    )
    try:
        room_files.promote_delivery(db, root, asset_id, 'Kurgu', 'Video Kurgucusu')
    except Exception:
        pass

    dub_id = studio.identifier()
    db.execute(
        'INSERT INTO episode_dubs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (dub_id, work, language, 'dub_and_subtitle', script[:6000], voice,
         'gemini_tts', asset_id, duration_ms, 'ready', '', now_iso, now_iso),
    )
    return {
        **dict(db.execute('SELECT * FROM episode_dubs WHERE id=?', (dub_id,)).fetchone()),
        'asset_name': fname,
        'sha256': hashlib.sha256(wav_bytes).hexdigest(),
    }


def listing(db, work):
    w_row = dict(studio.work_row(db, work))
    rows = [dict(r) for r in db.execute(
        'SELECT * FROM episode_dubs WHERE work=? ORDER BY created DESC LIMIT 40', (work,)
    )]
    return {
        'work': work,
        'recommended': recommended_strategy(w_row),
        'dubs': rows,
    }
