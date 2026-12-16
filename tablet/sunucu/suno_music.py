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
import kutuphane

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

CAPS = ('uret', 'kayittan', 'uzat', 'cover', 'stem', 'bolum', 'kredi', 'durum', 'indir')
LABELS = {'uret': 'üret', 'kayittan': 'ses kaydından başla', 'uzat': 'uzat', 'cover': 'cover', 'stem': 'stem',
          'bolum': 'bölüm değiştir', 'kredi': 'kredi', 'durum': 'durum', 'indir': 'indir', 'ses': 'Suno Voices',
          'sozyazar': 'söz yazar'}
SONG_PAGE = 'https://suno.com/song/'
# Suno indirme hakkı (3 Eylül 2026'dan beri): Pro ayda 20, Premier 60 şarkı; aynı şarkıyı yeniden indirmek ve
# stem'leri sayılmaz. Bu yüzden Atölye denemeleri indirmez; sürümler Suno'da dinlenir, yalnız seçilen indirilir.
DOWNLOADS = {2500: 20, 10000: 60}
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
    ('indir', r'download|export|get[\s_-]*(mp3|wav|audio[\s_-]*file)'),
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
        if cap in ('sozyazar', 'kredi', 'stem', 'bolum', 'uzat', 'cover', 'kayittan', 'ses', 'indir') and re.search(pattern, text):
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
            'stem': ('song',), 'bolum': ('song', 'start', 'end'), 'indir': ('song',)}.get(cap, ())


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
                     'paid': bool(re.search(PAID_WORDS, _text(tool)) and cap not in ('kredi', 'durum')),
                     'plan': bool(re.search(r'studio|premier|pro\s*plan|paid\s*plan|subscribers?\s*only', _text(tool)))}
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
            out.append(LABELS[cap] + (' ✓ (üst plan gerekebilir)' if caps[cap].get('plan') else ' ✓'))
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
                     "WHERE substr(updated,1,7)=? AND state IN ('tamam','secim','uretiliyor','geri-alindi')", (month,)).fetchone()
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


def _ago_from(stamp, seconds):
    from datetime import datetime, timedelta
    try:
        return (datetime.fromisoformat(stamp) - timedelta(seconds=seconds)).isoformat(timespec='microseconds')
    except ValueError:
        return ''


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
            kutuphane.safe_tag(db, out['asset'], name=name, room=ROOM, agent=AGENT, text=job['style'], source='suno')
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
            if _too_big(root, job['voice_asset']):  # D14(d): elle yükleme yerine istasyon küçültür
                import music_room
                with database() as db:
                    db.execute('BEGIN IMMEDIATE')
                    music_room.shrink_for_suno(db, job)
                _update(database, job['id'], state='kucultuluyor', seen=0,
                        note='Ses kaydı 20 MB’tan büyük; bilgisayar açılınca istasyon küçültecek, sonra Suno’ya kendim yükleyeceğim.')
                return None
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
    import hashlib
    if job['lyrics'] and hashlib.sha256(job['lyrics'].encode()).hexdigest() != job['lyrics_sha']:
        _update(database, job['id'], state='hata', seen=0, note='Söz kayıttan sonra değişmiş görünüyor; birebirlik için göndermedim.')
        return None
    with database() as db:  # GEL-026-B6: reddedilmiş aynı denemeye ikinci kez kredi harcanmaz
        refused = kutuphane.blocked(db, 'suno', kutuphane.suno_fp(job))
    if refused:
        _update(database, job['id'], state='hata', seen=0,
                note=f"Bu istem daha önce reddedildi ({refused['reason'] or 'beğenilmedi'}); aynı denemeye kredi harcamadım.")
        return None
    try:
        args = _coerce(tool, build_arguments(job, cap, extra))
        mcp_tools.validate(tool['inputSchema'], args)
    except ValueError as exc:
        return _manual(database, job, str(exc))
    read_credits(database, srv, cmap, caller)
    import autonomy_policy
    with database() as db:
        decision = autonomy_policy.classify_action(db, 'suno_generation', work=job['work'], suno_job=_row(db, job['id']))
        state, line = decision['suno_state'], decision['reason']
        autonomy_policy.log_decision(db, 'suno_generation', decision['tier'], decision['decision'], work=job['work'],
                                     detail=f"{LABELS[job['kind']]} · {job['title']} · {line}"[:500])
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
    """Üretim bitti. Suno'nun indirme hakkı sınırlı olduğu için denemeler indirilmez: sürümler Suno'da dinlenir,
    sahip seçtiğini "Bu sürümü indir" ile alır. MCP sesi zaten satır içi döndürdüyse (veri elimizde) kaydedilir."""
    after = read_credits(database, srv, cmap, caller, force=True) if (cmap.get('caps') or {}).get('kredi') else None
    spent = 0
    if after and isinstance(job['remote'].get('before'), int) and job['remote'].get('source') != 'yerel':
        spent = max(0, job['remote']['before'] - after['remaining'])
        if 0 < spent < 1000:
            with database() as db:
                _set(db, 'cost:' + job['kind'], spent)
    ids = [c['id'] for c in parsed['clips'] if c.get('id')] or job['remote'].get('ids', [])
    clips = [{'id': c.get('id', ''), 'url': c['url'], 'title': c.get('title', '')} for c in parsed['clips']][:MAX_CLIPS]
    if not clips and not inline:
        clips = [{'id': i, 'url': '', 'title': ''} for i in ids[:MAX_CLIPS]]
    remote = {**job['remote'], 'ids': ids[:8], 'status': 'done', 'clips': clips}
    credit = f' · {spent} kredi' if spent else ''
    if inline:
        saved = save_clips(database, root, job, list(inline))
        for idx, entry in enumerate(saved):
            entry['clip'] = clips[idx]['id'] if idx < len(clips) else ''
        _update(database, job['id'], state='tamam', seen=0, assets=saved, spent=spent, remote=remote,
                note=f"Suno {LABELS[job['kind']]}: {len(saved)} sürüm esere eklendi{credit}.")
        _music_follow(database, job['id'], saved)
        return saved
    if not clips:
        _update(database, job['id'], state='hata', seen=0, remote=remote,
                note='Suno şarkıyı üretti ama sürüm bilgisi dönmedi; şarkı Suno kitaplığında.')
        return None
    with database() as db:
        quota = download_view(db)
    _update(database, job['id'], state='secim', seen=0, spent=spent, remote=remote,
            note=(f"Suno {len(clips)} sürüm üretti{credit}. Suno’da dinle, beğendiğini indir "
                  f"(bu ay {quota['used']}/{quota['limit']} indirme)."))
    return clips


