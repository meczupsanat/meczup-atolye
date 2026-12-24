"""B9'un kalanı (ADR-036) · İki kayıtlı bilgiyi tarih ve sayıyla birleştirmek (0 token).

* **Hesap** (``birlestir``): "Deniz bu yıl liseye başladı" (Eylül 2026) + takvim → "gelecek yıl kaçıncı sınıfta olacak?": 10.
  Yaş, sınıf, geçen süre, kalan gün ve iki kişinin yaş farkı. Dayandığı söz tırnak içinde, günüyle durur; kesin olmayan yer
  söylenir ("doğum günü geçtiyse").
* **Ad ile yakınlık** (``esleri``): "Yeğenimin adı Deniz" + "yeğenim İzmir'de oturuyor" → "Deniz nerede oturuyor?". Aynı
  yakınlıkta iki ad varsa birleştirilmez.

Yalnız sahibin kendi söylediği cümlelere bakar; soru cümlesi, başkasının sözü ve Meczup'un cevabı dayanak olmaz.
"""
from __future__ import annotations

import re
from datetime import date, datetime

import hatirlama
import work_context

_SAYILAR = {w: n for n, w in enumerate('bir iki uc dort bes alti yedi sekiz dokuz on'.split(), 1)} | {
    'yirmi': 20, 'otuz': 30, 'kirk': 40, 'elli': 50, 'altmis': 60, 'yetmis': 70, 'seksen': 80, 'doksan': 90}
_SAYI = r'(?:\d{1,3}|(?:' + '|'.join(sorted(_SAYILAR, key=len, reverse=True)) + r')(?: (?:' + '|'.join(list(_SAYILAR)[:9]) + r'))?)'
_SIRA = {re.sub(r'dort$', 'dord', w): n for w, n in list(_SAYILAR.items())[:10]}
_OKUL = {'ilkokul': 1, 'ortaokul': 5, 'lise': 9}
_YAKIN = (r'(?:(?:kız |erkek |büyük |küçük )?kardeş|yeğen|torun|kuzen|oğl|kız|eş|karı|koca|abi|ağabey|abla|amca|dayı|hala|teyze|anne|baba|dede|nine|babaanne|anneanne|'
          r'komşu|arkadaş|patron|kedi|köpek|tekne|dükkân|dükkan)[ıiuü]?m')
_AD = r"([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})"
_TANITIR = (re.compile(r'(?i:\b(' + _YAKIN + r')(?:[ıiuü]n)? ad[ıi]) ' + _AD), re.compile(r'(?i:\b(' + _YAKIN + r')) ' + _AD + r"\b(?!['’])"),
            re.compile(r'\b' + _AD + r' (?i:(?:benim )?(' + _YAKIN + r')(?:d[ıiuü]r|d[ıi]|\b(?=[.!,]|$)))'))


def _alt(text):
    return ' '.join(re.sub(r"[^\w\s]", ' ', re.sub(r"['’](?=\w)", ' ', work_context.folded(text or ''))).split())


def _sayi(text):
    text = text.strip()
    return int(text) if text.isdigit() else sum(_SAYILAR[w] for w in text.split())


def _sozler(db, stems, uyar):
    """Sahibin, bütün ``stems`` geçen ve ``uyar(cümle)`` bir değer döndüren cümleleri: [(cümle, söylendiği gün, değer)], en yeni önce."""
    import modelsiz
    import vade
    rows = [h['tur'] for h in hatirlama.bul(db, ' '.join(stems), limit=24, kim='sahip') if not h['eksik']] if stems else [
        hatirlama._tur(db, t) for t in hatirlama._turlar(db)[:-1500:-1]]
    out = []
    for turn in sorted(rows, key=lambda r: r['created'], reverse=True):
        day = vade.today(datetime.fromisoformat(turn['created']))
        for sentence in modelsiz._cumleler(turn['message']):
            if modelsiz.soru_mu(sentence) or not modelsiz._hepsi(stems, sentence) or re.search(r'\b(?:dedi|diyor|demis|sanir\w*|galiba|keske)\b', _alt(sentence)):
                continue
            value = uyar(sentence, day)
            if value is not None and modelsiz._dizesiz(db, sentence):
                out.append((sentence, day, value))
    return out


