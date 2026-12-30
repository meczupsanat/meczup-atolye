"""L21 (soru 5) · Platform ajanları kendi platformlarının gündemini getirir (sahip, 16 Aralık 2026).

Sahip: "X'te kuantum sonrası kriptografiyi konuşurken insanlar Threads'te Victor Hugo'nun bir şiirini konuşuyor
olabilir… gündemi bulunduğu platformda elimize almalıyız." Varsayılan: içerik bütün platformlarda, her birinin
yapısına göre. İstisna: konu orada konuşulmuyorsa o platformda paylaşılmaz; bu kararın verisini o platformun ajanı
getirir. Refleks (şablon değil):

* **Başlangıç davranışı.** Bağlı hesabın izin verdiği yoldan platformun gündemi okunur (3 saatte bir, 0 token):
  YouTube'da Türkiye'nin öne çıkan videoları (`videos?chart=mostPopular`), X'te Türkiye gündemi
  (`trends/by/woeid`; X'in ücretli API düzeyi gerekir). Instagram, TikTok ve Threads gündem okuma izni vermiyor;
  oralarda Araştırmacı'nın genel gündemiyle yetinilir ve bağlantı satırı bunu söyler. Erişilemeyen platformda
  "konuşulmuyor" denmez (veri yok = atlama yok).
* **Ölçme.** Okunan gündem başlıkları 48 saat tutulur; Araştırmacı'nın taramasına "platform gündemi" olarak katılır
  (aynı tek süzgeçten geçer). Gündem paylaşımının tepkisi L10'daki gibi platform ölçümünden okunur (tür: gündem).
* **Kendini değiştirme.** Aynı tür orada üç kez tutmadıysa (L10 `weak`) atlanır, her beş atlamada bir yeniden denenir. Konunun
  platformun gündeminde geçmemesi artık atlama nedeni değil, Meczup'un seçerken gördüğü bilgidir (ADR-041, ``yer_secimi``).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode

import workspace_tools as studio

REFRESH = timedelta(hours=3)
KEEP = timedelta(hours=48)
TURKEY_WOEID = 23424969
RADAR_ITEMS = 4  # bir turda Araştırmacı'ya giden platform gündemi başlığı
READABLE = ('YouTube', 'X')
NO_ACCESS = {
    'Instagram': 'Instagram gündem okuma izni vermiyor; genel gündemle yetiniliyor',
    'TikTok': 'TikTok gündem okuma izni vermiyor; genel gündemle yetiniliyor',
    'Threads': 'Threads gündem okuma izni vermiyor; genel gündemle yetiniliyor',
}
LOCATIVE = {'YouTube': 'YouTube’da', 'X': 'X’te'}
PROVIDER = {'YouTube': 'youtube', 'X': 'x', 'Instagram': 'instagram', 'TikTok': 'tiktok', 'Threads': 'threads'}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS platform_agenda(
        platform TEXT NOT NULL, title TEXT NOT NULL, url TEXT NOT NULL, seen TEXT NOT NULL,
        given INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(platform, title));
      CREATE TABLE IF NOT EXISTS platform_agenda_state(
        platform TEXT PRIMARY KEY, ok INTEGER NOT NULL, note TEXT NOT NULL, checked TEXT NOT NULL);
    ''')


def _now(now=None):
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc)


def _api(url, token, http_call=None):
    if http_call:
        return http_call(url, token)
    import community_sync
    return community_sync._api_json(url, token)


def fetch(platform, token, *, http_call=None):
    """Platformun gündem başlıkları: [{'title','url'}]. Erişim yoksa hata fırlatır (nedeni sahibe söylenir)."""
    if platform == 'YouTube':
        params = urlencode({'part': 'snippet', 'chart': 'mostPopular', 'regionCode': 'TR', 'maxResults': 20})
        data = _api('https://www.googleapis.com/youtube/v3/videos?' + params, token, http_call)
        return [{'title': str((v.get('snippet') or {}).get('title') or '')[:160],
                 'url': 'https://www.youtube.com/watch?v=' + str(v.get('id') or '')}
                for v in (data or {}).get('items', []) if v.get('id') and (v.get('snippet') or {}).get('title')]
    if platform == 'X':
        data = _api(f'https://api.x.com/2/trends/by/woeid/{TURKEY_WOEID}?max_trends=20', token, http_call)
        return [{'title': str(t.get('trend_name') or '')[:160],
                 'url': 'https://x.com/search?q=' + quote(str(t.get('trend_name') or ''))}
                for t in (data or {}).get('data', []) if t.get('trend_name')]
    raise ValueError(NO_ACCESS.get(platform, 'gündem okunamıyor'))


def _reason(exc):
    from oauth_refresh import ConnectionRequired
    text = str(exc)
    if isinstance(exc, ConnectionRequired):  # oturum yenilenemedi: cümlesi sahibe yazılmıştır; ağ yoksa hesap suçlanmaz
        return 'platforma ulaşılamadı; sonra yeniden denenir' if getattr(exc, 'gecici', False) else text[:160]
    if '403' in text or '401' in text:
        return 'hesabın API izni gündemi okumaya yetmiyor; genel gündemle yetiniliyor'
    if '429' in text:
        return 'platformun okuma sınırı doldu; sonra yeniden denenir'
    import error_log
    return error_log.plain(exc)[:160]


def _yaz_hata(database, platform, exc, now):
    """Platformun durum satırına nedeni yazar; tanınmayan hata ayrıca hata kaydına düşer (yoksa nedeni hiç öğrenilemez)."""
    import error_log
    reason = _reason(exc)
    with database() as db:
        if reason == 'Beklenmeyen bir hata oluştu.':
            error_log.record_exception(db, exc, location='platform_gundem ' + platform)
            reason = 'okunamadı; ayrıntısı hata kaydında'
        _set_state(db, platform, False, reason, now)
    return reason


def _set_state(db, platform, ok, note, now):
    db.execute('INSERT INTO platform_agenda_state VALUES(?,?,?,?) ON CONFLICT(platform) DO UPDATE SET '
               'ok=excluded.ok, note=excluded.note, checked=excluded.checked',
               (platform, int(bool(ok)), note[:200], now.isoformat(timespec='seconds')))


def cycle(database, data_dir, *, http_call=None, now=None, force=False):
    """Bağlı her platformun gündemini okur (3 saatte bir). Döner: {platform: başlık sayısı ya da neden}."""
    import social_accounts
    now = _now(now)
    out = {}
    with database() as db:
        initialize(db)
        connected = {r['provider']: r['account_id'] for r in db.execute(
            'SELECT provider, account_id FROM social_accounts WHERE connected=1 ORDER BY is_primary, updated')}
        states = {r['platform']: r for r in db.execute('SELECT * FROM platform_agenda_state')}
        db.execute('DELETE FROM platform_agenda WHERE seen<?', ((now - KEEP).isoformat(timespec='seconds'),))
    for platform, provider in PROVIDER.items():
        if provider not in connected:
            continue
        state = states.get(platform)
        if state and not force and datetime.fromisoformat(state['checked']) + REFRESH > now:
            continue
        if platform not in READABLE:
            with database() as db:
                _set_state(db, platform, False, NO_ACCESS[platform], now)
            out[platform] = NO_ACCESS[platform]
            continue
        try:
            with database() as db:
                token, _ = social_accounts.get_valid_token(db, data_dir, provider, connected[provider])
            items = fetch(platform, token, http_call=http_call)
        except Exception as exc:
            out[platform] = _yaz_hata(database, platform, exc, now)
            continue
        with database() as db:
            for item in items:
                db.execute('INSERT INTO platform_agenda(platform,title,url,seen,given) VALUES(?,?,?,?,0) '
                           'ON CONFLICT(platform,title) DO UPDATE SET seen=excluded.seen',
                           (platform, item['title'], item['url'], now.isoformat(timespec='seconds')))
            _set_state(db, platform, True, f'gündem okunuyor ({len(items)} başlık)', now)
        out[platform] = len(items)
    return out


def items_for_radar(database, now=None):
    """Araştırmacı'nın taramasına katılan platform gündemi: henüz verilmemiş en yeni başlıklar, platformlardan sırayla (59-e: çok
    başlıklı platform ötekini dışarıda bırakmaz)."""
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda'").fetchone():
            return []
        lists = [db.execute('SELECT * FROM platform_agenda WHERE given=0 AND platform=? ORDER BY seen DESC, rowid LIMIT ?',
                            (platform, RADAR_ITEMS)).fetchall() for platform in READABLE]
        rows = [rows[i] for i in range(RADAR_ITEMS) for rows in lists if i < len(rows)][:RADAR_ITEMS]
        for row in rows:
            db.execute('UPDATE platform_agenda SET given=1 WHERE platform=? AND title=?', (row['platform'], row['title']))
    return [{'key': 'platform:' + r['platform'] + ':' + r['title'], 'title': r['title'], 'url': r['url'],
             'body': f"{LOCATIVE.get(r['platform'], r['platform'])} gündemde.", 'platform': r['platform'], 'published': r['seen'][:10]}
            for r in rows]


def geri_ver(db, items):
    """Meczup'un okuyamadığı (kota, tur payı) platform başlığı bir sonraki turda yeniden sorulur."""
    for item in items:
        if item.get('platform'):
            db.execute('UPDATE platform_agenda SET given=0 WHERE platform=? AND title=?', (item['platform'], item['title']))