def download_view(db):
    month = _month()
    used = _get(db, 'downloads:' + month, []) or []
    monthly = int(_get(db, 'monthly', DEFAULT_MONTHLY) or DEFAULT_MONTHLY)
    snap = _get(db, 'credits') or {}
    plan = snap.get('total') or monthly
    limit = _get(db, 'downloads_limit') or DOWNLOADS.get(plan, 60 if plan >= 10000 else 20)
    return {'used': len(used), 'limit': int(limit), 'clips': used}


def choose(database, root, identity, clip_id, *, caller, http=None):
    """Sahibin seçtiği sürümü indirir (Suno indirme hakkından bir şarkı; aynı şarkı yeniden sayılmaz).
    Ağ işi veritabanı işlemi dışında. İndirme aracı varsa önce o, yoksa sonuç adresi."""
    with database() as db:
        job = _row(db, identity)
        srv = server(db)
        cmap = caps_now(db) if srv else {}
        quota = download_view(db)
    if job['state'] not in ('secim', 'tamam'):
        raise ValueError('Bu Suno işinde seçilecek sürüm yok.')
    clips = job['remote'].get('clips') or []
    pos = next((i for i, c in enumerate(clips) if c['id'] == clip_id), None)
    if pos is None:
        raise ValueError('Bu sürüm bu işe ait değil.')
    if any(a.get('clip') == clip_id for a in job['assets']):
        raise ValueError('Bu sürüm zaten eserde.')
    clip = clips[pos]
    payload = None
    cap = (cmap.get('caps') or {}).get('indir')
    if srv and srv['connected'] and usable(cmap, 'indir') and clip_id:
        result = caller(srv, cap['tool'], {cap['fields']['song']: clip_id}, request_id=studio.identifier(), work=job['work'])
        inline = _inline_audio(result)
        if inline:
            payload = inline[0]
        else:
            got = parse_result(result)['clips']
            clip = {**clip, 'url': got[0]['url']} if got else clip
    if payload is None:
        if not clip.get('url'):
            raise ValueError('Bu sürümün indirme adresi yok; Suno’dan indirip esere ekle.')
        payload = fetch_audio(clip['url'], http=http)
    raw, ext = payload
    import project_center
    name = f"{_safe_title(job['title'])} · Suno {LABELS[job['kind']]} {pos + 1}{ext}"
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        out = project_center.save_file(db, root, job['work'], name, raw, room=ROOM, agent=AGENT)
        kutuphane.safe_tag(db, out['asset'], name=name, room=ROOM, agent=AGENT, text=job['style'], source='suno')
        kutuphane.suno_outcome(db, job, 'basarili', asset=out['asset'])  # GEL-026-B6: sahip bu sürümü seçti
        entry = {'asset': out['asset'], 'name': name, 'bytes': out['bytes'], 'clip': clip_id}
        assets = _row(db, identity)['assets'] + [entry]
        used = _get(db, 'downloads:' + _month(), []) or []
        if clip_id and clip_id not in used:
            used.append(clip_id)
            _set(db, 'downloads:' + _month(), used)
        db.execute("UPDATE suno_jobs SET state='tamam',seen=0,assets=?,note=?,updated=? WHERE id=?",
                   (json.dumps(assets, ensure_ascii=False),
                    f"Sürüm {pos + 1} esere indirildi (bu ay {len(used)}/{quota['limit']} indirme).", studio.stamp(), identity))
    _music_follow(database, identity, [entry])
    return {'ok': True, 'asset': entry, 'notice': f'Sürüm {pos + 1} esere indirildi.'}


