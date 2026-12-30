"""GEL-025 (K11): Global Language Strategy & Conversational Dubbing Audio Studio.

S11 (SON_HAL 6z, kullanıcı kararı): dublaj **proje (eser) başına seçilebilir ayar**. Varsayılan: İz ve Gölge açık;
Eşik ve Ses ve Yankı (ve diğer eserler) kapalı. Sahibin seçimi tek dokunuşla değişir ve varsayılana döner.
Dublaj ve Atölye'nin bütün TTS çağrıları model kullanım defterine (``model_usage``) yazılır (6t gözlem a):
bütçe/%99 ücretsiz fren önceden denetlenir, 404/429 alan istek 0 $ "işlenmedi" olarak kapanır.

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
import re
import urllib.error
import urllib.request
import wave

import math
import unicodedata

import model_catalog
import model_usage
import room_files
import workspace_tools as studio

# S27: TTS modeli canlı listeden (``model_catalog.chain('tts')``: en yeni kararlı Flash TTS, kota/yokluk
# hâlinde Flash-Lite TTS). Kapanan ``gemini-2.5-flash-preview-tts`` (17 Kasım 2026) kaldırıldı.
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
      CREATE TABLE IF NOT EXISTS work_dubbing(
        work TEXT PRIMARY KEY, enabled INTEGER NOT NULL, updated TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS ses_kimligi(
        scope TEXT NOT NULL, language TEXT NOT NULL, voice TEXT NOT NULL, work TEXT NOT NULL, dub TEXT NOT NULL,
        created TEXT NOT NULL, PRIMARY KEY(scope, language));
    ''')
    if 'model' not in {r[1] for r in db.execute('PRAGMA table_info(episode_dubs)')}:
        db.execute("ALTER TABLE episode_dubs ADD COLUMN model TEXT NOT NULL DEFAULT ''")


# ------------------------------------------------------------------ S11: proje başına dublaj ayarı

def _folded(value):
    value = str(value or '').casefold().replace('ı', 'i')
    return ''.join(c for c in unicodedata.normalize('NFKD', value) if not unicodedata.combining(c))


def _series(db, work):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
        return ''
    row = db.execute('SELECT series FROM project_profiles WHERE work=?', (work,)).fetchone()
    return (row['series'] if row else '') or ''


def default_for(db, work_row):
    """Varsayılan: yalnız İz ve Gölge'de açık (kullanıcı kararı). Döner: (açık mı, gerekçe)."""
    text = _folded(f"{work_row.get('title') or ''} {_series(db, work_row['id'])}")
    if re.search(r'\biz ve golge', text):  # L17: sözcük başından; "Deniz ve Gölge", "Kesik" bu serilerden sayılmaz
        return True, 'İz ve Gölge: dublaj varsayılan olarak açık.'
    if re.search(r'\bses ve yanki|\besik\b', text):
        return False, 'Ses ve Yankı / Eşik: özgün Türkçe ses korunur, dublaj varsayılan olarak kapalı (TR + EN altyazı).'
    return False, 'Dublaj yalnız İz ve Gölge’de varsayılan olarak açık; bu eserde kapalı.'


def setting(db, work):
    w_row = dict(studio.work_row(db, work))
    default, reason = default_for(db, w_row)
    row = db.execute('SELECT enabled,updated FROM work_dubbing WHERE work=?', (work,)).fetchone() \
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='work_dubbing'").fetchone() else None
    enabled = bool(row['enabled']) if row else default
    origin = 'sahip' if row else 'varsayılan'
    line = ('Dublaj ' + ('açık' if enabled else 'kapalı') + ' · '
            + ('senin seçimin (varsayılan: ' + ('açık' if default else 'kapalı') + ')' if row else 'varsayılan'))
    return {'work': work, 'enabled': enabled, 'default': default, 'origin': origin, 'reason': reason, 'line': line,
            'updated': row['updated'] if row else ''}


def set_setting(db, work, enabled):
    if type(enabled) is not bool:
        raise ValueError('Dublaj ayarını aç ya da kapat.')
    current = setting(db, work)
    if enabled == current['default']:
        db.execute('DELETE FROM work_dubbing WHERE work=?', (work,))  # varsayılana dönüş
    else:
        db.execute('INSERT INTO work_dubbing VALUES(?,?,?) ON CONFLICT(work) DO UPDATE SET enabled=excluded.enabled,'
                   'updated=excluded.updated', (work, int(enabled), studio.stamp()))
    result = setting(db, work)
    result['notice'] = ('Bu eserde dublaj ' + ('açıldı' if enabled else 'kapandı')
                        + ('; varsayılana döndü.' if result['origin'] == 'varsayılan' else '.'))
    return result


