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

M28 · Instagram/X/TikTok'ta da aynı (sahip, 9 Aralık 13:29). M21-c'nin izlediği gönderiler (Atölye'den ya da M21-b ile
elle paylaşılıp bağlantısı verilen) bağlı hesaptan günde bir kez okunur: metnin ve kapağın özeti ile o anki toplamlar
(``social_metrics.Reader.look``). Metin ya da kapak değişince değişiklik kaydı açılır (``social_changes``). Bu üç
platform gönderi başına geriye dönük günlük kırılım vermez; karşılaştırma toplamların farkıyla kurulur: önceki dönem,
son değişmemiş okumadan geriye en çok 7 gün içindeki en eski toplam (M21-c ölçümü, günlük okuma ya da yayım anının
sıfırı) ile o okuma arası; sonraki dönem, değişikliğin fark edildiği andaki toplam ile 7 gün sonra yapılan ek okumanın
farkı. Satırda bu açıkça söylenir. Aynı tek satır + Analiz odasına kanıtlı gözlem.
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


def _kinds_text(kinds, order=KIND_ORDER):
    names = [k for k in order if k in kinds]
    return ' ve '.join(names) if names else 'görünüm'


def compare_line(title, kinds, before, after, before_days, *, where='videosunda', metric='izlenme', note='',
                 order=KIND_ORDER):
    """Tek satır: «…» videosunda kapak değişikliğinden sonraki 7 günde günlük izlenme %58 arttı (önceki 7 gün ort. 12 → 19)."""
    what = _kinds_text(kinds, order)
    head = f'«{title[:70]}» {where} {what} değişikliğinden sonraki {WINDOW_DAYS} günde günlük {metric}'
    extra = f'; {note}' if note else ''
    tail = f'(önceki {before_days} gün ort. {before:.0f} → {after:.0f}{extra})'
    if before <= 0:
        return f'{head} ortalaması {after:.0f}; önceki {before_days} günde {metric} yoktu{extra}.'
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


def _lesson(db, change, line, evidence, agents=(('analysis', 'Performans Analisti'), ('social', 'YouTube'))):
    import learning_loop
    rooms = json.loads(studio.work_row(db, change['work'])['rooms'])
    for room, agent in agents:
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



# ------------------------------------------------------------------ M28 · Instagram/X/TikTok

SOCIAL_KINDS = ('kapak', 'metin')
SOCIAL_WATCH_DAYS = 90
SOCIAL_METRICS = (('views', 'izlenme'), ('likes', 'beğeni'), ('comments', 'yorum'))
SOCIAL_NOTE = 'platform günlük kırılım vermediği için toplamların farkından'
SOCIAL_AGENTS = (('analysis', 'Performans Analisti'), ('social', 'Sosyal Medya Koordinatörü'))
WHERE = {'Instagram': 'Instagram gönderisinde', 'X': 'X gönderisinde', 'TikTok': 'TikTok videosunda'}


