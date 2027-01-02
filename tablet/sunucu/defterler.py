"""C12, C4 (ADR-032) · Defterler: her ajanın, her odanın ve Meczup'un öğrendiği (0 token).

Sahibin 23 Aralık 2026 kuralları:

1. **Yazma.** Düzeltmenin dersi, işi yapan ajanın defterine düşer. Odanın defterini oda, ortak defteri Meczup yazar;
   sahip hepsini söyleyerek değiştirir ya da sildirir.
2. **Okuma.** Ajan kendi defterini ve odasınınkini okur. Meczup'un defterini açamaz: işi dağıtan Meczup, o işle ilgili
   ortak kuralı işin yanına kendisi koyar (``okut``). Kitabın metni hiçbir deftere yazılmaz.
3. **Ders.** Tek düzeltme başka eserlerdeki benzer işte de uygulanır. "Yalnız bunda" denen ve o eserin içeriğine ait olan
   söz eserde kalır. Aynı ders aynı odada iki ayrı ajana verilirse odanın, iki ayrı odada verilirse ya da "hep böyle"
   denirse Meczup'un defterine geçer. Tersi söylenirse son söz geçerlidir.

Kayıt veritabanındadır (gece yedeğine girer); ``DEFTER.md`` dosyaları onun okunur hâlidir. "Üç benzer düzeltmeden kalıcı
kural, sahibin onayıyla" yolu (``learning_loop``) ayrıca sürer.
"""
from __future__ import annotations

import re

import work_context
import workspace_tools as studio

DERS_BOYU = 240
PAY = {'ajan': 8, 'oda': 6, 'meczup': 5}  # isteme giren en çok ders
KARAR_PAY = 20  # sahibin "her yerde" dediği kararlar öğrenilen dersten önce girer, yeni geldi diye eskisi düşmez (ADR-036)
SON_SOZ_SAAT = 2

_BICIM = 'kelime cumle paragraf satir karakter madde baslik saniye dakika sayfa dize etiket'.split()
# Yazının kendisini anlatan sözler dersin konusu sayılmaz.
_DOLGU = frozenset(w[:5] for w in (
    'yazi yazin metin metni daha biraz cok fazla bunu sunu lutfen olsun olmasin yazma kullan kullanma bir bu su ve ile de da icin '
    'gibi ama her hep zaman daima bundan sonra artik bana gore yaz yap yapma tut olmus oldu geldi buldum duruyor dili dil '
    'uslup anlatim ifade kelime sozcuk lazim gerek gerekiyor asiri gereginden hicbir hic en az sakin').split())
_EKSEN = (
    ('uzunluk', r'kisa\w*|kisal\w*|ozet\w*', r'uzun\w*|uzat\w*|genislet\w*|detayl\w*|ayrintil\w*'),
    ('hava', r'resmi\w*|ciddi\w*|kurumsal\w*', r'samimi\w*|sicak\w*|icten\w*|esprili\w*|gunluk'),
    ('sus', r'sade\w*|yalin\w*|basit\w*|duz', r'suslu\w*|edebi\w*|siirsel\w*|sanatli\w*|abartil\w*'),
)
_EKSI = re.compile(r'\b(?:\w{2,}m[ae](?:y[iu]n\w*|s[iu]n\w*)?|cikar\w*|kaldir\w*|azalt\w*|sil(?:in)?|at|birak\w*|istemiyorum)$')
_EKSI_DEGIL = re.compile(r'\b(?:deneme|kisaltma|duzeltme|ekleme|calisma|konusma|animasyonlama)$')
_YAKINMA = re.compile(r'\b(?:cok|fazla|asiri|gereginden)\b')
_EMIR = re.compile(r'\b(?:\w*(?:yaz|tut|yap|kullan|et|koy|ekle|anlat|kis|kisalt|uzat|sec|ver|sadelestir|genislet)|ols[iu]n|\w+s[iu]n)$')
_HEP = re.compile(r'\b(?:hep|her zaman|daima|bundan sonra(?:ki\w*)?|bundan boyle|her yerde|her iste|her yazida|bir daha|'
                  r'(?:butun|tum) (?:yazi|metin|is|iste|gonderi|paylasim|oda|gorsel|video)\w*)\b')