def recommended_strategy(db, work):
    """K11 stratejisi S11 ayarından: dublaj açıksa dublaj + altyazı, kapalıysa yalnız altyazı."""
    if setting(db, work)['enabled']:
        return {
            'strategy': 'dub_and_subtitle',
            'label': 'Çok Dilli Dublaj + Altyazı (Global Konuşma/Analiz)',
            'reason': 'Bu eserde dublaj açık: yabancı dil seslendirme (dublaj) + çok dilli altyazı.',
        }
    return {
        'strategy': 'subtitle_only',
        'label': 'Saf Özgün Ses/Görsel + Çok Dilli Altyazı (Şiir/Şarkı)',
        'reason': 'Bu eserde dublaj kapalı: özgün Türkçe ses ve görseldeki dize korunur; anlam özenli altyazıyla taşınır.',
    }


# ------------------------------------------------------------------ GEL-026-C4: onaylı ses kimliği

def identity_scope(db, work):
    """Ses kimliğinin kapsamı: eserin serisi (aynı seride bütün bölümler) yoksa eserin kendisi."""
    import agent_skills
    series = agent_skills.series_of(db, work)
    return ('seri:' + _folded(series)) if series else ('eser:' + work)


def identity(db, work, language):
    """Onaylı ses kimliği (ses adı) ya da ''."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='ses_kimligi'").fetchone():
        return ''
    row = db.execute('SELECT voice FROM ses_kimligi WHERE scope=? AND language=?',
                     (identity_scope(db, work), str(language or '')[:2].lower())).fetchone()
    return row['voice'] if row else ''


def freeze_identity(db, work):
    """Eserin işi onaylanınca her dilin son dublaj sesi kimlik olur (kapsamda kimlik yoksa; 0 token).
    Döner: [(dil, ses)] yeni kilitlenenler."""
    initialize(db)
    scope = identity_scope(db, work)
    out = []
    for row in db.execute("SELECT language, voice_name, id FROM episode_dubs WHERE work=? AND state='ready' "
                          "ORDER BY created DESC", (work,)).fetchall():
        lang = str(row['language'])[:2].lower()
        if any(lang == o[0] for o in out):
            continue
        if db.execute('INSERT OR IGNORE INTO ses_kimligi VALUES(?,?,?,?,?,?)',
                      (scope, lang, row['voice_name'], work, row['id'], studio.stamp())).rowcount:
            out.append((lang, row['voice_name']))
    return out


def identities(db, work):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='ses_kimligi'").fetchone():
        return {}
    return {r['language']: r['voice'] for r in db.execute('SELECT language, voice FROM ses_kimligi WHERE scope=?',
                                                         (identity_scope(db, work),))}


def _pcm_to_wav_bytes(pcm_bytes, sample_rate=24000, channels=1, sampwidth=2):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    duration_ms = int((len(pcm_bytes) / max(1, channels * sampwidth * sample_rate)) * 1000)
    return buf.getvalue(), duration_ms


def _gemini_tts_request(api_key, text, voice_name, model='', style=''):
    """Tek TTS çağrısı. 3.8 TTS şeması: sürekli üslup (fısıltı vb.) ``speech_metadata.style``'da, anlık
    olaylar (<breath>, <sigh>, <laugh>, <cough>, <short pause>) metnin içinde; çıktı RIFF başlıklı WAV."""
    model = model or model_catalog.pick('tts')
    url = f'{GEMINI_API_BASE}/{model}:generateContent'
    part = {'text': text}
    if style:
        part['speech_metadata'] = {'style': style[:300]}
    payload = {
        'contents': [{'parts': [part]}],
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


AUDIO_TOKENS_PER_SECOND = 32  # Gemini ses tokenı (saniye başına)
SPEECH_CHARS_PER_SECOND = 12  # üst maliyet tahmini için temkinli konuşma hızı


def tts_tokens(text, duration_ms=None):
    """(girdi, çıktı) token tahmini. Süre biliniyorsa çıktı gerçek süreden, yoksa metinden ×1,5 temkinle."""
    tokens_in = max(1, math.ceil(len(str(text or '')) / 4))
    seconds = (duration_ms / 1000) if duration_ms else len(str(text or '')) / SPEECH_CHARS_PER_SECOND * 1.5
    return tokens_in, max(1, math.ceil(seconds * AUDIO_TOKENS_PER_SECOND))


def synthesize(api_key, text, voice_name, style='', *, requester=None, database=None, work='', purpose='Dublaj (TTS)'):
    """S27: TTS rol zinciri. Model yok (404) ya da ücretsiz kota/hız (429) → sıradaki TTS modeli.
    S11 / 6t-a: ``database`` verilirse her deneme model defterine yazılır (bütçe ve %99 ücretsiz fren önceden).
    Döner: (wav, süre_ms, kullanılan_model)."""
    requester = requester or _gemini_tts_request
    last = None
    for model in model_catalog.chain('tts')[:3]:
        if database is None:
            try:
                wav, duration = requester(api_key, text, voice_name, model=model, style=style)
                return wav, duration, model
            except urllib.error.HTTPError as exc:
                if exc.code not in (404, 429):
                    raise RuntimeError(f'Gemini ses üretimi HTTP {exc.code}.') from None
                last = exc.code
            continue
        maximum = model_usage.estimate(model, *tts_tokens(text))
        with model_usage.reserve(database, work, 'tts', purpose, model, maximum) as identity:
            try:
                wav, duration = requester(api_key, text, voice_name, model=model, style=style)
            except urllib.error.HTTPError as exc:
                if exc.code not in (404, 429):
                    raise RuntimeError(f'Gemini ses üretimi HTTP {exc.code}.') from None
                last = exc.code
                model_usage.finish(database, identity, 0, note=f'İstek işlenmedi (HTTP {exc.code}); sıradaki TTS modeli.')
                continue
            tokens_in, tokens_out = tts_tokens(text, duration)
            model_usage.finish(database, identity, model_usage.estimate(model, tokens_in, tokens_out),
                               tokens_in, tokens_out, note=f'TTS · {round(duration / 1000, 1)} sn ses (tahmini token).')
            return wav, duration, model
    raise RuntimeError('Gemini ses üretimi: TTS modelleri yanıt vermedi'
                       + (' (kota/hız sınırı).' if last == 429 else ' (model yok).'))


def generate_dub_track(database, root, data, *, api_key='', tts_requester=None):
    """Yabancı dil dublaj WAV'ı üretir ve eserin sürümlü dosyası olarak saklar. S11: yalnız dublajı açık eserde;
    model çağrısı veritabanı işlemi dışında ve model defterine yazılarak."""
    work = studio.field(data, 'work', 32)
    language = studio.field(data, 'language', 12).lower()
    if len(language) < 2:
        raise ValueError('Hedef dil kodunu gir (ör. en, de, es, ar).')
    script = studio.field(data, 'text', 12000)
    voice = studio.field(data, 'voice_name', 40, False) or DEFAULT_VOICES.get(language[:2], 'Orus')
    with database() as db:
        state = setting(db, work)
        locked = identity(db, work, language)  # GEL-026-C4: onaylı ses kimliği korunur
    if locked:
        voice = locked
    if not state['enabled']:
        raise ValueError('Bu eserde dublaj kapalı (proje ayarı: ' + state['line'] + '). '
                         'Açmak istersen “Dil ve dublaj” bölümündeki “Dublajı aç”.')
    if not api_key and tts_requester is None:
        raise ValueError('Dublaj ses üretimi için Gemini bağlantısını etkinleştir (veya hazır dublaj WAV dosyasını yükle).')

    used_model = ''
    if tts_requester is not None:
        wav_bytes, duration_ms = tts_requester(script, language, voice)
    else:
        wav_bytes, duration_ms, used_model = synthesize(api_key, script, voice, database=database, work=work,
                                                        purpose=f'Dublaj ({language})')
    if not wav_bytes or len(wav_bytes) < 44:
        raise RuntimeError('Üretilen dublaj ses dosyası geçersiz.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        out = _save_dub(db, root, work, language, script, voice, wav_bytes, duration_ms, used_model)
    out['ses_kimligi'] = locked
    out['notice'] = (f'Dublaj üretildi; onaylı ses kimliği korundu: {locked}.' if locked else
                     f'Dublaj üretildi ({voice}); iş onaylanınca bu ses bu dilin kimliği olur.')
    return out


def _save_dub(db, root, work, language, script, voice, wav_bytes, duration_ms, used_model):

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
        'INSERT INTO episode_dubs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
        (dub_id, work, language, 'dub_and_subtitle', script[:6000], voice,
         'gemini_tts', asset_id, duration_ms, 'ready', '', now_iso, now_iso, used_model),
    )
    return {
        **dict(db.execute('SELECT * FROM episode_dubs WHERE id=?', (dub_id,)).fetchone()),
        'asset_name': fname,
        'sha256': hashlib.sha256(wav_bytes).hexdigest(),
    }


def listing(db, work):
    studio.work_row(db, work)
    rows = [dict(r) for r in db.execute(
        'SELECT * FROM episode_dubs WHERE work=? ORDER BY created DESC LIMIT 40', (work,)
    )]
    return {
        'work': work,
        'setting': setting(db, work),
        'recommended': recommended_strategy(db, work),
        'dubs': rows,
        'ses_kimligi': identities(db, work),
    }
