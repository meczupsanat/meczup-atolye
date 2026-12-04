"""S26-Suno (6v, 4 Aralık 2026 kullanıcı kararı): müziği Atölye Suno'da kendisi üretir.

- Bağlantı: Suno resmî MCP (``mcp_tools`` önayarı ``suno_official``), sahibin Suno hesabı ve kredisi.
- Yetenek haritası: Suno araç adlarını yayımlamadı; harita ``tools/list``'ten (ad + açıklama + şema) çıkarılır:
  üret, ses kaydından başla, uzat, cover, stem, bölüm değiştir, kredi, durum. Söz yazan araç hiç çağrılmaz.
  Bir yeteneğin zorunlu alanları eşlenemiyorsa o iş "Suno'da elle" görevine düşer (gerekçesiyle).
- Onay beklemez: aylık kredinin %80'inde durur ve sorar ("Bu ay devam et"); kalan krediyi aşan ya da ek ücret
  çıkaran iş her zaman onaya gelir. Kredi aracı yoksa Atölye kendi harcamasını sayar (varsayılan aylık 2.500, Pro).
- Sonuç: MCP'nin döndürdüğü ses (base64) ya da URL'den indirme (yalnız HTTPS, yalnız genel IP, yönlendirme
  başına yeniden denetim, boyut sınırı, ses imzası). Uzun işlerde durum aracıyla sorgu.
- Her otomatik adım tek dokunuşla geri alınır (üretilen dosyalar eserden kalkar; Suno kredisi geri gelmez).
- Ağ çağrıları veritabanı işlemi dışında yapılır.
"""
import json
import re
import time
from urllib.parse import urlsplit, urljoin

import workspace_tools as studio

PRESET = 'suno_official'
ROOM, AGENT = 'Müzisyen', 'Müzisyen'
BRAKE = 0.80
DEFAULT_MONTHLY = 2500          # Suno Pro: 2.500 kredi/ay (ticari hak Pro/Premier'de)
DEFAULT_COST = 10               # şarkı başına bilinen Suno bedeli; gerçek fark gözlenince güncellenir
MAX_DOWNLOAD = 60 * 1024 * 1024
MAX_CLIPS = 2
POLL_SECONDS = 12
POLL_ROUNDS = 12                # tek koşuda en çok ~2,5 dk; sonra bir sonraki tetikte sürer
POLL_GIVE_UP_HOURS = 6

CAPS = ('uret', 'kayittan', 'uzat', 'cover', 'stem', 'bolum', 'kredi', 'durum')
LABELS = {'uret': 'üret', 'kayittan': 'ses kaydından başla', 'uzat': 'uzat', 'cover': 'cover', 'stem': 'stem',
          'bolum': 'bölüm değiştir', 'kredi': 'kredi', 'durum': 'durum', 'ses': 'Suno Voices', 'sozyazar': 'söz yazar'}
JOB_CAPS = ('uret', 'kayittan', 'uzat', 'cover', 'stem', 'bolum')

# Sıra önemli: ilk eşleşen yetenek. Söz yazan araç ayrı tutulur ve hiç çağrılmaz (söz sahipten, birebir).
RULES = (
    ('sozyazar', r'(generate|write|create|make)[\s_-]*lyrics|lyrics?[\s_-]*(generat|writ|creat)|^lyrics?$'),
    ('kredi', r'credit|balance|quota|billing|subscription|usage|remaining'),
    ('stem', r'stem|separat|split[\s_-]*(vocal|track|instrument)|isolat'),
    ('bolum', r'replace[\s_-]*section|inpaint|section[\s_-]*(replace|edit)|edit[\s_-]*section|replace[\s_-]*part'),
    ('uzat', r'extend|continu'),
    ('cover', r'cover|remix|reimagin'),
    ('kayittan', r'upload|voice[\s_-]*memo|from[\s_-]*audio|audio[\s_-]*input|recording|hum|audio[\s_-]*prompt'),
    ('ses', r'persona|suno[\s_-]*voices?|voice[\s_-]*(id|model|clone)'),
    ('durum', r'status|^get[\s_-]*(song|clip|track|generation|task)|feed|poll|retriev|fetch[\s_-]*(song|clip)|^get$'),
    ('uret', r'(generat|creat|make|compos)\w*[\s_-]*(a[\s_-]*)?(song|music|track)|^(song|music)[\s_-]*(generat|creat)|^generate$|^create$'),
)
PAID_WORDS = r'purchas|buy\b|top[\s_-]*up|add[\s_-]*on|extra[\s_-]*(charge|cost|fee)|pay(ment)?\b|charge[sd]?\b|billing'

# Alan rolleri (ad desenleri). Söz yalnız adı "lyric" olan alana gider; başka alana söz yazılmaz.
FIELDS = {
    'lyrics': r'lyric',
    'style': r'^(style|styles|tags?|genre|music[\s_-]*style|sound|style[\s_-]*prompt)$',
    'title': r'^(title|song[\s_-]*title|name)$',
    'instrumental': r'instrumental|no[\s_-]*vocal',
    'song': r'^(song|clip|track|audio|source)[\s_-]*(id|ids)$|^(id|clip|song)$',
    'start': r'^(continue[\s_-]*at|start|start[\s_-]*(s|sec|seconds|time)|from|section[\s_-]*start|infill[\s_-]*start[\s_-]*s?)$',
    'end': r'^(end|end[\s_-]*(s|sec|seconds|time)|to|section[\s_-]*end|infill[\s_-]*end[\s_-]*s?)$',
    'audio': r'audio[\s_-]*(data|base64|content|file)?$|recording|voice[\s_-]*memo|sample|upload',
    'voice': r'persona|voice[\s_-]*(id)?$',
}
AUDIO_EXT = {'audio/mpeg': '.mp3', 'audio/mp3': '.mp3', 'audio/wav': '.wav', 'audio/x-wav': '.wav',
             'audio/wave': '.wav', 'audio/mp4': '.m4a', 'audio/x-m4a': '.m4a', 'audio/aac': '.aac',
             'audio/ogg': '.ogg', 'audio/flac': '.flac', 'audio/webm': '.webm'}