def basliklar(db, platform, now=None, limit=8):
    """Platformun okunan gündemi (yoksa boş)."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda'").fetchone():
        return []
    return [r['title'] for r in db.execute('SELECT title FROM platform_agenda WHERE platform=? AND seen>=? ORDER BY seen DESC, rowid LIMIT ?',
                                           (platform, (_now(now) - KEEP).isoformat(timespec='seconds'), limit))]


def status_line(db, platform):
    """Bağlantılar satırına: platform gündeminin durumu (bağlı değilse boş)."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda_state'").fetchone():
        return ''
    row = db.execute('SELECT note FROM platform_agenda_state WHERE platform=?', (platform,)).fetchone()
    return ('Gündem: ' + row['note']) if row else ''


def choose(db, own=''):
    """Gündem paylaşımında Meczup'un önüne konan adaylar (seçim ``yer_secimi``'nde): bu tür orada tutmadıysa sorulmaz; konunun
    geldiği platform (``own``) her zaman adaydır ve başta gelir. Döner: (platformlar, [(platform, neden)])."""
    import yayin_plani
    picked, skipped = [], []
    for platform in yayin_plani.hepsi(db):
        if platform == own:
            picked.insert(0, platform)
        elif yayin_plani.weak(db, platform, 'gundem'):
            skipped.append((platform, 'bu tür orada tutmadı'))
        else:
            picked.append(platform)
    return picked, skipped
