"""M19 · Önce/sonra karşılaştırmasını Atölye kurar (sahip, 6 Aralık 00:57; M3b-2'de kalkan elle ölçüm defterinin yerine).

Sahip bir videonun kapağını, başlığını ya da açıklamasını değiştirince (YouTube Studio'da ya da Atölye'den) hiçbir şey
yazmaz, hiçbir şey seçmez. Raporlama işçisi (0 token, yalnız okuma):

* **Fark eder.** Takipteki videolar (``youtube_tracking``) ve Atölye'den yayımlanan YouTube videoları günde bir kez
  okunur: başlık, açıklama özeti ve küçük resmin özeti (``thumbnail_digest``; belirteç gönderilmez). İlk okuma taban
  olur; sonraki okumada fark varsa bir değişiklik kaydı açılır (``video_changes``).
* **Pencereyi kendisi kurar.** Önceki dönem: son "değişmemiş" okumanın gününden önceki en çok 7 kapanmış gün (videonun
  yayımından sonrası; 3 günden azsa karşılaştırma kurulmaz). Sonraki dönem: değişikliğin fark edildiği günden sonraki
  7 gün. Arada iki okuma arası 7 günden uzunsa (cihaz kapalı kaldıysa) değişikliğin günü belirsizdir, kurulmaz.
  Sonraki dönemde yeni bir değişiklik olursa ikisi birleşir (önceki dönem aynı kalır, sonraki dönem yeniden başlar).
* **Ölçer ve söyler.** Sonraki dönem kapanıp YouTube verisi oturunca (2 gün) iki dönem bağlı kanaldan okunur, günlük
  ortalama izlenme karşılaştırılır ve Meczup sohbetine tek satır düşer ("«…» videosunda kapak değişikliğinden sonraki
  7 günde günlük izlenme %58 arttı (önceki 7 gün ort. 12 → 19)."). Satır eserin Analiz odasına kanıtlı çalışma
  gözlemi olarak da yazılır (oda açıksa). Ölçüm üç denemede alınamazsa tek satır neden.
Karar istemez; Bugün'e düşmez.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import workspace_tools as studio

CHECK_HOURS = 20
WINDOW_DAYS = 7
MIN_BEFORE_DAYS = 3
MAX_GAP_DAYS = 7
LAG_DAYS = 2
MAX_FAILURES = 3
RETRY_HOURS = 6
PER_CYCLE = 5
KIND_ORDER = ('kapak', 'başlık', 'açıklama')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS video_fingerprints(
            account TEXT NOT NULL, video TEXT NOT NULL, work TEXT NOT NULL, title TEXT NOT NULL,
            description_sha TEXT NOT NULL, thumb_sha TEXT NOT NULL, published TEXT NOT NULL DEFAULT '',
            checked TEXT NOT NULL, PRIMARY KEY(account, video));
        CREATE TABLE IF NOT EXISTS video_changes(
            id TEXT PRIMARY KEY, work TEXT NOT NULL, account TEXT NOT NULL, video TEXT NOT NULL,
            title TEXT NOT NULL, kinds TEXT NOT NULL, before_start TEXT NOT NULL, before_end TEXT NOT NULL,
            after_start TEXT NOT NULL, after_end TEXT NOT NULL, state TEXT NOT NULL,
            failures INTEGER NOT NULL DEFAULT 0, result TEXT NOT NULL DEFAULT '', line TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS video_changes_open ON video_changes(state, after_end);
    """)


def _pacific():
    """YouTube raporlarının takvim günü (Pasifik). Saat dilimi veritabanı yoksa açılış düşmesin: sabit −8 saat."""
    try:
        return ZoneInfo('America/Los_Angeles')
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-8))


def _day(moment):
    value = moment if isinstance(moment, datetime) else datetime.fromisoformat(str(moment))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(_pacific()).date()


def _parse(stamp):
    value = datetime.fromisoformat(str(stamp))
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ izlenen videolar

def watched(db, account):
    """Takipteki ve Atölye'den yayımlanan YouTube videoları: [{'work','account','video'}]."""
    import youtube_test
    out, seen = [], set()
    if _has(db, 'youtube_tracking'):
        for row in db.execute('SELECT work,account,video FROM youtube_tracking WHERE enabled=1 AND account=?', (account,)):
            if row['video'] not in seen:
                seen.add(row['video'])
                out.append(dict(row))
    if _has(db, 'publication'):
        for row in db.execute("SELECT work,account,result FROM publication WHERE platform='YouTube' AND status='Yayımlandı' "
                              "AND work IS NOT NULL AND account=? ORDER BY created DESC LIMIT 200", (account,)):
            try:
                video = youtube_test.video_id(row['result'] or '')
            except (ValueError, TypeError):
                continue
            if video and video not in seen:
                seen.add(video)
                out.append({'work': row['work'], 'account': row['account'], 'video': video})
    return out


