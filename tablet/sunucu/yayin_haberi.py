"""K6 (31 Aralık 2026) · Meczup paylaşıma verdiğinin sonucunu da söyler (0 token).

"X'te paylaş" denen iş ya da sahibin onayladığı kart yayına gidince Meczup'un son sözü "paylaşıma verdim" olarak kalıyordu; platform geri çevirse
sohbette iz yoktu. Şimdi aynı işin (kartın) o an çıkan bütün gönderileri sonuçlanınca tek satır düşer. Elle yayımlanacaklar ve bölüm yayınları
kendi kartlarında izlenir, burada söylenmez.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import chain_keeper
import chain_voice
import workspace_tools as studio

CIKTI = {'Yayımlandı': 'yayında', 'Özel video yüklendi': 'özel video olarak yüklendi'}
CIKMADI = ('Hata', 'Yayın hatası', 'Bağlantı bekliyor', 'Yayın saati geçti')
BELIRSIZ = ('Teslim durumu belirsiz', 'YouTube yüklemesi doğrulanmadı')
SURUYOR = ('Gönderiliyor', 'Platform işliyor', 'Durum sorgulanıyor', 'Yeniden sırada')
TAZE = timedelta(hours=6)  # güncellemeden önceki eski hatalar sohbete dökülmez
YERDE = {'YouTube': 'YouTube’da', 'Instagram': 'Instagram’da', 'TikTok': 'TikTok’ta', 'X': 'X’te', 'Threads': 'Threads’te', 'Facebook': 'Facebook’ta'}


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS yayin_haberi(publication TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(publication,status))')


def _yer(platforms):
    names = list(dict.fromkeys(platforms))
    last = YERDE.get(names[-1], names[-1])
    return ', '.join(names[:-1]) + ' ve ' + last if len(names) > 1 else last


def _neden(row):
    import error_log
    if row['status'] == 'Bağlantı bekliyor':
        return 'hesabın bağlantısı düşmüş; Bağlantılar’dan yeniden bağlayınca Yayın takvimi’nden sürdürebilirsin'
    if row['status'] == 'Yayın saati geçti':
        return 'saati geldiğinde Atölye kapalıydı'
    import re
    text = error_log.plain(row['result'] or '').rstrip('.')
    code = re.search(r'HTTP (\d+)', text)
    if code:
        text = {'403': 'platform bu gönderiyi kabul etmedi (yetki ya da aynı metin)', '429': 'platformun günlük gönderi sınırı dolmuş'}.get(code.group(1), 'platform gönderiyi kabul etmedi')
    return text[:1].lower() + text[1:] if text and not text.startswith(('X ', 'YouTube', 'Instagram', 'TikTok', 'Threads', 'Facebook')) else text or 'nedeni bilinmiyor'


def bildir(db):
    """Sonuçlanan paylaşımların haberini verir. Döner: yazılan haber sayısı."""
    initialize(db)
    since = (datetime.now(timezone.utc) - TAZE).isoformat(timespec='microseconds')
    wanted = (*CIKTI, *CIKMADI, *BELIRSIZ)
    fresh = db.execute(f"""SELECT p.id FROM publication p WHERE p.status IN ({','.join('?' * len(wanted))}) AND p.due>=? AND p.mode!='manual'
        AND NOT EXISTS(SELECT 1 FROM yayin_haberi h WHERE h.publication=p.id AND h.status=p.status)""", (*wanted, since)).fetchall()
    groups = {}
    for row in fresh:
        run = db.execute('SELECT run FROM chain_publications WHERE publication=?', (row['id'],)).fetchone() if chain_keeper._has(db, 'chain_publications') else None
        post = None if run or not chain_keeper._has(db, 'character_posts') else db.execute(
            "SELECT COALESCE(NULLIF(card,''),id) AS kart,title,state FROM character_posts WHERE publication_id=?", (row['id'],)).fetchone()
        if run:
            groups.setdefault(('is', run[0]), [])
        elif post:
            groups.setdefault(('kart', post['kart']), [])
    said = 0
    for kind, identity in groups:
        rows = db.execute("SELECT p.*,'' AS onay FROM publication p JOIN chain_publications c ON c.publication=p.id WHERE c.run=? ORDER BY p.rowid" if kind == 'is' else
                          "SELECT p.*,s.state AS onay FROM publication p JOIN character_posts s ON s.publication_id=p.id WHERE COALESCE(NULLIF(s.card,''),s.id)=? ORDER BY p.rowid",
                          (identity,)).fetchall()
        soon = (datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat(timespec='microseconds')
        if any(r['status'] in SURUYOR or r['status'] == 'Planlandı' and r['due'] <= soon and r['mode'] != 'manual' for r in rows):
            continue  # ötekiler de sonuçlansın, tek haber gelsin
        rows = [r for r in rows if r['status'] in wanted and r['mode'] != 'manual' and r['due'] >= since
                and not db.execute('SELECT 1 FROM yayin_haberi WHERE publication=? AND status=?', (r['id'], r['status'])).fetchone()]
        ok = [r for r in rows if r['status'] in CIKTI and r['onay'] != 'meczup_approved']  # güvenle gidenin haberi Bugün'dedir
        bad = [r for r in rows if r['status'] in CIKMADI]
        unsure = [r for r in rows if r['status'] in BELIRSIZ]
        parts = []
        for status, word in CIKTI.items():
            out = [r['platform'] for r in ok if r['status'] == status]
            parts += [f'{_yer(out)} {word}'] if out else []
        parts += [f"{_yer([r['platform']])} çıkmadı: {_neden(r)}" for r in bad]
        parts += [f"{_yer([r['platform']])} çıkıp çıkmadığını doğrulayamadım, hesabına bir bak" for r in unsure]
        for r in rows:
            db.execute('INSERT OR IGNORE INTO yayin_haberi VALUES(?,?,?)', (r['id'], r['status'], studio.stamp()))
        if not parts:
            continue
        text = f"“{studio.clip(rows[0]['title'], 80)}” " + '; '.join(parts) + '.' + (' Metni Yayın takvimi’nde duruyor.' if bad else '')
        chain_voice.say(db, chain_keeper.conversation_of(db, identity) if kind == 'is' else 'meczup',
                        'yayin:' + ','.join(sorted(r['id'] + r['status'] for r in rows)), text, kind='yayin')
        said += 1
    return said
