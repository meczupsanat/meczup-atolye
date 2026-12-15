"""GEL-026-D1 (b): Zamanlı iş — sahibin "her pazartesi / her sabah / her ay" dediği iş kendiliğinden yinelenir (0 token).

GEL-026 §4 D1-3 "zamanlanmış profesyonel bülten hattı"nın eksik halkası: Atölye'de yinelenen Meczup işi yoktu (yalnız
kaynak taramaları ve özet rutinleri). Sahip form doldurmaz; talimatın kendisinde söyler:

* **Yakalama** — sohbetten başlayan işin talimatında yineleme sözü varsa ("her pazartesi sabah 8'de", "her gün",
  "haftalık", "ayda bir") iş kaydedilir (``capture``); bu ilk sayıdır. Meczup aynı sohbete tek satır söyler.
* **Yineleme** — vakti gelince aynı talimat Meczup işi olarak yeniden açılır (``cycle`` → ``meczup_planner.defer``;
  süreci yine Meczup kurar). Sonuç işin verildiği sohbete gelir; e-postaysa alıcılar eserin listesinden (D1 e-posta
  teslimi), gönderim yine sahibin "gönder"iyle (S2).
* **Durdurma** — sahip doğal dille söyler ("bülteni durdur", "finans bültenini artık hazırlama"); ``reply`` 0 token
  eşler ve tek satırla kapatır. Şimdi bir sayı daha istenirse yeni talimat olağan iş olarak başlar.

Saat Türkiye saatidir (Europe/Istanbul; saat dilimi verisi yoksa UTC+3)."""
import json
import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

DAYS = (('pazartesi', 0), ('salı', 1), ('sali', 1), ('çarşamba', 2), ('carsamba', 2), ('perşembe', 3),
        ('persembe', 3), ('cumartesi', 5), ('cuma', 4), ('pazar', 6))
DAY_NAMES = ('pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi', 'pazar')
DEFAULT_HOUR = 9
_STOP = re.compile(r'\b(?:durdur\w*|birak\w*|iptal\w*|kapat\w*|sonlandir\w*|artik (?:\w+ ){0,2}(?:hazirlama\w*|'
                   r'gonderme\w*|yapma\w*|gelmesin|istemiyorum|olmasin))')
