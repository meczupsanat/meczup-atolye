"""GEL-026-D2 (a): Aykırı başarı — kanal ortancasına göre sıçrayan video (0 token; GEL-026 §4 D2, §3 #12).

Önce (kodda doğrulandı): ``source_research`` sinyalleri ham metin/izlenmesiz tutuyordu; Atölye başka bir kanalın
videolarını hiç okumuyordu (YouTube istemcisi yalnız bağlı kanalın analitiği). Şimdi:

* **Kaynak** — Esin Atlası'ndaki YouTube kaynakları (``inspiration_sources``; kanal, @ad ya da video bağlantısı).
  Kanal günde en çok bir kez, bağlı kanalın okuma izniyle okunur (yalnız GET, ~3 birim): son 30 yükleme, izlenme.
* **Ölçü** — en az 2 günlük videoların izlenme ortancası; bir video ortancanın en az ``RATIO`` katıysa aykırıdır.
  Ham izlenme değil, kanalın kendi çizgisine göre sıçrama (küçük kanaldaki sıçrama da yakalanır).
* **Soğuk başlangıç (§6.2)** — yalnız kayıt + öneri: her yeni aykırı video Bugün'e tek "bağımsız öneri" olarak düşer
  (``trend_project_pitches``; onaylanırsa Tasarı'da "neden tuttu, bize nasıl uyar" işi açılır). Eşik ilk gerçek
  kullanımdan sonra bir kez ayarlanır. Odaların istemine son aykırılar salt veri olarak girer."""
import json
import re
from datetime import datetime, timedelta, timezone
from statistics import median

import owner_waiting
import workspace_tools as studio

RATIO = 5.0
MIN_VIDEOS = 5
MIN_AGE_DAYS = 2
SCAN_HOURS = 24
PER_CYCLE = 4
_CHANNEL = re.compile(r'youtube\.com/channel/(UC[A-Za-z0-9_-]{22})')
_HANDLE = re.compile(r'youtube\.com/@([A-Za-z0-9._-]{3,30})')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS aykiri_kanallar(
        url TEXT PRIMARY KEY, channel TEXT NOT NULL DEFAULT '', title TEXT NOT NULL DEFAULT '', work TEXT NOT NULL,
        median INTEGER NOT NULL DEFAULT 0, scanned TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS aykiri_videolar(
        video TEXT PRIMARY KEY, channel TEXT NOT NULL, channel_title TEXT NOT NULL, work TEXT NOT NULL,
        title TEXT NOT NULL, views INTEGER NOT NULL, median INTEGER NOT NULL, ratio REAL NOT NULL,
        published TEXT NOT NULL, found TEXT NOT NULL, pitch TEXT NOT NULL DEFAULT '');
    """)


def sources(db):
    """Esin Atlası'ndaki YouTube kaynakları → [(url, eser)]."""
    if not _has(db, 'inspiration_sources'):
        return []
    rows = db.execute("SELECT url,work FROM inspiration_sources WHERE url LIKE '%youtube.com/%' OR url LIKE "
                      "'%youtu.be/%' ORDER BY created DESC LIMIT 40").fetchall()
    seen, out = set(), []
    for r in rows:
        if r['url'] not in seen:
            seen.add(r['url'])
            out.append((r['url'], r['work'] or ''))
    return out


def _resolve(read, url):
    """Bağlantı → kanal kimliği (UC…) ya da ''."""
    import youtube_test
    hit = _CHANNEL.search(url)
    if hit:
        return hit.group(1)
    hit = _HANDLE.search(url)
    if hit:
        items = read('channels', {'part': 'id', 'forHandle': '@' + hit.group(1)}).get('items') or []
        return items[0]['id'] if items else ''
    video = youtube_test.video_id(url) if 'watch' in url or 'youtu.be' in url or 'shorts' in url else ''
    if video:
        items = read('videos', {'part': 'snippet', 'id': video}).get('items') or []
        return items[0]['snippet']['channelId'] if items else ''
    return ''


def channel_videos(read, channel, limit=30):
    """Kanalın son yüklemeleri → (kanal adı, [{id, title, views, published}])."""
    info = (read('channels', {'part': 'snippet,contentDetails', 'id': channel}).get('items') or [{}])[0]
    uploads = info.get('contentDetails', {}).get('relatedPlaylists', {}).get('uploads', '')
    title = info.get('snippet', {}).get('title', '')
    if not uploads:
        return title, []
    items = read('playlistItems', {'part': 'contentDetails', 'playlistId': uploads, 'maxResults': limit}).get('items') or []
    ids = [i['contentDetails']['videoId'] for i in items if i.get('contentDetails', {}).get('videoId')][:limit]
    if not ids:
        return title, []
    stats = read('videos', {'part': 'snippet,statistics', 'id': ','.join(ids)}).get('items') or []
    out = []
    for v in stats:
        try:
            out.append({'id': v['id'], 'title': v['snippet']['title'], 'published': v['snippet']['publishedAt'],
                        'views': int(v.get('statistics', {}).get('viewCount') or 0)})
        except (KeyError, ValueError, TypeError):
            continue
    return title, out


def outliers(videos, now, ratio=RATIO):
    """Ortanca (≥2 günlük videolar) ve aykırılar → (ortanca, [video + oran])."""
    def age_days(v):
        try:
            return (now - datetime.fromisoformat(v['published'].replace('Z', '+00:00'))).total_seconds() / 86400
        except ValueError:
            return 0
    settled = [v for v in videos if age_days(v) >= MIN_AGE_DAYS]
    if len(settled) < MIN_VIDEOS:
        return 0, []
    mid = int(median(v['views'] for v in settled))
    if mid <= 0:
        return 0, []
    found = [{**v, 'ratio': round(v['views'] / mid, 1)} for v in settled if v['views'] >= ratio * mid]
    return mid, sorted(found, key=lambda v: -v['ratio'])[:3]


def _pitch(db, row):
    """Soğuk başlangıç: aykırı video Bugün'e bağımsız öneri olarak (onaylanırsa Tasarı incelemesi açılır)."""
    import source_research
    source_research.initialize(db)
    key = 'aykiri:' + row['video']
    if db.execute('SELECT 1 FROM trend_project_pitches WHERE work=? AND signal_key=?', (row['work'], key)).fetchone():
        return ''
    if owner_waiting.oneri_dursun(db):  # B1: yarım iş birikmiş; masa boşalınca `tutulan` açar
        owner_waiting.bekleyeni_hatirlat(db)
        return ''
    pid = studio.identifier()
    url = 'https://www.youtube.com/watch?v=' + row['video']
    title = f"Aykırı başarı: “{row['title'][:70]}” ({row['channel_title'][:40]}, kanal ortancasının {str(row['ratio']).replace('.', ',').removesuffix(',0')} katı)"
    says = (f"{row['channel_title']} kanalında “{row['title']}” {row['views']:,} izlendi; kanalın son videolarının "
            f"ortancası {row['median']:,}.").replace(',', '.')
    db.execute('INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (pid, row['work'], 'Tasarı', 'Araştırmacı', key, title[:140], 'aykırı başarı', json.dumps([url]),
                says[:2500], 'Neden tuttuğunu (konu, başlık, açılış, kapak, süre) incele; bize uyan tek deneme öner.',
                json.dumps(['Kanalın kendi çizgisine göre sıçrama: tesadüf değil, izleyici karşılığı var.'],
                           ensure_ascii=False),
                json.dumps(['Tek video; başka kanalda tekrarlanmadıkça kural sayılmaz.'], ensure_ascii=False),
                0, 'Tasarı incelesin ve tek deneme önersin.', 'Şimdilik kayıtta kalsın.', 'A', 'pending', '', '',
                studio.stamp(), ''))
    return pid


