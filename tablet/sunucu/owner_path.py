"""M3-soru (3) — sahibin yolu bağlayıcı (sahip, 5 Aralık 2026, 21:50).

"Bir işle ilgili özel olarak bir yol belirlemek istesem bunu zaten Meczup üzerinden yapamaz mıyım?"

Sahibin kendi yazdığı talimat (sohbet, telefon talimatı, "Meczup'a ver") güvenilirdir. İçinde **adıyla**
geçen odalar, sıra ("önce … sonra …", "…'ten sonra", "… bitince", "…'ten önce") ve dışlamalar ("…
açılmasın / olmasın / girmesin", "… hariç", "… olmadan") burada **kuralla** çıkarılır (0 token) ve
Meczup'un planına bağlayıcı kısıt olur:

* Sahip oda adı verdiyse plan **yalnız o odalarla** kurulur. Meczup eksik gördüğü odayı kendisi eklemez;
  tek satırla önerir ("Kapak için Görsel ve Kurgu'yu da ekleyeyim mi?").
* Sahibin sırası modelin beklemelerinden önce gelir; modelin ters beklemesi döngü sayılıp düşer.
* Dışlanan oda hiçbir planda açılmaz (öğrenilmiş ya da onaylı plan dahil) ve "Açılmayan" satırında
  "sen istemedin" diye görünür.

Yalnız oda adları yol sayılır: "kapak hazırla" gibi işin kendisi yol değildir (oda seçimi Meczup'ta kalır).
Tek kelimelik ve gündelik dilde de geçen adlar (Finans, Pazarlama, Muhasebe, Sosyal Medya, İş Birlikleri,
Müzik, Yazı, Görsel, Kurgu, Analiz) ancak "odası/atölyesi" ile ya da bir yol sözüyle (önce, sonra,
açılmasın …) birlikte oda sayılır; "pazarlama metni yaz" bir yol değildir.

Dışarıdan gelen metin (haber, radar, kaynak önerisi) bu yoldan geçmez: onlar ``room`` yolundan açılır ve
plancıya hiç uğramaz; plancıya giden malzemede de güvenilmeyen veri olarak kalır.
"""
import re

import work_context
import workspace_tools as studio

# Her oda: (her zaman oda sayılan biçimler, yalnız yol sözüyle oda sayılan biçimler) — aksansız.
ROOM_FORMS = {
    'Müzisyen': (('muzik atolye', 'muzik oda', 'muzisyen oda'), ('muzik',)),
    'Redaktör': (('yazi atolye', 'yazi oda', 'redaktor oda'), ('yazi',)),
    'Kurgu': (('gorsel ve kurgu', 'kurgu oda', 'gorsel oda', 'gorsel atolye', 'kurgu atolye'), ('gorsel', 'kurgu')),
    'Tasarı': (('tasari oda', 'tasari'), ()),
    'analysis': (('analiz masa', 'analiz oda'), ('analiz',)),
    'finance': (('finans oda', 'finans masa'), ('finans',)),
    'social': (('sosyal medya oda',), ('sosyal medya',)),
    'marketing': (('pazarlama oda',), ('pazarlama',)),
    'mail': (('is birlikleri oda', 'isbirlikleri oda'), ('is birlikleri', 'isbirlikleri')),
    'ledger': (('muhasebe oda',), ('muhasebe',)),
}

ROOM_NAMES = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}

_SUFFIX = r"[a-z']*"
# Odayı dışlayan sözler (odanın hemen ardından; arada "odası", "de/da" olabilir).
_NEG = (r"(acilmasin|acilmayacak|acma|olmasin|olmayacak|girmesin|karismasin|katilmasin|katma|"
        r"yer almasin|dahil (edilmesin|olmasin|etme)|devreye girmesin|kullanilmasin|calismasin|"
        r"verme|haric|olmadan|gerek yok|istemiyorum|istemem|bulasmasin|dokunmasin)")