def _dedin(sentence, day):
    from oda_verisi import _gun
    return f'Şöyle demiştin ({_gun(day.isoformat())}): “{sentence.rstrip(".")}.”'


# ------------------------------------------------------------------ cümledeki tarih

def _aylar():
    import modelsiz
    return modelsiz._AY


def tarih(sentence, said):
    """Cümlenin anlattığı gün → (gün ya da yıl başı, kesinlik 'gün' | 'yıl') ya da None. "bugün", "dün" söylendiği güne göredir."""
    low, months = _alt(sentence), _aylar()
    found = re.search(r'\b(\d{1,2}) (' + '|'.join(months) + r')\w*(?: (\d{4}))?', low)
    if found:
        year = int(found.group(3) or said.year)
        try:
            day = date(year, months[found.group(2)], int(found.group(1)))
        except ValueError:
            return None
        return day, 'gün' if found.group(3) else 'gün?'
    found = re.search(r'\b((?:19|20)\d\d)(?! (?:tl|lira|dolar|euro|metre|adet|kisi))\b', low)
    if found:
        return date(int(found.group(1)), 1, 1), 'yıl'
    from datetime import timedelta
    for word, back in (('bugun', 0), ('dun', 1), ('evvelsi gun', 2), ('onceki gun', 2)):
        if re.search(rf'\b{word}\b', low):
            return said - timedelta(days=back), 'gün'
    if re.search(r'\b(?:gecen|gectigimiz) (?:yil|sene)\b', low):
        return date(said.year - 1, 1, 1), 'yıl'
    if re.search(r'\bbu (?:yil|sene)\b', low):
        return date(said.year, 1, 1), 'yıl'
    return None


def _yil_farki(first, second):
    return second.year - first.year - ((second.month, second.day) < (first.month, first.day))


# ------------------------------------------------------------------ yaş

def _dogum(sentence, said):
    """Doğum (gün, kesin mi) ya da söylenen yaş: ('dogum', gün, kesinlik) · ('yas', sayı, söylendiği gün)."""
    low = _alt(sentence)
    if re.search(r'\bdog(?:umlu\w*|du\w*|mus\w*|um (?:tarih|yil)\w*)\b', low):
        when = tarih(sentence, said)
        if when and when[1] != 'gün?' and not re.search(r'\bdogumlu\w* (?:de|da) degil\b', low):
            return 'dogum', when[0], when[1]
    found = re.search(r'\b(' + _SAYI + r') (?:yasinda\w*|yasina (?:girdi|basti|bastim|girdim))\b', low)
    return ('yas', _sayi(found.group(1)), said) if found and not re.search(r'\byasindayken\b|\byasindaki\b|\byasindaydi\b', low) else None


def _yas(fact, day):
    """Bu gündeki yaş: (en az, en çok)."""
    if fact[0] == 'dogum':
        if fact[2] == 'yıl':
            return day.year - fact[1].year - 1, day.year - fact[1].year
        n = _yil_farki(fact[1], day)
        return n, n
    n = _yil_farki(fact[2], day)
    return fact[1] + n, fact[1] + n + (0 if day == fact[2] else 1)


def _yazi(span):
    return str(span[0]) if span[0] == span[1] else f'{span[0]} ya da {span[1]}'


def _kisi(db, text, uyar):
    """Sorunun konusu olan kişi ya da şey için sahibin dayanak cümlesi; adı ile yakınlığı birbirinin yerine de denenir."""
    first = bool(re.search(r'\b(?:yasindayim|benim|ben)\b', _alt(text)) and not [s for s in hatirlama.aranan(text) if s not in ('yasind', 'pen')])
    if first:
        own = lambda s, d: uyar(s, d) if re.search(r'\b(?:dogumluyum|yasindayim|dogdum|yasina (?:girdim|bastim))\b', _alt(s)) else None
        return next(iter(_sozler(db, [], own)), None), ''
    for said, why in ((text, ''), *esleri(db, text)):
        stems = hatirlama.aranan(said)
        found = _sozler(db, stems, uyar) if stems else []
        if found:
            return found[0], why
    return None, ''


