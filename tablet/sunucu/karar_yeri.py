"""C14 ve ADR-032'nin 3. kuralı (ADR-036) · Sohbette söylenen karar nereye yazılır: esere mi, seriye mi, her yere mi (0 token).

* **Seri** ("Kıyı serisinde müzik hep piyano olsun"): serinin kararı olur, seriye bağlı bütün eserlere gider. Seri henüz yoksa
  bu kararla açılır; adı bilinen birden çok seriye uyuyorsa sorulur.
* **Her yer** ("bundan sonra her yazıda kaynak belirtilsin"): Meczup'un ortak defterine yazılır; işi dağıtırken ilgili ajana
  kendisi verir. O an konuşulan esere yakıştırılmaz.
* Ötekiler eserindir (``sohbet_eylem._hangi_eser``).

Yer, eser kimliğinin durduğu alanda ``seri:<ad>`` ya da ``genel:`` diye taşınır; soru–cevap ve geri alma aynı yoldan yürür.
"""
from __future__ import annotations

import re

import work_context
import workspace_tools as studio

SERI, GENEL = 'seri:', 'genel:'
# "her bölümün sonunda" bir eserin içidir; "her ay" zamandır: yalnız işin kendisini söyleyen sözler.
_IS = (r'(?:yazi|metin|metn|is|eser|gonderi|paylasim|gorsel|video|kapa[kg]|sarki|afis|klip|bulten|rapor|teklif|mektu[pb]|siir|oda|icerik|icerig|yayin|post|tanitim)')
_HER = re.compile(r'\b(?:her yerde|her (?:zaman )?her yerde|(?:her|hicbir|butun|tum) (?:bir )?' + _IS + r'\w*)\b')
_YALNIZ_HER = re.compile(r'(?:evet |tamam |hayir )?(?:bunu )?(?:her (?:yer(?:de|e)|iste|yazida)|hepsi(?:ne|nde)?|genel\w*|butun (?:eserler|isler|odalar)\w*|tumu(?:ne|nde)?)(?: (?:olsun|gecerli|olarak|icin|ekle|kaydet|yaz)\w*)*')
_HEP = re.compile(r'\b(?:hep|her zaman|daima|bundan sonra|bundan boyle|bir daha|artik|asla)\b')
_SERI = re.compile(r"\bserisi(?:n(?:de(?:ki(?:ler\w*)?|n)?|in|e|i)|yle|)\b")
_DEGIL = frozenset('bu o su bir yeni ayni hangi her butun tum video sarki kitap dizi yazi bizim benim sonra bundan karar artik ve ile'.split())


def _kat(text):
    return ' '.join(re.sub(r"[^\w\s]", ' ', re.sub(r"['’](?=\w)", ' ', work_context.folded(text or ''))).split())


def seri_adi(yer):
    return yer[len(SERI):] if str(yer).startswith(SERI) else ''


def seriler(db):
    """Bilinen seriler: kararı olanlar ve eser profillerinde yazanlar."""
    import memory_unify
    names = {_kat(n): n for n in memory_unify.series_names(db)}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
        for r in db.execute("SELECT DISTINCT series FROM project_profiles WHERE COALESCE(series,'')!='' ORDER BY series"):
            names.setdefault(_kat(r[0]), r[0])
    return list(names.values())


def _buyut(text):
    return ' '.join((w[0].replace('i', 'İ').upper() + w[1:]) if w not in ('ve', 'ile') else w for w in text.split())