def tutulan(db, now):
    """B1: yarım iş yüzünden önerilmemiş son aykırılar, masa boşalınca Bugün'e gelir."""
    for r in db.execute("SELECT * FROM aykiri_videolar WHERE pitch='' AND found>=? ORDER BY found",
                        ((now - timedelta(days=14)).isoformat(),)).fetchall():
        if owner_waiting.oneri_dursun(db):
            return
        db.execute('UPDATE aykiri_videolar SET pitch=? WHERE video=?', (_pitch(db, dict(r)), r['video']))


def cycle(database, youtube, stop=None, now=None, read=None):
    """Raporlama işçisi turu: vakti gelen kaynak kanalları okur, aykırıları kaydeder, öneri açar. Döner: yeni sayı."""
    account = youtube.account() if youtube is not None else None
    if not account and read is None:
        return 0
    read = read or (lambda resource, params: youtube.public_read(account['id'], resource, params))
    now = now or datetime.now(timezone.utc)
    limit = (now - timedelta(hours=SCAN_HOURS)).isoformat()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        tutulan(db, now)
        for url, work in sources(db):
            db.execute('INSERT OR IGNORE INTO aykiri_kanallar(url,work) VALUES(?,?)', (url, work))
        due = [dict(r) for r in db.execute('SELECT * FROM aykiri_kanallar WHERE scanned<=? ORDER BY scanned LIMIT ?',
                                           (limit, PER_CYCLE))]
    found = 0
    for item in due:
        if stop is not None and stop.is_set():
            break
        try:
            channel = item['channel'] or _resolve(read, item['url'])
            title, videos = channel_videos(read, channel) if channel else ('', [])
            mid, hits = outliers(videos, now)
            error = '' if channel else 'Kanal bulunamadı.'
        except Exception as exc:  # okunamadı: ertesi gün yeniden
            channel, title, mid, hits, error = item['channel'], item['title'], 0, [], str(exc)[:200]
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('UPDATE aykiri_kanallar SET channel=?,title=?,median=?,scanned=?,error=? WHERE url=?',
                       (channel, title or item['title'], mid, now.isoformat(), error, item['url']))
            for v in hits:
                if db.execute('SELECT 1 FROM aykiri_videolar WHERE video=?', (v['id'],)).fetchone():
                    continue
                row = {'video': v['id'], 'channel': channel, 'channel_title': title, 'work': item['work'],
                       'title': v['title'], 'views': v['views'], 'median': mid, 'ratio': v['ratio'],
                       'published': v['published'], 'found': now.isoformat()}
                db.execute('INSERT INTO aykiri_videolar(video,channel,channel_title,work,title,views,median,ratio,'
                           'published,found) VALUES(:video,:channel,:channel_title,:work,:title,:views,:median,:ratio,'
                           ':published,:found)', row)
                db.execute('UPDATE aykiri_videolar SET pitch=? WHERE video=?', (_pitch(db, row), v['id']))
                found += 1
    return found


def recent(db, work='', limit=5):
    """Odaların istemine salt veri: son aykırılar (eserin kaynaklarından ya da eserden bağımsız)."""
    if not _has(db, 'aykiri_videolar'):
        return []
    rows = db.execute("SELECT title,channel_title,ratio,video FROM aykiri_videolar WHERE work IN (?, '') "
                      'ORDER BY found DESC LIMIT ?', (work, limit))
    return [{'baslik': r['title'], 'kanal': r['channel_title'], 'kat': r['ratio'],
             'adres': 'https://www.youtube.com/watch?v=' + r['video']} for r in rows]
