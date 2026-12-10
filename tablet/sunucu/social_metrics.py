"""M21-c · Instagram/X/TikTok ölçümünü Atölye bağlı hesaptan kendisi çeker (sahip, 6 Aralık 01:10 ve 9 Aralık).

Eskiden bölüm ekranında elle "Ölçüm kaydı ekle" formu vardı (platform, hesap, bağlantı, izlenme, beğeni); seri
öğrenmesi bu kayıtlardan besleniyordu. Form kalktı; aynı kayıt (``growth_studio.record_platform_metrics``, SHA'lı
kanıt dosyası) raporlama işçisinde kendiliğinden yazılır (0 token, yalnız okuma):

* **Gönderiyi kendisi bulur.** Eserli ve yayımlanmış Instagram/X/TikTok gönderileri (Atölye'den ya da M21-b ile
  sahibin elle paylaşıp bağlantısını verdiği) izlenir. X'te gönderi kimliği yayın sonucundadır; Instagram'da medya
  kimliği (Atölye'den) ya da bağlantının kısa kodu (elle; hesabın son gönderilerinde eşlenir); TikTok'ta bağlantıdaki
  video kimliği (elle) ya da gelen kutusuna gönderilen videonun paylaşımdan sonra hesapta beliren ilk videosu.
* **1. ve 7. günde ölçer.** O günün toplamları (izlenme, beğeni, yorum, paylaşım, kaydetme) platform ölçüm kaydı
  olur; platformun vermediği alan "veri yok" kalır, sıfır sayılmaz.
* **Takılırsa kendisi yeniden dener** (6 saat arayla en çok 3 kez); yine olmazsa Meczup sohbetine tek satır neden.
  TikTok videosu 7 gün içinde hesapta bulunamazsa da tek satır.
Karar istemez; Bugün'e düşmez.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode

import workspace_tools as studio

PLATFORMS = ('Instagram', 'X', 'TikTok')
PUBLISHED = ('Yayımlandı', 'Reels yayımlandı', 'TikTok paylaşımı tamamlandı',
             'TikTok gelen kutusuna gönderildi', 'Elle yayımlandı')
PERIODS = (1, 7)
SETTLE_HOURS = 2
MAX_TRIES = 3
RETRY_HOURS = 6
MATCH_DAYS = 7
PER_CYCLE = 5
COVER_HOSTS = ('.cdninstagram.com', '.fbcdn.net', '.tiktokcdn.com', '.tiktokcdn-us.com', '.tiktokcdn-eu.com',
               '.ibyteimg.com')
COVER_BYTES = 4 * 1024 * 1024


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS social_metric_posts(
            publication TEXT PRIMARY KEY, work TEXT NOT NULL, platform TEXT NOT NULL, account TEXT NOT NULL,
            title TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, published TEXT NOT NULL,
            state TEXT NOT NULL, tries INTEGER NOT NULL DEFAULT 0, next_try TEXT NOT NULL DEFAULT '',
            error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS social_metric_checks(
            publication TEXT NOT NULL, days INTEGER NOT NULL, state TEXT NOT NULL, due TEXT NOT NULL,
            tries INTEGER NOT NULL DEFAULT 0, snapshot TEXT NOT NULL DEFAULT '', error TEXT NOT NULL DEFAULT '',
            PRIMARY KEY(publication, days));
        CREATE INDEX IF NOT EXISTS social_metric_checks_due ON social_metric_checks(state, due);
        CREATE TABLE IF NOT EXISTS social_post_reads(
            publication TEXT NOT NULL, read_at TEXT NOT NULL, metrics TEXT NOT NULL,
            PRIMARY KEY(publication, read_at));
    """)


METRIC_KEYS = ('views', 'likes', 'comments', 'shares', 'saves')


def note_reading(db, publication, metrics, now):
    """M28: gönderinin o anki toplamları (M21-c ölçümü ya da günlük okuma); önce/sonra karşılaştırması bunlardan kurulur."""
    db.execute('INSERT OR REPLACE INTO social_post_reads(publication,read_at,metrics) VALUES(?,?,?)',
               (publication, now.isoformat(timespec='microseconds'),
                json.dumps({k: metrics.get(k) for k in METRIC_KEYS}, ensure_ascii=False)))


def _parse(stamp):
    value = datetime.fromisoformat(str(stamp))
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def reference(platform, result):
    """Yayın sonucundan (Atölye ya da elle verilen bağlantı) okunabilir gönderi başvurusu: (tür, değer)."""
    text = str(result or '')
    if platform == 'X':
        found = re.search(r'(?:x|twitter)\.com/(?:[^/\s]+|i/web)/status/([0-9]{1,25})', text)
        return ('id', found.group(1)) if found else ('', '')
    if platform == 'Instagram':
        found = re.search(r'Instagram medya kimliği · ([0-9]{1,32})', text)
        if found:
            return 'id', found.group(1)
        found = re.search(r'instagram\.com/(?:[A-Za-z0-9_.]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]{4,40})', text)
        return ('shortcode', found.group(1)) if found else ('', '')
    if platform == 'TikTok':
        found = re.search(r'tiktok\.com/@[^/\s]+/(?:video|photo)/([0-9]{5,30})', text)
        if found:
            return 'id', found.group(1)
        return ('', '') if 'tiktok.com' in text else ('match', '')
    return '', ''