def fingerprint(youtube, account, video):
    """Videonun okunan hâli (yalnız okuma). Küçük resim okunamazsa kapak özeti boş kalır (o tur karşılaştırılmaz)."""
    meta = youtube.episode_metadata(account, video)
    snippet = meta.get('snippet') or {}
    thumbs = snippet.get('thumbnails') or {}
    url = (thumbs.get('medium') or thumbs.get('default') or {}).get('url') or ''
    thumb = ''
    if url:
        try:
            thumb = youtube.thumbnail_digest(url)
        except Exception:  # görsel sunucusu: kapak bu tur karşılaştırılmaz
            thumb = ''
    return {'title': str(snippet.get('title') or '')[:300],
            'description_sha': hashlib.sha256(str(snippet.get('description') or '').encode()).hexdigest(),
            'thumb_sha': thumb, 'published': str(snippet.get('publishedAt') or ''),
            'public': (meta.get('status') or {}).get('privacyStatus') == 'public'}


def observe(db, item, fp, now):
    """Okunan hâli tabanla karşılaştırır; fark varsa değişiklik kaydı açar ya da açık olanla birleştirir."""
    initialize(db)
    prev = db.execute('SELECT * FROM video_fingerprints WHERE account=? AND video=?',
                      (item['account'], item['video'])).fetchone()
    stamp = now.isoformat(timespec='microseconds')
    if not prev:
        db.execute('INSERT INTO video_fingerprints VALUES(?,?,?,?,?,?,?,?)',
                   (item['account'], item['video'], item['work'], fp['title'], fp['description_sha'], fp['thumb_sha'],
                    fp['published'], stamp))
        return None
    kinds = []
    if fp['thumb_sha'] and prev['thumb_sha'] and fp['thumb_sha'] != prev['thumb_sha']:
        kinds.append('kapak')
    if fp['title'] != prev['title']:
        kinds.append('başlık')
    if fp['description_sha'] != prev['description_sha']:
        kinds.append('açıklama')
    db.execute('UPDATE video_fingerprints SET work=?,title=?,description_sha=?,thumb_sha=?,published=?,checked=? '
               'WHERE account=? AND video=?',
               (item['work'], fp['title'], fp['description_sha'], fp['thumb_sha'] or prev['thumb_sha'],
                fp['published'] or prev['published'], stamp, item['account'], item['video']))
    if not kinds or not fp['public']:
        return None
    prev_day, cur_day = _day(prev['checked']), _day(now)
    if (cur_day - prev_day).days > MAX_GAP_DAYS:
        return None  # cihaz uzun süre kapalıydı: değişikliğin günü belirsiz
    after_start = cur_day + timedelta(days=1)
    after_end = after_start + timedelta(days=WINDOW_DAYS - 1)
    open_row = db.execute("SELECT * FROM video_changes WHERE account=? AND video=? AND state='waiting'",
                          (item['account'], item['video'])).fetchone()
    if open_row:  # sonraki dönemde yeni değişiklik: birleşir, önceki dönem aynı kalır
        merged = [k for k in KIND_ORDER if k in set(json.loads(open_row['kinds'])) | set(kinds)]
        db.execute('UPDATE video_changes SET kinds=?,title=?,after_start=?,after_end=?,updated=? WHERE id=?',
                   (json.dumps(merged, ensure_ascii=False), fp['title'], after_start.isoformat(), after_end.isoformat(),
                    stamp, open_row['id']))
        return open_row['id']
    before_end = prev_day - timedelta(days=1)
    before_start = before_end - timedelta(days=WINDOW_DAYS - 1)
    published = fp['published'] or prev['published']
    if published:
        before_start = max(before_start, _day(published) + timedelta(days=1))
    if (before_end - before_start).days + 1 < MIN_BEFORE_DAYS:
        return None  # video çok yeni: önceki dönem karşılaştırmaya yetmez
    identity = studio.identifier()
    db.execute("INSERT INTO video_changes(id,work,account,video,title,kinds,before_start,before_end,after_start,after_end,"
               "state,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,'waiting',?,?)",
               (identity, item['work'], item['account'], item['video'], fp['title'],
                json.dumps([k for k in KIND_ORDER if k in kinds], ensure_ascii=False), before_start.isoformat(),
                before_end.isoformat(), after_start.isoformat(), after_end.isoformat(), stamp, stamp))
    return identity


# ------------------------------------------------------------------ karşılaştırma

def _average(report):
    rows = [r for r in report.get('daily') or [] if isinstance(r, dict)]
    if len(rows) < MIN_BEFORE_DAYS:
        return None, len(rows)
    return sum(r.get('views', 0) for r in rows) / len(rows), len(rows)


def _kinds_text(kinds):
    names = [k for k in KIND_ORDER if k in kinds]
    return ' ve '.join(names) if names else 'görünüm'


def compare_line(title, kinds, before, after, before_days):
    """Tek satır: «…» videosunda kapak değişikliğinden sonraki 7 günde günlük izlenme %58 arttı (önceki 7 gün ort. 12 → 19)."""
    what = _kinds_text(kinds)
    head = f'«{title[:70]}» videosunda {what} değişikliğinden sonraki {WINDOW_DAYS} günde günlük izlenme'
    tail = f'(önceki {before_days} gün ort. {before:.0f} → {after:.0f})'
    if before <= 0:
        return f'{head} ortalaması {after:.0f}; önceki {before_days} günde izlenme yoktu.'
    pct = round((after - before) * 100 / before)
    if abs(pct) < 3:
        return f'{head} neredeyse değişmedi {tail}.'
    return f'{head} %{abs(pct)} {"arttı" if pct > 0 else "azaldı"} {tail}.'