_JOIN = r"[\s,]*((ve|ile|veya|ya da|ne de|da|de|odalari\w*|odasi\w*|atolyesi\w*|masasi\w*)[\s,]*)*"
_BITINCE = re.compile(r"^" + _SUFFIX + r"(\s+(odasi|atolyesi|masasi)" + _SUFFIX + r")?\s+"
                      r"(bitince|bittikten sonra|tamamlaninca|tamamlandiktan sonra|teslim ed\w* sonra|isini bitirince)\b")
_THEN = re.compile(r"(?<![a-z0-9])(sonra|ardindan|daha sonra|en son|son olarak|sonunda)(?![a-z0-9])")
_ONLY = re.compile(r"(?<![a-z0-9])(yalniz|yalnizca|sadece)(?![a-z0-9])")
# Zayıf biçimi oda yapan yol sözleri (önünde ya da ardında).
_CUE_BEFORE = re.compile(r"(once|sonra|ardindan|en son|son olarak|yalniz|yalnizca|sadece|ilk|ilk once)\s*[,:]?\s*$")
_CUE_AFTER = re.compile(r"^" + _SUFFIX + r"\s*(" + _NEG[1:-1] + r"|bitince|bittikten|tamamlaninca|sonra|once|"
                        r"baslasin|devralsin|yapsin|hazirlasin|baksin|yazsin|ustlensin|ilgilensin)")


def _forms():
    out = []
    for room, (strong, weak) in ROOM_FORMS.items():
        out += [(f, room, True) for f in strong] + [(f, room, False) for f in weak]
    return sorted(out, key=lambda x: -len(x[0]))


def _mentions(folded):
    """Talimatta adıyla geçen odalar: [(başlangıç, bitiş, oda)] (soldan sağa, çakışmasız).

    Zayıf ad (gündelik dilde de geçen) ancak yol sözüyle ya da "odası" ile oda sayılır; bağlaçla
    zincirlenmiş adlar sözü paylaşır ("Sosyal Medya ve Pazarlama açılmasın")."""
    taken, found = [], []
    for form, room, strong in _forms():
        for hit in re.finditer(r'(?<![a-z0-9])' + re.escape(form), folded):
            start = hit.start()
            end = start + len(re.match(r"[a-z0-9 ]*?" + re.escape(form.split()[-1]) + _SUFFIX,
                                       folded[start:]).group(0))
            if any(s < end and start < e for s, e in taken):
                continue
            after = folded[hit.end():hit.end() + 40]
            if not strong and re.match(r"^\s+(videosu|klibi|dili|metni|plani|stratejisi|kampanyasi|hesab|tablosu)",
                                       after):
                continue  # zayıf ad bir şeyin sıfatı ("müzik videosu", "pazarlama metni"): oda değil
            taken.append((start, end))
            found.append([start, end, room, strong])
    found.sort()

    def cued(item):
        start, end, _, strong = item
        if strong:
            return True
        before, after = folded[max(0, start - 24):start], folded[end:end + 40]
        return bool(_CUE_BEFORE.search(before) or _CUE_AFTER.match(after)
                    or re.match(r"\s+(odasi|atolyesi|masasi)", after))

    ok = [cued(m) for m in found]
    changed = True
    while changed:  # bağlaçla zincirlenen komşu oda sayıldıysa bu da sayılır
        changed = False
        for i in range(len(found)):
            if ok[i]:
                continue
            for j in (i - 1, i + 1):
                if 0 <= j < len(found) and ok[j]:
                    lo, hi = sorted((i, j))
                    if re.fullmatch(_JOIN, folded[found[lo][1]:found[hi][0]]):
                        ok[i] = changed = True
                        break
    return [(s, e, r) for (s, e, r, _), keep in zip(found, ok) if keep]


def _excluded(folded, mentions):
    out = []
    for neg in re.finditer(r'(?<![a-z0-9])' + _NEG + r'(?![a-z0-9])', folded):
        # Sözden geriye doğru: araya yalnız ek, bağlaç ve "odası" giren odalar.
        cursor = neg.start()
        for start, end, room in reversed([m for m in mentions if m[1] <= neg.start()]):
            gap = folded[end:cursor]
            if not re.fullmatch(_JOIN, gap):
                break
            out.append(room)
            cursor = start
    return list(dict.fromkeys(out))