_SKIP = {'her', 'bir', 've', 'ile', 'icin', 'bu', 'su', 'artik', 'lutfen', 'hafta', 'gun', 'sabah', 'aksam', 'saat',
         'hazirla', 'yap', 'gonder', 'durdur', 'birak', 'iptal', 'kapat', 'listeme', 'listeye', 'bana', 'beni',
         'simdi', 'dene', 'deneme', 'calistir', 'beklemeden', 'sayi', 'sayisini', 'sayisi'}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def _tz():
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try:
            return ZoneInfo('Europe/Istanbul')
        except ZoneInfoNotFoundError:
            return timezone(timedelta(hours=3))
    except ImportError:
        return timezone(timedelta(hours=3))


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS zamanli_isler(
        id TEXT PRIMARY KEY, goal TEXT NOT NULL, work TEXT NOT NULL, conversation TEXT NOT NULL, rule TEXT NOT NULL,
        first_run TEXT NOT NULL, next_run TEXT NOT NULL, state TEXT NOT NULL, count INTEGER NOT NULL,
        last_run TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
    """)


# ------------------------------------------------------------------ yineleme sözü

def _hour(low):
    hit = re.search(r'\bsaat (\d{1,2})(?:[:.](\d{2}))?', low) or re.search(r'\b(\d{1,2})[:.](\d{2})\b', low) \
        or re.search(r"\b(\d{1,2})(?:'|’)?(?:de|da|te|ta)\b", low)
    if hit and 0 <= int(hit.group(1)) <= 23:
        minute = int(hit.group(2)) if hit.lastindex and hit.lastindex >= 2 and hit.group(2) else 0
        hour = int(hit.group(1))
        if re.search(r'\b(?:aksam|ogleden sonra)', low) and hour < 12:
            hour += 12
        return hour, min(minute, 59)
    if re.search(r'\bsabah', low):
        return 8, 0
    if re.search(r'\bogle', low):
        return 12, 0
    if re.search(r'\baksam', low):
        return 19, 0
    return DEFAULT_HOUR, 0


def parse(text):
    """Talimattaki yineleme → {'every': gun|hafta|ay, 'weekday', 'day', 'hour', 'minute'} ya da None."""
    low = _fold(text)
    hour, minute = _hour(low)
    for name, num in DAYS:
        folded = _fold(name)
        if re.search(r'\bher ' + folded + r'\b', low) or re.search(r'\b' + folded + r'(?:leri|lari)\b', low):
            return {'every': 'hafta', 'weekday': num, 'hour': hour, 'minute': minute}
    if re.search(r'\bher (?:gun|sabah|aksam|ogle)\b|\bgunde bir\b|\bher gunun\b', low):
        return {'every': 'gun', 'hour': hour, 'minute': minute}
    if re.search(r'\bher hafta\b|\bhaftalik\b|\bhaftada bir\b', low):
        return {'every': 'hafta', 'weekday': 0, 'hour': hour, 'minute': minute}
    if re.search(r'\bher ay\b|\baylik\b|\bayda bir\b', low):
        day = re.search(r"\bayin (\d{1,2})(?:'|’)?\w*", low)
        return {'every': 'ay', 'day': max(1, min(28, int(day.group(1)))) if day else 1, 'hour': hour, 'minute': minute}
    return None


def describe(rule):
    when = f"{rule['hour']:02d}:{rule['minute']:02d}"
    if rule['every'] == 'gun':
        return f'her gün {when}'
    if rule['every'] == 'hafta':
        return f"her {DAY_NAMES[rule['weekday']]} {when}"
    return f"her ayın {rule['day']}'i {when}"


def next_time(rule, after):
    """``after`` (UTC) sonrasındaki ilk vakit (UTC ISO)."""
    tz = _tz()
    local = after.astimezone(tz)
    cand = local.replace(hour=rule['hour'], minute=rule['minute'], second=0, microsecond=0)
    if rule['every'] == 'gun':
        if cand <= local:
            cand += timedelta(days=1)
    elif rule['every'] == 'hafta':
        cand += timedelta(days=(rule['weekday'] - cand.weekday()) % 7)
        if cand <= local:
            cand += timedelta(days=7)
    else:
        cand = cand.replace(day=rule['day'])
        if cand <= local:
            cand = (cand.replace(day=1) + timedelta(days=32)).replace(day=rule['day'])
    return cand.astimezone(timezone.utc).isoformat()


def _key(goal):
    return ' '.join(sorted(set(re.findall(r'\w{3,}', _fold(goal)))))


# ------------------------------------------------------------------ kayıt

def capture(db, goal, work, conversation, first_run, now=None):
    """Sohbetten başlayan işte yineleme sözü varsa kaydeder. Döner: sohbete tek satır ya da ''."""
    rule = parse(goal)
    if not rule:
        return ''
    initialize(db)
    now = now or datetime.now(timezone.utc)
    for row in db.execute("SELECT id,goal FROM zamanli_isler WHERE conversation=? AND state='acik'", (conversation,)):
        if _key(row['goal']) == _key(goal):
            return ''  # aynı iş zaten yineleniyor (yeniden başlatma / geri alıp yeniden verme)
    stamp = now.isoformat()
    db.execute('INSERT INTO zamanli_isler VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), str(goal)[:4000], work or '', conversation, json.dumps(rule), first_run or '',
                next_time(rule, now), 'acik', 1, stamp, stamp, stamp))
    return f'Bunu {describe(rule)} yeniden hazırlarım; sonucu buraya getiririm.'


def active(db, conversation=None):
    if not _has(db, 'zamanli_isler'):
        return []
    sql = "SELECT * FROM zamanli_isler WHERE state='acik'" + (' AND conversation=?' if conversation else '')
    return [dict(r) for r in db.execute(sql + ' ORDER BY created', (conversation,) if conversation else ())]


def _resolve_work(db, row):
    if row['work']:
        return row['work']
    run = row['first_run']
    if run.startswith('wait:') and _has(db, 'meczup_plan_waits'):
        hit = db.execute('SELECT run FROM meczup_plan_waits WHERE id=?', (run[5:],)).fetchone()
        run = hit[0] if hit else ''
    hit = db.execute('SELECT work FROM personal_runs WHERE id=?', (run,)).fetchone() if run and _has(
        db, 'personal_runs') else None
    if hit and hit[0]:
        db.execute('UPDATE zamanli_isler SET work=? WHERE id=?', (hit[0], row['id']))
        return hit[0]
    return ''


def _launch(db, row, now, *, advance=True):
    """Zamanlı işin bir sayısını Meczup işi olarak açar (plan arka planda; sonuç aynı sohbete)."""
    import meczup_intent
    import meczup_planner
    rule = json.loads(row['rule'])
    work = _resolve_work(db, row)
    number = row['count'] + 1
    brief = (row['goal'] + f'\n\nZamanlı iş: {number}. sayı ({describe(rule)}). Önceki sayıları tekrar etme; '
             'bugünün güncel olanını yaz.')
    payload = {'action': 'launch', 'route': 'meczup', 'work': work, 'brief': brief,
               'title': row['goal'].splitlines()[0][:90], 'request_id': studio.identifier(),
               'work_choice': '' if work else 'new'}
    try:
        scope = meczup_intent.parse_conversation(row['conversation'])
    except ValueError:
        scope = {'kind': 'meczup'}
    if scope['kind'] == 'room':
        payload.update({'route': 'agent' if scope['agent'] else 'room', 'room': scope['room'],
                        'agent': scope['agent']})
    meczup_intent.initialize(db)
    wait_id = meczup_planner.defer(db, payload, work=work)
    meczup_intent.link(db, 'zamanli:' + wait_id, intent='instruction', state='waiting', work=work,
                       run=meczup_intent.WAIT_PREFIX + wait_id, goal=row['goal'], reason='Zamanlı iş',
                       conversation=row['conversation'])
    db.execute('UPDATE zamanli_isler SET next_run=?,count=?,last_run=?,updated=? WHERE id=?',
               (next_time(rule, now) if advance else row['next_run'], number, meczup_intent.WAIT_PREFIX + wait_id,
                now.isoformat(), row['id']))


def cycle(db, now=None):
    """Vakti gelen zamanlı işler Meczup işi olarak yeniden açılır (plan arka planda; sonuç aynı sohbete). Döner: sayı."""
    if not _has(db, 'zamanli_isler'):
        return 0
    now = now or datetime.now(timezone.utc)
    started = 0
    for row in db.execute("SELECT * FROM zamanli_isler WHERE state='acik' AND next_run<=? ORDER BY next_run LIMIT 3",
                          (now.isoformat(),)).fetchall():
        _launch(db, dict(row), now)
        started += 1
    return started


# ------------------------------------------------------------------ durdurma

def _words(text):
    return {w for w in re.findall(r'\w{3,}', _fold(text)) if w not in _SKIP}


def _stem(word):
    return word[:5]


_NOW = re.compile(r'\bsimdi\b.*\b(?:dene\w*|hazirla\w*|calistir\w*|bir sayi\w*|gonder\w*|yap\w*)'
                  r'|\b(?:dene\w*|hazirla\w*|calistir\w*)\b.*\bsimdi\b|\bbeklemeden\b')


def reply(db, message, conversation='meczup'):
    """"Bülteni durdur / artık hazırlama": eşleşen zamanlı iş kapanır; "bülteni şimdi bir dene": vaktini beklemeden
    bir sayı açılır, sıradaki vakit değişmez (GEL-026-D3 "şimdi dene"). 0 token. Döner: tek satır ya da None."""
    low = _fold(message)
    now_run = bool(_NOW.search(low)) and not _STOP.search(low)
    if not low or low.endswith('?') or len(low) > 300 or not (_STOP.search(low) or now_run):
        return None
    rows = active(db, conversation) or active(db)
    if not rows:
        return None
    said = {_stem(w) for w in _words(message)}
    scored = [(len(said & {_stem(w) for w in _words(r['goal'])}), r) for r in rows]
    best = max(s for s, _ in scored)
    hits = [r for s, r in scored if s == best]
    if now_run:  # "şimdi" yalnız sözün tamamı o zamanlı işi anlatıyorsa (yeni talimat ona karışmasın)
        hits = [r for r in hits if said and said <= {_stem(w) for w in _words(r['goal'])}]
        if not hits or best == 0:
            return None
    if best == 0:
        if not re.search(r'\b(?:zamanli|her hafta|her gun|rutin|tekrar eden|yinelenen)', low) or len(rows) != 1:
            return None
        hits = rows
    if len(hits) > 1:
        names = ', '.join('“' + ' '.join(r['goal'].split()[:6]) + '…”' for r in hits[:3])
        return f"Hangisini {'şimdi hazırlayayım' if now_run else 'durdurayım'}: {names}?"
    row = hits[0]
    rule = json.loads(row['rule'])
    if now_run:
        _launch(db, row, datetime.now(timezone.utc), advance=False)
        return (f"Tamam, bir sayısını şimdi hazırlıyorum; sonucu buraya getiririm. Sıradaki yine "
                f"{describe(rule)}.")
    db.execute("UPDATE zamanli_isler SET state='durdu',updated=? WHERE id=?", (studio.stamp(), row['id']))
    words = row['goal'].split()
    short = ' '.join(words[:14]) + ('…' if len(words) > 14 else '')
    return f"Tamam, “{short}” artık {describe(rule)} kendiliğinden gelmeyecek."