# ------------------------------------------------------------------ sorular

_KAC_YAS = re.compile(r'\bkaç yaş(?:ında\w*|ına\w*|(?=\s*\??$))', re.I)
_KAC_SINIF = re.compile(r'\b(?:kaçıncı sınıf\w*|kaça (?:gidiyor|gidecek|geçti|geçecek|geçiyor|gider)|hangi sınıf\w*)(?: (?:geç|gid|git|oku|başla)\w+)?', re.I)
_NE_KADAR_OLDU = re.compile(r'\b(?:kaç (?:yıl|sene|ay|gün|hafta) (?:oldu|geçti|önce\w*)|ne kadar (?:oldu|zaman (?:oldu|geçti))|kaç (?:yıldır|senedir|aydır|gündür))\b', re.I)
_KAC_GUN = re.compile(r'\b(?:kaç gün|ne kadar)(?: daha)? (?:var|kaldı)\b', re.I)
_YAS_FARKI = re.compile(r'\bkaç yaş (?:küçük|büyük|fark|var)\w*', re.I)
_ILERI = re.compile(r'\b(?:gelecek (?:yıl|sene)|önümüzdeki (?:yıl|sene)|seneye|((?:19|20)\d\d)(?:[’\'][dt][ae])?)\b', re.I)
_CEKIM = re.compile(r'\b(?:olacak|olur|olmuş|oldu|şimdi|şu an|bu yıl|bu sene|acaba|peki|tam|artık)\b', re.I)


def _ileri(text, today):
    """(hedef gün, sözü). "gelecek yıl" bir yıl sonrası; "2030'da" o yılın sonu."""
    found = _ILERI.search(text)
    if not found:
        return today, 'şu an'
    if found.group(1):
        return date(int(found.group(1)), 12, 31), found.group(1) + ' sonunda'
    return date(today.year + 1, today.month, min(today.day, 28)), 'gelecek yıl'


def _okul_yili(day):
    return day.year if day.month >= 9 else day.year - 1


def _sinif(sentence, said):
    """(sınıf, o sınıfın okul yılı) ya da None."""
    low, year = _alt(sentence), _okul_yili(said)
    if re.search(r'\bgecen (?:yil|sene)\b', low):
        year -= 1
    when = re.search(r'\b(20\d\d)\b', low)
    if when:
        year = int(when.group(1))
    found = re.search(r'\b(ilkokul|ortaokul|lise)\w* (?:\w+ ){0,1}?(basla\w+|gec\w+|yazil\w+|kayd\w+)', low)
    if found:
        later = re.search(r'\b(?:seneye|(?:gelecek|onumuzdeki) (?:yil|sene))\b', low)
        if not when and (later or re.search(r'[ae]c[ae]k', found.group(2)) and said.month != 9):
            year = _okul_yili(said) + 1
        elif not when and 6 <= said.month <= 8 and found.group(2).startswith(('gec', 'yaz', 'kay')):
            year = said.year  # yazın söylenen "liseye geçti": eylülde başlar
        return _OKUL[found.group(1)], year
    found = re.search(r'\b(\d{1,2}|(?:' + '|'.join(_SIRA) + r')\w{0,2}nc[iu])(?: | nci | inci )?sinif(?!lar)\w*(?: (gec\w+|basla\w+|bitir\w+))?', low)
    if not found:
        return None
    text = found.group(1)
    grade = int(text) if text.isdigit() else next((n for w, n in _SIRA.items() if text.startswith(w)), 0)
    if found.group(2) and found.group(2).startswith('bitir'):
        grade += 1  # "7. sınıfı bitirdi": sonraki okul yılı 8
        year = said.year if said.month >= 5 else year
    elif found.group(2) and 6 <= said.month <= 8:
        year = said.year
    return (grade, year) if 1 <= grade <= 12 and not re.search(r'\buniversite\w*\b', low) else None