def _music_follow(database, identity, saved):
    """Bu Suno sonucunu bekleyen miksaj işi varsa sıraya girer (music_room)."""
    try:
        import music_room
        with database() as db:
            if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='music_ops'").fetchone():
                music_room.on_suno_done(db, identity, saved)
    except Exception:
        pass


SUNO_UPLOAD_LIMIT = 20 * 1024 * 1024


def _too_big(root, asset_id):
    path = root / asset_id
    return path.is_file() and path.stat().st_size > SUNO_UPLOAD_LIMIT


def _asset_b64(database, root, job, asset_id):
    import base64
    with database() as db:
        row = db.execute('SELECT * FROM assets WHERE id=? AND url IS NULL', (asset_id,)).fetchone()
    if not row:
        raise ValueError('Ses kaydı bulunamadı.')
    path = root / asset_id
    if not path.is_file() or path.stat().st_size > SUNO_UPLOAD_LIMIT:
        raise ValueError('Ses kaydı 20 MB’tan büyük; Suno’ya elle yükle.')
    return base64.b64encode(path.read_bytes()).decode('ascii')


def _song_id_for(db, asset_id):
    for row in db.execute("SELECT assets,remote FROM suno_jobs WHERE state='tamam' ORDER BY updated DESC LIMIT 50"):
        assets = json.loads(row['assets'] or '[]')
        ids = json.loads(row['remote'] or '{}').get('ids', [])
        for idx, entry in enumerate(assets):
            if entry.get('asset') == asset_id and entry.get('clip'):
                return entry['clip']
            if entry.get('asset') == asset_id and ids:
                return ids[min(idx, len(ids) - 1)]
    return ''


# ---------------------------------------------------------------- söz (sahipten, birebir) ve vokal (6u kararı)

LYRICS_HEAD = re.compile(r'^\s*(söz|sözler|soz|sozler|güfte|gufte|lyrics?)\s*[:：]\s?(.*)$', re.IGNORECASE)
OTHER_HEAD = re.compile(r'^\s*(tarz|stil|style|başlık|baslik|title|not|notlar|vokal|vocal|kaynak|işlem|islem|süre|sure)\s*[:：]', re.IGNORECASE)
LYRICS_FILE = re.compile(r'(söz|soz|güfte|gufte|lyric)', re.IGNORECASE)
# L9 (Ö31): komut kalıbı yok — söz sohbete düz yazılır ya da adı ne olursa olsun .txt dosyasıyla gelir.
LYRICS_ASK = ('Sözleri bekliyorum: sohbete yaz ya da sözün olduğu .txt dosyasını ekle; gelince kendiliğinden '
              'üretirim. Sözü ben yazmam.')
AUDIO_FILE = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.oga', '.opus', '.flac')
GENERATED_HINT = re.compile(r'suno|tts|dublaj|flow|miks|mix|master|seslendirme|ritim', re.IGNORECASE)
SAMPLE_HINT = re.compile(r'kayıt|kayit|vokal|ses[\s_-]*örne|ses[\s_-]*ornek|voice|sample|demo|sesim', re.IGNORECASE)


def _trim_blank(lines):
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return '\n'.join(lines)