def ready(db, now):
    if not _has(db, 'video_changes'):
        return []
    limit = (_day(now) - timedelta(days=LAG_DAYS + 1)).isoformat()
    retry = now - timedelta(hours=RETRY_HOURS)
    rows = [dict(r) for r in db.execute("SELECT * FROM video_changes WHERE state='waiting' AND after_end<=? "
                                        "ORDER BY after_end LIMIT 20", (limit,))]
    return [r for r in rows if not r['failures'] or _parse(r['updated']) <= retry][:3]


def _say(db, key, line):
    import chain_voice
    if _has(db, 'meczup_conversation'):
        chain_voice.post(db, key, line)


def _lesson(db, change, line, evidence):
    import learning_loop
    rooms = json.loads(studio.work_row(db, change['work'])['rooms'])
    for room, agent in (('analysis', 'Performans Analisti'), ('social', 'YouTube')):
        if room in rooms:
            try:
                learning_loop.record(db, work=change['work'], room=room, agent=agent, subject='once-sonra:' + change['id'],
                                     kind='verified_result', note=line, evidence=json.dumps(evidence, ensure_ascii=False))
            except ValueError:
                pass
            return


def measure(database, youtube, change, now):
    """İki dönemi bağlı kanaldan okur (yalnız okuma), satırı yazar. Döner: satır ya da ''."""
    try:
        before = youtube.episode_analytics(change['account'], change['video'], change['before_start'], change['before_end'])
        after = youtube.episode_analytics(change['account'], change['video'], change['after_start'], change['after_end'])
        b_avg, b_days = _average(before)
        a_avg, a_days = _average(after)
        if b_avg is None or a_avg is None:
            raise ValueError('YouTube günlük verisi iki dönemde de en az 3 gün dönmedi.')
    except Exception as exc:  # ağ, yetki, eksik veri: yeniden dener, üçüncüde tek satır neden
        error = str(exc)[:240] or type(exc).__name__
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            failures = change['failures'] + 1
            if failures < MAX_FAILURES:
                db.execute('UPDATE video_changes SET failures=?,error=?,updated=? WHERE id=? AND state=?',
                           (failures, error, now.isoformat(timespec='microseconds'), change['id'], 'waiting'))
                return ''
            line = (f'«{change["title"][:70]}» videosundaki {_kinds_text(json.loads(change["kinds"]))} değişikliğinin '
                    f'önce/sonra karşılaştırmasını kuramadım: {error}')
            db.execute("UPDATE video_changes SET state='failed',failures=?,error=?,line=?,updated=? WHERE id=?",
                       (failures, error, line, now.isoformat(timespec='microseconds'), change['id']))
            _say(db, 'once-sonra:' + change['id'], line)
            return line
    kinds = json.loads(change['kinds'])
    line = compare_line(change['title'], kinds, b_avg, a_avg, b_days)
    evidence = {'video': change['video'], 'kinds': kinds,
                'before': {'start': change['before_start'], 'end': change['before_end'], 'days': b_days,
                           'daily_views': round(b_avg, 2)},
                'after': {'start': change['after_start'], 'end': change['after_end'], 'days': a_days,
                          'daily_views': round(a_avg, 2)}}
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        done = db.execute("UPDATE video_changes SET state='done',result=?,line=?,updated=? WHERE id=? AND state='waiting'",
                          (json.dumps(evidence, ensure_ascii=False), line, now.isoformat(timespec='microseconds'),
                           change['id'])).rowcount
        if not done:
            return ''
        _say(db, 'once-sonra:' + change['id'], line)
        _lesson(db, change, line, evidence)
    return line


def cycle(database, youtube, stop=None, now=None):
    """Raporlama işçisi turu: okur, fark eder, dönemi kapanan karşılaştırmaları ölçüp söyler. Döner: söylenen satırlar."""
    account = youtube.account() if youtube is not None else None
    if not account:
        return []
    now = now or datetime.now(timezone.utc)
    limit = (now - timedelta(hours=CHECK_HOURS)).isoformat(timespec='microseconds')
    with database() as db:
        initialize(db)
        checked = {(r['account'], r['video']): r['checked'] for r in db.execute('SELECT account,video,checked FROM video_fingerprints')}
        due = [w for w in watched(db, account['id']) if checked.get((w['account'], w['video']), '') <= limit][:PER_CYCLE]
    for item in due:
        if stop is not None and stop.is_set():
            return []
        try:
            fp = fingerprint(youtube, item['account'], item['video'])
        except Exception:  # okunamadı: sonraki tur yeniden
            continue
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            observe(db, item, fp, now)
    lines = []
    with database() as db:
        waiting = ready(db, now)
    for change in waiting:
        if stop is not None and stop.is_set():
            break
        line = measure(database, youtube, change, now)
        if line:
            lines.append(line)
    return lines