def initialize_social(db):
    import social_metrics
    social_metrics.initialize(db)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS social_fingerprints(
            publication TEXT PRIMARY KEY, text_sha TEXT NOT NULL, cover_sha TEXT NOT NULL, checked TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS social_changes(
            id TEXT PRIMARY KEY, publication TEXT NOT NULL, work TEXT NOT NULL, platform TEXT NOT NULL,
            account TEXT NOT NULL, ref TEXT NOT NULL, title TEXT NOT NULL, kinds TEXT NOT NULL,
            before_a TEXT NOT NULL, before_b TEXT NOT NULL, after_a TEXT NOT NULL, after_due TEXT NOT NULL,
            state TEXT NOT NULL, failures INTEGER NOT NULL DEFAULT 0, result TEXT NOT NULL DEFAULT '',
            line TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS social_changes_open ON social_changes(state, after_due);
    """)


def social_watched(db, now):
    """M21-c'nin okuyabildiği (kimliği çözülmüş) son 90 günün eserli gönderileri."""
    since = (now - timedelta(days=SOCIAL_WATCH_DAYS)).isoformat()
    return studio.rows(db.execute("""
        SELECT s.publication,s.work,s.platform,s.account,s.ref,s.title,s.published,f.checked FROM social_metric_posts s
        LEFT JOIN social_fingerprints f ON f.publication=s.publication
        WHERE s.kind='id' AND s.ref!='' AND s.state IN ('active','done') AND s.published>=?
        ORDER BY COALESCE(f.checked,'')""", (since,)))


def _point(at, metrics):
    return {'at': at if isinstance(at, str) else at.isoformat(timespec='microseconds'), 'metrics': metrics}


def _before_start(db, post, prev_checked):
    """Önceki dönemin başı: son değişmemiş okumadan geriye en çok 7 gün içindeki en eski toplam."""
    floor = _parse(prev_checked) - timedelta(days=WINDOW_DAYS)
    published = _parse(post['published'])
    if published >= floor:  # yayım anında toplamlar sıfırdır
        return _point(published, {k: 0 for k, _ in SOCIAL_METRICS})
    row = db.execute('SELECT read_at,metrics FROM social_post_reads WHERE publication=? AND read_at>=? '
                     'ORDER BY read_at LIMIT 1', (post['publication'], floor.isoformat(timespec='microseconds'))).fetchone()
    return _point(row['read_at'], json.loads(row['metrics'])) if row else None


def observe_social(db, post, look, now):
    """Okunan hâli tabanla karşılaştırır; metin/kapak değiştiyse değişiklik kaydı açar ya da açık olanla birleştirir."""
    import social_metrics
    initialize_social(db)
    stamp = now.isoformat(timespec='microseconds')
    metrics = look['metrics']
    prev = db.execute('SELECT * FROM social_fingerprints WHERE publication=?', (post['publication'],)).fetchone()
    prev_read = None
    if prev:
        prev_read = db.execute('SELECT metrics FROM social_post_reads WHERE publication=? AND read_at=?',
                               (post['publication'], prev['checked'])).fetchone()
    social_metrics.note_reading(db, post['publication'], metrics, now)
    if not prev:
        db.execute('INSERT INTO social_fingerprints VALUES(?,?,?,?)',
                   (post['publication'], look['text_sha'], look['cover_sha'], stamp))
        return None
    kinds = []
    if look['cover_sha'] and prev['cover_sha'] and look['cover_sha'] != prev['cover_sha']:
        kinds.append('kapak')
    if look['text_sha'] != prev['text_sha']:
        kinds.append('metin')
    db.execute('UPDATE social_fingerprints SET text_sha=?,cover_sha=?,checked=? WHERE publication=?',
               (look['text_sha'], look['cover_sha'] or prev['cover_sha'], stamp, post['publication']))
    if not kinds or (now - _parse(prev['checked'])).days > MAX_GAP_DAYS:
        return None  # değişiklik yok ya da cihaz uzun süre kapalıydı (değişikliğin anı belirsiz)
    after_due = (now + timedelta(days=WINDOW_DAYS)).isoformat(timespec='microseconds')
    open_row = db.execute("SELECT * FROM social_changes WHERE publication=? AND state='waiting'",
                          (post['publication'],)).fetchone()
    if open_row:  # sonraki dönemde yeni değişiklik: birleşir, önceki dönem aynı kalır
        merged = [k for k in SOCIAL_KINDS if k in set(json.loads(open_row['kinds'])) | set(kinds)]
        db.execute('UPDATE social_changes SET kinds=?,after_a=?,after_due=?,updated=? WHERE id=?',
                   (json.dumps(merged, ensure_ascii=False), json.dumps(_point(now, metrics)), after_due, stamp,
                    open_row['id']))
        return open_row['id']
    if not prev_read:
        return None
    start = _before_start(db, post, prev['checked'])
    end = _point(prev['checked'], json.loads(prev_read['metrics']))
    if not start or (_parse(end['at']) - _parse(start['at'])) < timedelta(days=MIN_BEFORE_DAYS):
        return None  # önceki dönem karşılaştırmaya yetmez
    identity = studio.identifier()
    db.execute("INSERT INTO social_changes(id,publication,work,platform,account,ref,title,kinds,before_a,before_b,after_a,"
               "after_due,state,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'waiting',?,?)",
               (identity, post['publication'], post['work'], post['platform'], post['account'], post['ref'], post['title'],
                json.dumps(kinds, ensure_ascii=False), json.dumps(start), json.dumps(end),
                json.dumps(_point(now, metrics)), after_due, stamp, stamp))
    return identity


def _rate(a, b, key):
    first, last = a['metrics'].get(key), b['metrics'].get(key)
    days = (_parse(b['at']) - _parse(a['at'])).total_seconds() / 86400
    if first is None or last is None or days <= 0:
        return None, days
    return max(last - first, 0) / days, days


def social_compare(change, now_point):
    """İki dönemin günlük ortalaması, ilk ortak ölçüte göre (izlenme → beğeni → yorum). Döner: (satır, kanıt)."""
    before_a, before_b = json.loads(change['before_a']), json.loads(change['before_b'])
    after_a = json.loads(change['after_a'])
    kinds = json.loads(change['kinds'])
    for key, word in SOCIAL_METRICS:
        before, b_days = _rate(before_a, before_b, key)
        after, a_days = _rate(after_a, now_point, key)
        if before is None or after is None:
            continue
        line = compare_line(change['title'], kinds, before, after, round(b_days), where=WHERE[change['platform']],
                            metric=word, note=SOCIAL_NOTE, order=SOCIAL_KINDS)
        evidence = {'platform': change['platform'], 'post': change['ref'], 'kinds': kinds, 'metric': key,
                    'method': 'toplam farkı', 'before': {'from': before_a, 'to': before_b, 'daily': round(before, 2)},
                    'after': {'from': after_a, 'to': now_point, 'daily': round(after, 2)}}
        return line, evidence
    raise ValueError('platform iki dönemde de ortak bir sayı (izlenme, beğeni ya da yorum) vermedi')


def social_ready(db, now):
    if not _has(db, 'social_changes'):
        return []
    retry = now - timedelta(hours=RETRY_HOURS)
    rows = studio.rows(db.execute("SELECT * FROM social_changes WHERE state='waiting' AND after_due<=? "
                                  "ORDER BY after_due LIMIT 20", (now.isoformat(timespec='microseconds'),)))
    return [r for r in rows if not r['failures'] or _parse(r['updated']) <= retry][:3]


def measure_social(database, reader, change, now):
    """7 gün sonra ek okuma yapar (yalnız okuma), satırı yazar. Döner: satır ya da ''."""
    stamp = now.isoformat(timespec='microseconds')
    try:
        look = reader.look(change['platform'], change['account'], change['ref'])
        point = _point(now, look['metrics'])
        line, evidence = social_compare(change, point)
    except Exception as exc:  # ağ, yetki, eksik veri: yeniden dener, üçüncüde tek satır neden
        import social_metrics
        error = social_metrics._reason(exc)[:240]
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            failures = change['failures'] + 1
            if failures < MAX_FAILURES:
                db.execute('UPDATE social_changes SET failures=?,error=?,updated=? WHERE id=? AND state=?',
                           (failures, error, stamp, change['id'], 'waiting'))
                return ''
            line = (f'«{change["title"][:70]}» {WHERE[change["platform"]]} '
                    f'{_kinds_text(json.loads(change["kinds"]), SOCIAL_KINDS)} değişikliğinin önce/sonra '
                    f'karşılaştırmasını kuramadım: {error.rstrip(".")}.')
            db.execute("UPDATE social_changes SET state='failed',failures=?,error=?,line=?,updated=? WHERE id=?",
                       (failures, error, line, stamp, change['id']))
            _say(db, 'once-sonra:' + change['id'], line)
            return line
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        import social_metrics
        social_metrics.note_reading(db, change['publication'], look['metrics'], now)
        done = db.execute("UPDATE social_changes SET state='done',result=?,line=?,updated=? WHERE id=? AND state='waiting'",
                          (json.dumps(evidence, ensure_ascii=False), line, stamp, change['id'])).rowcount
        if not done:
            return ''
        _say(db, 'once-sonra:' + change['id'], line)
        _lesson(db, change, line, evidence, SOCIAL_AGENTS)
    return line


def social_cycle(database, reader, stop=None, now=None):
    """Raporlama işçisi turu (M28): okur, fark eder, 7 günü dolan karşılaştırmaları ölçüp söyler."""
    if reader is None:
        return []
    now = now or datetime.now(timezone.utc)
    limit = now - timedelta(hours=CHECK_HOURS)
    with database() as db:
        initialize_social(db)
        due = [p for p in social_watched(db, now) if not p['checked'] or _parse(p['checked']) <= limit][:PER_CYCLE]
    for post in due:
        if stop is not None and stop.is_set():
            return []
        try:
            look = reader.look(post['platform'], post['account'], post['ref'])
        except Exception:  # okunamadı: sonraki tur yeniden (ölçüm hatasını M21-c söyler)
            continue
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            observe_social(db, post, look, now)
    lines = []
    with database() as db:
        waiting = social_ready(db, now)
    for change in waiting:
        if stop is not None and stop.is_set():
            break
        line = measure_social(database, reader, change, now)
        if line:
            lines.append(line)
    return lines
