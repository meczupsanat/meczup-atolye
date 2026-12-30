"""Yol haritası 26 · Dİ-9 · Android "Paylaş → Meczup Atölye" (13 Aralık 2026).

WhatsApp'tan, galeriden ya da dosya yöneticisinden paylaşılan dosya doğrudan Meczup sohbetine düşer. Eser şu sırayla
bulunur: ajanın beklediği malzeme → son saatlerin sohbet eseri → dosya adında geçen eser adı. Hiçbiri yoksa dosya
sessizce son esere bağlanmaz: bir kenarda bekler ve Meczup tek satırla “Hangi esere ekleyeyim?” diye sorar. Sahibin
cevabı (eser adı) ``sohbet_eylem.pending_reply`` ile 0 token sonuçlanır; dosya o anda esere girer.
"""
import json
import re
import shutil
import time
from datetime import datetime

import anlama
import meczup_ihtiyac
import meczup_routing
import sohbet_eylem
import workspace_tools as studio

FOLDER = 'paylasim-bekleyen'
GROUP_SECONDS = 300  # art arda paylaşılan dosyalar tek soruda toplanır
KEEP_SECONDS = 2 * sohbet_eylem.PENDING_HOURS * 3600


def choose_work(db, name):
    """Paylaşılan dosyanın eseri ya da '' (belirsiz). Son çalışılan esere sessizce düşülmez."""
    works = meczup_routing.works_for(db)
    ids = {w['id'] for w in works}
    asked = [n for n in meczup_ihtiyac.waiting(db, conversation='meczup') if n['kind'] == 'need']
    if asked and asked[0]['work'] in ids:
        return asked[0]['work']
    found = (meczup_routing.conversation_work(db, works=works) or {}).get('work')
    said = anlama.adiyla(db, re.sub(r'\.\w{2,5}$|[\W_]+', ' ', str(name or '')), works)  # A10: dosyanın adı da bir sözdür
    named = {i['work'] for i in said['eserler'] or said['belki']}
    if found in ids:
        return found if not named or found in named else ''  # adı başka eseri söylüyor: Meczup sorar
    return named.pop() if len(named) == 1 else ''


def _held_dir(root):
    return root / FOLDER


def purge(db, root, now=None):
    """Cevabı gelmeyen ya da reddedilen bekleyen paylaşımlar süre dolunca silinir."""
    folder = _held_dir(root)
    if not folder.is_dir():
        return 0
    sohbet_eylem.initialize(db)
    live = set()
    for row in db.execute("SELECT content FROM chat_actions WHERE kind='paylasim' AND state='needs_work'"):
        try:
            live.add(json.loads(row['content'])['held'])
        except (ValueError, KeyError, TypeError):
            continue
    now = time.time() if now is None else now
    removed = 0
    for item in folder.iterdir():
        if item.name in live and now - item.stat().st_mtime < KEEP_SECONDS:
            continue
        shutil.rmtree(item, ignore_errors=True)
        removed += 1
    return removed


def hold(db, root, name, stream, size, shared=True):
    """Belirsiz paylaşım (L6: ya da sohbetten eklenen dosya): dosyayı bekletir, Meczup sohbetine tek satırlık soruyu yazar → sohbet satırı."""
    sohbet_eylem.initialize(db)
    held = studio.identifier()
    folder = _held_dir(root) / held
    folder.mkdir(parents=True, mode=0o700)
    target = folder / 'dosya'
    try:
        with target.open('xb') as handle:
            remaining = size
            while remaining:
                chunk = stream.read(min(remaining, 1024 * 1024))
                if not chunk:
                    raise ValueError('Dosya aktarımı yarıda kaldı.')
                handle.write(chunk)
                remaining -= len(chunk)
    except (OSError, ValueError):
        shutil.rmtree(folder, ignore_errors=True)
        raise
    stamp = studio.stamp()
    turn = _open_question(db, stamp)
    names = [name]
    if turn:
        names = [json.loads(r['content'])['name'] for r in db.execute(
            "SELECT content FROM chat_actions WHERE conversation='meczup' AND turn=? AND kind='paylasim' "
            "AND state='needs_work' ORDER BY created", (turn,))] + [name]
        db.execute('UPDATE meczup_conversation SET message=? WHERE id=?', ('📎 ' + ', '.join(names)[:900], turn))
        reply = _question(len(names), shared)
    else:
        turn = studio.identifier()
        reply = _question(1, shared)
        db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                   (turn, studio.identifier(), '📎 ' + name[:900], reply, 'local', 'Yerel', 0, '', stamp))
    db.execute('INSERT INTO chat_actions VALUES (?,?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), 'meczup', turn, 'paylasim', '', '', '',
                json.dumps({'held': held, 'name': name, 'size': size, 'shared': bool(shared)}, ensure_ascii=False), 'needs_work', '{}', stamp))
    if len(names) > 1:
        db.execute('UPDATE meczup_conversation SET answer=? WHERE id=?', (reply, turn))
    return {'id': turn, 'reply': reply, 'held': True}