def seri(db, text, name=''):
    """Sözde adı geçen seri: {'ad', 'yeni', 'adaylar'} ya da None. ``name``: modelin yazdığı ad ("Kıyı serisi")."""
    raw = ' '.join(re.sub(r'[“”"«»]', ' ', str(text or '')).split())
    low = work_context.folded(raw)
    found = _SERI.search(low) if len(low) == len(raw) else None
    given = re.sub(r'\s+seri(?:si\w*)?$', '', str(name or '').strip(' “”"\''), flags=re.I) if re.search(r'\bseri', work_context.folded(name or '')) else ''
    if not found and not given:
        return None
    known = {_kat(n): n for n in seriler(db)}
    before = raw[:found.start()].strip() if found else given
    said = _kat(before)
    hits = [n for k, n in known.items() if said == k or said.endswith(' ' + k)]
    if hits:
        return {'ad': max(hits, key=len), 'yeni': False, 'adaylar': []}
    if _kat(given) in known:
        return {'ad': known[_kat(given)], 'yeni': False, 'adaylar': []}
    big = re.search(r"((?:[A-ZÇĞİÖŞÜ0-9][\w’'-]*)(?:\s+(?:(?:ve|ile)\s+)?[A-ZÇĞİÖŞÜ0-9][\w’'-]*)*)$", before)
    words = big.group(1).split() if big else []
    while words and (work_context.folded(words[0]) in _DEGIL or any(re.search("['’]", w) for w in words[:-1])):
        words.pop(0)  # cümle başındaki "Bu", "Bundan"; "Fener'i Gece Masalları serisine": ek almış söz ayrı bir addır
    title = ' '.join(words) or (given if _kat(given) not in _DEGIL else '')
    if not title:
        last = before.split()[-1:] or ['']
        title = _buyut(last[0]) if len(last[0]) > 2 and _kat(last[0]) not in _DEGIL else ''
    if not title:
        return None
    near = [n for k, n in known.items() if set(_kat(title).split()) <= set(k.split())]  # "Gölge serisinde" → "İz ve Gölge"
    if len(near) == 1:
        return {'ad': near[0], 'yeni': False, 'adaylar': []}
    return {'ad': title[:120], 'yeni': True, 'adaylar': near}


def genel_mi(text):
    """Karar bir esere değil bütün işlere mi söylendi ("her yerde", "hiçbir videoda")?"""
    return bool(_HER.search(_kat(text)))


def bul(db, message, name='', kind='decision'):
    """Eserden başka bir yer söylendiyse {'work': yer, 'soru', 'aday', 'soz'}; söylenmediyse None (eser aranır)."""
    if kind != 'decision':
        return None
    found = seri(db, message, name)
    if found:
        ask = ''
        if found['adaylar']:
            ask = 'Hangi seriye kaydedeyim: ' + ', '.join(f'“{n}”' for n in found['adaylar'][:4]) + '? Yeni bir seriyse adını yaz.'
        return {'work': '' if ask else SERI + found['ad'], 'soru': ask, 'aday': bool(ask), 'soz': ''}
    said = _kat(name)
    everywhere = bool(re.fullmatch(r'her yer(?:de)?|genel|butun (?:eserler|isler)', said))
    if everywhere or not said and genel_mi(message):
        named = _anilan(db, message)
        if not named or everywhere and len(named) == 1:  # "Kıyı'da hiçbir videoda": eser adıyla söylendi, söz onundur
            return {'work': named[0] if named else GENEL, 'soru': '', 'aday': False, 'soz': ''}
    return None


def _anilan(db, message):
    """Sözde adıyla anılan eserler."""
    import anlama
    import meczup_intent
    works, low = meczup_intent.works_for(db), f' {_kat(message)} '
    return list(dict.fromkeys(i['work'] for i in anlama.adiyla(db, message, works)['eserler'])) or [
        w['id'] for w in works if len(_kat(w['title'])) > 2 and f" {_kat(w['title'])} " in low]


def cevap(db, message):
    """"Hangi esere?" sorusunun cevabı bir seri ya da "her yerde" ise yeri; değilse ''."""
    if _YALNIZ_HER.fullmatch(_kat(message)):
        return GENEL
    found = seri(db, message)
    tail = _SERI.split(work_context.folded(message), maxsplit=1)[-1].split() if found else []
    return SERI + found['ad'] if found and not found['adaylar'] and len(str(message).split()) <= 6 and len(tail) <= 1 else ''


def adi(yer):
    """Soruda geçecek hâli: "“Kıyı” serisi için", "her yerde geçerli"."""
    return f'“{seri_adi(yer)}” serisi için ' if yer.startswith(SERI) else 'her yerde geçerli '


def soru(note):
    """Eseri söylenmemiş kararda sorulacak söz."""
    return 'Hangi esere ekleyeyim, yoksa her yerde mi geçerli olsun?' if _HEP.search(_kat(note)) else 'Hangi esere ekleyeyim? Adını söylemen yeter.'