_GECMIS = re.compile(r'\w(?:m[iu]s(?:s[iu]n)?|[dt][iu](?:n|m)?)$')
_BURADA = re.compile(r'\b(?:yalniz(?:ca)?|sadece|sirf)\s+(?:bu\w*|burada|su)\b|\bbu sefer(?:lik)?\b|\bbu (?:eser|is|yazi)\w* ozel\b')
_AYRICA = re.compile(r'\w+\s+(?:da|de)\s+(?:\w+\s+){0,2}(?:anlat|ekle|bahset|degin|yaz|soyle|koy|gecsin|olsun|gir)\w*$')
_YER = re.compile(r'\b(?:ilk|son|ikinci|ucuncu|dorduncu|besinci|\d+)\W*(?:\w+\s+){0,1}(?:sahne\w*|(?:paragra[fp]|cumle|bolum|kisim|kism|dize|satir|madde)\w*[iu]\b)')
_DILLER = ('ingilizce', 'turkce', 'osmanlica', 'arapca', 'almanca', 'fransizca', 'japonca', 'farsca')
_ALAN = {'Kurgu': r'gorsel\w*|afis\w*|kapak\w*|klip\w*|video\w*|sahne\w*|kare\w*|renk\w*|animasyon\w*|kamera\w*',
         'Müzisyen': r'sarki\w*|beste\w*|muzik\w*|ritim\w*|melodi\w*|vokal\w*|nakarat\w*|gitar\w*|piyano\w*'}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    """kimin: ajan · oda · meczup; kapsam: genel · eser; durum: gecerli · yukseldi · kalkti · silindi. ``bas``: işi alan
    ajan (aynı işte çalışan ötekilerin defterine de aynı ders düşer, ayrı ajan sayılmaz)."""
    db.execute("""CREATE TABLE IF NOT EXISTS defter(
        id TEXT PRIMARY KEY, kimin TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL, bas TEXT NOT NULL,
        kapsam TEXT NOT NULL, work TEXT NOT NULL, ders TEXT NOT NULL, durum TEXT NOT NULL, dayanak TEXT NOT NULL,
        created TEXT NOT NULL, updated TEXT NOT NULL)""")
    db.execute('CREATE INDEX IF NOT EXISTS defter_yer ON defter(kimin,room,agent,durum)')


# ------------------------------------------------------------------ sözü anlamak

def _kat(text):
    return re.sub(r'\s+', ' ', re.sub(r"[^\w\s]", ' ', work_context.folded(text or ''))).strip()


def _eksi(low):
    return bool(_EKSI.search(low)) and not _EKSI_DEGIL.search(low)


def yon(text):
    """Dersin yönü: {'uzunluk': 0 (kısa) | 1 (uzun), …}. "Çok uzun olmuş" kısa, "uzun yazma" kısa demektir."""
    low, out = _kat(text), {}
    if ',' in str(text) and any(all(re.search(r'\b(?:' + p + r')\b', low) for p in poles) for _, *poles in _EKSEN):
        return yon(str(text).rsplit(',', 1)[1])  # "çok uzun olmuş, kısalt": isteği son söz söyler
    turn = _eksi(low) != bool(_YAKINMA.search(low) and not _EMIR.search(low) and not _eksi(low))
    for name, *poles in _EKSEN:
        hit = [i for i, p in enumerate(poles) if re.search(r'\b(?:' + p + r')\b', low)]
        if len(hit) == 1:
            out[name] = 1 - hit[0] if turn else hit[0]
    return out


def nesne(text):
    """Dersin neden söz ettiği: yönü ve dolgu sözleri çıkınca kalan sözlerin kökleri."""
    low = _kat(text)
    axes = '|'.join(p for _, *poles in _EKSEN for p in poles)
    words = [w for w in low.split() if not re.fullmatch(axes, w) and len(w) > 2]
    if words and (_eksi(low) or _EMIR.search(low)) and words[-1] == low.split()[-1]:
        words = words[:-1]
    # "Her yazıda kaynak belirtilsin" kaynağı, "hiçbir yazıda emoji kullanılmasın" emojiyi anlatır: nerede dendiği konu değildir.
    words = [w for w in words if not re.fullmatch(r'\w{2,}[dt][ae]', w)] or words
    return {w[:5] for w in words} - _DOLGU


def _denk(a, b):
    a, b = nesne(a), nesne(b)  # yarısı tutan başka derstir: "kapak mavi olsun" ile "kapaklarda yüz olmasın" yan yana durur
    return a == b or len(a & b) * 2 > max(len(a), len(b))