def discover(db, now=None):
    """Yeni yayımlanmış eserli gönderileri izlemeye alır. Döner: eklenen sayı."""
    now = now or datetime.now(timezone.utc)
    marks = ','.join('?' * len(PUBLISHED))
    rows = studio.rows(db.execute(f"""
        SELECT p.id,p.work,p.platform,p.account,p.title,p.status,p.result,p.created FROM publication p
        WHERE p.platform IN ('Instagram','X','TikTok') AND p.work IS NOT NULL AND p.status IN ({marks})
          AND NOT EXISTS (SELECT 1 FROM social_metric_posts s WHERE s.publication=p.id)
        ORDER BY p.created LIMIT 50""", PUBLISHED))
    added = 0
    for row in rows:
        kind, ref = reference(row['platform'], row['result'])
        if row['platform'] == 'TikTok' and kind == 'match' and row['status'] == 'Elle yayımlandı':
            kind = ''
        seen = db.execute('SELECT MIN(created) FROM publication_history WHERE publication=? AND status=?',
                          (row['id'], row['status'])).fetchone()
        published = _parse(seen[0] if seen and seen[0] else row['created'])
        state = 'active' if kind else 'unreadable'
        db.execute('INSERT INTO social_metric_posts(publication,work,platform,account,title,kind,ref,published,state,created) '
                   'VALUES(?,?,?,?,?,?,?,?,?,?)',
                   (row['id'], row['work'], row['platform'], row['account'], row['title'], kind, ref,
                    published.isoformat(), state, now.isoformat()))
        if state == 'active':
            for days in PERIODS:
                due = published + timedelta(days=days, hours=SETTLE_HOURS)
                db.execute("INSERT OR IGNORE INTO social_metric_checks(publication,days,state,due) VALUES(?,?,'pending',?)",
                           (row['id'], days, due.isoformat()))
            added += 1
    return added


def _say(db, key, text):
    import chain_voice
    chain_voice.post(db, 'm21c:' + key, text)


def _fail(db, post, error, now, days=None):
    """Bir deneme daha düştü; üçüncüde bırakır ve Meczup tek satır neden söyler."""
    error = str(error)[:300] or 'bilinmeyen hata'
    if days is None:
        tries = post['tries'] + 1
        gone = tries >= MAX_TRIES
        db.execute('UPDATE social_metric_posts SET tries=?,next_try=?,error=?,state=? WHERE publication=?',
                   (tries, (now + timedelta(hours=RETRY_HOURS)).isoformat(), error,
                    'failed' if gone else post['state'], post['publication']))
    else:
        row = db.execute('SELECT tries FROM social_metric_checks WHERE publication=? AND days=?',
                         (post['publication'], days)).fetchone()
        tries = row[0] + 1
        gone = tries >= MAX_TRIES
        db.execute('UPDATE social_metric_checks SET tries=?,due=?,error=?,state=? WHERE publication=? AND days=?',
                   (tries, (now + timedelta(hours=RETRY_HOURS)).isoformat(), error, 'failed' if gone else 'pending',
                    post['publication'], days))
    if gone:
        _say(db, post['publication'], f"«{post['title']}» için {post['platform']} ölçümünü alamadım: {error.rstrip('.')}.")
    return gone