def lyrics_from_text(text):
    """Talimattaki söz: 'Söz:' başlığından sonraki satırlar (başka bir başlığa kadar) ya da ``` bloğu.
    İç satırlar birebir korunur; yalnız baştaki/sondaki boş satırlar atılır."""
    lines = str(text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    for idx, line in enumerate(lines):
        m = LYRICS_HEAD.match(line)
        if not m:
            continue
        body = [m.group(2)] if m.group(2).strip() else []
        for nxt in lines[idx + 1:]:
            if OTHER_HEAD.match(nxt) or nxt.strip().startswith('```'):
                break
            body.append(nxt)
        found = _trim_blank(body)
        if found.strip():
            return found
    fence = re.search(r'```[^\n]*\n(.*?)\n```', str(text or ''), re.S)
    if fence and fence.group(1).strip():
        return _trim_blank(fence.group(1).split('\n'))
    return ''


def owner_lyrics(db, root, work, goal):
    """Sahibin sözü: önce talimat, sonra eserdeki en yeni söz dosyası (.txt/.md). Model sözü hiç kullanılmaz."""
    found = lyrics_from_text(goal)
    if found:
        return found, 'talimat'
    for row in db.execute('SELECT id,name,size FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 60', (work,)):
        name = str(row['name'])
        if LYRICS_FILE.search(name) and name.lower().endswith(('.txt', '.md')) and 0 < int(row['size'] or 0) <= 64 * 1024:
            try:
                raw = (root / row['id']).read_bytes().decode('utf-8-sig')
            except (OSError, UnicodeDecodeError):
                continue
            text = _trim_blank(raw.replace('\r\n', '\n').replace('\r', '\n').split('\n'))
            if text.strip():
                return text, f'dosya: {name}'
    return '', ''


def _generated_ids(db):
    ids = set()
    for row in db.execute('SELECT assets FROM suno_jobs'):
        for entry in json.loads(row['assets'] or '[]'):
            if isinstance(entry, dict) and not entry.get('owner'):
                ids.add(entry.get('asset'))
    return ids


def ready_recordings(db, work):
    """Atölye'de hazır kayıtlar: bu eserin ses dosyaları + başka eserlerde adı kayıt/vokal/ses örneği olanlar
    (Suno/TTS/Flow çıktıları hariç). En yeni önce, en çok 3."""
    generated = _generated_ids(db)
    out = []
    for row in db.execute('SELECT a.id,a.name,a.work,a.created,w.title FROM assets a JOIN works w ON w.id=a.work '
                          'WHERE a.url IS NULL ORDER BY a.created DESC LIMIT 400'):
        name = str(row['name'])
        if not name.lower().endswith(AUDIO_FILE) or row['id'] in generated or GENERATED_HINT.search(name):
            continue
        if row['work'] == work or SAMPLE_HINT.search(name):
            out.append({'asset': row['id'], 'name': name, 'work': row['work'], 'work_title': row['title'], 'created': row['created']})
    return out[:3]


VOCAL_WORDS = {
    'enstrumantal': r'enstr[üu]mantal|s[öo]zs[üu]z|vokals[ıi]z|instrumental',
    'suno': r'vokali?\s*suno|suno\s*(s[öo]ylesin|seslendirsin|vokal)|suno.?nun\s*sesi',
    'kendi': r'kendi\s*ses|sesimle|sesimi|kayd[ıi]m|kayd[ıi]m[ıi]|benim\s*sesim',
}


def decide_vocal(db, work, goal, stage_vocal, since=''):
    """6u kararı: kayıt verildiyse o; hazır kayıt varsa ve belirtilmediyse sor; yoksa vokali Suno üretir.
    Döner: (vocal, voice_asset, options) — options doluysa soru sorulur."""
    low = str(goal or '').lower()
    stage = str(stage_vocal or '').lower()
    if stage.startswith('enstr') or re.search(VOCAL_WORDS['enstrumantal'], low):
        return 'enstrumantal', '', []
    recordings = ready_recordings(db, work)
    named = [r for r in recordings if r['name'].lower() in low]
    attached = [r for r in recordings if r['work'] == work and since and r['created'] >= since]
    if named or attached:
        return 'kendi', (named or attached)[0]['asset'], []
    if re.search(VOCAL_WORDS['suno'], low) or stage == 'suno':
        return 'suno', '', []
    wants_own = re.search(VOCAL_WORDS['kendi'], low) or stage == 'kendi'
    if recordings:
        options = [{'id': r['asset'], 'label': f"Kaydım: {r['name'][:40]}"} for r in recordings]
        options.append({'id': 'suno', 'label': 'Vokali Suno üretsin'})
        return 'sor', '', options
    if wants_own:
        return 'sor', '', [{'id': 'suno', 'label': 'Vokali Suno üretsin'}, {'id': 'bekle', 'label': 'Kaydımı ekleyeceğim'}]
    return 'suno', '', []


# ---------------------------------------------------------------- Müzisyen teslimi → Suno işi

STAGE_LINE = re.compile(r'^\s*[-*•]?\s*SUNO\s*(?:→|->|:)\s*(.+)$', re.IGNORECASE | re.MULTILINE)
KINDS = (('bölüm', 'bolum'), ('bolum', 'bolum'), ('replace', 'bolum'), ('stem', 'stem'), ('uzat', 'uzat'),
         ('extend', 'uzat'), ('cover', 'cover'), ('yeniden aranj', 'cover'), ('aranj', 'cover'), ('remix', 'cover'),
         ('kayıttan', 'kayittan'), ('kayittan', 'kayittan'), ('ses kayd', 'kayittan'), ('üret', 'uret'),
         ('uret', 'uret'), ('generate', 'uret'))

STAGE_RULE = ('Suno’da üretilecek ya da işlenecek müzik varsa teslimine her biri için ayrı bir satır yaz: '
              "'SUNO → işlem: <üret | uzat | cover | yeniden aranje | stem | bölüm değiştir | kayıttan> · başlık: <şarkı adı> · "
              "tarz: <Suno tarz istemi, İngilizce, en çok 200 karakter: tür, tempo, enstrümanlar, vokal rengi> · "
              "vokal: <suno | kendi | enstrümantal | belirtilmedi> · kaynak: <eserdeki şarkı dosyası (uzat/cover/stem/bölüm için)> · "
              "aralık: <0:45-1:10 (bölüm değiştir/uzat için)>'. Söz YAZMA ve değiştirme: Suno’ya yalnız sahibin sözü birebir gider, "
              'Atölye onu kendisi ekler. Atölye bu satırla Suno’da kendisi üretir (onay beklemez, kredi freniyle).')


def _seconds(text):
    m = re.fullmatch(r'(?:(\d{1,2}):)?(\d{1,2}(?:[.,]\d+)?)', text.strip())
    if not m:
        return None
    return round(int(m.group(1) or 0) * 60 + float(m.group(2).replace(',', '.')), 2)


def parse_stage(text):
    out = []
    for match in STAGE_LINE.finditer(str(text or '')):
        fields = {}
        for part in re.split(r'\s*[·|]\s*', match.group(1)):
            if ':' in part:
                key, value = part.split(':', 1)
                fields[key.strip().lower()] = value.strip()
        op = fields.get('işlem') or fields.get('islem') or 'üret'
        kind = next((k for word, k in KINDS if word in op.lower()), 'uret')
        span = re.split(r'\s*[-–]\s*', fields.get('aralık') or fields.get('aralik') or '')
        params = {}
        if len(span) == 2 and _seconds(span[0]) is not None and _seconds(span[1]) is not None:
            params = {'start': _seconds(span[0]), 'end': _seconds(span[1])}
        elif span and span[0] and _seconds(span[0]) is not None and kind == 'uzat':
            params = {'start': _seconds(span[0])}
        out.append({'kind': kind, 'title': (fields.get('başlık') or fields.get('baslik') or '')[:120],
                    'style': (fields.get('tarz') or fields.get('stil') or '')[:1000],
                    'vocal': (fields.get('vokal') or '').lower(), 'source': fields.get('kaynak') or '', 'params': params})
    return out[:4]


def _source_asset(db, work, name):
    rows = db.execute('SELECT id,name FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 200', (work,)).fetchall()
    audio = [r for r in rows if str(r['name']).lower().endswith(AUDIO_FILE)]
    if name:
        hit = next((r for r in audio if r['name'].lower() == name.lower()), None) or next(
            (r for r in audio if name.lower() in r['name'].lower()), None)
        if hit:
            return hit['id']
    generated = _generated_ids(db)
    return next((r['id'] for r in audio if r['id'] in generated), '')


def from_stage(db, root, work, job, text, goal='', since=''):
    """Müzisyen teslimindeki SUNO satırlarından iş açar (aynı teslim için bir kez). Söz sahipten birebir;
    vokal 6u kuralıyla. Yürütme arka planda (``run_pending``)."""
    rows = parse_stage(text)
    if not rows:
        return []
    olds = [dict(r) for r in db.execute("SELECT * FROM suno_jobs WHERE job=? ORDER BY created", (job,))]
    if olds:  # GEL-026-C2: düzeltilmiş teslim — yalnız değişen şarkı yeni iş açar (aynısı yeniden üretilmez)
        import keep_split
        for o in olds:
            try:
                o['params'] = json.loads(o['params'] or '{}')
            except ValueError:
                o['params'] = {}
        rows, stale = keep_split.suno_plan(rows, olds)
        for identity in stale:
            db.execute("UPDATE suno_jobs SET state='iptal',seen=1,note='Düzeltmeyle yenisi açıldı.',updated=? WHERE id=?",
                       (studio.stamp(), identity))
        if not rows:
            return []
    title = studio.work_row(db, work)['title']
    created = []
    for r in rows:
        state, reason, note, params = 'bekliyor', '', '', dict(r['params'])
        lyrics, source = ('', '')
        vocal, voice, options = ('enstrumantal', '', []) if r['kind'] == 'stem' else decide_vocal(db, work, goal, r['vocal'], since)
        needs_lyrics = r['kind'] in ('uret', 'kayittan', 'cover') and vocal != 'enstrumantal'
        if needs_lyrics or r['kind'] in ('uzat', 'bolum'):
            lyrics, source = owner_lyrics(db, root, work, goal)
        kind = 'kayittan' if (vocal == 'kendi' and r['kind'] == 'uret') else r['kind']
        source_asset = ''
        if kind in ('uzat', 'cover', 'stem', 'bolum'):
            source_asset = _source_asset(db, work, r['source'])
            if not source_asset:
                state, reason = 'soru', 'kaynak'
                note = 'Hangi şarkıyla çalışayım? Şarkı dosyasını esere ekle (adında şarkının adı geçsin); gelince kendiliğinden sürerim.'
        if vocal == 'sor' and state == 'bekliyor':
            state, reason = 'soru', 'vokal'
            params['options'] = options
            note = 'Vokal için hazır kaydın var: hangisini kullanayım, yoksa vokali Suno mu üretsin?'
            vocal = ''
        if needs_lyrics and not lyrics and state == 'bekliyor':
            state, reason = 'soru', 'soz'
            params['options'] = [{'id': 'enstrumantal', 'label': 'Enstrümantal üret'}]
            note = LYRICS_ASK
        if kind == 'uret':  # GEL-026-B6: önce kütüphanede ara (soğuk başlangıç: yalnız kayıt)
            kutuphane.lookup(db, work, 'suno', r['style'] or r['title'] or title, 'suno:' + job)
        created.append(create(db, work=work, kind=kind, job=job, title=r['title'] or title, style=r['style'],
                              lyrics=lyrics, lyrics_source=source, vocal=vocal, voice_asset=voice,
                              source_asset=source_asset, params=params, state=state, reason=reason, note=note))
    return created


def answer(db, root, identity, choice):
    """Tek satırlık sorunun cevabı: kayıt seçimi / Suno vokali / enstrümantal / bekle."""
    job = _row(db, identity)
    if job['state'] != 'soru':
        raise ValueError('Bu Suno işi soru beklemiyor.')
    params = {k: v for k, v in job['params'].items() if k != 'options'}
    fields = {'state': 'bekliyor', 'reason': '', 'note': ''}
    if choice == 'suno':
        fields['vocal'] = 'suno'
    elif choice == 'enstrumantal':
        fields['vocal'] = 'enstrumantal'
    elif choice == 'bekle':
        return {'ok': True, 'notice': 'Kaydını eserine eklediğinde soruyu yeniden göreceksin.'}
    elif re.fullmatch(r'[0-9a-f]{32}', str(choice or '')) and any(o.get('id') == choice for o in job['params'].get('options', [])):
        fields.update({'vocal': 'kendi', 'voice_asset': choice})
        if job['kind'] == 'uret':
            fields['kind'] = 'kayittan'
    else:
        raise ValueError('Seçeneklerden birini seç.')
    vocal = fields.get('vocal', job['vocal'])
    if job['kind'] in ('uret', 'kayittan', 'cover') and vocal != 'enstrumantal' and not job['lyrics']:
        goal = ''
        lyrics, source = owner_lyrics(db, root, job['work'], goal)
        if not lyrics:
            fields.update({'state': 'soru', 'reason': 'soz', 'note': LYRICS_ASK})
            params['options'] = [{'id': 'enstrumantal', 'label': 'Enstrümantal üret'}]
        else:
            import hashlib
            fields.update({'lyrics': lyrics, 'lyrics_source': source, 'lyrics_sha': hashlib.sha256(lyrics.encode()).hexdigest()})
    fields['params'] = json.dumps(params, ensure_ascii=False)
    fields['updated'] = studio.stamp()
    db.execute(f"UPDATE suno_jobs SET {','.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), identity))
    return {'ok': True, 'notice': 'Tamam; Suno’da sürüyorum.' if fields['state'] == 'bekliyor' else fields['note']}


def _asset_text(root, asset):
    path = root / asset
    try:
        if not 0 < path.stat().st_size <= 64 * 1024:
            return ''
        raw = path.read_bytes().decode('utf-8-sig')
    except (OSError, UnicodeDecodeError):
        return ''
    return _trim_blank(raw.replace('\r\n', '\n').replace('\r', '\n').split('\n'))


def _give_lyrics(db, job_id, lyrics, source):
    import hashlib
    db.execute("UPDATE suno_jobs SET state='bekliyor',reason='',note='',lyrics=?,lyrics_source=?,lyrics_sha=?,params='{}',"
               "updated=? WHERE id=?", (lyrics, source, hashlib.sha256(lyrics.encode()).hexdigest(), studio.stamp(), job_id))


def chat_lyrics(db, message):
    """L9 (Ö31): Meczup'un söz sorusuna sohbetten düz cevap (0 token) → (iş kimliği, söz) ya da None.

    Söz bekleyen iş varsa: "Söz:" başlıklı ya da ``` bloklu mesaj her zaman sözdür; başlıksız mesaj yalnız sorunun
    kendisi sohbetin son turuysa sözdür. Soru cümlesi, tek satırlık kısa sonuç komutu (düzelt / paylaş / sil /
    teşekkürler / geri al) ve "enstrümantal" söz sayılmaz (bunlar kendi yoluna gider)."""
    import chain_keeper
    import chain_voice
    import hashlib
    text = str(message or '').replace('\r\n', '\n').strip()
    if not text or len(text) > 8000:
        return None
    jobs = [dict(r) for r in db.execute("SELECT id FROM suno_jobs WHERE state='soru' AND reason='soz' "
                                        "ORDER BY updated DESC")]
    if not jobs:
        return None
    explicit = lyrics_from_text(text)
    if explicit:
        return jobs[0]['id'], explicit
    lines = [line for line in text.split('\n') if line.strip()]
    if text.endswith('?') or re.search(r'enstr[üu]mantal|s[öo]zs[üu]z', text, re.I):
        return None
    if len(lines) == 1 and (len(text.split()) < 3 or (len(text.split()) <= 8 and chain_keeper.read(text))):
        return None
    latest = chain_voice.latest_turn(db, 'meczup')
    for job in jobs:
        key = f"suno:{job['id']}:soru:soz"
        if latest == 'bildirim:' + hashlib.sha256(key.encode()).hexdigest()[:40]:
            return job['id'], _trim_blank(text.split('\n'))
    return None


def on_new_asset(db, root, work, asset, name):
    """Esere yeni dosya: söz dosyası sözü bekleyen işi sürdürür; kaynak şarkı bekleyeni bağlar; "Suno'da elle"
    işinin sonucu (adında şarkı adı ya da 'suno' geçen ses) o işe bağlanır. Belirsizse dokunmaz."""
    low = str(name).lower()
    touched = []
    waiting = db.execute("SELECT id FROM suno_jobs WHERE work=? AND state='soru' AND reason='soz'", (work,)).fetchall()
    if low.endswith(('.txt', '.md')) and (LYRICS_FILE.search(name) or waiting):
        # L9 (Ö31): söz bekleyen iş varken esere gelen metin dosyası, adında "söz" geçmese de sözdür.
        lyrics = _asset_text(root, asset)
        source = f'dosya: {name}'
        if not lyrics:
            lyrics, source = owner_lyrics(db, root, work, '')
        if lyrics:
            for row in waiting:
                _give_lyrics(db, row['id'], lyrics, source)
                touched.append(row['id'])
        return touched
    if not low.endswith(AUDIO_FILE):
        return touched
    for row in db.execute("SELECT * FROM suno_jobs WHERE work=? AND state='soru' AND reason='kaynak'", (work,)).fetchall():
        job = item(row)
        if job['title'].lower() in low or 'suno' in low:
            db.execute("UPDATE suno_jobs SET state='bekliyor',reason='',note='',source_asset=?,updated=? WHERE id=?",
                       (asset, studio.stamp(), job['id']))
            touched.append(job['id'])
    waiting = [item(r) for r in db.execute("SELECT * FROM suno_jobs WHERE work=? AND state='elle' ORDER BY created", (work,))]
    matched = [j for j in waiting if (j['title'] and j['title'].lower() in low) or 'suno' in low]
    if len(matched) == 1 or (len(waiting) == 1 and matched):
        job = matched[0]
        db.execute("UPDATE suno_jobs SET state='tamam',seen=0,assets=?,note=?,updated=? WHERE id=?",
                   (json.dumps([{'asset': asset, 'name': name, 'owner': True}], ensure_ascii=False),
                    f'Suno’dan getirdiğin “{name}” bu işe bağlandı.', studio.stamp(), job['id']))
        touched.append(job['id'])
        if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='music_ops'").fetchone():
            import music_room
            music_room.on_suno_done(db, job['id'], [{'asset': asset}])
    return touched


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
    if job['assets'] and all(a.get('owner') for a in job['assets']):
        db.execute("UPDATE suno_jobs SET state='elle',seen=0,assets='[]',note=?,updated=? WHERE id=?",
                   ('Bağlantı geri alındı; dosyan eserde duruyor.', studio.stamp(), identity))
        return {'ok': True, 'notice': 'Dosyanın bu işe bağlantısı geri alındı (dosya eserde duruyor).'}
    removed = remove_assets(db, root, [a for a in job['assets'] if not a.get('owner')])
    if job['remote'].get('clips'):
        db.execute("UPDATE suno_jobs SET state='secim',assets='[]',seen=1,note=?,updated=? WHERE id=?",
                   (f'{removed} dosya eserden kaldırıldı; sürümler Suno’da duruyor, istersen başkasını indir.',
                    studio.stamp(), identity))
        return {'ok': True, 'notice': f'{removed} Suno dosyası eserden kaldırıldı; sürümler Suno’da duruyor.'}
    kutuphane.suno_outcome(db, job, 'ret', reason='Sahip geri aldı')  # GEL-026-B6: aynı denemeye kredi harcanmaz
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

STATE_LABELS = {'bekliyor': 'Sırada', 'uretiliyor': 'Suno’da üretiliyor', 'tamam': 'Esere eklendi', 'secim': 'Dinle ve seç', 'onay': 'Onayını bekliyor',
                'elle': 'Suno’da elle', 'soru': 'Sorum var', 'hata': 'Durdu', 'baglanti': 'Suno bağlantısı bekleniyor',
                'geri-alindi': 'Geri alındı', 'iptal': 'İptal'}


def view(job, titles=None):
    return {'id': job['id'], 'work': job['work'], 'work_title': (titles or {}).get(job['work'], ''),
            'kind': job['kind'], 'kind_label': LABELS[job['kind']], 'state': job['state'],
            'state_label': STATE_LABELS.get(job['state'], job['state']), 'reason': job['reason'],
            'title': job['title'], 'style': job['style'], 'vocal': job['vocal'], 'note': job['note'],
            'lyrics': job['lyrics'] if job['state'] in ('elle', 'soru') else '',
            'lyrics_source': job['lyrics_source'], 'assets': job['assets'], 'params': job['params'],
            'clips': [{'id': c['id'], 'listen': (SONG_PAGE + c['id']) if c.get('id') else c.get('url', ''),
                       'downloaded': any(a.get('clip') == c['id'] for a in job['assets'])}
                      for c in (job['remote'].get('clips') or []) if c.get('id') or c.get('url')],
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
            'credits': credit_view(db), 'downloads': download_view(db), 'jobs': listing(db, work), 'studio': studio_advice(db),
            'music_ops': _music_listing(db, work)}


def _music_listing(db, work):
    try:
        import music_room
        return music_room.listing(db, work)
    except Exception:
        return []


def brief(db):
    """Bugün: dikkat isteyen Suno satırları (onay, elle, soru, hata, tamam/geri al)."""
    if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='suno_jobs'").fetchone():
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    rows = db.execute("SELECT * FROM suno_jobs WHERE seen=0 AND state IN ('onay','elle','soru','hata','tamam','baglanti','secim') "
                      "ORDER BY updated DESC LIMIT 4").fetchall()
    return [view(item(r), titles) for r in rows]


def studio_advice(db):
    """Suno Studio önerisi yalnız MCP üzerinden bir iş açıyorsa ve plan engeli dönüyorsa (gerekçesiyle)."""
    flag = _get(db, 'studio_needed')
    if not flag or _get(db, 'studio_dismissed'):
        return None
    return {'text': ('Suno MCP’de “' + flag.get('label', '') + '” aracı var ama planın izin vermiyor (' + flag.get('why', '')[:120]
                     + '). Suno Studio bu işi MCP üzerinden açıyorsa almaya değer; almak senin kararın.')}