def ayni(a, b):
    if _kat(a) == _kat(b):
        return True
    if yon(a) or yon(b):
        return yon(a) == yon(b) and _denk(a, b)
    return bool(nesne(a)) and _denk(a, b) and _eksi(_kat(a)) == _eksi(_kat(b))


def ters(a, b):
    one, two = yon(a), yon(b)
    if one or two:
        return _denk(a, b) and any(two.get(k, v) != v for k, v in one.items())
    return bool(nesne(a)) and _denk(a, b) and _eksi(_kat(a)) != _eksi(_kat(b))


def _konu(db, work):
    """Eserin konusunu anlatan kökler (adından ve talimatlarından)."""
    import is_siniflari
    row = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()
    said = [row[0]] if row else []
    if _has(db, 'autonomous_goals'):
        said += [r[0] for r in db.execute('SELECT goal FROM autonomous_goals WHERE work=? ORDER BY rowid DESC LIMIT 5', (work,))]
    return {low[:5] for text in said for low in map(work_context.folded, is_siniflari.sozler(text))
            if not is_siniflari._FORM.fullmatch(low)} - _DOLGU


def kapsam(text, konu=()):
    """'meczup' ("hep böyle") · 'genel' (benzer işlerde de) · 'eser' (o eserin içeriği ya da "yalnız bunda")."""
    low = _kat(text)
    if _BURADA.search(low):
        return 'eser'
    if _HEP.search(low) and not _GECMIS.search(low):
        return 'meczup'
    if re.search(r'["“”«»]|\[kitap', text) or _AYRICA.search(low) or _YER.search(low):
        return 'eser'
    if re.search(r'\d', re.sub(r'\d+\s+(?:' + '|'.join(_BICIM) + r')\w*', '', low)):
        return 'eser'  # tutar, tarih, saat
    if {w[:5] for w in low.split()} & set(konu):
        return 'eser'
    for name in re.findall(r"(?<=[\wçğıöşü,] )[A-ZÇĞİÖŞÜ][\wçğıöşü]+", text):
        if not _kat(name).startswith(_DILLER):
            return 'eser'  # kişi, yer, marka
    return 'genel'


def soru_mu(text):
    """"Konunun deprem olduğuna emin misin?" ders değildir; "daha kısa yazar mısın?" istektir."""
    low = _kat(text).strip()
    return not re.search(r'(?<!yo)r m[iu](?:s[iu]n\w*|y[iu]z)?\W*$', low) and bool(str(text).strip().endswith('?') or re.search(r'\bm[iu](?:s[iu]n\w*|y[iu][mz]|yd[iu]\w*|d[iu]r)?\W*$', low))


def dersler(note):
    """Sahibin düzeltmesi → ders cümleleri. "Sade yaz, emoji kullanma" iki derstir; "kısa, net olsun" birdir."""
    text = str(note or '').split('\n[Danışman')[0].strip()
    text = re.sub(r'^[^,.;:!\n]*?\bdüzelt(?:in|ir misin|sene|iver)?\b\s*(?:[,:;.–-]+\s*|$|(?=\S))', '', text, flags=re.I).strip()  # "fener yazısını düzelt, …"
    out = []
    for sentence in re.split(r'[.;!\n]+(?=\s|$)|(?<=\?)\s+', text):
        parts = [p.strip() for p in sentence.split(',') if p.strip()]
        if len(parts) > 1 and all(_EMIR.search(_kat(p)) or _eksi(_kat(p)) for p in parts):
            out += parts
        elif sentence.strip():
            out.append(sentence.strip())
    return [studio.clip(t, DERS_BOYU) for t in out if len(_kat(t)) >= 4 and not soru_mu(t)]


# ------------------------------------------------------------------ yazmak

_BU_IS = re.compile(r'(?:yazi|metn|metin|isi|klib|klip|afis|teklif|mektu|rapor|siir|sarki|gonderi|paylasim|gorsel|kapa[kg])\w*')


def _adsiz(ders, konu):
    """Baştaki işin adı dersten değildir: "fener yazısını kısalt" → "kısalt"."""
    words = ders.split()
    for at, word in enumerate(words[:5]):
        if at and at + 1 < len(words) and _BU_IS.fullmatch(_kat(word)):
            return ' '.join(words[at + 1:])
        if _kat(word)[:5] not in konu:
            break
    return ders


