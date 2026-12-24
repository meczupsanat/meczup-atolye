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
* **Kendini değiştirme.** Bir gündem paylaşımı için platformun gündeminde konu sözcükleri hiç geçmiyorsa o platform
  atlanır; aynı tür orada üç kez tutmadıysa (L10 `weak`) atlanır, her beş atlamada bir yeniden denenir.
"""
from __future__ import annotations

import json
import re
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
STOP = {'için', 'icin', 'olan', 'gibi', 'daha', 'kadar', 'üzerine', 'hakkında', 'yeni', 'bugün', 'bugun', 'ilk',
        'nasıl', 'neden', 'with', 'from', 'that', 'this', 'about', 'your', 'have', 'will', 'video', 'resmi'}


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
    text = str(exc)
    if '403' in text or '401' in text:
        return 'hesabın API izni gündemi okumaya yetmiyor; genel gündemle yetiniliyor'
    if '429' in text:
        return 'platformun okuma sınırı doldu; sonra yeniden denenir'
    import error_log
    return error_log.plain(exc)[:160]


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
            with database() as db:
                _set_state(db, platform, False, _reason(exc), now)
            out[platform] = _reason(exc)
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
    """Araştırmacı'nın taramasına katılan platform gündemi (henüz verilmemiş en yeni başlıklar)."""
    with database() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda'").fetchone():
            return []
        rows = db.execute('SELECT * FROM platform_agenda WHERE given=0 ORDER BY seen DESC LIMIT ?',
                          (RADAR_ITEMS,)).fetchall()
        for row in rows:
            db.execute('UPDATE platform_agenda SET given=1 WHERE platform=? AND title=?', (row['platform'], row['title']))
    return [{'key': 'platform:' + r['platform'] + ':' + r['title'], 'title': r['title'], 'url': r['url'],
             'body': f"{LOCATIVE.get(r['platform'], r['platform'])} gündemde.", 'platform': r['platform'], 'published': r['seen'][:10]}
            for r in rows]


def _words(text):
    import work_context
    return {w for w in re.findall(r'[a-z0-9]{4,}', work_context.folded(text or '')) if w not in STOP}


def talked_on(db, platform, text, now=None):
    """Bu konu o platformda konuşuluyor mu? Veri yoksa None (atlama yok); varsa True/False."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda_state'").fetchone():
        return None
    state = db.execute('SELECT ok FROM platform_agenda_state WHERE platform=?', (platform,)).fetchone()
    if not state or not state['ok']:
        return None
    since = (_now(now) - KEEP).isoformat(timespec='seconds')
    titles = [r['title'] for r in db.execute('SELECT title FROM platform_agenda WHERE platform=? AND seen>=?',
                                             (platform, since))]
    if not titles:
        return None
    mine = _words(text)
    return any(mine & _words(t) for t in titles)


def status_line(db, platform):
    """Bağlantılar satırına: platform gündeminin durumu (bağlı değilse boş)."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='platform_agenda_state'").fetchone():
        return ''
    row = db.execute('SELECT note FROM platform_agenda_state WHERE platform=?', (platform,)).fetchone()
    return ('Gündem: ' + row['note']) if row else ''


def choose(db, text, now=None):
    """Gündem paylaşımının platformları: varsayılan hepsi; konu orada konuşulmuyorsa ya da bu tür orada tutmadıysa
    atlanır. Döner: (platformlar, [(platform, neden)])."""
    import yayin_plani
    picked, skipped = [], []
    for platform in yayin_plani.hepsi(db):
        if talked_on(db, platform, text, now) is False:
            skipped.append((platform, 'konu orada konuşulmuyor'))
        elif yayin_plani.weak(db, platform, 'gundem'):
            skipped.append((platform, 'bu tür orada tutmadı'))
        else:
            picked.append(platform)
    return picked, skipped
