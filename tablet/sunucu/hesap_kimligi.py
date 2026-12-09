"""GEL-026-D1 (d): Hesap kimliği + X özgünlük kalkanı — D1-2'nin yalnız temeli (0 token).

Sahip kararı (GEL-026 §6.5): çoklu konsept / niş hesap yönetimi çok sonraki iş; şimdilik yalnız temel. Not: X'in
yapay etkileşim / hesap manipülasyonu kuralları — her hesabın kendi kimliği ve kuralı olur, paylaşım sahip ya da
Meczup onayında kalır.

* **Kimlik** — sahip doğal dille söyler ("X'teki spor hesabım esprili ve kısa konuşsun"); Meczup sohbetinin gizli
  kayıt satırı (tür ``hesap``) bağlı hesabı bulur ve kimliği kaydeder (``from_chat``, geri alınabilir).
* **İstem** — Sosyal Medya ve Pazarlama istemine bağlı hesaplar (platform, ad, bağlı oda, kimlik) ve hesap kuralı
  girer: her hesap kendi sesiyle, metin hesaplar arasında kopyalanmaz, hesaplar birbirine yapay etkileşim yapmaz.
* **Kalkan** — X/Threads metninde yapay zekâ / bot kokusu (kalıp sözler, uzun tire yığını, etiket ve emoji
  yığını) yerelde aranır; bulgu Meczup'un son okumasına ipucu olur (``traces``). Kendiliğinden düzeltme yok."""
import re

import workspace_tools as studio

ROOMS = ('social', 'marketing')
RULE = ("Hesaplar: her hesap kendi kimliğiyle ve sesiyle yazılır ('hesaplar' listesindeki kimlik bağlayıcıdır). Aynı "
        "metni iki hesaba kopyalama; hesaplar birbirini beğenme, yorum ya da yeniden paylaşımla yapay etkileşime "
        "sokmaz. X ve Threads metni insan gibi yazılır: kalıp açılış ('İşte…', 'Hadi gelin…', 'Biliyor muydunuz?'), "
        "uzun tire yığını, 2'den çok etiket ve emoji yağmuru yok. Paylaşım sahibin ya da Meczup'un onayındadır.")
READ_RULE = ("'yerel_teknik_izler'de X özgünlük izi varsa metnin bot gibi okunup okunmadığını değerlendir; gerekiyorsa "
             "KARAR: DÜZELT. ")
CLICHES = ('işte size', 'iste size', 'hadi gelin', 'biliyor muydunuz', 'kaçırmayın', 'kacirmayin', 'unutmayın',
           'unutmayin', 'sonuç olarak', 'sonuc olarak', 'günümüzde', 'gunumuzde', 'hepimizin bildiği', 'merak etmeyin',
           'şimdi hemen', 'simdi hemen', 'oyunun kurallarını', "in today's", 'game changer', 'game-changer',
           'dive into', 'unlock', 'let that sink in', 'here’s why', "here's why")
_PLATFORM = re.compile(r'^\W*(youtube|instagram|tiktok|facebook|threads|x|twitter)\b', re.IGNORECASE)
_EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿]')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS hesap_kimlikleri(account TEXT PRIMARY KEY, kimlik TEXT NOT NULL, '
               'updated TEXT NOT NULL)')


def accounts(db):
    """Bağlı sosyal hesaplar ve kimlikleri (şifre/belirteç yok)."""
    if not _has(db, 'social_accounts'):
        return []
    initialize(db)
    rows = db.execute("""SELECT a.id,a.platform,a.label,a.handle,a.room,a.is_primary,k.kimlik FROM social_accounts a
        LEFT JOIN hesap_kimlikleri k ON k.account=a.id WHERE a.connected=1 ORDER BY a.platform,a.is_primary DESC""")
    return [dict(r) for r in rows]


def _name(acc):
    return (acc['handle'] and '@' + acc['handle'].lstrip('@')) or acc['label'] or acc['platform']


