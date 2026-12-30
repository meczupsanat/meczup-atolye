"""M21-b · Elle yayın modundaki gönderinin bağlantısını Meczup sorar (sahip, 9 Aralık 2026; 0 token).

API'si olmayan (ya da elle seçilen) yayın modunda saat gelince gönderi 'Elle yayın bekliyor' olur: paylaşımı sahip
yapar, bağlantıyı yalnız o bilir. Eskiden yayın takviminde "Yayın bağlantısını kaydet" formu bekliyordu. Artık Meczup
sohbete tek satır sorar; aynı satır Bugün'e ve telefon Onay'a düşer (``meczup_ihtiyac`` kaydı, kind='publication_link').
Sahibin cevabındaki bağlantı gönderiye yazılır ('Elle yayımlandı'); YouTube bağlantısıysa ölçüm takibine de girer
(M21-a, eserliyse). "Paylaşmadım / vazgeçtim / hayır" → soru kapanır, gönderi olduğu gibi kalır.
"""
from __future__ import annotations

import re

import workspace_tools as studio

_URL = re.compile(r'https://[^\s<>"“”]+')
_DENY = re.compile(r'^(hayir|hayır|yok|paylasmadim|paylaşmadım|paylasmayacagim|paylaşmayacağım|yayimlamadim|yayımlamadım|'
                   r'vazgec|vazgeç|bos ?ver|boş ?ver|gerek yok|iptal)')


HOSTS = {'YouTube': {'youtube.com', 'studio.youtube.com', 'youtu.be'}, 'Instagram': {'instagram.com'},
         'TikTok': {'tiktok.com', 'studio.tiktok.com', 'vm.tiktok.com'}, 'X': {'x.com', 'twitter.com'}}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _short(text, limit=70):
    text = ' '.join(str(text or '').split())
    return text[:limit].rstrip() + ('…' if len(text) > limit else '')


def post_asks(db):
    """Bağlantısı beklenen elle yayınlar için Meczup bir kez sorar. Döner: sorulan sayı."""
    if not (_has(db, 'publication') and _has(db, 'meczup_conversation')):
        return 0
    import chain_voice
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    asked = 0
    for row in db.execute("""SELECT id,platform,title,work FROM publication p WHERE status='Elle yayın bekliyor'
            AND NOT EXISTS (SELECT 1 FROM run_needs n WHERE n.kind='publication_link' AND n.run=p.id)
            ORDER BY due LIMIT 5""").fetchall():
        need = studio.identifier()
        now = studio.stamp()
        title = _short(row['title'])
        db.execute("INSERT INTO run_needs(id,kind,run,work,room,agent,text,conversation,state,created,updated) "
                   "VALUES(?,'publication_link',?,?,'social','',?,'meczup','waiting',?,?)",
                   (need, row['id'], row['work'] or '', f'«{title}» · {row["platform"]} gönderisinin bağlantısı', now, now))
        notice = chain_voice.say(db, 'meczup', f'elle-yayin:{row["id"]}',
                                 f'«{title}» için {row["platform"]} yayın saati geldi. Paylaştığında gönderinin '
                                 'bağlantısını yazarsan kaydederim; ölçümünü de ben izlerim.')
        db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
        asked += 1
    return asked


def live(db, need):
    if need['state'] != 'waiting':
        return False
    row = db.execute('SELECT status FROM publication WHERE id=?', (need['run'],)).fetchone()
    return bool(row and row['status'] == 'Elle yayın bekliyor')


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute("SELECT * FROM run_needs WHERE id=? AND kind='publication_link'", (need_id,)).fetchone()
    if not need or not live(db, dict(need)):
        raise ValueError('Bu gönderi artık bağlantı beklemiyor.')
    return dict(need)


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        meczup_ihtiyac._finish(db, need, 'declined', via)
    return 'Tamam, sormayı bırakıyorum; gönderi takvimde bekliyor.'


def reply(database, need_id, text, *, via='sohbet', youtube=None):
    """Sahibin cevabı: bağlantı → kaydedilir · "paylaşmadım/hayır" → soru kapanır · başka → tek satır yeniden sorar."""
    import meczup_ihtiyac
    raw = ' '.join(str(text or '').split())
    found = _URL.search(raw)
    if not found:
        if _DENY.match(raw.lower()):
            return decline(database, need_id, via=via)
        import anlama
        if via == 'sohbet' and anlama.is_emri(raw) == 'kesin':
            return None  # yeni bir iş emri bu sorunun cevabı değildir; soru yerinde kalır
        return 'Gönderinin bağlantısını göremedim; adresini yazar mısın?'
    link = found.group(0).rstrip('.,;)')
    from urllib.parse import urlsplit
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        entry = db.execute('SELECT platform,title,work FROM publication WHERE id=?', (need['run'],)).fetchone()
        host = (urlsplit(link).hostname or '').removeprefix('www.').removeprefix('m.')
        allowed = HOSTS.get(entry['platform'])
        if allowed and host not in allowed:
            return f'Bu bağlantı {entry["platform"]} adresi değil; gönderinin {entry["platform"]} bağlantısını yazar mısın?'
        if not studio.publication_action(db, {'id': need['run'], 'action': 'record', 'url': link}):
            raise ValueError('Gönderinin durumu değişmiş; bağlantı kaydedilmedi.')
        meczup_ihtiyac._finish(db, need, 'answered', link)
    line = f'Kaydettim: «{_short(entry["title"])}» {entry["platform"]}’da yayımlandı.'
    if entry['platform'] == 'YouTube' and entry['work'] and youtube is not None:
        import work_reporting
        import youtube_test
        try:  # M21-a: YouTube bağlantısı ölçüm takibine de girer (yalnız okuma)
            work_reporting.link_and_track(database, youtube, entry['work'], youtube_test.video_id(link))
            line += ' Ölçümünü her gün kendim alıyorum.'
        except (ValueError, RuntimeError, OSError):
            pass
    return line