def _order(folded, mentions, rooms):
    """Sahibin sırası: {oda: [beklediği odalar]} (döngüsüz)."""
    import meczup_routing
    waits = {r: [] for r in rooms}
    sentences = [(m.start(), m.end()) for m in re.finditer(r'[^.;!?\n]+', folded)]

    def sentence_of(pos):
        return next(((s, e) for s, e in sentences if s <= pos < e), (0, len(folded)))

    consumed = set()
    # 1) Odaya bağlı sözler: "X'ten sonra", "X bitince" → aynı cümlenin öteki odaları X'i bekler;
    #    "X'ten önce" → X aynı cümlenin öteki odalarını bekler.
    for start, end, room in mentions:
        if room not in waits:
            continue
        tail = folded[end:end + 48]
        word_tail = folded[start:end]
        pred = _BITINCE.match(folded[end:]) or (re.search(r"[dt][ae]n$", word_tail) and re.match(
            r"^(\s+(odasi|atolyesi|masasi)n?[dt][ae]n)?\s+sonra\b", tail))
        before = re.search(r"[dt][ae]n$", word_tail) and re.match(
            r"^(\s+(odasi|atolyesi|masasi)n?[dt][ae]n)?\s+once\b", tail)
        if not (pred or before):
            continue
        s, e = sentence_of(start)
        consumed.update(m.start() for m in _THEN.finditer(folded) if end <= m.start() <= end + 48)
        others = [r for st, en, r in mentions if s <= st < e and r != room and r in waits]
        for other in others:
            if pred:
                meczup_routing._add_wait(waits, other, room)
            else:
                meczup_routing._add_wait(waits, room, other)
    # 2) Serbest sıra sözleri: "önce X, sonra Y", "X; ardından Y" → sözden sonraki odalar öncekileri bekler.
    cuts = [m.start() for m in _THEN.finditer(folded) if m.start() not in consumed]
    if cuts:
        groups, last = [], 0
        for cut in cuts + [len(folded) + 1]:
            here = [r for st, en, r in mentions if last <= st < cut and r in waits]
            groups.append(list(dict.fromkeys(here)))
            last = cut
        seen = []
        for group in groups:
            for room in group:
                for earlier in seen:
                    if earlier not in group:
                        meczup_routing._add_wait(waits, room, earlier)
            seen += [r for r in group if r not in seen]
    return waits


def extract(goal_text, names=()):
    """Sahibin talimatındaki yol (0 token).

    Dönüş: ``None`` (yol yok) ya da ``{'rooms': [oda, …], 'waits': {oda: [oda, …]}, 'excluded': [oda, …]}``.
    ``rooms`` boşsa yalnız dışlama vardır: odaları Meczup seçer, dışlananları açamaz."""
    import meczup_routing
    folded = meczup_routing._strip_names(work_context.folded(goal_text or ''), names)
    folded = re.sub(r'\s+', ' ', folded)
    mentions = [m for m in _mentions(folded) if m[2] in studio.ROOMS]
    if not mentions:
        return None
    excluded = _excluded(folded, mentions)
    rooms = list(dict.fromkeys(r for _, _, r in mentions if r not in excluded))
    waits = _order(folded, [m for m in mentions if m[2] in rooms], rooms)
    return {'rooms': rooms, 'waits': {r: list(v) for r, v in waits.items()}, 'excluded': excluded}


def material(path):
    """Modele giden "sahibin yolu" bölümü (Türkçe adlarla)."""
    if not path:
        return None
    name = lambda r: ROOM_NAMES.get(r, r)
    out = {}
    if path['rooms']:
        out['odalar'] = [name(r) for r in path['rooms']]
    order = [f"{name(r)}, {', '.join(name(n) for n in needs)} teslimini bekler"
             for r, needs in path['waits'].items() if needs]
    if order:
        out['sıra'] = order
    if path['excluded']:
        out['açılmayacaklar'] = [name(r) for r in path['excluded']]
    return out


_VOWELS = 'aıoueiöüâ'


def _last_vowel(word):
    found = [c for c in word.casefold() if c in _VOWELS]
    return found[-1] if found else 'e'