def _satirlar(db, where, *args):
    return [dict(r) for r in db.execute(f"SELECT * FROM defter WHERE durum='gecerli' AND {where} "
                                        'ORDER BY updated DESC,rowid DESC', args) if not soru_mu(r['ders'])]  # eski sürümün ders sandığı soru


def _yaz(db, kimin, room, agent, bas, kap, work, ders, dayanak):
    """Aynı defterde aynı ders bir kez durur (son sözle); tersi kalkar."""
    now = studio.stamp()
    for old in _satirlar(db, 'kimin=? AND room=? AND agent=? AND kapsam=?', kimin, room, agent, kap):
        if kap == 'eser' and old['work'] != work:
            continue
        if ters(old['ders'], ders) or ayni(old['ders'], ders):
            db.execute("UPDATE defter SET durum='kalkti',updated=? WHERE id=?", (now, old['id']))
    identity = studio.identifier()
    db.execute('INSERT INTO defter VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, kimin, room, agent, bas, kap, work, ders, 'gecerli', dayanak, now, now))
    return identity


def _yukselt(db, ids, kimin, room, ders, work, dayanak):
    db.executemany("UPDATE defter SET durum='yukseldi',updated=? WHERE id=?", [(studio.stamp(), i) for i in ids])
    return _yaz(db, kimin, room, '', '', 'genel', work, ders, dayanak)


def _tart(db, room, bas, ders, work, dayanak):
    """Ders yükselir mi: iki ayrı odada → Meczup; aynı odada iki ayrı ajanda → oda."""
    same = [r for r in _satirlar(db, "kapsam='genel' AND kimin!='meczup'") if ayni(r['ders'], ders)]
    if any(r['room'] != room for r in same):
        return _yukselt(db, [r['id'] for r in same], 'meczup', '', ders, work, dayanak)
    if any(r['kimin'] == 'ajan' and r['bas'] != bas for r in same):
        return _yukselt(db, [r['id'] for r in same], 'oda', room, ders, work, dayanak)
    return None


def duzeltme(db, *, work, room, agent, note, dayanak, ekip=(), konu=''):
    """Sahibin düzeltmesi (tek düzeltme yeter). Döner: yazılan [(kapsam, ders)]."""
    import learning_loop
    initialize(db)
    import is_siniflari
    konu = (_konu(db, work) if work else set()) | {work_context.folded(w)[:5] for w in is_siniflari.sozler(konu)}
    out = []
    for ders in (_adsiz(d, konu) for d in dersler(note)):
        if learning_loop._kitapsiz(db, ders) != ders:
            continue  # kitabın dizesi deftere yazılmaz
        kap = kapsam(ders, konu)
        out.append((kap, ders))
        if kap == 'meczup':
            same = [r['id'] for r in _satirlar(db, "kimin!='meczup' AND kapsam='genel'") if ayni(r['ders'], ders) or ters(r['ders'], ders)]
            _yukselt(db, same, 'meczup', '', ders, work, dayanak)
            continue
        for name in dict.fromkeys([agent, *(a for a in ekip if a in studio.ROOMS.get(room, ()))]):
            _yaz(db, 'ajan', room, name, agent, kap, work, ders, dayanak)
        if kap == 'genel':
            _tart(db, room, agent, ders, work, dayanak)
    return out


def geri(db, dayanak):
    """Düzeltme istenmemişti ("onu demedim"): ondan çıkan ders de silinir."""
    if _has(db, 'defter'):
        db.execute("UPDATE defter SET durum='silindi',updated=? WHERE dayanak=? AND durum!='silindi'", (studio.stamp(), dayanak))


# ------------------------------------------------------------------ okumak

def _ilgili(ders, room):
    """Meczup'un süzgeci: görselin kuralı yazara, müziğin kuralı ressama verilmez."""
    fields = {r for r, words in _ALAN.items() if re.search(r'\b(?:' + words + r')\b', _kat(ders))}
    return not fields or room in fields


def okut(db, work, room, agent, skip=''):
    """Ajanın isteminde defterler: kendi defteri, odasınınki ve Meczup'un bu iş için verdiği ortak kurallar. Üstteki defterde
    kalan eski söz, alttaki yeni ve ters sözün önüne geçmez."""
    if not _has(db, 'defter'):
        return {}
    titles = dict(db.execute('SELECT id,title FROM works'))
    heard = [{'ders': skip, 'updated': '~'}] if skip else []

    def pick(rows, size):
        out = []
        for r in rows:
            if any(ayni(r['ders'], h['ders']) or ters(r['ders'], h['ders']) and h['updated'] >= r['updated'] for h in heard):
                continue
            heard.append(r)
            out.append(r['ders'] + (f" ({titles[r['work']]})" if r['kapsam'] == 'genel' and r['work'] not in ('', work)
                                    and r['work'] in titles else ''))
        return out[:size]

    own = 'kimin=? AND room=? AND agent=? AND kapsam=?'
    out = {'bu_eserde': pick([r for r in _satirlar(db, own, 'ajan', room, agent, 'eser') if r['work'] == work], PAY['ajan']),
           'defterin': pick(_satirlar(db, own, 'ajan', room, agent, 'genel'),
                             PAY['ajan'] * (1 + sum(to == agent for *_, to in studio.BIRLESEN.values()))),  # katılan ajanın dersi sessizce düşmesin
           'odanin_defteri': pick(_satirlar(db, "kimin='oda' AND room=?", room), PAY['oda']),
           'meczup_bu_is_icin_verdi': pick(ortak := sorted((r for r in _satirlar(db, "kimin='meczup'") if _ilgili(r['ders'], room)),
                                                           key=lambda r: not r['dayanak'].startswith('karar:')),
                                           max(PAY['meczup'], min(KARAR_PAY, sum(r['dayanak'].startswith('karar:') for r in ortak))))}
    out = {k: v for k, v in out.items() if v}
    if out:
        out['kural'] = ('Sahibin önceki işlerdeki düzeltmeleridir: işe başlarken uygula ki aynı düzeltmeyi yeniden vermesin. '
                        'Bu işin talimatı başka bir şey istiyorsa talimat geçerlidir; bu işe uymayanı yok say.')
    return out


def istem(db, work, room, agent):
    """Kısa istemler (paylaşım metni) için aynı ders listesi, düz yazıyla."""
    found = okut(db, work, room, agent)
    lines = [d for k, v in found.items() if k != 'kural' for d in v]
    return '\nSahibin önceki düzeltmeleri (bu metne uyanı uygula, uymayanı yok say): ' + ' · '.join(lines) if lines else ''


# ------------------------------------------------------------------ dosya (okunur hâli)

def metin(db, kimin, room='', agent=''):
    """``DEFTER.md`` içeriği."""
    import room_files
    head = agent if kimin == 'ajan' else room_files.ROOM_NAMES[room] if kimin == 'oda' else 'Meczup'
    lines = [f'# {head} · Defter']
    if kimin == 'ajan':
        lines += [f'Oda: {room_files.ROOM_NAMES[room]}', '', '## İşim', studio.METHODS.get(
            agent, 'Kanıta ve eserin yaratıcı kurallarına bağlı uzman üretimi yürüt.')]
        import agent_skills
        rules = [s for s in agent_skills.active_room_skills(db, room, agent) if s.get('custom')]
        if rules:
            lines += ['', '## Kalıcı kurallarım'] + [f"- {s['name']}: {s['description']}" for s in rules]
    rows = _satirlar(db, 'kimin=? AND room=? AND agent=?', kimin, room, agent) if _has(db, 'defter') else []
    titles = dict(db.execute('SELECT id,title FROM works'))
    general = [r for r in rows if r['kapsam'] == 'genel']
    lines += ['', '## Öğrendiklerim'] + ([f"- {r['ders']} ({r['updated'][:10]})" for r in general] or ['- Henüz yok.'])
    for work in dict.fromkeys(r['work'] for r in rows if r['kapsam'] == 'eser'):
        lines += ['', f"## Yalnız “{titles.get(work, 'silinen eser')}”"] + [
            f"- {r['ders']}" for r in rows if r['kapsam'] == 'eser' and r['work'] == work]
    return '\n'.join(lines) + '\n'


# ------------------------------------------------------------------ sahibin sözü

_DEFTER = re.compile(r'\bdefter(?!dar)\w*')


def _kimin(message):
    """Sözde adı geçen defter: (kimin, oda, ajan); yoksa None."""
    import room_files
    low = _kat(message.replace('’', ' ').replace("'", ' '))

    def named(key):
        return re.search(r'\b' + key + r'\w{0,4}(?: \w{1,3})?( odas\w*)?(?: ajan\w*)? defter(?!dar)', low)

    best = None
    for room, agents in studio.ROOMS.items():
        for name, hit in [*((a, ('ajan', room, a)) for a in agents),
                          *((old, ('ajan', room, to)) for old, (_, r, to) in studio.BIRLESEN.items() if r == room), (room_files.ROOM_NAMES[room], ('oda', room, ''))]:
            key = _kat(name)
            found = named(re.escape(key))
            if found and (not best or len(key) > len(best[0])):
                best = (key, ('oda', room, '') if found.group(1) else hit)
    return best[1] if best else ('meczup', '', '') if named('(?:meczup|senin|ortak)') else None


def _ad(kimin, room, agent):
    import room_files
    return agent if kimin == 'ajan' else room_files.ROOM_NAMES[room] if kimin == 'oda' else 'Ortak'


def _son(db):
    """Sahibin az önce verdiği düzeltmenin dersleri."""
    from datetime import datetime, timedelta, timezone
    row = db.execute("SELECT dayanak,created FROM defter WHERE dayanak NOT LIKE 'karar:%' ORDER BY created DESC,rowid DESC LIMIT 1").fetchone()
    since = (datetime.now(timezone.utc) - timedelta(hours=SON_SOZ_SAAT)).isoformat(timespec='microseconds')
    if not row or row['created'] < since:
        return []
    import anlama
    later = [r[0] for r in db.execute("SELECT message FROM meczup_conversation WHERE mode!='bildirim' AND created>? AND id NOT IN "
                                      "(SELECT turn FROM chat_actions WHERE kind='defter') ORDER BY created LIMIT 6", (row['created'],))]
    if any(not anlama._KESIN_TESEKKUR.search(m.lower()) for m in later[1:]):  # ilki düzeltmenin kendi turu
        return []  # araya başka söz girdi: "hep böyle olsun" artık o düzeltmeye söylenmiyor
    return [dict(r) for r in db.execute("SELECT * FROM defter WHERE dayanak=? AND durum IN ('gecerli','yukseldi') "
                                        'ORDER BY rowid', (row['dayanak'],))]


_BOYLE = r'(?: (?:boyle|oyle|kalsin|olsun|gecerli\w*|uygula\w*|yap\w*|kural)){0,3}'
_YALNIZ = re.compile(r'(?:bu |bunu |o )?(?:(?:yalniz(?:ca)?|sadece|sirf) (?:bunda|burada|bunun icin|bu \w+(?:da|de|ta|te|nda|nde)|'
                     r'bu \w+ icin)|bu seferlik)' + _BOYLE)
_HEPSI = re.compile(r'(?:bu |bunu )?(?:hep|her zaman|her yerde|bundan sonra(?: hep)?|her iste|butun odalar\w*)'
                    + _BOYLE.replace('{0,3}', '{1,3}'))


def soz(db, message, kayit=None):
    """Sahibin defter için söylediği: göster · "yalnız bunda" / "hep böyle olsun" (son düzeltme için) · sil · yaz.
    Başka söz None."""
    if not _has(db, 'defter'):
        return None
    low = _kat(message)
    kayit = [] if kayit is None else kayit
    if len(low) > 220:
        return None
    whole = re.sub(r'^(?:tamam|peki|ama|evet|lutfen) ', '', low)
    if _YALNIZ.fullmatch(whole) or _HEPSI.fullmatch(whole):
        rows = _son(db)
        if not rows:
            return None
        said = ', '.join(dict.fromkeys(r['ders'] for r in rows))
        before = [(r['id'], r['durum'], r['kapsam']) for r in rows]
        if _YALNIZ.fullmatch(whole):
            for r in rows:
                own = r['kimin'] == 'ajan'
                db.execute('UPDATE defter SET kapsam=?,durum=?,updated=? WHERE id=?',
                           ('eser' if own else r['kapsam'], 'gecerli' if own else 'kalkti', studio.stamp(), r['id']))
            title = db.execute('SELECT title FROM works WHERE id=?', (rows[0]['work'],)).fetchone()
            reply = f'Tamam, “{said}” yalnız “{title[0] if title else "bu iş"}” için geçerli.'
            made = []
        else:
            made = [_yukselt(db, [r['id'] for r in rows if r['ders'] == ders], 'meczup', '', ders, rows[0]['work'], rows[0]['dayanak'])
                    for ders in dict.fromkeys(r['ders'] for r in rows)]
            reply = f'Tamam, “{said}” bundan sonra bütün odalarda geçerli.'
        kayit.append({'kind': 'defter', 'work': '', 'content': said, 'state': 'done',
                      'undo': {'kind': 'defter', 'eski': before, 'yeni': made}})
        return reply
    if not _DEFTER.search(low):
        return None
    who = _kimin(message)
    if not who:
        return None
    where = 'kimin=? AND room=? AND agent=?'
    rows = _satirlar(db, where, *who)
    name = _ad(*who)
    book = 'Ortak defter' if who[0] == 'meczup' else f'{name} defteri'
    write = re.search(r'\bdefter\w*\s+(?:şunu |şöyle |bunu )?(?:yaz|ekle|not al|not et)\w*\s*[:,-]?\s*(.+)$', message, re.I | re.S) \
        or re.search(r'\bdefterine\s+[“"]?(.+?)[”"]?\s+(?:diye\s+)?(?:yaz|ekle|not al|not et)\w*\s*[.!]*$', message, re.I | re.S)
    if write:
        import learning_loop
        ders = studio.clip(write.group(1).strip(' “”".'), DERS_BOYU)
        if learning_loop._kitapsiz(db, ders) != ders:
            return 'Kitabın metnini deftere yazmıyorum.'
        made = _yaz(db, *who, who[2], 'genel', '', ders, 'sahip')
        kayit.append({'kind': 'defter', 'work': '', 'content': ders, 'state': 'done',
                      'undo': {'kind': 'defter', 'eski': [], 'yeni': [made]}})
        return f'{book}{"ne" if who[0] != "meczup" else "e"} yazdım: “{ders}”.'
    if re.search(r'\b(?:sil|cikar|kaldir|unut|temizle)\w*$', low):
        rest = re.sub(r'.*?\bdefter\w*\s*', '', low, count=1)
        rest = re.sub(r'\s*\b(?:dersini|notunu|kuralini|yazisini|satirini|olani|diyeni)?\s*(?:sil|cikar|kaldir|unut|temizle)\w*$', '', rest).strip()
        whole = bool(re.search(r'\b(?:her ?sey\w*|hepsi\w*|tamami\w*|butun\w*|tum\w*)\b', rest))
        found = rows if whole else [r for r in rows if rest and (rest in _kat(r['ders']) or ayni(rest, r['ders']))]
        if not found:
            return f'{book}{"nde" if who[0] != "meczup" else "de"} öyle bir ders yok.' + (' Yazanlar: ' + '; '.join(f'“{r["ders"]}”' for r in rows[:6]) + '.' if rows else '')
        ids = {r['id'] for r in found}
        for r in found:  # aynı düzeltmeden aynı işteki öteki ajana düşen de
            ids |= {s['id'] for s in _satirlar(db, 'dayanak=? AND ders=? AND bas=?', r['dayanak'], r['ders'], r['bas'])
                    if r['dayanak'] != 'sahip'}
        before = [(i, 'gecerli', None) for i in ids]
        db.executemany("UPDATE defter SET durum='silindi',updated=? WHERE id=?", [(studio.stamp(), i) for i in ids])
        said = ', '.join(dict.fromkeys(r['ders'] for r in found))
        kayit.append({'kind': 'defter', 'work': '', 'content': said, 'state': 'done',
                      'undo': {'kind': 'defter', 'eski': before, 'yeni': []}})
        return f'{book}{"nden" if who[0] != "meczup" else "den"} sildim: “{said}”.'
    if re.search(r'\b(?:goster|getir|oku|ac|listele)\w*$|\bne (?:var|yaziyor|yazmis|yazili)|\bneler (?:var|yaziyor)|defteri$', low):
        body = metin(db, *who).split('\n', 1)[1].strip()
        return f'{book}:\n\n{body}'
    return None


def undo(db, saved):
    for identity, durum, kap in saved.get('eski') or []:
        db.execute('UPDATE defter SET durum=?,kapsam=COALESCE(?,kapsam),updated=? WHERE id=?', (durum, kap, studio.stamp(), identity))
    db.executemany("UPDATE defter SET durum='silindi',updated=? WHERE id=?",
                   [(studio.stamp(), i) for i in saved.get('yeni') or []])
    return True