def _question(count, shared=True):
    return (('Paylaştığın ' if shared else 'Eklediğin ') + (f'{count} dosyayı' if count > 1 else 'dosyayı')
            + ' hangi esere ekleyeyim? Adını söylemen yeter; hiçbirine ait değilse “yeni eser” de.')


def _open_question(db, stamp):
    """Son Meczup turu birkaç dakika içindeki açık paylaşım sorusuysa onun kimliği (dosyalar tek soruda toplanır)."""
    row = db.execute('SELECT id, created FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()
    if not row:
        return ''
    asked = db.execute("SELECT 1 FROM chat_actions WHERE conversation='meczup' AND turn=? AND kind='paylasim' "
                       "AND state='needs_work'", (row['id'],)).fetchone()
    if not asked:
        return ''
    try:
        gap = (datetime.fromisoformat(stamp) - datetime.fromisoformat(row['created'])).total_seconds()
    except (ValueError, TypeError):
        return ''
    return row['id'] if 0 <= gap <= GROUP_SECONDS else ''


def held_file(root, content):
    """Bekleyen paylaşımın (yol, ad, boyut)'u; dosya yoksa ValueError."""
    data = json.loads(content)
    path = _held_dir(root) / str(data['held']) / 'dosya'
    if not str(data['held']).isalnum() or not path.is_file():
        raise ValueError('Paylaşılan dosya artık bekleyenler arasında yok; yeniden paylaş.')
    return path, str(data['name']), path.stat().st_size


def release(root, content):
    shutil.rmtree(_held_dir(root) / str(json.loads(content)['held']), ignore_errors=True)


# L21 (Ö39 kalanı): metin ve bağlantı paylaşımı. Eskiden "yalnız dosya paylaşılabilir" deniyordu; YouTube, X ya da
# haber bağlantısı Atölye'ye gelemiyordu. Paylaşılan metin Meczup sohbetine tek tur olarak düşer (0 token): Meczup
# neyi tanıdığını söyler ve ne yapılacağını sorar; sahip bir sonraki mesajında doğal dille söyler. Bağlantı bir
# esere sessizce bağlanmaz.
TEXT_MAX = 4000
_URL = re.compile(r'https?://[^\s<>"]+')
_SITES = (('youtube.com', 'YouTube'), ('youtu.be', 'YouTube'), ('x.com', 'X'), ('twitter.com', 'X'),
          ('instagram.com', 'Instagram'), ('tiktok.com', 'TikTok'), ('threads.net', 'Threads'),
          ('threads.com', 'Threads'), ('spotify.com', 'Spotify'), ('suno.com', 'Suno'))


def text_kind(text):
    """(tanınan tür, bağlantı) — 'YouTube bağlantısı', 'bağlantı (site)', 'metin'."""
    from urllib.parse import urlparse
    match = _URL.search(text or '')
    if not match:
        return 'metin', ''
    url = match.group(0).rstrip('.,;:!?)»”')
    host = (urlparse(url).hostname or '').lower().removeprefix('www.').removeprefix('m.')
    for site, name in _SITES:
        if host == site or host.endswith('.' + site):
            return f'{name} bağlantısı', url
    return f'bağlantı ({host})' if host else 'bağlantı', url


def share_text(db, text, subject=''):
    """Paylaşılan metin/bağlantı → Meczup sohbetinde tek tur {'id','reply'}."""
    text = ' '.join(str(text or '').split())[:TEXT_MAX]
    subject = ' '.join(str(subject or '').split())[:200]
    if not text:
        raise ValueError('Paylaşılan metin boş.')
    kind, url = text_kind(text)
    shown = (subject + ' — ' if subject and subject not in text else '') + text
    if url:
        reply = (f'Tanıdığım: {kind}. Ne yapmamı istersin? Araştırıp özetleyebilirim, bir işe ekleyebilirim '
                 'ya da üzerine paylaşım hazırlayabilirim; bir eserle ilgiliyse adını söyle.')
    else:
        reply = ('Paylaştığın metni aldım. Ne yapmamı istersin? Özetleyebilirim, bir işe ekleyebilirim ya da '
                 'üzerine paylaşım hazırlayabilirim.')
    identity = studio.identifier()
    db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
               (identity, studio.identifier(), ('🔗 ' if url else '📝 ') + shown[:TEXT_MAX], reply, 'local', 'Yerel',
                0, '', studio.stamp()))
    return {'id': identity, 'reply': reply, 'kind': kind, 'url': url}
