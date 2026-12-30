"""K2 (31 Aralık 2026) · "… yazısını yarın akşam 8'de paylaş": söylenen yayın saati (0 token).

Saat anlaşılırsa paylaşım o saate konur ve sahibe tarihiyle söylenir. Zaman söylenmiş ama saati belli değilse ya da geçmişse hiçbir şey
yayına verilmez, Meczup saatini sorar. İşin adında geçen zaman sözü ("Yarın Akşam" yazısı) yayın saati sayılmaz.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import work_context

TR = timezone(timedelta(hours=3))
_GUN = ('pazartesi', 'sali', 'carsamba', 'persembe', 'cuma', 'cumartesi', 'pazar')
_AY = ('ocak', 'subat', 'mart', 'nisan', 'mayis', 'haziran', 'temmuz', 'agustos', 'eylul', 'ekim', 'kasim', 'aralik')
_SAYI = {w: n for n, w in enumerate('sifir bir iki uc dort bes alti yedi sekiz dokuz on onbir oniki'.split())}
_EK = r"\s?['’]?(?:[dt][ae]|[ae]|y[ae]|s[ıi]nd[ae])(?:n sonra|n once)?\b"
_BICIM = {
    'saatli': re.compile(r"\b(?:saat(?:i|ini)?\s+)?([01]?\d|2[0-3])[:.]([0-5]\d)(?:\b" + _EK + r")?"),
    'bucuk': re.compile(r"\b(?:saat\s+)?([01]?\d|2[0-3]|" + '|'.join(w for w in _SAYI if w != 'sifir') + r")\s+bucuk(?:ta|a)?\b"),
    'saat': re.compile(r"\bsaat\s+([01]?\d|2[0-3]|" + '|'.join(_SAYI) + r")(?:" + _EK + r"|\b)"),
    'ekli': re.compile(r"\b([01]?\d|2[0-3])\s?['’]?[dt][ae]\b(?!\s+(?:\d|bir\b))"),
    'yonelme': re.compile(r"\b(?:saat\s+)?([01]?\d|2[0-3])(?:[:.]([0-5]\d))?\s?['’]?y?[ae]\s+(?:al|ertele|kaydir|tasi|cek|koy|kur|ayarla)\w*"),
    'sozle': re.compile(r"\b(bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|on bir|on iki)(?:[dt]e|[dt]a)\b"),
}
_SURE = re.compile(r"\b(\d{1,3}|yarim|bir|iki|uc|dort|bes|alti|on|on bes|yirmi|otuz)\s+(saat|dakika|dk|gun)\s+sonra\b")
_BOLUM = r'(?:sabah(?:leyin)?|ogleden sonra|ogle(?:n|yin)?|ikindi|aksam(?:a|ustu|leyin)?|gece)'
_GUNLER = re.compile(r'\b(?:bugun|yarin(?:a)?|obur gun(?:e)?|ertesi gun(?:e)?|haftaya|(?:' + '|'.join(sorted(_GUN, key=len, reverse=True)) + r')(?:ye|ya|a|e|si)?(?: gunu(?:ne)?)?)\b')
_TARIH = re.compile(r'\b(\d{1,2})\s+(' + '|'.join(_AY) + r")(?:\s?['’]?[dt][ae])?\b")
_FIIL = r"(?:paylas|yayinla|gonder|cik|git|koy|olsun|onayla)\w*"
_YER = r"(?:x|twitter|threads|instagram|insta|facebook|youtube|tiktok)(?:\s?['’]?\w{1,3})?"
_ZAMAN = '(?:' + _GUNLER.pattern + '|' + _TARIH.pattern + r'|\b(?:bu\s+)?' + _BOLUM + r"\b|\bhafta sonu\b|\bdaha sonra\b|\bsaat \d\d?(?:['’]?[dt][ae])?\b)"
_SAATSIZ = re.compile(_ZAMAN + r'(?:\s+(?:' + _ZAMAN + r'|saatlerinde|saati(?:nde)?))*[\s,]+(?:' + _YER + r'[\s,]+)?' + _FIIL)

SORU = 'Kaçta çıksın? “Yarın akşam 8’de paylaş” gibi söyle. Şimdilik hiçbir yere gitmedi.'
GECTI = 'Söylediğin saat geçti; ne zaman çıksın? Şimdilik hiçbir yere gitmedi.'


def _sayi(word):
    word = word.replace(' ', '')
    return int(word) if word.isdigit() else {**_SAYI, 'yarim': .5, 'onbes': 15, 'yirmi': 20, 'otuz': 30}[word]


def _duz(text):
    """Aksansız küçük harf; uzunluk korunur (söz yerinden çıkarılabilsin)."""
    text = str(text or '')
    out = ''.join(c if len(c) == 1 else ch for ch in text for c in [work_context.folded(ch) or ch])
    return out if len(out) == len(text) else text.lower()


def oku(text, ad='', now=None, *, serbest=False):
    """(yayın vakti [TR] ya da None, sorulacak söz ya da '', sözün zamanı çıkarılmış hâli). ``ad``: işin adı. ``serbest``: "kaçta çıksın?"
    sorusunun cevabı; "akşam 8" ve yalın "20" de saattir."""
    text = str(text or '')
    low = _duz(text)
    name = _duz(ad).strip()
    if name and name in low:  # işin adındaki zaman sözü sayılmaz
        at = low.index(name)
        low = low[:at] + '\x00' * len(name) + low[at + len(name):]
    now = (now or datetime.now(timezone.utc)).astimezone(TR)
    spans = []

    def bul(rx):
        found = rx.search(low)
        if found:
            spans.append(found.span())
        return found

    def kalan():
        out = list(text)
        for a, b in spans:
            out[a:b] = ' ' * (b - a)
        return ' '.join(''.join(out).split())

    sure = bul(_SURE)
    if sure:
        n = _sayi(sure.group(1))
        when = now + (timedelta(days=n) if sure.group(2) == 'gun' else timedelta(hours=n) if sure.group(2) == 'saat' else timedelta(minutes=n))
        if sure.group(2) != 'gun':
            return when.replace(second=0, microsecond=0), '', kalan()
    tarih = bul(_TARIH)
    if tarih:
        low = low[:tarih.start()] + ' ' * (tarih.end() - tarih.start()) + low[tarih.end():]  # "5 Ocak'ta" beşte değildir
    saat = next(((k, m) for k, rx in _BICIM.items() for m in [rx.search(low)] if m), None)
    if not saat and serbest:
        found = re.search(r"\b([01]?\d|2[0-3])(?:\s?['’]?y?[ae])?[\s.!]*$", low)
        saat = ('saat', found) if found else None
    if not saat:
        if not (sure or tarih or _SAATSIZ.search(low)):
            return None, '', text
        spans += [m.span() for m in re.finditer(_ZAMAN, low)]
        return None, SORU, kalan()
    kind, found = saat
    spans.append(found.span())
    hour = _sayi(found.group(1))
    minute = int(found.group(2) or 0) if kind in ('saatli', 'yonelme') else 30 if kind == 'bucuk' else 0
    if hour > 23:
        return None, SORU, text
    bolum = bul(re.compile(r'\b(?:bu\s+)?' + _BOLUM + r'\b'))
    part = re.sub(r'^bu\s+', '', bolum.group(0)) if bolum else ''
    gece_yarisi = False
    if hour <= 12:
        if part.startswith(('aksam', 'ikindi', 'ogleden')):
            hour = hour if hour == 12 else hour + 12
        elif part.startswith('ogle') and hour < 7:
            hour += 12
        elif part == 'gece':
            gece_yarisi = hour == 12 or hour < 6
            hour = 0 if hour == 12 else hour if hour < 6 else hour + 12
    if hour == 24:
        hour, gece_yarisi = 0, True
    gun = bul(_GUNLER)
    day, said = now.date(), gun.group(0) if gun else ''
    if tarih:
        try:
            day = day.replace(month=_AY.index(tarih.group(2)) + 1, day=int(tarih.group(1)))
        except ValueError:
            return None, SORU, text
        if day < now.date():
            day = day.replace(year=day.year + 1)
    elif sure:
        day += timedelta(days=int(_sayi(sure.group(1))))
    elif said.startswith('yarin') or said.startswith('ertesi'):
        day += timedelta(days=1)
    elif said.startswith('obur'):
        day += timedelta(days=2)
    elif said.startswith('haftaya'):
        rest = re.search(r'haftaya\s+(' + '|'.join(sorted(_GUN, key=len, reverse=True)) + ')', low)
        day = day - timedelta(days=day.weekday()) + timedelta(days=7 + _GUN.index(rest.group(1))) if rest else day + timedelta(days=7)
        if rest:
            spans.append(rest.span())
    elif said and not said.startswith('bugun'):
        index = _GUN.index(next(g for g in sorted(_GUN, key=len, reverse=True) if said.startswith(g)))
        day += timedelta(days=(index - now.weekday()) % 7)
    when = datetime(day.year, day.month, day.day, hour, minute, tzinfo=TR)
    if part == 'gece' and gece_yarisi and (said or not bolum.group(0).startswith('bu')) and not (now.hour < 6 and not said):
        when += timedelta(days=1)  # "yarın gece 12'de": o günün gecesi
    elif part == 'gece' and gece_yarisi and when <= now:
        when += timedelta(days=1)
    if when <= now and not (tarih or said):  # "8'de": bugünün sekizi geçtiyse sıradaki sekiz
        if not part and hour < 12 and when + timedelta(hours=12) > now:
            when += timedelta(hours=12)
        else:
            when += timedelta(days=1)
    elif when <= now and said.startswith('bugun') and not part and hour < 12:
        when += timedelta(hours=12)
    elif when <= now and said and not said.startswith('bugun') and not tarih:
        when += timedelta(days=7)
    if when <= now:
        return None, GECTI, text
    return when, '', kalan()


def yaz(value):
    """"1 Ocak 20:00" (TR); geçmiş ya da boşsa ''."""
    from oda_verisi import AYLAR
    try:
        when = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    except ValueError:
        return ''
    when = when.astimezone(TR)
    return f'{when.day} {AYLAR[when.month - 1]} {when:%H:%M}' if when > datetime.now(timezone.utc) else ''