def _bagli(db, name):
    """Seriye bağlı eserlerin adları."""
    import memory_layers
    key = work_context.folded(name).strip()
    return [r['title'] for r in db.execute('SELECT id,title FROM works ORDER BY created') if key in memory_layers.work_lineage(db, r['id'])[0]]


def kaydet(db, yer, note):
    """Seri kararı ya da ortak kural → (cevap, geri alma bilgisi)."""
    import memory_layers
    note = ' '.join(str(note).split())[:2000]
    if yer.startswith(SERI):
        import memory_unify
        name = seri_adi(yer)
        first = _kat(name) not in {_kat(n) for n in seriler(db)}
        before = [d for d in memory_layers.gecerli(db, query=name) if d['scope_kind'] == 'series' and _kat(d['scope_key']) == _kat(name)]
        saved = memory_unify.save_series(db, name, note)
        memory_unify.auto_link(db)  # adında ya da kararda açıkça geçen eser bağlanır
        lines, replaced = _celisen(db, before, saved, note, name)
        works = _bagli(db, name)
        head = f'“{name}” serisini açtım ve ilk kararını yazdım' if first else f'“{name}” serisinin kararlarına ekledim'
        tail = f" Gittiği eserler: {', '.join(works[:5])}{f' ve {len(works) - 5} tane daha' if len(works) > 5 else ''}." if works else \
            ' Bu seriye bağlı eser henüz yok; hangisi o seridense söyle, bağlarım.'
        return f'{head}: {saved["title"].rstrip(".")}.{tail}' + ''.join('\n' + x for x in lines), \
            {'kind': 'decision', 'id': saved['id'], **({'eski': replaced} if replaced else {})}
    import defterler
    import learning_loop
    ders = studio.clip(note, defterler.DERS_BOYU)
    if learning_loop._kitapsiz(db, ders) != ders:
        return 'Kitabın metnini deftere yazmıyorum.', None
    defterler.initialize(db)
    old = [r['id'] for r in defterler._satirlar(db, "kimin='meczup'")]
    made = defterler._yaz(db, 'meczup', '', '', '', 'genel', '', ders, 'karar:' + studio.identifier())
    gone = [i for i in old if db.execute('SELECT durum FROM defter WHERE id=?', (i,)).fetchone()[0] == 'kalkti']
    dropped = [db.execute('SELECT ders FROM defter WHERE id=?', (i,)).fetchone()[0] for i in gone]
    lines = [f'Eskisi kalktı: “{d}”. Yanlışsa “geri al” de.' for d in dropped if defterler._kat(d) != defterler._kat(ders)]
    active = memory_layers._ready(db) and [memory_layers._decision_row(r, db) for r in db.execute("SELECT * FROM memory_decisions WHERE state='active' ORDER BY created")]
    for d, _ in memory_layers.celisen(active or [], ders)[:2]:
        lines.append(f'Dikkat: {memory_layers.scope_text(d)} için “{studio.clip(d["note"].strip().rstrip("."), 160)}” demiştin; orada o karar geçerli kalır.')
    return f'Ortak defterime yazdım, bundan sonra bütün işlerde geçerli: {ders.rstrip(".")}.' + ''.join('\n' + x for x in lines), \
        {'kind': 'defter', 'eski': [(i, 'gecerli', None) for i in gone], 'yeni': [made]}


def _celisen(db, before, saved, note, name):
    import memory_layers
    import tekrar
    lines, replaced = [], []
    for old, whole in memory_layers.celisen(before, note, name)[:2]:
        said = f'Dikkat: {tekrar.ne_zaman(old["created"])} “{studio.clip(old["note"].strip().rstrip("."), 160)}” demiştin; bununla çelişiyor.'
        if whole:
            memory_layers.yerine(db, old['id'], saved['id'])
            replaced.append(old['id'])
            said += ' Son sözünü geçerli saydım, eskisi kalktı. Yanlışsa “geri al” de.'
        else:
            said += ' İkisi de duruyor; eskisi geçersizse söyle.'
        lines.append(said)
    return lines, replaced