def accusative(label):
    """Belirtme eki: Kurgu'yu, Finans'ı, Müzik Atölyesi'ni, Muhasebe'yi."""
    v = _last_vowel(label)
    vowel = {'a': 'ı', 'ı': 'ı', 'â': 'ı', 'o': 'u', 'u': 'u', 'e': 'i', 'i': 'i', 'ö': 'ü', 'ü': 'ü'}[v]
    last = label.casefold()[-1:]
    if last in _VOWELS:
        possessive = re.search(r'(s[ıiuü]|ler[i]|lar[ı])$', label.casefold())
        return label + "'" + ('n' if possessive else 'y') + vowel
    return label + "'" + vowel


def _also(word):
    return 'da' if _last_vowel(word) in 'aıouâ' else 'de'


EXCLUDED_WHY = 'sen istemedin'


def _suggestion(dropped, reasons):
    name = lambda r: ROOM_NAMES.get(r, r)
    if not dropped:
        return ''
    labels = [name(r) for r in dropped][:2]
    acc = accusative(labels[-1])
    target = ' ve '.join(labels[:-1] + [acc])
    why = reasons.get(dropped[0]) or ''
    return (f"{why[:1].upper() + why[1:]} için " if why else '') + f"{target} {_also(acc)} ekleyeyim mi?"


def enforce(result, path):
    """Modelin (ya da öğrenilmiş/onaylı) planını sahibin yoluna uydurur. Plan boş kalırsa ``ValueError``."""
    import meczup_routing
    if not path:
        return result
    excluded = set(path['excluded'])
    dropped = []
    if path['rooms']:
        dropped = [r for r in result['rooms'] if r not in path['rooms'] and r not in excluded]
        rooms = list(path['rooms'])
    else:
        rooms = [r for r in result['rooms'] if r not in excluded]
    if not rooms:
        raise ValueError('plan sahibin yoluna aykırı')
    waits = {r: [] for r in rooms}
    for room, needs in path['waits'].items():  # sahibin sırası önce
        for need in needs:
            if room in waits and need in waits:
                meczup_routing._add_wait(waits, room, need)
    for room in rooms:  # modelin beklemeleri: sahibin sırasını bozan (döngü) düşer
        for need in (result.get('waits') or {}).get(room, ()):
            if need in waits:
                meczup_routing._add_wait(waits, room, need)
    model_reasons = dict(result.get('reasons') or {})
    reasons = {r: model_reasons.get(r) or 'senin yolun' for r in rooms}
    agents = {r: (result.get('agents') or {}).get(r, '') for r in rooms}
    notes = {r: v for r, v in (result.get('notes') or {}).items() if r in rooms}
    tiers = {r: v for r, v in (result.get('tiers') or {}).items() if r in rooms}
    skipped = [(r, EXCLUDED_WHY) for r in path['excluded']]
    skipped += [(k, why) for k, why in result.get('skipped') or [] if k not in excluded and k not in rooms]
    suggestion = result.get('suggestion') or ''
    if path['rooms']:
        if not suggestion and dropped:
            suggestion = _suggestion(dropped, model_reasons)
        if suggestion and not suggestion.rstrip().endswith('?'):
            suggestion = suggestion.rstrip(' .') + '?'
    else:
        suggestion = ''
    return {**result, 'rooms': rooms, 'waits': waits, 'reasons': reasons, 'agents': agents, 'notes': notes,
            'tiers': tiers, 'skipped': skipped[:4], 'suggestion': suggestion[:160], 'owner_path': True,
            'suggest_rooms': [r for r in dropped if r not in excluded][:2] if suggestion else [],
            'owner_rooms': bool(path['rooms'])}


def from_path(path):
    """Modele ulaşılamadığında sahibin oda adı verdiği yol (0 token): plan sahibin kendi kararıdır,
    tahmin değildir; ajanları oda seçer."""
    if not path or not path['rooms']:
        return None
    base = {'rooms': list(path['rooms']), 'waits': {}, 'reasons': {}, 'agents': {}, 'notes': {},
            'skipped': [], 'summary': '', 'model': '', 'model_label': 'senin yolun', 'reused': True}
    return enforce(base, path)