def prompt_part(db, room):
    if room not in ROOMS:
        return {}
    import room_files
    listed = [{'platform': a['platform'], 'hesap': _name(a),
               'oda': room_files.ROOM_NAMES.get(a['room'], a['room']) if a['room'] else 'ana hesap',
               'kimlik': a['kimlik'] or 'Meczup\'un kendi sesi'} for a in accounts(db)][:12]
    part = {'hesap_kurali': RULE}
    if listed:
        part['hesaplar'] = listed
    return part


_PLATFORM_WORDS = (('x', ('x', 'twitter', "x'", 'x’')), ('instagram', ('instagram', 'insta')),
                   ('tiktok', ('tiktok',)), ('youtube', ('youtube',)), ('threads', ('threads',)),
                   ('facebook', ('facebook',)))


def _match(db, target):
    low = _fold(target)
    words = set(re.findall(r"[\w@'’]+", low))
    found = []
    for acc in accounts(db):
        handle = _fold(acc['handle']).lstrip('@')
        label = _fold(acc['label'])
        if (handle and (handle in low or '@' + handle in low)) or (label and label in low):
            found.append(acc)
    if found:
        return found
    for key, forms in _PLATFORM_WORDS:
        if any(f in words or low.startswith(f + ' ') for f in forms):
            same = [a for a in accounts(db) if _fold(a['platform']).startswith(key)]
            rooms = [a for a in same if a['room'] and _fold(a['room']) in low]
            return rooms or same
    return []


def from_chat(db, content):
    """Gizli kayıt satırından (tür ``hesap``): "<hesap ya da platform>: <kimlik>" → (cevap, geri alma)."""
    target, sep, identity = str(content or '').partition(':')
    if not sep:
        target, identity = content, content
    identity = ' '.join(identity.split())[:600]
    if not identity:
        return 'Hesabın nasıl konuşacağını söylersen kaydederim.', None
    hits = _match(db, target)
    if not hits:
        return 'Bu adla bağlı bir hesap bulamadım.', None
    if len(hits) > 1:
        return 'Hangi hesap: ' + ', '.join(_name(a) for a in hits[:4]) + '?', None
    acc = hits[0]
    old = db.execute('SELECT kimlik FROM hesap_kimlikleri WHERE account=?', (acc['id'],)).fetchone()
    db.execute('INSERT INTO hesap_kimlikleri VALUES(?,?,?) ON CONFLICT(account) DO UPDATE SET kimlik=excluded.kimlik,'
               'updated=excluded.updated', (acc['id'], identity, studio.stamp()))
    return (f"{_name(acc)} ({acc['platform']}) artık şöyle konuşacak: {identity}",
            {'kind': 'account', 'id': acc['id'], 'old': old[0] if old else None})


def undo(db, item):
    if item.get('old') is None:
        db.execute('DELETE FROM hesap_kimlikleri WHERE account=?', (item['id'],))
    else:
        db.execute('UPDATE hesap_kimlikleri SET kimlik=?,updated=? WHERE account=?',
                   (item['old'], studio.stamp(), item['id']))


# ------------------------------------------------------------------ X özgünlük kalkanı

def x_parts(text):
    """Teslimdeki X/Threads bölümleri (platform başlığından sonraki satırlar, sonraki başlığa kadar)."""
    out, current = [], None
    for line in str(text or '').split('\n'):
        head = _PLATFORM.match(line)
        if head:
            if current is not None:
                out.append('\n'.join(current))
            current = [line[head.end():]] if _fold(head.group(1)) in ('x', 'twitter', 'threads') else None
            continue
        if current is not None:
            current.append(line)
    if current is not None:
        out.append('\n'.join(current))
    return [p for p in out if p.strip()]


def smells(text):
    low = _fold(text)
    out = [c for c in CLICHES if c in low][:3]
    if str(text).count('—') >= 3:
        out.append('uzun tire yığını')
    if len(re.findall(r'(?<!\w)#\w+', str(text))) > 2:
        out.append('etiket yığını')
    if len(_EMOJI.findall(str(text))) > 3:
        out.append('emoji yağmuru')
    return out


def traces(deliveries):
    found = []
    for d in deliveries:
        if d.get('oda') not in ROOMS:
            continue
        for part in x_parts(d.get('teslim', '')):
            found.extend(s for s in smells(part) if s not in found)
    return ['X özgünlük: bot izi — ' + ', '.join(found[:5])] if found else []