def birlestir(db, message, today=None):
    """Sahibin eski sözünden tarih ve sayıyla çıkan cevap; dayanağı yoksa ''."""
    import vade
    today = today or vade.today()
    text = ' '.join(str(message or '').split())
    if len(text.split()) > 14:
        return ''
    note = lambda why: f' {why}' if why else ''
    if _YAS_FARKI.search(text):
        return _fark(db, text, today)
    if _KAC_YAS.search(text):
        day, when = _ileri(text, today)
        subject = _CEKIM.sub(' ', _ILERI.sub(' ', _KAC_YAS.sub(lambda m: ' yaşındayım ' if m.group().lower().endswith(('yım', 'yim', 'ğım')) else ' ', text)))
        found, why = _kisi(db, subject, _dogum)
        if not found:
            return ''
        span = _yas(found[2], day)
        tail = '' if span[0] == span[1] else ' (doğum gününe göre)'
        return f'{_dedin(*found[:2])}{note(why)} Buna göre {when} {_yazi(span)} yaşında{tail}.' if 0 <= span[0] <= 120 else ''
    if _KAC_SINIF.search(text):
        day, when = _ileri(text, today)
        subject = _CEKIM.sub(' ', _ILERI.sub(' ', _KAC_SINIF.sub(' ', text)))
        found, why = _kisi(db, subject, _sinif)
        if not found:
            return ''
        grade, year = found[2]
        now = grade + (_okul_yili(today) + (day.year - today.year) - year)
        if now < 1:
            return ''
        if now > 12:
            return f'{_dedin(*found[:2])}{note(why)} Buna göre {when} liseyi bitirmiş olmalı (sınıf tekrarı yoksa).'
        return f'{_dedin(*found[:2])}{note(why)} Buna göre {when} {now}. sınıfta (sınıf tekrarı yoksa).'
    if _NE_KADAR_OLDU.search(text):
        subject = _CEKIM.sub(' ', _NE_KADAR_OLDU.sub(' ', re.sub(r'\b(\w{2,}?)(?:y?[ae]l[ıi]|dı[ğ]\w+|di[ğ]\w+|du[ğ]\w+|dü[ğ]\w+)\b(?=.*(?:kaç|ne kadar))', r'\1dı', text)))
        found, why = _kisi(db, subject, lambda s, d: (t := tarih(s, d)) and (t if t[1] != 'gün?' else (t[0] if t[0] <= d else date(t[0].year - 1, t[0].month, t[0].day), 'gün')))
        if not found or found[2][0] > today:
            return ''
        return f'{_dedin(*found[:2])}{note(why)} Üzerinden {_sure(*found[2], today, text)} geçti.'
    if _KAC_GUN.search(text):
        subject = _CEKIM.sub(' ', _KAC_GUN.sub(' ', text))
        found, why = _kisi(db, subject, lambda s, d: (t := tarih(s, d)) and t[1] != 'yıl' and t or None)
        if not found:
            return ''
        sentence, said, (day, sure) = found
        every = bool(re.search(r'\b(?:dogum gun|yas gun|yil ?donum|evlilik)\w*', _alt(sentence)))
        if every:
            day = day.replace(year=today.year, day=min(day.day, 28) if day.month == 2 else day.day)
            day = day if day >= today else day.replace(year=today.year + 1)
        elif sure == 'gün?' and day < said:
            day = day.replace(year=day.year + 1, day=min(day.day, 28) if day.month == 2 else day.day)
        import modelsiz
        left = (day - today).days
        return f'{_dedin(sentence, said)}{note(why)} ' + (f'{left} gün var: {modelsiz._tarih(day)}.' if left > 0 else f'Bugün: {modelsiz._tarih(day)}.' if not left
                                                          else f'{-left} gün önceydi: {modelsiz._tarih(day)}.')
    return ''