def _resolve(db, post, reader, now):
    """Kısa kodu ya da gelen kutusu videosunu gönderi kimliğine çevirir. Döner: kimlik ya da ''."""
    published = _parse(post['published'])
    if post['kind'] == 'shortcode':
        found = reader.find_instagram(post['account'], post['ref'])
        if not found:
            raise ValueError('bağlantıdaki gönderi bağlı Instagram hesabında bulunamadı')
    else:
        claimed = {r[0] for r in db.execute(
            "SELECT ref FROM social_metric_posts WHERE platform='TikTok' AND kind='id' AND ref!=''")}
        videos = reader.list_tiktok(post['account'])
        candidates = sorted((created, vid) for vid, created in videos
                            if vid not in claimed and created >= published - timedelta(minutes=10))
        if not candidates:
            if now >= published + timedelta(days=MATCH_DAYS):
                db.execute("UPDATE social_metric_posts SET state='unmatched' WHERE publication=?", (post['publication'],))
                db.execute("UPDATE social_metric_checks SET state='cancelled' WHERE publication=? AND state='pending'",
                           (post['publication'],))
                _say(db, post['publication'],
                     f"«{post['title']}» TikTok’ta 7 gün içinde paylaşılmamış görünüyor; ölçümünü almıyorum.")
            return ''
        found = candidates[0][1]
    db.execute("UPDATE social_metric_posts SET kind='id',ref=?,tries=0,error='' WHERE publication=?",
               (found, post['publication']))
    # Gelen kutusu videosu geç paylaşıldıysa ölçüm günleri paylaşım anından sayılır.
    if post['kind'] == 'match':
        start = max(published, min(c for c, v in candidates if v == found))
        db.execute('UPDATE social_metric_posts SET published=? WHERE publication=?', (start.isoformat(), post['publication']))
        for days in PERIODS:
            db.execute("UPDATE social_metric_checks SET due=? WHERE publication=? AND days=? AND state='pending'",
                       ((start + timedelta(days=days, hours=SETTLE_HOURS)).isoformat(), post['publication'], days))
    return found


def _record(db, root, post, days, metrics, now=None):
    import growth_studio
    saved = growth_studio.record_platform_metrics(db, root, {
        'work': post['work'], 'platform': post['platform'], 'account': post['account'] or post['platform'],
        'post_ref': post['ref'], 'period_days': days,
        **{key: metrics.get(key) for key in ('views', 'likes', 'comments', 'shares', 'saves')},
    })
    db.execute("UPDATE social_metric_checks SET state='ready',snapshot=?,error='' WHERE publication=? AND days=?",
               (saved['id'], post['publication'], days))
    note_reading(db, post['publication'], metrics, now or datetime.now(timezone.utc))
    if not db.execute("SELECT 1 FROM social_metric_checks WHERE publication=? AND state='pending'",
                      (post['publication'],)).fetchone():
        db.execute("UPDATE social_metric_posts SET state='done' WHERE publication=?", (post['publication'],))
    return saved


def cycle(database, root, reader, stop=None, now=None):
    """Raporlama işçisi turu. Döner: yazılan ölçüm kaydı sayısı."""
    now = now or datetime.now(timezone.utc)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        discover(db, now)
        pending = studio.rows(db.execute("""
            SELECT * FROM social_metric_posts WHERE state='active' AND kind IN ('shortcode','match')
              AND (next_try='' OR next_try<=?) ORDER BY published LIMIT ?""", (now.isoformat(), PER_CYCLE)))
    for post in pending:
        if stop is not None and stop.is_set():
            return 0
        try:
            with database() as db:
                _resolve(db, post, reader, now)
        except Exception as exc:  # okuma hatası: bir deneme düştü
            with database() as db:
                _fail(db, post, _reason(exc), now)
    with database() as db:
        due = studio.rows(db.execute("""
            SELECT c.days,c.tries AS check_tries,s.* FROM social_metric_checks c
            JOIN social_metric_posts s ON s.publication=c.publication
            WHERE c.state='pending' AND c.due<=? AND s.state='active' AND s.kind='id'
            ORDER BY c.due LIMIT ?""", (now.isoformat(), PER_CYCLE)))
    written = 0
    for item in due:
        if stop is not None and stop.is_set():
            break
        try:
            metrics = reader.read(item['platform'], item['account'], item['ref'])
        except Exception as exc:
            with database() as db:
                _fail(db, item, _reason(exc), now, item['days'])
            continue
        with database() as db:
            _record(db, root, item, item['days'], metrics, now)
        written += 1
    return written


def _reason(exc):
    if isinstance(exc, HTTPError):
        if exc.code in (401, 403):
            return 'hesabın okuma izni yok ya da bağlantı yenilenmeli'
        return f'platform yanıt vermedi (HTTP {exc.code})'
    name = type(exc).__name__
    if name == 'ConnectionRequired':
        return 'hesap bağlantısı yenilenmeli'
    if isinstance(exc, (OSError, TimeoutError)):
        return 'platforma ulaşılamadı'
    return str(exc) or name


def _count(value):
    return value if type(value) is int and value >= 0 else None


# ------------------------------------------------------------------ bağlı hesaptan okuma (gerçek platformlar)