DONE = ('complete', 'completed', 'succeeded', 'success', 'done', 'finished', 'ready')
FAILED = ('error', 'failed', 'failure', 'cancelled', 'canceled', 'rejected')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS suno_jobs(
        id TEXT PRIMARY KEY, work TEXT NOT NULL, job TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL,
        state TEXT NOT NULL, title TEXT NOT NULL DEFAULT '', style TEXT NOT NULL DEFAULT '',
        lyrics TEXT NOT NULL DEFAULT '', lyrics_source TEXT NOT NULL DEFAULT '', lyrics_sha TEXT NOT NULL DEFAULT '',
        vocal TEXT NOT NULL DEFAULT '', voice_asset TEXT NOT NULL DEFAULT '', source_asset TEXT NOT NULL DEFAULT '',
        params TEXT NOT NULL DEFAULT '{}', tool TEXT NOT NULL DEFAULT '', request TEXT NOT NULL DEFAULT '',
        remote TEXT NOT NULL DEFAULT '{}', estimate INTEGER NOT NULL DEFAULT 0, spent INTEGER NOT NULL DEFAULT 0,
        allow_over INTEGER NOT NULL DEFAULT 0, assets TEXT NOT NULL DEFAULT '[]', note TEXT NOT NULL DEFAULT '',
        reason TEXT NOT NULL DEFAULT '', seen INTEGER NOT NULL DEFAULT 0, polled TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS suno_jobs_state ON suno_jobs(state, created);
      CREATE TABLE IF NOT EXISTS suno_state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    ''')


def _get(db, key, default=None):
    row = db.execute('SELECT value FROM suno_state WHERE key=?', (key,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row['value'])
    except ValueError:
        return default


def _set(db, key, value):
    db.execute('INSERT OR REPLACE INTO suno_state VALUES(?,?)', (key, json.dumps(value, ensure_ascii=False)))


def _month():
    return studio.stamp()[:7]


# ---------------------------------------------------------------- yetenek haritası

def _text(tool):
    return (str(tool.get('name', '')) + ' ' + str(tool.get('title', '')) + ' ' + str(tool.get('description', ''))).lower()


def classify(tool):
    name = str(tool.get('name', '')).lower().replace('-', '_')
    text = _text(tool)
    for cap, pattern in RULES:
        if re.search(pattern, name.replace('_', ' ')) or re.search(pattern, name):
            return cap
    for cap, pattern in RULES:
        if cap in ('sozyazar', 'kredi', 'stem', 'bolum', 'uzat', 'cover', 'kayittan', 'ses') and re.search(pattern, text):
            return cap
    if re.search(RULES[-1][1], text) or re.search(r'\b(song|music)\b', text):
        return 'uret'
    return ''


def _fields(tool):
    props = (tool.get('inputSchema') or {}).get('properties') or {}
    found = {}
    for prop, schema in props.items():
        key = prop.lower().replace('-', '_')
        for role, pattern in FIELDS.items():
            if role in found:
                continue
            if re.search(pattern, key.replace('_', ' ')) or re.search(pattern, key):
                # ses verisi yalnız base64/veri kabul eden metin alanına (genel URL veremeyiz: Atölye yerelde)
                if role == 'audio' and not _accepts_inline_audio(schema):
                    found.setdefault('audio_url_only', prop)
                    break
                found[role] = prop
                break
    return found


def _accepts_inline_audio(schema):
    text = (str(schema.get('description', '')) + ' ' + str(schema.get('format', ''))).lower()
    if schema.get('type') != 'string' or re.search(r'\burl\b|\buri\b|https?://', text) and 'base64' not in text:
        return False
    return int(schema.get('maxLength') or 10**9) >= 200_000


def _needs(cap):
    return {'uret': ('style',), 'kayittan': ('audio',), 'uzat': ('song',), 'cover': ('song',),
            'stem': ('song',), 'bolum': ('song', 'start', 'end')}.get(cap, ())


def capability_map(tools):
    """tools/list → {yetenek: {tool, fields, missing, paid, readonly}} + söz yazar/eşleşmeyen araçlar."""
    caps, other = {}, []
    for tool in tools:
        cap = classify(tool)
        if not cap:
            other.append(tool.get('name', ''))
            continue
        if cap in caps and cap != 'sozyazar':
            other.append(tool.get('name', ''))
            continue
        fields = _fields(tool)
        required = list((tool.get('inputSchema') or {}).get('required') or [])
        mapped = set(fields.values())
        missing = [r for r in _needs(cap) if r not in fields]
        unmapped_required = [r for r in required if r not in mapped]
        if cap == 'uret' and 'lyrics' not in fields:
            note = 'söz alanı yok: sözlü şarkı elle, enstrümantal otomatik'
        else:
            note = ''
        caps[cap] = {'tool': tool.get('name', ''), 'fields': fields, 'missing': missing,
                     'unmapped_required': unmapped_required, 'note': note,
                     'readonly': (tool.get('annotations') or {}).get('readOnlyHint') is True,
                     'paid': bool(re.search(PAID_WORDS, _text(tool)) and cap not in ('kredi', 'durum'))}
    return {'caps': caps, 'other': [o for o in other if o][:20]}


def usable(cmap, cap):
    item = (cmap or {}).get('caps', {}).get(cap)
    return bool(item and not item['missing'] and not item['unmapped_required'])


def summary(cmap):
    """Panel satırı: 'üret ✓ · uzat ✓ · stem ✗ …'"""
    caps = (cmap or {}).get('caps', {})
    out = []
    for cap in CAPS:
        if usable(cmap, cap):
            out.append(LABELS[cap] + ' ✓')
        elif cap in caps:
            out.append(LABELS[cap] + ' (eşleşmedi)')
        else:
            out.append(LABELS[cap] + ' ✗')
    return ' · '.join(out)


def server(db):
    """Etkin Suno sunucusu (önayar, Müzisyen odası, resmî uç nokta) ya da None."""
    import mcp_tools
    row = db.execute("SELECT * FROM mcp_tool_servers WHERE enabled=1 AND preset=? ORDER BY created DESC LIMIT 1",
                     (PRESET,)).fetchone()
    if not row or row['endpoint'] != mcp_tools.PRESETS[PRESET]['endpoint'] or row['room'] != ROOM:
        return None
    item = dict(row)
    item['tools'] = json.loads(item['tools'])
    item['connected'] = item['id'] in mcp_tools.KEYS
    return item


def refresh_map(db):
    srv = server(db)
    cmap = capability_map(srv['tools']) if srv else {'caps': {}, 'other': []}
    _set(db, 'capabilities', cmap)
    return cmap


def caps_now(db):
    cmap = _get(db, 'capabilities')
    srv = server(db)
    if srv and (cmap is None or _get(db, 'map_version') != srv['version']):
        cmap = refresh_map(db)
        _set(db, 'map_version', srv['version'])
    return cmap or {'caps': {}, 'other': []}


# ---------------------------------------------------------------- iş kaydı

def create(db, *, work, kind='uret', job='', title='', style='', lyrics='', lyrics_source='', vocal='suno',
           voice_asset='', source_asset='', params=None, state='bekliyor', reason='', note=''):
    if kind not in JOB_CAPS:
        raise ValueError('Geçerli bir Suno işi seç.')
    studio.work_row(db, work)
    identity, now = studio.identifier(), studio.stamp()
    import hashlib
    db.execute('INSERT INTO suno_jobs(id,work,job,kind,state,title,style,lyrics,lyrics_source,lyrics_sha,vocal,'
               'voice_asset,source_asset,params,estimate,note,reason,created,updated) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, job, kind, state, title[:120], style[:1000], lyrics, lyrics_source[:160],
                hashlib.sha256(lyrics.encode()).hexdigest() if lyrics else '', vocal, voice_asset, source_asset,
                json.dumps(params or {}, ensure_ascii=False), _cost(db, kind), note[:600], reason, now, now))
    return item(db.execute('SELECT * FROM suno_jobs WHERE id=?', (identity,)).fetchone())


def item(row):
    if not row:
        raise ValueError('Suno işi bulunamadı.')
    out = dict(row)
    for key, default in (('params', {}), ('remote', {}), ('assets', [])):
        try:
            out[key] = json.loads(out[key] or json.dumps(default))
        except ValueError:
            out[key] = default
    return out


def _row(db, identity):
    return item(db.execute('SELECT * FROM suno_jobs WHERE id=?', (identity,)).fetchone())


def _update(database, identity, **fields):
    fields['updated'] = studio.stamp()
    for key in ('params', 'remote', 'assets'):
        if key in fields and not isinstance(fields[key], str):
            fields[key] = json.dumps(fields[key], ensure_ascii=False)
    cols = ','.join(f'{k}=?' for k in fields)
    with database() as db:
        db.execute(f'UPDATE suno_jobs SET {cols} WHERE id=?', (*fields.values(), identity))


def _cost(db, kind):
    observed = _get(db, 'cost:' + kind)
    return int(observed) if isinstance(observed, (int, float)) and 0 < observed < 1000 else DEFAULT_COST


# ---------------------------------------------------------------- kredi

def _numbers(value, out=None, prefix=''):
    out = {} if out is None else out
    if isinstance(value, dict):
        for k, v in value.items():
            _numbers(v, out, (prefix + '.' if prefix else '') + str(k).lower())
    elif isinstance(value, list):
        for v in value[:20]:
            _numbers(v, out, prefix)
    elif type(value) in (int, float) and value >= 0:
        out.setdefault(prefix.rsplit('.', 1)[-1], value)
    return out


def _payload(result):
    """MCP sonucu → JSON değer (structuredContent ya da metin içerikteki JSON)."""
    if isinstance(result.get('structuredContent'), (dict, list)):
        return result['structuredContent']
    texts = [p.get('text', '') for p in (result.get('content') or []) if isinstance(p, dict) and p.get('type') == 'text']
    for text in texts:
        try:
            return json.loads(text)
        except ValueError:
            match = re.search(r'(\{.*\}|\[.*\])', text, re.S)
            if match:
                try:
                    return json.loads(match.group(1))
                except ValueError:
                    pass
    return {'_text': '\n'.join(texts)[:4000]}


def parse_credits(result):
    data = _payload(result)
    nums = _numbers(data)
    if not nums and isinstance(data, dict) and data.get('_text'):
        text = data['_text'].lower()
        m = re.search(r'(\d[\d.,]*)\s*(?:credits?)?\s*(?:left|remaining|kaldı)', text) or re.search(r'(?:remaining|left|balance)\D{0,12}(\d[\d.,]*)', text)
        t = re.search(r'(?:of|/|total|monthly)\D{0,12}(\d[\d.,]*)', text)
        if m:
            nums['remaining'] = _int(m.group(1))
        if t:
            nums['total'] = _int(t.group(1))
    remaining = next((nums[k] for k in ('credits_left', 'remaining_credits', 'remaining', 'credits_remaining', 'balance',
                                        'available_credits', 'left', 'credits') if k in nums), None)
    total = next((nums[k] for k in ('monthly_limit', 'monthly_credits', 'total_credits', 'credit_limit', 'limit', 'total',
                                    'plan_credits', 'monthly_allowance') if k in nums), None)
    used = next((nums[k] for k in ('monthly_usage', 'used_credits', 'used', 'credits_used', 'usage') if k in nums), None)
    if remaining is None and total is not None and used is not None:
        remaining = max(0, total - used)
    if total is None and remaining is not None and used is not None:
        total = remaining + used
    if remaining is None:
        return None
    return {'remaining': int(remaining), 'total': int(total) if total else 0, 'checked': studio.stamp()}


def _int(text):
    return int(re.sub(r'[.,](?=\d{3}(?!\d))', '', text).replace(',', '.').split('.')[0] or 0)


def local_spend(db):
    month = _month()
    row = db.execute("SELECT COALESCE(SUM(CASE WHEN spent>0 THEN spent ELSE estimate END),0) FROM suno_jobs "
                     "WHERE substr(updated,1,7)=? AND state IN ('tamam','uretiliyor','geri-alindi')", (month,)).fetchone()
    return int(row[0] or 0)


def credit_view(db):
    """Kredi durumu: aracı varsa son okuma, yoksa yerel sayım + varsayılan aylık."""
    snap = _get(db, 'credits')
    if snap and snap.get('checked', '')[:7] == _month() and snap.get('total'):
        total, remaining = snap['total'], snap['remaining']
        source = 'suno'
    elif snap and snap.get('checked', '')[:7] == _month():
        total = int(_get(db, 'monthly', DEFAULT_MONTHLY) or DEFAULT_MONTHLY)
        remaining = snap['remaining']
        source = 'suno-kalan'
    else:
        total = int(_get(db, 'monthly', DEFAULT_MONTHLY) or DEFAULT_MONTHLY)
        remaining = max(0, total - local_spend(db))
        source = 'yerel'
    used = max(0, total - remaining)
    return {'total': total, 'remaining': remaining, 'used': used, 'ratio': (used / total) if total else 1.0,
            'source': source, 'continued': _get(db, 'month_continue') == _month()}


def gate(db, job):
    """Kredi kuralı: ('ok'|'fren'|'kredi'|'ucret', satır)."""
    view = credit_view(db)
    cmap = caps_now(db)
    cap = (cmap.get('caps') or {}).get(job['kind']) or {}
    if job['allow_over']:
        return 'ok', ''
    if cap.get('paid'):
        return 'ucret', f"Suno aracı ({cap.get('tool')}) ek ücret çıkarabilir; onayın olmadan başlatmadım."
    if view['remaining'] < job['estimate']:
        return 'kredi', (f"Bu iş kalan Suno kredisini aşıyor (kalan {view['remaining']}, gereken ~{job['estimate']}); "
                         'Suno ek kredi isteyebilir. Onaylarsan üretirim.')
    if view['ratio'] >= BRAKE and not view['continued']:
        return 'fren', (f"Bu ay Suno kredisinin %{round(view['ratio'] * 100)}’i kullanıldı ({view['used']}/{view['total']}); "
                        'üretimi durdurdum. "Bu ay devam et" dersen sürerim (kalanı aşan iş yine sorulur).')
    return 'ok', ''


def read_credits(database, srv, cmap, caller, force=False):
    """Kredi aracı varsa okur ve saklar (en çok 10 dk'da bir; iş sonunda zorla). Ağ işi."""
    cap = (cmap.get('caps') or {}).get('kredi')
    if not cap:
        return None
    with database() as db:
        snap = _get(db, 'credits')
    if snap and not force and snap.get('checked', '') > _ago(600):
        return snap
    try:
        result = caller(srv, cap['tool'], {})
    except Exception:
        return snap
    found = parse_credits(result)
    if found:
        with database() as db:
            _set(db, 'credits', found)
    return found or snap


def _ago(seconds):
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds)).isoformat(timespec='microseconds')


# ---------------------------------------------------------------- sonuç ve indirme

URL_KEYS = ('audio_url', 'song_url', 'stream_audio_url', 'url', 'audio', 'mp3_url', 'wav_url', 'download_url', 'file_url')
ID_KEYS = ('id', 'clip_id', 'song_id', 'track_id')


def parse_result(result):
    """→ {'clips': [{'id','url','title'}], 'status': 'done'|'pending'|'failed', 'ids': [...], 'error': ''}"""
    data = _payload(result)
    clips, ids, statuses = [], [], []

    def walk(value):
        if isinstance(value, dict):
            status = str(value.get('status') or value.get('state') or '').lower()
            if status:
                statuses.append(status)
            cid = next((str(value[k]) for k in ID_KEYS if isinstance(value.get(k), (str, int)) and str(value[k])), '')
            url = next((value[k] for k in URL_KEYS if isinstance(value.get(k), str) and value[k].startswith('https://')), '')
            if cid and cid not in ids:
                ids.append(cid)
            if url and (_audio_like(url) or 'audio' in str(value.get('type', '')) or cid):
                clips.append({'id': cid, 'url': url, 'title': str(value.get('title') or '')[:120], 'status': status})
            for v in value.values():
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(value, list):
            for v in value[:20]:
                walk(v)
    walk(data)
    if isinstance(data, dict) and data.get('_text'):
        for url in re.findall(r'https://[^\s)\]"\'<>]+', data['_text']):
            if _audio_like(url) and url not in [c['url'] for c in clips]:
                clips.append({'id': '', 'url': url, 'title': '', 'status': ''})
    seen, unique = set(), []
    for clip in clips:
        if clip['url'] not in seen:
            seen.add(clip['url'])
            unique.append(clip)
    failed = any(s in FAILED for s in statuses)
    pending = any(s not in DONE + FAILED for s in statuses if s) and not failed
    ready = [c for c in unique if not c['status'] or c['status'] in DONE]
    if failed and not ready:
        status = 'failed'
    elif ready and not pending:
        status = 'done'
    elif ready and all(c['status'] in DONE for c in ready if c['status']) and len(ready) >= min(len(ids) or 1, MAX_CLIPS):
        status = 'done'
    else:
        status = 'pending' if (ids or pending or unique) else ('done' if unique else 'failed')
    error = ''
    if status == 'failed':
        error = str((data.get('error') if isinstance(data, dict) else '') or (data.get('_text', '') if isinstance(data, dict) else ''))[:200]
    return {'clips': (ready if status == 'done' else unique)[:MAX_CLIPS], 'status': status, 'ids': ids[:8], 'error': error}


def _audio_like(url):
    path = urlsplit(url).path.lower()
    return path.endswith(('.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.webm')) or 'audio' in path


def sniff_audio(raw):
    head = raw[:16]
    if head.startswith(b'ID3') or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0):
        return '.mp3'
    if head.startswith(b'RIFF') and raw[8:12] == b'WAVE':
        return '.wav'
    if raw[4:8] == b'ftyp':
        return '.m4a'
    if head.startswith(b'OggS'):
        return '.ogg'
    if head.startswith(b'fLaC'):
        return '.flac'
    if head.startswith(b'\x1aE\xdf\xa3'):
        return '.webm'
    return ''


def fetch_audio(url, *, http=None, max_bytes=MAX_DOWNLOAD, redirects=3):
    """Sonuç URL'sinden ses indirir: yalnız HTTPS + genel IP (her yönlendirmede yeniden), boyut sınırı, ses imzası."""
    import mcp_tools
    http = http or mcp_tools.HTTP
    current = url
    for _ in range(redirects + 1):
        parsed = urlsplit(current)
        if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Suno sonucu yalnız HTTPS adresinden indirilir.')
        status, headers, raw = http('GET', current, b'', {'Accept': 'audio/*, application/octet-stream'},
                                    max_bytes=max_bytes, timeout=120)
        if status in (301, 302, 303, 307, 308) and headers.get('location'):
            current = urljoin(current, headers['location'])
            continue
        if status != 200:
            raise ValueError(f'Suno sonucu indirilemedi (HTTP {status}).')
        ctype = headers.get('content-type', '').split(';')[0].strip().lower()
        ext = sniff_audio(raw)
        if not ext or not (ctype.startswith('audio/') or ctype in ('application/octet-stream', 'binary/octet-stream', '')):
            raise ValueError('Suno sonucu ses dosyası değil; kaydedilmedi.')
        return raw, AUDIO_EXT.get(ctype, ext)
    raise ValueError('Suno sonucu çok fazla yönlendirildi.')


def _inline_audio(result):
    import base64
    out = []
    for part in (result.get('content') or [])[:8]:
        if not isinstance(part, dict):
            continue
        mime = str(part.get('mimeType', '')).lower().split(';')[0]
        blob = part.get('data') if part.get('type') == 'audio' or mime.startswith('audio/') else None
        if not blob and isinstance(part.get('resource'), dict):
            res = part['resource']
            mime = str(res.get('mimeType', '')).lower().split(';')[0]
            blob = res.get('blob') if mime.startswith('audio/') else None
        if isinstance(blob, str) and blob:
            try:
                raw = base64.b64decode(blob, validate=True)
            except ValueError:
                continue
            ext = sniff_audio(raw)
            if ext and len(raw) <= MAX_DOWNLOAD:
                out.append((raw, AUDIO_EXT.get(mime, ext)))
    return out


def _safe_title(text):
    clean = re.sub(r'[^0-9A-Za-zÇĞİÖŞÜçğıöşü _.-]+', '', str(text or '')).strip()
    return re.sub(r'\s+', ' ', clean)[:60] or 'suno'


def save_clips(database, root, job, payloads):
    import project_center
    saved = []
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        for idx, (raw, ext) in enumerate(payloads[:MAX_CLIPS], 1):
            name = f"{_safe_title(job['title'])} · Suno {LABELS[job['kind']]} {idx}{ext}"
            out = project_center.save_file(db, root, job['work'], name, raw, room=ROOM, agent=AGENT)
            saved.append({'asset': out['asset'], 'name': name, 'bytes': out['bytes']})
    return saved


def remove_assets(db, root, assets):
    """Geri al: Atölye'nin ürettiği dosyaları eserden kaldırır (havuz/oda kopyaları dahil)."""
    import room_files
    removed = 0
    for entry in assets:
        identity = entry.get('asset') if isinstance(entry, dict) else entry
        row = db.execute('SELECT * FROM assets WHERE id=? AND url IS NULL', (identity,)).fetchone()
        if not row:
            continue
        work = db.execute('SELECT title FROM works WHERE id=?', (row['work'],)).fetchone()
        targets = [root / identity]
        if work:
            targets.append(room_files.pool_folder(root, work['title']) / f"{identity[:8]}-{room_files._safe_name(row['name'], 'Dosya', 96)}")
        for f in db.execute('SELECT room,agent,kind FROM room_files WHERE asset=?', (identity,)).fetchall():
            targets.append(room_files.filename(root, identity, row['name'], (f['room'], f['agent'], f['kind'])))
        db.execute('DELETE FROM room_files WHERE asset=?', (identity,))
        db.execute('DELETE FROM assets WHERE id=?', (identity,))
        for target in targets:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
        removed += 1
    return removed


# ---------------------------------------------------------------- çalıştırma

def build_arguments(job, cap, extra=None):
    """Yetenek alan eşlemesiyle MCP argümanları. Söz yalnız söz alanına, birebir. Eşlenemezse ValueError."""
    fields = cap['fields']
    args = {}

    def put(role, value):
        if role in fields and value not in (None, ''):
            args[fields[role]] = value
    if job['kind'] in ('uret', 'kayittan', 'cover', 'uzat', 'bolum'):
        instrumental = job['vocal'] == 'enstrumantal'
        if not instrumental and job['kind'] in ('uret', 'kayittan', 'cover'):
            if 'lyrics' not in fields:
                raise ValueError('Suno aracında söz alanı yok; sözlü şarkıyı otomatik üretemem (söz başka alana yazılmaz).')
            if not job['lyrics']:
                raise ValueError('Söz yok.')
        if job['lyrics'] and not instrumental:
            put('lyrics', job['lyrics'])
        put('style', job['style'])
        put('title', job['title'])
        if 'instrumental' in fields:
            args[fields['instrumental']] = instrumental
    for role in ('song', 'start', 'end', 'audio', 'voice'):
        if role in (extra or {}):
            put(role, extra[role])
    return args


def _coerce(tool, args):
    """Şema türüne uydur: dizi alana virgülle bölünmüş liste, sayı alana sayı."""
    props = (tool.get('inputSchema') or {}).get('properties') or {}
    out = {}
    for key, value in args.items():
        schema = props.get(key) or {}
        kind = schema.get('type')
        kind = next((k for k in kind if k != 'null'), 'string') if isinstance(kind, list) else kind
        if kind == 'array' and isinstance(value, str):
            value = [v.strip() for v in value.split(',') if v.strip()][:int(schema.get('maxItems') or 10)]
        elif kind == 'integer' and isinstance(value, (int, float, str)) and str(value).replace('.', '', 1).isdigit():
            value = int(float(value))
        elif kind == 'number' and isinstance(value, (int, float, str)) and str(value).replace('.', '', 1).isdigit():
            value = float(value)
        elif kind == 'string' and isinstance(value, (int, float)) and type(value) is not bool:
            value = str(value)
        if isinstance(value, str) and schema.get('maxLength') and len(value) > schema['maxLength']:
            raise ValueError(f'{key} alanı Suno sınırını aşıyor ({len(value)}/{schema["maxLength"]}); kısaltmadan göndermem.')
        out[key] = value
    return out


def pending_ids(database, limit=4):
    with database() as db:
        return [r['id'] for r in db.execute(
            "SELECT id FROM suno_jobs WHERE state IN ('bekliyor','uretiliyor','baglanti') ORDER BY created LIMIT ?", (limit,))]


def run_pending(database, root, *, caller, http=None, sleep=time.sleep, limit=4):
    """Bekleyen Suno işlerini yürütür (veritabanı işlemi dışında). Döner: işlenen sayısı."""
    done = 0
    with database() as db:
        srv = server(db)
        cmap = caps_now(db) if srv else {}
    for identity in pending_ids(database, limit):
        with database() as db:
            job = _row(db, identity)
        if not srv or not srv['connected']:
            if job['state'] != 'baglanti':
                _update(database, identity, state='baglanti', seen=0,
                        note='Suno bağlı değil; bağlandığında bu iş kendiliğinden üretilir.')
            continue
        if job['state'] == 'baglanti':
            _update(database, identity, state='bekliyor', note='')
            job['state'] = 'bekliyor'
        try:
            if job['state'] == 'bekliyor':
                _start(database, root, srv, cmap, job, caller=caller, http=http, sleep=sleep)
            else:
                _poll(database, root, srv, cmap, job, caller=caller, http=http, sleep=sleep)
        except Exception as exc:  # beklenmeyen hata işi durdurur; otomatik ücretli tekrar yok
            _update(database, identity, state='hata', seen=0, note=f'Suno işi durdu: {str(exc)[:240]}')
        done += 1
    return done


def _manual(database, job, why):
    """Otomatik yapılamayan iş → "Suno'da elle" görevi (adımlar + söz birebir)."""
    steps = manual_steps(job)
    _update(database, job['id'], state='elle', seen=0, reason='elle', note=f'{why} · {steps}'[:600])


def manual_steps(job):
    what = {'uret': 'Create’da yeni şarkı', 'kayittan': 'kaydını yükleyip “ses kaydından” şarkı',
            'uzat': 'şarkıyı Extend ile uzat', 'cover': 'şarkıdan Cover', 'stem': 'şarkıdan Get Stems',
            'bolum': 'şarkıda Replace Section'}[job['kind']]
    parts = [f"Suno’da {what}"]
    if job['style']:
        parts.append(f"tarz: {job['style'][:120]}")
    if job['vocal'] == 'enstrumantal':
        parts.append('Instrumental açık')
    elif job['lyrics']:
        parts.append('sözler kartta (birebir yapıştır)')
    if job['params'].get('start') is not None:
        parts.append(f"aralık: {job['params'].get('start')}–{job['params'].get('end')} sn")
    parts.append('çıkan dosyayı esere ekle, Atölye kendiliğinden bağlar')
    return '; '.join(parts)


def _start(database, root, srv, cmap, job, *, caller, http, sleep):
    import mcp_tools
    if not usable(cmap, job['kind']):
        cap = (cmap.get('caps') or {}).get(job['kind'])
        why = ('Suno MCP’de bu iş için araç yok' if not cap else
               'Suno aracının alanları eşlenemedi (' + ', '.join(cap['missing'] + cap['unmapped_required']) + ')')
        return _manual(database, job, why)
    cap = cmap['caps'][job['kind']]
    tool = next((t for t in srv['tools'] if t['name'] == cap['tool']), None)
    if not tool:
        return _manual(database, job, 'Suno aracı listede yok')
    extra = dict(job['params'])
    if job['kind'] in ('kayittan',) or job['voice_asset']:
        if 'audio' in cap['fields'] and job['voice_asset']:
            try:
                extra['audio'] = _asset_b64(database, root, job, job['voice_asset'])
            except ValueError as exc:
                return _manual(database, job, str(exc))
        elif job['kind'] == 'kayittan' or job['vocal'] == 'kendi':
            return _manual(database, job, 'Suno aracı ses kaydını doğrudan almıyor (yalnız genel adres)')
    if job['source_asset'] and 'song' in cap['fields'] and 'song' not in extra:
        with database() as db:
            extra['song'] = _song_id_for(db, job['source_asset'])
        if not extra['song']:
            return _manual(database, job, 'kaynak şarkının Suno kimliği bilinmiyor (Atölye’de üretilmemiş)')
    try:
        args = _coerce(tool, build_arguments(job, cap, extra))
        mcp_tools.validate(tool['inputSchema'], args)
    except ValueError as exc:
        return _manual(database, job, str(exc))
    read_credits(database, srv, cmap, caller)
    with database() as db:
        state, line = gate(db, _row(db, job['id']))
    if state != 'ok':
        _update(database, job['id'], state='onay', reason=state, seen=0, note=line)
        return None
    request = job['request'] or studio.identifier()
    _update(database, job['id'], state='uretiliyor', request=request, tool=tool['name'], note='Suno’da üretiliyor…')
    before = credit_view_safe(database)
    try:
        result = caller(srv, tool['name'], args, request_id=request, work=job['work'])
    except Exception as exc:
        text = str(exc)
        if re.search(r'upgrade|plan\b|studio|subscription|tier|not available on', text, re.I) and job['kind'] in ('stem', 'bolum', 'uzat', 'cover'):
            with database() as db:
                _set(db, 'studio_needed', {'label': LABELS[job['kind']], 'why': text[:160], 'at': studio.stamp()})
            return _manual(database, job, 'Suno planın bu işi MCP’de açmıyor')
        if re.search(r'credit|kredi|payment|insufficient|quota|402', text, re.I):
            _update(database, job['id'], state='onay', reason='kredi', seen=0,
                    note=f'Suno krediyle ilgili bir engel bildirdi ({text[:160]}); onaylarsan yeniden denerim.')
            return None
        raise
    _store_remote(database, job, result, before)
    return _poll(database, root, srv, cmap, _reload(database, job['id']), caller=caller, http=http, sleep=sleep,
                 first=result)


def credit_view_safe(database):
    with database() as db:
        return credit_view(db)


def _reload(database, identity):
    with database() as db:
        return _row(db, identity)


def _store_remote(database, job, result, before):
    parsed = parse_result(result)
    remote = {'ids': parsed['ids'], 'status': parsed['status'], 'before': before['remaining'], 'source': before['source']}
    _update(database, job['id'], remote=remote, polled=studio.stamp())


def _poll(database, root, srv, cmap, job, *, caller, http, sleep, first=None):
    result = first
    rounds = 0
    while True:
        parsed = parse_result(result) if result is not None else {'status': 'pending', 'clips': [], 'ids': job['remote'].get('ids', [])}
        inline = _inline_audio(result) if result is not None else []
        if inline or parsed['status'] == 'done':
            return _finish(database, root, srv, cmap, job, parsed, inline, caller=caller, http=http)
        if parsed['status'] == 'failed':
            _update(database, job['id'], state='hata', seen=0,
                    note=f"Suno üretimi başarısız oldu{': ' + parsed['error'] if parsed['error'] else ''}. Otomatik tekrar yok.")
            return None
        status_cap = (cmap.get('caps') or {}).get('durum')
        ids = parsed['ids'] or job['remote'].get('ids', [])
        if not status_cap or not ids:
            if result is not None and not ids:
                _update(database, job['id'], state='hata', seen=0, note='Suno sonuç ya da iş kimliği döndürmedi.')
                return None
            if job['created'] < _ago(POLL_GIVE_UP_HOURS * 3600):
                _update(database, job['id'], state='elle', reason='elle', seen=0,
                        note='Suno sonucu sorgulanamadı (durum aracı yok); şarkı Suno kitaplığında, dosyayı esere ekle.')
            return None
        if rounds >= POLL_ROUNDS:
            _update(database, job['id'], polled=studio.stamp(), remote={**job['remote'], 'ids': ids})
            if job['created'] < _ago(POLL_GIVE_UP_HOURS * 3600):
                _update(database, job['id'], state='hata', seen=0, note='Suno sonucu 6 saatte gelmedi; Suno kitaplığına bak.')
            return None
        sleep(POLL_SECONDS)
        rounds += 1
        tool = next((t for t in srv['tools'] if t['name'] == status_cap['tool']), None)
        props = (tool.get('inputSchema') or {}).get('properties', {}) if tool else {}
        field = status_cap['fields'].get('song') or next(iter(props), None)
        if not field:
            return None
        value = ids if (props.get(field) or {}).get('type') == 'array' else ids[0]
        result = caller(srv, status_cap['tool'], {field: value})


def _finish(database, root, srv, cmap, job, parsed, inline, *, caller, http):
    payloads = list(inline)
    errors = []
    for clip in parsed['clips']:
        if len(payloads) >= MAX_CLIPS:
            break
        try:
            payloads.append(fetch_audio(clip['url'], http=http))
        except ValueError as exc:
            errors.append(str(exc))
    if not payloads:
        _update(database, job['id'], state='hata', seen=0,
                note='Suno şarkıyı üretti ama dosya indirilemedi (' + '; '.join(errors)[:200] + '). Şarkı Suno kitaplığında.')
        return None
    saved = save_clips(database, root, job, payloads)
    after = read_credits(database, srv, cmap, caller, force=True) if (cmap.get('caps') or {}).get('kredi') else None
    spent = 0
    if after and isinstance(job['remote'].get('before'), int) and job['remote'].get('source') != 'yerel':
        spent = max(0, job['remote']['before'] - after['remaining'])
        if 0 < spent < 1000:
            with database() as db:
                _set(db, 'cost:' + job['kind'], spent)
    ids = [c['id'] for c in parsed['clips'] if c.get('id')] or job['remote'].get('ids', [])
    _update(database, job['id'], state='tamam', seen=0, assets=saved, spent=spent,
            remote={**job['remote'], 'ids': ids[:8], 'status': 'done'},
            note=f"Suno {LABELS[job['kind']]}: {len(saved)} sürüm esere eklendi"
                 + (f' · {spent} kredi' if spent else '') + '.')
    return saved


def _asset_b64(database, root, job, asset_id):
    import base64
    with database() as db:
        row = db.execute('SELECT * FROM assets WHERE id=? AND url IS NULL', (asset_id,)).fetchone()
    if not row:
        raise ValueError('Ses kaydı bulunamadı.')
    path = root / asset_id
    if not path.is_file() or path.stat().st_size > 20 * 1024 * 1024:
        raise ValueError('Ses kaydı 20 MB’tan büyük; Suno’ya elle yükle.')
    return base64.b64encode(path.read_bytes()).decode('ascii')


def _song_id_for(db, asset_id):
    for row in db.execute("SELECT assets,remote FROM suno_jobs WHERE state='tamam' ORDER BY updated DESC LIMIT 50"):
        assets = json.loads(row['assets'] or '[]')
        ids = json.loads(row['remote'] or '{}').get('ids', [])
        for idx, entry in enumerate(assets):
            if entry.get('asset') == asset_id and ids:
                return ids[min(idx, len(ids) - 1)]
    return ''


# ---------------------------------------------------------------- sahip eylemleri

def approve(db, identity):
    job = _row(db, identity)
    if job['state'] != 'onay':
        raise ValueError('Bu Suno işi onay beklemiyor.')
    if job['reason'] == 'fren':
        return continue_month(db)
    db.execute("UPDATE suno_jobs SET state='bekliyor',allow_over=1,reason='',note='Onaylandı; üretiliyor.',updated=? WHERE id=?",
               (studio.stamp(), identity))
    return {'ok': True, 'notice': 'Onaylandı; Suno’da üretiyorum.'}


def continue_month(db):
    _set(db, 'month_continue', _month())
    db.execute("UPDATE suno_jobs SET state='bekliyor',reason='',note='',updated=? WHERE state='onay' AND reason='fren'",
               (studio.stamp(),))
    return {'ok': True, 'notice': 'Suno bu ay %80 freninin üstünde de sürer (kalanı aşan iş yine sorulur).'}


def cancel(db, identity):
    job = _row(db, identity)
    if job['state'] in ('tamam', 'geri-alindi', 'iptal'):
        raise ValueError('Bu Suno işi kapanmış.')
    db.execute("UPDATE suno_jobs SET state='iptal',seen=1,note='İptal edildi.',updated=? WHERE id=?", (studio.stamp(), identity))
    return {'ok': True, 'notice': 'Suno işi iptal edildi.'}


def undo(db, root, identity):
    job = _row(db, identity)
    if job['state'] != 'tamam':
        raise ValueError('Geri alınacak Suno çıktısı yok.')
    removed = remove_assets(db, root, job['assets'])
    db.execute("UPDATE suno_jobs SET state='geri-alindi',seen=1,note=?,updated=? WHERE id=?",
               (f'{removed} Suno dosyası eserden kaldırıldı (kredi geri gelmez; şarkı Suno kitaplığında kalır).',
                studio.stamp(), identity))
    return {'ok': True, 'notice': f'{removed} Suno dosyası eserden kaldırıldı.'}


def seen(db, identity):
    db.execute('UPDATE suno_jobs SET seen=1 WHERE id=?', (identity,))
    return {'ok': True}


def set_monthly(db, value):
    if type(value) is not int or not 10 <= value <= 100000:
        raise ValueError('Aylık Suno kredisini sayı olarak gir.')
    _set(db, 'monthly', value)
    return {'ok': True, 'notice': f'Aylık Suno kredisi {value} olarak sayılıyor.'}


# ---------------------------------------------------------------- görünüm

STATE_LABELS = {'bekliyor': 'Sırada', 'uretiliyor': 'Suno’da üretiliyor', 'tamam': 'Esere eklendi', 'onay': 'Onayını bekliyor',
                'elle': 'Suno’da elle', 'soru': 'Sorum var', 'hata': 'Durdu', 'baglanti': 'Suno bağlantısı bekleniyor',
                'geri-alindi': 'Geri alındı', 'iptal': 'İptal'}


def view(job, titles=None):
    return {'id': job['id'], 'work': job['work'], 'work_title': (titles or {}).get(job['work'], ''),
            'kind': job['kind'], 'kind_label': LABELS[job['kind']], 'state': job['state'],
            'state_label': STATE_LABELS.get(job['state'], job['state']), 'reason': job['reason'],
            'title': job['title'], 'style': job['style'], 'vocal': job['vocal'], 'note': job['note'],
            'lyrics': job['lyrics'] if job['state'] in ('elle', 'soru') else '',
            'lyrics_source': job['lyrics_source'], 'assets': job['assets'], 'params': job['params'],
            'undo': job['state'] == 'tamam', 'created': job['created']}


def listing(db, work=None):
    if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='suno_jobs'").fetchone():
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    rows = db.execute('SELECT * FROM suno_jobs' + (' WHERE work=?' if work else '') + ' ORDER BY created DESC LIMIT 30',
                      (work,) if work else ()).fetchall()
    return [view(item(r), titles) for r in rows]


def status(db, work=None):
    srv = server(db)
    cmap = caps_now(db) if srv else {'caps': {}, 'other': []}
    return {'connected': bool(srv and srv['connected']), 'known': bool(srv), 'server': srv['id'] if srv else '',
            'tools': len(srv['tools']) if srv else 0, 'skipped': json.loads(srv.get('skipped') or '[]') if srv else [],
            'capabilities': summary(cmap) if srv else '', 'caps': {k: usable(cmap, k) for k in CAPS},
            'credits': credit_view(db), 'jobs': listing(db, work), 'studio': studio_advice(db)}


def brief(db):
    """Bugün: dikkat isteyen Suno satırları (onay, elle, soru, hata, tamam/geri al)."""
    if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='suno_jobs'").fetchone():
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    rows = db.execute("SELECT * FROM suno_jobs WHERE seen=0 AND state IN ('onay','elle','soru','hata','tamam','baglanti') "
                      "ORDER BY updated DESC LIMIT 4").fetchall()
    return [view(item(r), titles) for r in rows]


def studio_advice(db):
    """Suno Studio önerisi yalnız MCP üzerinden bir iş açıyorsa ve plan engeli dönüyorsa (gerekçesiyle)."""
    flag = _get(db, 'studio_needed')
    if not flag or _get(db, 'studio_dismissed'):
        return None
    return {'text': ('Suno MCP’de “' + flag.get('label', '') + '” aracı var ama planın izin vermiyor (' + flag.get('why', '')[:120]
                     + '). Suno Studio bu işi MCP üzerinden açıyorsa almaya değer; almak senin kararın.')}
