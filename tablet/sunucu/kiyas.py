"""B9'un kalanı (ADR-036; GEL-027 §4.4, 3. satır) · Kurala ve sayıya dayalı hüküm (0 token).

* **İki dönem** (``donem``): "bu ay geçen aydan çok mu harcadık?", "altın geçen haftaya göre arttı mı?". Kayıttaki iki sayıyı
  yan yana koyar, farkını hesaplar. Süren dönemin bitmediğini ve öncekinin aynı gününe kadarki hâlini de söyler.
* **Sahibin koyduğu sınır** (``sinir``): "marj %25'in altına inmesin" kararı varken "%16 marjla iş alalım mı?". Hangi kararın,
  hangi günkü sözün olduğunu yazar; kararı sahip verir.

Bir yanın kaydı yoksa hüküm verilmez: kayıt yokluğu sıfır demek değildir. Para birimleri toplanmaz, çevrilmez.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

import work_context
from oda_verisi import AYLAR, _ay, _gun, _has, _kat, _para

_AY = {_kat(name): n for n, name in enumerate(AYLAR, 1)}
_HAL = r'(?:[dt]an|[dt]en|n[dt]an|n[dt]en|ya|ye|na|ne|a|e|da|de|ta|te|ki(?:nden|ne)?|in|nin|la|le|yla|yle)?'
_DONEM = re.compile(r'\b(?:(bu|gecen|onceki|evvelki|gectigimiz) (ay|hafta|yil|sene)' + _HAL + r'|(bugun)(?:ku\w*|e|den)?|(dun)(?:ku\w*|e|den)?|'
                    r'(' + '|'.join(_AY) + r')(?: ayi)?' + _HAL + r')\b')
_ARTI = re.compile(r'\b(?:cok|fazla|yuksek|pahali|art(?:ti|mis|iyor|is)\w*|yuksel\w+|cik(?:ti|mis)\w*|cogal\w*|ustunde)\b')
_EKSI = re.compile(r'\b(?:az|dusuk|ucuz|azal\w*|dus(?:tu|mus|uyor|us)\w*|geriled\w*|in(?:di|mis)\w*|altinda)\b')
_KIYAS = re.compile(r'\b(?:gore|kiyasla|karsilastir\w*|fark\w*|daha|cok mu|fazla mi|az mi)\b')
_KONU = (('gider', r'harca\w*|gider(?:l\w+|imiz\w*|i|in|e|de|den)?|masraf\w*'), ('gelir', r'kazan\w*|gelir(?:l\w+|imiz\w*|i|in)|tahsil\w*'),
         ('paylasim', r'paylas\w*|yayinla\w*|gonderi\w*'), ('is', r'is(?:ler)? (?:bitir\w*|yap\w*|cikar\w*|tamamla\w*)|bitir\w* is\w*'))
_AD = {'gider': 'harcanmış', 'gelir': 'gelmiş', 'paylasim': 'paylaşım', 'is': 'biten iş'}
_KAYIT = {'gider': 'gider', 'gelir': 'gelir', 'paylasim': 'paylaşım', 'is': 'biten iş'}
_ODA = {'gider': 'Muhasebe', 'gelir': 'Muhasebe', 'paylasim': 'Sosyal Medya', 'is': 'Meczup'}


# ------------------------------------------------------------------ dönem

def _once(kind, start):
    """Dönemin bir öncekinin ilk günü."""
    if kind == 'ay':
        return (start - timedelta(days=1)).replace(day=1)
    return date(start.year - 1, 1, 1) if kind == 'yıl' else start - timedelta(days=7 if kind == 'hafta' else 1)


def _son(kind, start):
    if kind == 'ay':
        return (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return date(start.year, 12, 31) if kind == 'yıl' else start + timedelta(days=6 if kind == 'hafta' else 0)


def _yap(kind, start, back, today):
    name = {'ay': 'ay', 'hafta': 'hafta', 'yıl': 'yıl', 'gün': 'gün'}[kind]
    said = {'gün': ('Bugün', 'Dün')}.get(kind, (f'Bu {name}', f'Geçen {name}'))
    label = said[back] if back in (0, 1) else f'Ondan önceki {name}' if back else ''
    exact = {'ay': _ay(start.isoformat()[:7]), 'yıl': str(start.year)}.get(kind, '')
    return {'tur': kind, 'ilk': start, 'son': _son(kind, start), 'ad': f'{label} ({exact})' if label and exact else label or exact,
            'suruyor': start <= today <= _son(kind, start) and kind != 'gün'}


def donemler(text, today):
    """Sözde geçen dönemler, geçtiği sırayla. Yalnız biri söylenmiş ve karşılaştırma isteniyorsa öteki tamamlanır."""
    out = []
    for m in _DONEM.finditer(_kat(re.sub(r"['’](?=\w)", '', str(text)))):
        which, unit, now, yesterday, month = m.groups()
        if month:
            n = _AY[month]
            start = date(today.year if n <= today.month else today.year - 1, n, 1)
            out.append(_yap('ay', start, 0 if start == today.replace(day=1) else 9, today) | {'ad': _ay(start.isoformat()[:7])})
            continue
        kind = 'gün' if now or yesterday else {'sene': 'yıl', 'yil': 'yıl'}.get(unit, unit)
        start = {'gün': today, 'ay': today.replace(day=1), 'hafta': today - timedelta(days=today.weekday()), 'yıl': date(today.year, 1, 1)}[kind]
        back = 0 if now or which == 'bu' else 1
        if which in ('onceki', 'evvelki') and any(p['tur'] == kind and p['geri'] == 1 for p in out):
            back = 2  # "geçen ay önceki aydan çok mu"
        for _ in range(back):
            start = _once(kind, start)
        out.append(_yap(kind, start, back, today) | {'geri': back})
    out = [p | {'geri': p.get('geri', 9)} for p in out]
    out = [p for n, p in enumerate(out) if p['ilk'] not in [q['ilk'] for q in out[:n]]]
    if len(out) == 1:
        kind, only = out[0]['tur'], out[0]
        start = {'gün': today, 'ay': today.replace(day=1), 'hafta': today - timedelta(days=today.weekday()), 'yıl': date(today.year, 1, 1)}[kind]
        now = _yap(kind, start, 0, today) | {'geri': 0}
        before = _yap(kind, _once(kind, start), 1, today) | {'geri': 1}
        out = [now, before] if only['ilk'] == start else [now, only]
    return out[:2] if len(out) >= 2 and out[0]['tur'] == out[1]['tur'] else []


def _kayitlar(db, konu, work=''):
    """[(gün, birim, miktar)] · ilk kaydın gününden önceki dönem için hüküm verilmez."""
    import oda_verisi
    if konu == 'gider':
        return [(r['gun'], r['para'], r['tutar']) for r in oda_verisi._giderler(db) if not work or r['work'] == work] if _has(db, 'company_costs') else []
    if konu == 'gelir':
        rows = db.execute("SELECT substr(settled,1,10),currency,amount FROM work_payments WHERE kind='Tahsilat' AND settled IS NOT NULL "
                          'AND cancelled IS NULL').fetchall() if _has(db, 'work_payments') else []
        rows += db.execute("SELECT date(e.created,'+3 hours'),c.currency,e.amount FROM campaign_events e JOIN campaigns c ON c.id=e.campaign "
                           "WHERE e.kind='Gelir kaydı'").fetchall() if _has(db, 'campaigns') else []
        return [tuple(r) for r in rows]
    if konu == 'paylasim':
        import social_metrics
        done = social_metrics.PUBLISHED
        return [(r[0], '', 1) for r in db.execute(f"SELECT date(due,'+3 hours') FROM publication WHERE status IN ({','.join('?' * len(done))})", done)] \
            if _has(db, 'publication') else []
    import anlama
    from datetime import datetime
    import vade
    return [(vade.today(datetime.fromisoformat(i['created'])).isoformat(), '', 1) for i in anlama.isler(db) if i['created'] and i['round']]


def _topla(rows, first, last):
    total = {}
    for day, unit, amount in rows:
        if first.isoformat() <= day <= last.isoformat():
            total[unit] = total.get(unit, 0) + amount
    return total


def _yaz(value, unit):
    return _para(value, unit) if unit else str(value)


def _hukum(low, sign):
    """Sorunun yönüne göre "Evet" / "Hayır"; yönü yoksa ('' "karşılaştır")."""
    up, down = bool(_ARTI.search(low)), bool(_EKSI.search(low))
    if up == down or not re.search(r'\bm[iu]\w*\b', low):
        return ''
    return 'Aynı. ' if not sign else 'Evet. ' if (sign > 0) == up else 'Hayır. '


def _yuzde(new, old):
    return f'%{round(abs(new - old) * 100 / old)} ' if old else ''


def donem(db, message, today=None):
    """İki dönemin kayıttaki sayıları ve farkı; böyle bir soru değilse ''."""
    import oda_verisi
    today = today or oda_verisi._bugun()
    low = _kat(re.sub(r"['’](?=\w)", '', str(message)))
    if len(low.split()) > 14 or not (_KIYAS.search(low) or (_ARTI.search(low) or _EKSI.search(low)) and re.search(r'\bm[iu]\b', low)):
        return ''
    konu = next((k for k, words in _KONU if re.search(r'\b(?:' + words + r')\b', low)), '')
    two = donemler(message, today)
    if not two:
        return ''
    if not konu:
        return _fiyat(db, low, two, today)
    new, old = sorted(two, key=lambda p: p['ilk'], reverse=True)
    rows = _kayitlar(db, konu)
    a, b = _topla(rows, new['ilk'], min(new['son'], today)), _topla(rows, old['ilk'], old['son'])
    foot = f"\n({_ODA[konu]} kaydı · {_gun(today.isoformat())})"
    what = _AD[konu]
    said = lambda p, total: f"{p['ad']}: " + (', '.join(_yaz(v, u) for u, v in sorted(total.items())) + f' {what}' if total else f"{_KAYIT[konu]} kaydı yok")
    if not a or not b:
        if konu in ('paylasim', 'is') and rows and (a or b) and min(r[0] for r in rows) < new['ilk'].isoformat():
            a, b = a or {'': 0}, b or {'': 0}  # sayılan şey: hiç olmaması da bir sayıdır
        else:
            tail = ' Bir yanın kaydı eksik olduğu için karşılaştıramam.' if a or b else ''
            return f"{said(new, a)}. {said(old, b)}.{tail}{foot}"
    # "Geçen ay bu aydan az mı": hüküm ilk söylenen dönem içindir.
    flip = -1 if two[0] is old and not re.search(r'\bgore\b|\bkiyasla\b', low) else 1
    way = lambda x, y: {u: (x.get(u, 0) > y.get(u, 0)) - (x.get(u, 0) < y.get(u, 0)) for u in {*x, *y}}
    signs = way(a, b)
    head = _hukum(low, flip * next(iter(signs.values()))) if len(set(signs.values())) == 1 else ''
    same = _topla(rows, old['ilk'], min(old['son'], old['ilk'] + (today - new['ilk']))) if new['suruyor'] and today < new['son'] else None
    if head and same is not None and way(a, same) != signs:  # aynı güne kadar bakınca tersi: hüküm kesin değil
        head = 'Şimdilik ' + head[0].lower() + head[1:]
    parts = [f'{head}{said(new, a)}. {said(old, b)}.']
    for unit in sorted(signs):
        x, y = a.get(unit, 0), b.get(unit, 0)
        if unit in a and unit in b:
            parts.append(f"Fark {_yaz(abs(x - y), unit)}: {new['ad'].split(' (')[0].lower() if new['geri'] < 9 else new['ad']} "
                         f"{_yuzde(x, y)}{'fazla' if x > y else 'az'}." if x != y else 'Fark yok.')
    if same is not None:
        parts.append(f"{ {'ay': 'Ay', 'hafta': 'Hafta', 'yıl': 'Yıl'}[new['tur']]} henüz bitmedi; {old['ad'].split(' (')[0].lower() if old['geri'] < 9 else old['ad']} "
                     f"bu güne kadar {', '.join(_yaz(v, u) for u, v in sorted(same.items())) or 'kayıt yok'}{' idi' if same else 'tu'}.")
    return ' '.join(parts) + foot


def _fiyat(db, low, two, today):
    """"Altın geçen haftaya göre arttı mı?" → izlenen fiyatın iki günkü değeri."""
    import finance_desk
    import modelsiz
    if not _has(db, 'finance_series') or modelsiz._MALI.search(low):
        return ''
    keys, left = [], low
    for pattern, found in modelsiz._VARLIK:
        if re.search(rf'\b(?:{pattern})\b', left):
            left = re.sub(rf'\b(?:{pattern})\b', ' ', left)
            keys += [k for k in found if k not in keys]
    new, old = sorted(two, key=lambda p: p['ilk'], reverse=True)
    back = {'gün': 1, 'hafta': 7, 'ay': 30, 'yıl': 365}[new['tur']]
    lines, signs = [], set()
    for key in keys[:3]:
        points = finance_desk.series(db, key)
        now = finance_desk._value_on_or_before(points, today.isoformat()) if points else None
        # "bu ay geçen aya göre": bugünkü değer ile bir ay önceki; adıyla söylenen eski ay: o ayın son günü
        then = finance_desk._value_on_or_before(points, (old['son'] if old['geri'] > 1 else date.fromisoformat(now[0]) - timedelta(days=back)).isoformat()) if now else None
        if not then or then[0] >= now[0]:
            continue
        digits = 4 if now[1] < 10 and not finance_desk.is_rate(key) else 2
        change = finance_desk.fmt_change(key, finance_desk.change_of(key, then[1], now[1]))
        signs.add((now[1] > then[1]) - (now[1] < then[1]))
        lines.append(f'{finance_desk.BY_KEY[key][1]}: {finance_desk.fmt(then[1], digits)} ({_gun(then[0])}) → {finance_desk.fmt(now[1], digits)} '
                     f'({modelsiz._hangi_gun(now[0])}), {change}')
    return (_hukum(low, signs.pop()) if len(signs) == 1 else '') + '\n'.join(lines) if lines else ''


def izlenme(db, message):
    """"En çok hangi video izlendi?" · "Martı belgeseli önceki ölçümden çok mu izlendi?" → kayıtlı ölçümler yan yana."""
    import oda_verisi
    low = _kat(message)
    if not re.search(r'\bizlen\w*\b', low) or len(low.split()) > 10:
        return ''
    most = re.search(r'\ben (cok|az)\b.*\b(?:hangi\w*|ne\w*)\b|\b(?:hangi\w*|ne)\b.*\b(?:en|daha) (cok|az)\b', low)
    before = re.search(r'\bonceki(?:nden|ne|yle)?\b|\bgecen olcum\w*\b|\bart\w* m[iu]\b|\bazal\w* m[iu]\b|\bdus\w* m[iu]\b', low)
    if not most and not before:
        return ''
    rows = [[(stamp, head, m['views'], donem) for stamp, head, m, donem, _ in found if m.get('views') is not None] for found in oda_verisi._olcum_kayitlari(db).values()]
    named = [r for r in rows if r and any(len(w) > 3 and w in low.split() for w in _kat(r[0][1][1]).split())]
    foot = f'\n(Analiz Masası kaydı · {_gun(oda_verisi._bugun().isoformat())})'
    show = lambda r: f'{r[1][0]} · {r[1][1]}: {oda_verisi._sayi(r[2])} izlenme ({r[3]}, ölçüm {_gun(r[0])})'
    if most:
        least = 'az' in most.groups()
        top = sorted((r[0] for r in rows if r), key=lambda r: r[2], reverse=not least)[:3]
        mixed = '' if len({r[3] for r in top}) < 2 else '\nDönemleri aynı değil; birebir kıyas sayılmaz.'
        return (f"En {'az' if least else 'çok'} izlenen: {show(top[0])}." + ''.join('\nSonra: ' + show(r) + '.' for r in top[1:]) + mixed + foot) if len(top) > 1 else ''
    lines, signs = [], set()
    for r in (named or rows)[:5]:
        if len(r) > 1:
            now, then = r[0], r[1]
            signs.add((now[2] > then[2]) - (now[2] < then[2]))
            lines.append(f'{now[1][1]}: {oda_verisi._sayi(then[2])} ({_gun(then[0])}) → {oda_verisi._sayi(now[2])} ({_gun(now[0])}), {_yuzde(now[2], then[2])}'
                         f"{'fazla' if now[2] > then[2] else 'az' if now[2] < then[2] else 'değişmemiş'}.")
    return (_hukum(re.sub(r'\bizlen\w*', '', low), signs.pop()) if len(signs) == 1 else '') + '\n'.join(lines) + foot if lines else ''


# ------------------------------------------------------------------ sahibin koyduğu sınır

_YAZI = {w: n for n, w in enumerate('sifir bir iki uc dort bes alti yedi sekiz dokuz on'.split())} | {
    'yirmi': 20, 'otuz': 30, 'kirk': 40, 'elli': 50, 'altmis': 60, 'yetmis': 70, 'seksen': 80, 'doksan': 90, 'yuz': 100, 'bin': 1000, 'milyon': 1_000_000}
_OLCU = {'%': r'%', 'TL': r'tl|lira|try', '$': r'dolar|usd|\$', '€': r'euro|avro|eur|€', 'saniye': 'saniye', 'dakika': 'dakika|dk', 'saat': 'saat',
         'gün': 'gun', 'hafta': 'hafta', 'kelime': 'kelime', 'cümle': 'cumle', 'paragraf': 'paragraf', 'sayfa': 'sayfa', 'satır': 'satir', 'dize': 'dize',
         'karakter': 'karakter|harf', 'bölüm': 'bolum', 'kişi': 'kisi', 'derece': 'derece', 'adet': 'adet|tane', 'gönderi': 'gonderi', 'şarkı': 'sarki'}
_SAYI = r'(?:\d[\d.]*(?:,\d+)?(?: (?:bin|milyon))?|(?:' + '|'.join(sorted(_YAZI, key=len, reverse=True)) + r')(?: (?:' + '|'.join(sorted(_YAZI, key=len, reverse=True)) + r'))*)'
_MIKTAR = re.compile(r'(?:(?P<on>%|yuzde )\s*(?P<a>' + _SAYI + r')|(?P<b>' + _SAYI + r')\s*(?P<birim>' + '|'.join(p for k, p in _OLCU.items() if k != '%') + r'|\$|€))'
                     r"(?P<ek>(?:['’]?[a-z]{1,4})?)(?![a-z0-9])")
_OLMAZ = r'(?:\w*m[ae](?:s[iu]n\w*|y[iu]n\w*|yalim|yelim|yiz|yacagiz|yecegiz|yacak|yecek|mali\w*|meli\w*)?|\w*m[iu]yoruz|olmaz|yok|\w*(?:il|in|n|ul|un|l)maz|\w+mez)'
# Miktardan hemen sonra gelen söz: "%25'in altına inmesin", "sekiz dakikayı geçmesin", "300 kelimeden az olmasın"
_ALT = re.compile(r'(?:\w+ )?(?:alt(?:in)?(?:a|da|i)|asagi(?:sina|ya|da|si)?|(?P<den>az|kisa|dusuk))\b(?: \w+){0,2}? ' + _OLMAZ + r'\b')
_UST = re.compile(r'(?:\w+ )?(?:(?:ust(?:un)?(?:e|de|u)|yukari\w*|(?P<den>fazla\w*|cok|uzun|yuksek))\b(?: \w+){0,2}? ' + _OLMAZ + r'|(?:gec|as)m(?:[ae]\w*|iyo\w*))\b')
_ENAZ = re.compile(r'\b(?:en az|asgari|en dusuk|minimum)\b')
_ENCOK = re.compile(r'\b(?:en cok|en fazla|azami|maksimum|en uzun|en yuksek)\b')
_BOS = re.compile(r'alt[ıi]\w*|ust\w*|asagi\w*|yukari\w*|fazla\w*|cok|az|en|azami|asgari|sinir\w*|kural\w*|karar\w*|deger|oran\w*|kisa|uzun|dusuk|yuksek|hep|hic|her|artik|uygun|'
                  r'riskli|kabul|tane|adet|yuzde|eser\w*|ay(?:da|lik)?|hafta(?:da|lik)?|sence|gibi|is(?:i|e|ler)?|bile')
_EYLEM = re.compile(r'\w+(?:[ae]l[iu]m|[ae]y[iu]m|s[ae][kmn]|[iu]yor\w*|[ae]c[ae]\w+|[dt][iu]k?|m[iu]s)|\w+(?:m[ae]z?|s[iu]n)|(?:gir|al|yap|ver|et)\w{0,2}')
_NIYET = re.compile(r'\b(?:\w+(?:[ae]l[iu]m|[ae]y[iu]m) m[iu]|olur mu|\w+s[ae]k|\w+s[ae]m|uygun\w*|riskli\w*|mantikli\w*|kural\w*|ne dersin|kabul\w*|yeterli mi|az mi|cok mu)\b')


def _katla(text):
    """Sayının ve birimin tanınması için: '%25’in' ve '1.500' bozulmadan küçük, aksansız harf."""
    return ' '.join(re.sub(r"[^\w\s%$€.,'’]", ' ', work_context.folded(text or '')).split())


def _deger(text):
    text = text.strip()
    if text[0].isdigit():
        head, _, scale = text.partition(' ')
        return float(re.sub(r'\.(?=\d{3}(?:\D|$))', '', head).rstrip('.').replace(',', '.')) * _YAZI.get(scale, 1)
    total = part = 0
    for word in text.split():
        n = _YAZI[word]
        if n >= 1000:
            total, part = (total + max(part, 1) * n), 0
        else:
            part = part * n if n == 100 and part else part + n
    return float(total + part)


def miktarlar(text):
    """[(değer, birim, başı, sonu)] — "sekiz dakikayı", "%25’in", "5.000 TL"."""
    out = []
    for m in _MIKTAR.finditer(_katla(text)):
        unit = '%' if m['on'] else next(k for k, p in _OLCU.items() if re.fullmatch(p, m['birim']))
        out.append((_deger(m['a'] or m['b']), unit, m.start(), m.end()))
    return out


def kural(clause):
    """"Marj %25'in altına inmesin" → ('en az', 25.0, '%'); sınır koymayan cümle None."""
    found = miktarlar(clause)
    if len(found) != 1:
        return None
    value, unit, start, end = found[0]
    low = _katla(clause)
    before, after = low[:start], low[end:].strip()
    than = re.search(r'(?:[dt][ae]n)$', low[start:end])
    for side, words, wide in (('en az', _ENAZ, _ALT), ('en çok', _ENCOK, _UST)):
        hit = wide.match(after)
        if words.search(before) or hit and (than or not hit['den']):  # "300 kelimeden az" ölçer; "300 kelime az" ölçmez
            return side, value, unit
    return None


_GENEL_OLCU = ('saniye', 'dakika', 'saat', 'gün', 'hafta', 'kişi', 'derece', 'adet')  # konusuz sınırda her söze uyar
_IS = re.compile(r'\b(?:is(?:i|e|ler\w*)?|teklif\w*|anlasma\w*|marj\w*|siparis\w*|proje\w*)\b')


def _kokler(text):
    import hatirlama
    plain = _MIKTAR.sub(' ', _katla(text))
    words = [w for w in re.findall(r'[a-z0-9]+', plain) if hatirlama.soz_mu(w) and not _BOS.fullmatch(w) and not _EYLEM.fullmatch(w)]
    return {w[:4] for w in words}


def _kurallar(db):
    """Sahibin geçerli kararlarındaki sınırlar: [(cümle, gün, kapsam eseri ya da '', sınır)]."""
    import memory_layers
    rows = [(r['note'], r['created'], r['scope_key'] if r['scope_kind'] == 'work' else '') for r in db.execute(
        "SELECT note,created,scope_kind,scope_key FROM memory_decisions WHERE state='active' ORDER BY created DESC")] if memory_layers._ready(db) else []
    if _has(db, 'defter'):  # "her yerde" denen ortak kural
        rows += [(r[0], r[1], '') for r in db.execute("SELECT ders,updated FROM defter WHERE kimin='meczup' AND durum='gecerli' ORDER BY updated DESC")]
    out = []
    for note, created, work in rows:
        for clause in re.split(r'(?<!\d)[.;\n]+|[.;\n]+(?!\d)', str(note)):
            limit = kural(clause)
            if limit:
                out.append((' '.join(clause.split()), created, work, limit))
    return out


def _sayi(value, unit):
    import finance_desk
    text = finance_desk.fmt(value, 0 if value == int(value) else 2)
    return f'%{text}' if unit == '%' else f'{text} {unit}'


def _aylik(clause):
    low = _kat(clause)
    return 'ay' if re.search(r'\b(?:ayda|aylik|bir ayda|her ay|bu ay)\b', low) else 'hafta' if re.search(r'\b(?:haftada|haftalik|her hafta)\b', low) else ''


def _harcanan(db, clause, unit, today, work):
    """"Ayda 5.000 TL'yi geçmeyelim": bu ay harcanan."""
    if not re.search(r'\b(?:harca\w*|gider\w*|masraf\w*|butce\w*)\b', _kat(clause)) or not _aylik(clause):
        return None
    first = today.replace(day=1) if _aylik(clause) == 'ay' else today - timedelta(days=today.weekday())
    code = {'TL': 'TRY', '$': 'USD', '€': 'EUR'}.get(unit)
    return _topla(_kayitlar(db, 'gider', work), first, today).get(code, 0) / 100 if code else None


def _butce(db, message, low):
    """"Kıyı bütçesini aştık mı?" → eserin bütçesi ve harcananı."""
    import anlama
    import meczup_intent
    if not re.search(r'\bbutce\w*\b', low) or not re.search(r'\b(?:as\w*|gec\w*|doldu\w*|kaldi\w*|yet\w*|ne kadar)\b', low) or not _has(db, 'company_budgets'):
        return ''
    limits = {r['work']: r['limit_cents'] for r in db.execute('SELECT * FROM company_budgets')}
    works = [w for w in meczup_intent.works_for(db) if w['id'] in limits]
    named = [i['work'] for i in anlama.adiyla(db, message, works)['eserler']] or [w['id'] for w in works if re.search(r'\b' + re.escape(_kat(w['title'])), low)]
    if not named and len(works) == 1:
        named = [works[0]['id']]
    lines = []
    for w in works:
        if w['id'] in named[:3]:
            spent = db.execute('SELECT COALESCE(SUM(cents),0) FROM company_costs WHERE work=?', (w['id'],)).fetchone()[0]
            left = limits[w['id']] - spent
            head = '' if not re.search(r'\b(?:as|gec)\w* m[iu]\b', low) else 'Evet. ' if left < 0 else 'Hayır. '
            lines.append(f"{head}“{w['title']}” bütçesi {_para(limits[w['id']], 'TRY')}, harcanan {_para(spent, 'TRY')}; "
                         + (f"{_para(-left, 'TRY')} aşılmış." if left < 0 else f"{_para(left, 'TRY')} kaldı."))
    return '\n'.join(lines) + '\n(Muhasebe kaydı)' if lines else ''


def sinir(db, message, today=None):
    """Sorudaki (ya da kayıttan hesaplanan) sayıyı sahibin koyduğu sınırla karşılaştırır; uyan kural yoksa ''."""
    import anlama
    import meczup_intent
    import oda_verisi
    today = today or oda_verisi._bugun()
    low = _kat(message)
    if len(low.split()) > 25:
        return ''
    text = _butce(db, message, low)
    if text:
        return text
    asked, topic = miktarlar(message), _kokler(message)
    spent = re.search(r'\b(?:sinir\w*|limit\w*|as(?:ti|tik|iyor|ildi)\w*|gec(?:ti|tik|iyor)\w*)\b', low) and re.search(r'\b(?:harca\w*|gider\w*|masraf\w*|butce\w*)\b', low)
    if not asked and not spent:
        return ''
    named = {i['work'] for i in anlama.adiyla(db, message, meczup_intent.works_for(db))['eserler']}
    titles = dict(db.execute('SELECT id,title FROM works'))
    lines = []
    for clause, created, work, (side, limit, unit) in _kurallar(db):
        own = _kokler(titles.get(work, '')) if work else set()
        subject = _kokler(clause) - own
        if work and named and work not in named or subject and not subject & topic:
            continue
        if not subject and not spent and (work not in named or unit in _GENEL_OLCU) and (
                not _NIYET.search(low) or unit in _GENEL_OLCU or bool(_IS.search(_kat(clause))) and not _IS.search(low)):
            continue  # "%25 altına girme": neyin sınırı olduğu yazmıyor; ancak bir niyet sorulunca hatırlatılır
        values = [(v, '') for v, u, _, _ in asked if u == unit and _aylik(clause) == _aylik(message)]
        if not values and spent:
            total = _harcanan(db, clause, unit, today, work)
            values = [(total, {'ay': 'Bu ay', 'hafta': 'Bu hafta'}[_aylik(clause)] + ' harcanan ')] if total is not None else []
        for value, head in values[:2]:
            out = value < limit if side == 'en az' else value > limit
            gap = _sayi(abs(value - limit), unit).replace('%', '') + (' puan' if unit == '%' else '')
            verdict = (f"sınırın {gap} {'altında' if side == 'en az' else 'üstünde'}, kuralına uymuyor" if out else 'kuralına uyuyor' + (', tam sınırda' if value == limit else ''))
            shown = oda_verisi.studio.clip(clause, 200)
            lines.append(f"{'Kuralın' if not work or work not in titles else f'“{titles[work]}” kuralın'} ({_gun(created)}): “{shown.rstrip('.')}.” {head}{_sayi(value, unit)} {verdict}.")
        if len(lines) >= 2:
            break
    if not lines:
        return ''
    import kitap_metni
    text = kitap_metni.gizle(db, '\n'.join(lines))
    return '' if kitap_metni.GIZLI in text else text + ('\nKarar senin.' if 'uymuyor' in text and not spent else '')