class Reader:
    """Bağlı hesabın belirteciyle yalnız okuma. ``token_for(platform, account) -> (belirteç, hesap kimliği)``."""

    def __init__(self, token_for):
        self.token_for = token_for

    def read(self, platform, account, ref):
        return self._fetch(platform, account, ref)[0]

    def look(self, platform, account, ref):
        """M28: toplamlar + gönderinin metni ve kapağının özeti (yalnız okuma). Kapak okunamazsa özet boş kalır."""
        import hashlib
        metrics, text, cover = self._fetch(platform, account, ref, True)
        digest = ''
        if cover:
            try:
                digest = self.cover_digest(cover)
            except Exception:  # görsel sunucusu: kapak bu tur karşılaştırılmaz
                digest = ''
        return {'metrics': metrics, 'text_sha': hashlib.sha256(str(text or '').encode()).hexdigest(),
                'cover_sha': digest}

    def cover_digest(self, url):
        """Kapak görselinin özeti: yalnız platformun görsel sunucusu, belirteçsiz, yönlendirmesiz, ≤4 MB."""
        import hashlib
        from urllib.request import Request, build_opener
        from urllib.parse import urlsplit
        from oauth_refresh import NoRedirect
        parts = urlsplit(str(url or ''))
        host = parts.hostname or ''
        if parts.scheme != 'https' or not host.endswith(COVER_HOSTS):
            raise ValueError('Kapak adresi platformun görsel sunucusunda değil.')
        with build_opener(NoRedirect()).open(Request(url), timeout=15) as response:
            raw = response.read(COVER_BYTES + 1)
        if not raw or len(raw) > COVER_BYTES:
            raise ValueError('Kapak boyutu doğrulanamadı.')
        return hashlib.sha256(raw).hexdigest()

    def _fetch(self, platform, account, ref, extra=False):
        import social_posts
        token, owner = self.token_for(platform, account)
        if platform == 'X':
            fields = 'public_metrics,text' if extra else 'public_metrics'
            data = social_posts.api_json('https://api.x.com/2/tweets/' + ref + '?' +
                                         urlencode({'tweet.fields': fields}), token)['data']
            pm = data.get('public_metrics') or {}
            shares = [_count(pm.get('retweet_count')), _count(pm.get('quote_count'))]
            return ({'views': _count(pm.get('impression_count')), 'likes': _count(pm.get('like_count')),
                     'comments': _count(pm.get('reply_count')),
                     'shares': None if None in shares else sum(shares), 'saves': _count(pm.get('bookmark_count'))},
                    str(data.get('text') or ''), '')
        if platform == 'Instagram':
            fields = 'like_count,comments_count' + (',caption,media_type,thumbnail_url,media_url' if extra else '')
            media = social_posts.api_json(social_posts.META + ref + '?' + urlencode({'fields': fields}), token)
            out = {'views': None, 'likes': _count(media.get('like_count')),
                   'comments': _count(media.get('comments_count')), 'shares': None, 'saves': None}
            try:  # içgörü izni (instagram_manage_insights) yoksa izlenme/paylaşım/kaydetme "veri yok" kalır
                insight = social_posts.api_json(social_posts.META + ref + '/insights?' +
                                                urlencode({'metric': 'views,shares,saved'}), token)
                for entry in insight.get('data') or []:
                    values = entry.get('values') or [{}]
                    key = {'views': 'views', 'shares': 'shares', 'saved': 'saves'}.get(entry.get('name'))
                    if key:
                        out[key] = _count(values[0].get('value'))
            except HTTPError:
                pass
            cover = media.get('thumbnail_url') or (media.get('media_url') if media.get('media_type') == 'IMAGE' else '')
            return out, str(media.get('caption') or ''), str(cover or '')
        if platform == 'TikTok':
            fields = 'id,view_count,like_count,comment_count,share_count'
            if extra:
                fields += ',title,video_description,cover_image_url'
            data = social_posts.tiktok('video/query/?fields=' + fields, token, {'filters': {'video_ids': [ref]}})
            videos = data.get('videos') or []
            if not videos:
                raise ValueError('video TikTok hesabında bulunamadı')
            v = videos[0]
            text = '\n'.join(str(v.get(k) or '') for k in ('title', 'video_description'))
            return ({'views': _count(v.get('view_count')), 'likes': _count(v.get('like_count')),
                     'comments': _count(v.get('comment_count')), 'shares': _count(v.get('share_count')), 'saves': None},
                    text, str(v.get('cover_image_url') or ''))
        raise ValueError('desteklenmeyen platform')

    def find_instagram(self, account, shortcode):
        import social_posts
        token, owner = self.token_for('Instagram', account)
        listing = social_posts.api_json(social_posts.META + owner + '/media?' +
                                        urlencode({'fields': 'id,permalink', 'limit': 50}), token)
        for media in listing.get('data') or []:
            if '/' + shortcode + '/' in str(media.get('permalink') or '') + '/':
                return str(media.get('id') or '')
        return ''

    def list_tiktok(self, account):
        import social_posts
        token, owner = self.token_for('TikTok', account)
        data = social_posts.tiktok('video/list/?fields=id,create_time', token, {'max_count': 20})
        out = []
        for v in data.get('videos') or []:
            if isinstance(v.get('id'), str) and type(v.get('create_time')) is int:
                out.append((v['id'], datetime.fromtimestamp(v['create_time'], timezone.utc)))
        return out