def _sure(first, exact, today, asked=''):
    years = _yil_farki(first, today)
    if exact == 'yıl':
        return f'{today.year - first.year} yıl' if today.year > first.year else 'bir yıldan az'
    days = (today - first).days
    if re.search(r'\bkaç gün', asked, re.I) and days:
        return f'{days} gün'
    months = (today.year - first.year) * 12 + today.month - first.month - (today.day < first.day)
    return f'{years} yıl' + (f' {months - 12 * years} ay' if months - 12 * years else '') if years else f'{months} ay' if months else f'{days} gün' if days else 'daha bir gün'


def _fark(db, text, today):
    """"Yeğenim benden kaç yaş küçük?" → iki doğumun farkı."""
    subject = re.sub(r'\b(?:benden|benimle|aram(?:ız)?da|ile)\b', ' ', _CEKIM.sub(' ', _YAS_FARKI.sub(' ', text)))
    if not re.search(r'\b(?:benden|benimle|aram[ıi]zda|aramda)\b', text):
        return ''
    one, why = _kisi(db, re.sub(r'(?<=m)l[ae]\b', '', subject), _dogum)
    me, _ = _kisi(db, 'ben', _dogum)
    if not one or not me:
        return ''
    a, b = _yas(one[2], today), _yas(me[2], today)
    if one[2][0] == me[2][0] == 'dogum' and 'yıl' in (one[2][2], me[2][2]):
        span = (abs(one[2][1].year - me[2][1].year),) * 2
    else:
        gaps = sorted(abs(x - y) for x in a for y in b)
        span = gaps[0], gaps[-1]
    kind = 'küçük' if sum(a) < sum(b) else 'büyük'
    return f'{_dedin(*one[:2])}\n{_dedin(*me[:2])}{" " + why if why else ""}\nBuna göre senden {_yazi(span)} yaş {kind}.'


# ------------------------------------------------------------------ ad ile yakınlık

def _tanit(db, words):
    """{(yakınlık, ad)}: sahibin bu sözlerin geçtiği tanıtmaları ("Yeğenimin adı Deniz", "yeğenim Deniz geldi")."""
    import modelsiz
    months, out = _aylar(), set()
    for word in words:
        for hit in hatirlama.bul(db, word, limit=40, kim='sahip'):
            for sentence in modelsiz._cumleler(hit['tur']['message']):
                if modelsiz.soru_mu(sentence):
                    continue
                for at, pattern in enumerate(_TANITIR):
                    for m in pattern.finditer(sentence):
                        near, name = (m.group(2), m.group(1)) if at == 2 else m.groups()
                        if work_context.folded(name) not in months:
                            out.add((modelsiz.anlasilir(near), name))
    return out


def esleri(db, text):
    """Sorudaki adın yerine yakınlığı, yakınlığın yerine adı konmuş soru: [(soru, dayanağı)]. Karışabiliyorsa boş."""
    import modelsiz
    out = []
    for name in dict.fromkeys(re.findall(r'\b' + _AD, str(text))):
        near = {n for n, a in _tanit(db, [name]) if a == name}
        if len(near) == 1:
            near = near.pop()
            if len({a for n, a in _tanit(db, [near]) if n == near}) == 1:
                out.append((re.sub(rf"\b{name}(?:['’]\w+)?", near, str(text)), f'“{near[:1].upper() + near[1:]}” dediğin {name}.'))
    said = re.search(r'\b(' + _YAKIN + r')(?:[ıiuü]n|[ıiuüae]|[dt][ae]n?|l[ae])?\b', modelsiz.anlasilir(text))
    if said:
        names = {a for n, a in _tanit(db, [said.group(1)]) if n == said.group(1)}
        if len(names) == 1:
            name = names.pop()
            out.append((modelsiz.anlasilir(text).replace(said.group(0), name, 1), f'{said.group(1)[:1].upper() + said.group(1)[1:]}: {name}.'))
    return out
