"""Açık not 60 (ADR-043) · Meczup'un paylaşım kartı sohbetten de yönetilir.

Sahip (25 Aralık 2026): "sohbetten de yönetilsin." Kart Bugün'de ne ise burada da odur: karar aynı kapıdan geçer (``yer_secimi.karar``),
platform sözleri aynı yerden okunur (``platform_metni.cevap``). Burası yalnız sözün hangi karta söylendiğini bulur (0 token).

* **Hangi kart?** Haberin adıyla ("kütüphane paylaşımından…"), yalnız "paylaşım / kart" diye ya da az önce gösterilen kart. Birden çok kart
  uyuyorsa sorar; öyle bir kart yoksa eldekine dokunmaz, söyler. "Paylaşım" sözü bekleyen bir işin kendi biçimiyse o iştir.
* **Onay.** Yalnız az önce sohbette gösterilen metinlere verilen açık evet sayılır; araya söz girdiyse ya da metin bu arada değiştiyse
  yeniden gösterilir. Emin olunamayan söz hiçbir şeyi yayına vermez, reddetmez.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import anlama
import chain_keeper
import platform_metni
import takvim_sohbet
import work_context
import workspace_tools as studio
import yayin_plani
import yer_secimi

KART = 'kart'  # ``anlama_kaydi.run``: Meczup'un son sözü bir paylaşım kartıyla ilgiliydi
_KISI = r'(?:y?[ıiuü]n(?:[ıiuü]z)?|s[ae]n[ae]|[ae]l[ıi]m|(?:[ıiuü])?ver(?:in)?|[ae]bil[ıi]rs[ıi]n)?'


def _soz(pattern):
    """Türkçe harfsiz yazılanı da tanıyan kelime ölçüsü ("cikar", "paylasimindan")."""
    full = re.compile(f'(?:{pattern})|(?:{pattern.translate(str.maketrans("çğıöşü", "cgiosu"))})')
    return lambda word: bool(full.fullmatch(word))


_ad = _soz(r'(?:paylaşım|gönderi|post|tweet|twit)(?:' + anlama._EK + r'){0,4}|kart(?:l[ae]r)?(?:[ıi]n?)?(?:[ıiae]|[dt][ae]n?)?(?:ki(?:n[ıi])?)?')
_at = _soz(r'(?:çıkar|kaldır|sil|iptal)' + _KISI)
_atma = _soz(r'(?:çıkar|kaldır|sil)m[ae](?:y[ıi]n)?')
_atti = _soz(r'(?:çıkar|kaldır|sil|reddet)[dt][ıi]\w*')
_red = _soz(r'(?:reddet|redded|sil|iptal|kaldır|vazgeç)' + _KISI + r'|paylaşma(?:y[ıi]n|yal[ıi]m)?|gönderme(?:yin|yelim)?|yayınlama(?:y[ıi]n|yal[ıi]m)?'
            r'|istemiyorum|istemem|gitmesin|çıkmasın|olmasın')
_onay = _soz(r'onayla' + _KISI + r'|onaylıyorum|onay|gitsin|çıksın')
_vakit = _soz(r'yarın\w*|akşam\w*|sabah\w*|öğle\w*|gece\w*|saat\w*|hafta\w*|sonra|birazdan|\d+|(?:pazartesi|salı|çarşamba|perşembe|cuma|cumartesi|pazar)\w*')
_goster_sozu = _soz(r'(?:göster|getir|oku|aç)(?:s[ae]n[ae])?|ne|neler|nedir|hangileri|yaz[ıi]yor|yazd[ıi]n|diyor|göreyim|görelim|bakayım|bakal[ıi]m|var|m[ıi]|'
                    r'buraya|tekrar|yeniden|bekliyor')
_zayif = re.compile(r'ne|neler|nedir|hangileri|var|m[ıi]|aç|tekrar|yeniden|bekliyor|buraya')  # "açık iş var mı": paylaşım sorulmuyor
# Yeni iş, kayıt ya da genel kural sözü karta söylenmemiştir (``platform_metni.cevap`` ile aynı ölçü).
_BASKA = re.compile(r'\b(?:hazırla|tasarla|araştır|oluştur|üret)\w*|\bhep\b|her (?:yerde|zaman|gönderi|paylaşım)|bundan sonra|\bkarar\b|\bseri|\bdefter')
_RET_NEDENI = re.compile(r'\bkonu|ilgi|istemiyorum|istemem|sevm|beğenm|gereksiz|bana göre değil|uygun değil|bize göre değil|sıkıcı|yanlış|eski')
_KIBAR = re.compile(r'(\w{2,}?)(?:y?[ae]bil[ıi]r|[ıiuüae]?r) m[ıiuü]s[ıiuü]n(?:[ıi]z)?\s*[?.!]*\s*$')
_DOLU = (anlama._DOLGU | anlama._ONAY_SOZU | platform_metni._BAG | platform_metni._OVGU
         | frozenset('bekleyen bekleyenler son şu bugünkü dünkü günün yeni gündem haberi haberinin haber ile olan için et ediver edin ediyorum '
                     'hazırladığın hazırladığını olanı şunu hepsinden hepsine tüm bütün'.split()))
_NITELIK = frozenset('bekleyen son bu şu o bugünkü dünkü günün yeni gündem haber haberi bir ilk tüm bütün her hazırladığın onay onaylanacak'.split())
_AYNEN = re.compile(r'(?:şöyle olsun|şu olsun|böyle olsun|şunu yaz|şöyle yaz|böyle yaz|metni şu)\s*:\s*(.+)$', re.S | re.I)


def _kartlar(db):
    if not chain_keeper._has(db, 'character_posts'):
        return []
    return [{**c, 'run': c['id'], 'work': '', 'goal': '', 'etiket': studio.clip(c['title'], 70)} for c in yer_secimi.kartlar(db)]


def _son(db, conversation):
    last = anlama._son_kayit(db, conversation)
    return last if last and last['run'] == KART and last['state'] == 'soruldu' else None


def _emirce(message):
    """"çıkarır mısın?", "gösterebilir misin?" → "çıkar", "göster": rica da istektir. Onay vermez, yalnız kartı gösterir."""
    text = str(message or '').strip()
    low = anlama.kucuk(text)
    ask = None if re.search(r'[ıiuü]yor m[ıiuü]s', low) else _KIBAR.search(low)  # "görebiliyor musun?" soru, "gösterir misin?" rica
    return text[:ask.start()] + ask.group(1) if ask and len(low) == len(text) else text


def _adi(words, cards):
    """Sözde haberi anılan kartlar ve anıldığı kelimeler. "gece" gibi zaman sözü tek başına ad sayılmaz; haberin adında geçse de "kalsın",
    "olsun", "çıkar" sözü istektir, ad değildir."""
    def istek(w):
        return any(f(w) for f in (_ad, _at, _atma, _red, _onay)) or any(rx.fullmatch(w) for rx in (
            platform_metni._OLUMSUZ, platform_metni._OLUMLU, platform_metni._YALNIZ)) or bool(anlama._degisim(w) or anlama._yayin(w))
    plain = not re.search('[çğıöşü]', ' '.join(w for w, _, _, _ in words))
    best, hit, spans = 0, [], set()
    for card in cards:
        names = {w for w in anlama._konu(card['title']) if w not in anlama._ZAMAN and w not in anlama._BELIRTEC}
        own = {i for i, (w, _, _, _) in enumerate(words) if len(w) >= 3 and w not in _DOLU and not istek(w)
               and any(anlama.ayni(w, n) or plain and anlama.ayni(w, work_context.folded(n)) for n in names)}
        own |= {i + 1 for i in own if i + 1 < len(words) and re.fullmatch(r'haber\w*', words[i + 1][0])}  # "kütüphane haberini"

        if own and len(own) > best:
            best, hit, spans = len(own), [], set()
        if own and len(own) == best:
            hit.append(card)
            spans |= own
    return hit, spans


def _istek(kalan, card_platforms, baglam, adli=True):
    """Adı çıkarılmış söz → (istek, platformlar). ``baglam``: kart az önce gösterildi; ``adli``: "paylaşım" sözü geçti. Belirsizse ('', [])."""
    low = anlama.kucuk(kalan).strip()
    bas, ayrac, neden = (re.split(r'([,;:.!]|\bçünkü\b)', kalan, maxsplit=1) + ['', ''])[:3]
    if ayrac and _RET_NEDENI.search(anlama.kucuk(neden)) and not neden.strip().endswith('?') and _istek(bas, card_platforms, baglam, adli)[0] == 'reddet':
        return 'reddet', []  # "reddet, bu konu ilgimi çekmiyor"
    words = [w for w, _, _, _ in anlama.kelimeler(kalan)]
    named = platform_metni.platformlar(kalan)
    extra = [w for w in words if not platform_metni._ad(w) and w not in _DOLU and not _ad(w)]
    if chain_keeper._UNDO.search(low) and len(words) <= 6:
        return 'geri', named
    if any(_goster_sozu(w) and (adli or not _zayif.fullmatch(w)) for w in extra) and all(_goster_sozu(w) or any(anlama.ayni(w, k) for k in anlama._GENEL) for w in extra):
        return 'göster', named
    if low.endswith('?'):
        return '', []
    if any(map(_atti, extra)):
        return '', []  # "Threads'i çıkardım": haber veriyor
    if extra and all(map(_atma, extra)):
        return 'göster', []  # "Threads'i çıkarma": değişen bir şey yok
    if any(map(_vakit, extra)) and (any(anlama._yayin(w) == 'emir' or _onay(w) for w in words) or baglam and words[0] in ('evet', 'olur', 'tamam')) \
            and all(_vakit(w) or _onay(w) or anlama._yayin(w) == 'emir' or w in ('olsun', 'çıksın') for w in extra):
        return 'zaman', []
    if named and extra and all(map(_at, extra)):
        return 'çıkar', named
    if not named and extra and (all(map(_red, extra)) or all(map(_at, extra)) and any(w.startswith('hepsi') for w in words)):
        return 'reddet', []
    if platform_metni.paylas_mi(kalan) or extra and all(_onay(w) for w in extra) and not named:
        return 'paylaş', []
    found = platform_metni.cevap(kalan, card_platforms)
    if found:
        op, places = found
        if op == 'çıkar':
            out = platform_metni.yonler(kalan)[1]
            return ('çıkar', out) if out else ('yalnız mı', places)  # yalın "Instagram": ötekiler kendiliğinden çıkmaz, sorulur
        if op == 'seç':
            return 'yalnız', places
        if op == 'düzelt':
            return 'düzelt', named and places or []
        return ('sor', []) if baglam else ('', [])
    if (chain_keeper.read(kalan) or ('',))[0] == 'revise' and not _BASKA.search(low):  # "ikinci cümleyi çıkar", "yazıyı kısalt"
        return 'düzelt', named
    return '', []


def oku(db, message, conversation='meczup'):
    """Söz bir paylaşım kartına mı? → eylem ya da None. Adı söylenen kart her sorudan önce gelir."""
    text = _emirce(message)
    if not text or len(text) > 1200:
        return None
    if _BASKA.search(anlama.kucuk(text)) and not _AYNEN.search(text):
        return None
    cards, last = _kartlar(db), _son(db, conversation)
    aynen = _AYNEN.search(text)
    said = text[:aynen.start()] if aynen else text
    words = anlama.kelimeler(said)
    noun = [i for i, (w, _, _, _) in enumerate(words) if _ad(w) and not _tamlama(words, i)]
    if last:
        options = json.loads(last['adaylar'])
        act = takvim_sohbet.cevap(db, last, text, options, conversation) if options and options[0]['run'].startswith('takvim:') \
            else _cevap(db, last, text, said, aynen, cards, words, noun, conversation)
        if act:
            return act
    hits, spans = _adi(words, cards)
    act = None if aynen else takvim_sohbet.oku(db, text, words, noun, conversation, bool(hits or cards and noun and all(_niteleyen(words, i) for i in noun)))  # K7
    if act or not cards:
        return act
    if hits and not noun and (_isin_adi(db, text, conversation) or len(spans) < 2 and not platform_metni.platformlar(said)):
        return None  # "paylaşım" denmedi: aynı adla bir iş de var ya da haberin yalnız bir kelimesi geçiyor
    if not hits and not noun:  # "Threads'i çıkar": gösterilmiş bir iş metni yoksa, o yeri taşıyan bekleyen karta
        op, places = _istek(said, [], False)
        found = [c for c in cards if set(places) & set(c['platforms'])] \
            if op == 'çıkar' and any(_at(w) for w, _, _, _ in words) and not _metin_bekliyor(db, places, conversation) else []
        act = {'kind': KART, 'yerler': places, 'note': str(message).strip(), 'aynen': '', 'conversation': conversation, 'message': text}
        return None if not found else {**act, 'op': op, 'kart': found[0]} if len(found) == 1 else {**act, 'op': 'hangisi', 'istek': op, 'kartlar': found}
    if not hits:
        if not noun or not all(_niteleyen(words, i) for i in noun):
            return _yok(cards, words, noun, conversation)
        if _isin_bicimi(db, words, noun, conversation):
            return None
        near = [p for i in noun if i for p in [platform_metni._ad(words[i - 1][0])] if p]  # "X paylaşımını sil"
        hits = [c for c in cards if set(near) & set(c['platforms'])] if near else cards
        if not hits:
            return None
    kalan = _kalan(said, words, spans | set(noun))
    op, places = _istek(kalan, [p for c in hits for p in c['platforms']], False)
    if aynen:
        op, places = 'düzelt', platform_metni.platformlar(said)
    if op in ('', 'sor', 'geri', 'yalnız mı') or op == 'düzelt' and not aynen and anlama.soylendi(
            db, 'revise', said, [{'title': 'paylaşım gönderi ' + c['title'], 'goal': ''} for c in hits]) is not True:
        return None
    if op in ('çıkar', 'yalnız') or op == 'düzelt' and places:
        hits = [c for c in hits if set(places) & set(c['platforms'])] or hits
    act = {'kind': KART, 'op': op, 'yerler': places, 'note': str(message).strip(), 'aynen': aynen.group(1).strip(' "“”') if aynen else '',
           'conversation': conversation, 'message': text}
    if len(hits) > 1:
        return {**act, 'op': 'hangisi', 'istek': op, 'kartlar': hits}
    return {**act, 'kart': hits[0]}


def yalin(db, message, conversation='meczup'):
    """Bekleyen iş yokken yalın "paylaş": kastedilen kart olabilir; gösterir, yayına vermez."""
    cards = _kartlar(db)
    if not cards or not platform_metni.paylas_mi(message):
        return None
    act = {'kind': KART, 'yerler': [], 'note': str(message).strip(), 'aynen': '', 'conversation': conversation, 'message': str(message)}
    return {**act, 'op': 'paylaş', 'kart': cards[0]} if len(cards) == 1 else {**act, 'op': 'hangisi', 'istek': 'paylaş', 'kartlar': cards}


def _kalan(said, words, atla):
    out, at = [], 0
    for i, (_, _, start, end) in enumerate(words):
        if i in atla:
            out.append(said[at:start])
            at = end
    return ' '.join(''.join([*out, said[at:]]).split())


def _tamlama(words, i):
    """"paylaşım takvimini", "kart oyununu": söz karta değil, ardından gelen ada."""
    after = words[i + 1][0] if i + 1 < len(words) else ''
    return words[i][0] in ('paylaşım', 'paylasim', 'gönderi', 'gonderi', 'post', 'tweet', 'kart') and not platform_metni._ad(after) and not _ad(after) \
        and bool(re.fullmatch(r'\w{3,}[ıiuü]n?[ıiuüae]?\w{0,3}', after)) and not any(anlama.ayni(after, k) for k in ('metin', 'yazı', 'hal'))


def _niteleyen(words, i):
    """"bekleyen paylaşımı", "X paylaşımını", "paylaşımı" → belli bir haber adı söylenmemiş."""
    if not i:
        return True
    w = words[i - 1][0]
    return w in _NITELIK or w in _DOLU or bool(platform_metni._ad(w)) or bool(_ad(w))


def _yok(cards, words, noun, conversation):
    """"balina paylaşımını reddet": öyle bir kart yok. Karar sözüyse söyler; değilse söz karta değildir."""
    i = next((i for i in noun if not _niteleyen(words, i)), None)
    rest = [w for n, (w, _, _, _) in enumerate(words) if n not in noun and n != i - 1] if i else []
    if i is None or words[i][0].startswith('kart') or not re.search(r'[ıiuüae]n?[ıiuü]?$|[dt][ae]n?$', words[i][0]) or not rest or not all(
            platform_metni._ad(w) or w in _DOLU or _at(w) or _red(w) or _onay(w) or anlama._yayin(w) == 'emir' for w in rest) \
            or not any(_at(w) or _red(w) or _onay(w) for w in rest):
        return None
    return {'kind': KART, 'op': 'yok', 'ad': words[i - 1][0], 'kartlar': cards, 'conversation': conversation, 'message': ''}


def _metin_bekliyor(db, places, conversation):
    return any(row['metin'] and p in places for item in anlama.isler(db, conversation) if item['bekliyor']
               for p, row in platform_metni.oku(db, item['run'], item['round']).items())


def _isin_adi(db, text, conversation):
    import meczup_intent
    return bool(anlama.an(text, anlama.isler(db, conversation))['bulunan'] or anlama.adiyla(db, text, meczup_intent.works_for(db))['eserler'])


def _isin_bicimi(db, words, noun, conversation):
    """"gönderiyi kısalt": bekleyen iş kendisi bir gönderiyse söz onadır. "Kart" her zaman paylaşım kartıdır."""
    said = [words[i][0] for i in noun]
    if any(w.startswith('kart') for w in said):
        return False
    return any(anlama.ayni(w, k) for item in anlama.isler(db, conversation) if item['bekliyor']
               for k, _, _, _ in anlama.kelimeler(f"{item['title']} {item['goal']}") for w in said)


def _cevap(db, last, text, said, aynen, cards, words, noun, conversation):
    """Kart az önce gösterildi ya da hangisi olduğu soruldu: hemen ardından gelen söz."""
    options = json.loads(last['adaylar'])
    act = {'kind': KART, 'yerler': [], 'note': text, 'aynen': '', 'conversation': conversation, 'message': text, 'kayit': last}
    low = anlama.kucuk(text).strip()
    if last['kind'] == 'hangisi':
        if anlama._HAYIR.fullmatch(low) or anlama._VAZGEC.match(low):
            return {**act, 'op': 'bırak'}
        one = anlama._sec(text, options)
        card = next((c for c in cards if one and c['id'] == one['run']), None)
        if not card:
            return None
        again = oku_istek(last['message'], card)
        return {**act, **again, 'note': last['message'], 'message': last['message'], 'kart': card}
    shown = options[0]
    card = next((c for c in cards if c['id'] == shown['run']), None)
    hits, spans = _adi(words, cards)
    if hits and not (card and card['id'] in [c['id'] for c in hits]):
        return None  # başka bir haberin kartı anılıyor
    if noun and not hits and not all(_niteleyen(words, i) for i in noun):
        return None
    kalan = _kalan(said, words, spans | set(noun))
    if chain_keeper._UNDO.search(low) and len(words) <= 6 and shown.get('cikan'):
        return {**act, 'op': 'geri', 'id': shown['run'], 'idler': shown['cikan']}
    if not card or not shown.get('metinler'):
        return None
    act['kart'] = card
    if aynen:
        return {**act, 'op': 'düzelt', 'yerler': platform_metni.platformlar(said), 'aynen': aynen.group(1).strip(' "“”')}
    if platform_metni.paylas_mi(kalan) or anlama._evet_mi(anlama.kucuk(kalan).strip(), 'share', [shown]):
        if shown.get('yalniz'):
            return {**act, 'op': 'yalnız', 'yerler': shown['yalniz'], 'metinler': shown['metinler']}
        return {**act, 'op': 'onay', 'metinler': shown['metinler']}
    op, places = _istek(kalan, card['platforms'], True, bool(noun or hits))
    if anlama._HAYIR.fullmatch(low) or anlama._VAZGEC.match(low):
        return {**act, 'op': 'bırak'}
    if op in ('reddet', 'çıkar', 'göster', 'zaman', 'yalnız mı'):
        return {**act, 'op': op, 'yerler': places}
    if op == 'paylaş':
        return {**act, 'op': 'onay', 'metinler': shown['metinler']}
    if op == 'yalnız':
        return {**act, 'op': 'yalnız', 'yerler': places, 'metinler': shown['metinler']}
    if op == 'sor':
        return {**act, 'op': 'sor'}
    if op == 'düzelt':
        item = {'title': card['title'], 'goal': ''}
        if not hits and (anlama.an(text, [item])['bilinmeyen'] or _isin_adi(db, text, conversation)):
            return None  # "balık pazarı yazısını düzelt": başka bir iş
        if not places and not noun and not re.search(r'emoji|etiket|hashtag', low) \
                and anlama.soylendi(db, 'revise', anlama._HAYIR_BASI.sub('', text), [item]) is not True:
            return None  # "listeye ekmek ekle", "bugün daha iyi hissediyorum"
        return {**act, 'op': 'düzelt', 'yerler': places}
    absent = [p for p in platform_metni.platformlar(kalan) if p not in card['platforms']]
    if absent and re.search(r'\b(?:yaz|ekle|koy|paylaş|gönder|gitsin|olsun)\b', low):
        return {**act, 'op': 'düzelt', 'yerler': absent}  # "Facebook'a da yaz": bu kartta öyle bir yer yok
    return None


def oku_istek(message, card):
    """"Hangisi?" sorusundan önce söylenen söz, seçilen kart için."""
    aynen = _AYNEN.search(message)
    said = message[:aynen.start()] if aynen else message
    words = anlama.kelimeler(said)
    op, places = _istek(_kalan(said, words, {i for i, w in enumerate(words) if _ad(w[0])}), card['platforms'], False)
    return {'op': 'düzelt' if aynen else op or 'göster', 'yerler': platform_metni.platformlar(said) if aynen else places,
            'aynen': aynen.group(1).strip(' "“”') if aynen else ''}


# ------------------------------------------------------------------ yapılması

def _liste(names):
    names = list(dict.fromkeys(names))
    return ', '.join(names[:-1]) + ' ve ' + names[-1] if len(names) > 1 else (names[0] if names else '')


def _zaman(value):
    """Kartın ileri bir yayın zamanı varsa: "31 Aralık 09:00"."""
    from oda_verisi import AYLAR
    try:
        when = datetime.fromisoformat(str(value)).astimezone()
    except ValueError:
        return ''
    if when <= datetime.now().astimezone():
        return ''  # vakti geçmiş: onaylanınca hemen çıkar
    return f'{when.day} {AYLAR[when.month - 1]} {when:%H:%M}'


def _yaz(db, act, kind, options):
    if act.get('kayit'):
        db.execute("UPDATE anlama_kaydi SET state='cevaplandı' WHERE id=?", (act['kayit']['id'],))
    anlama._kayit(db, act['conversation'], kind, act.get('message', ''), adaylar=options, run=KART, state='soruldu')


def _secenek(card, **more):
    return {'run': card['id'], 'work': '', 'title': card['title'], 'goal': '', 'etiket': card['etiket'], **more}


def _goster(db, act, card_id, bas='', cikan=()):
    """Kartın yayına gidecek son metinleri ve sorusu; evet yalnız bunların hemen ardından sayılır."""
    card = next(c for c in _kartlar(db) if c['id'] == card_id)
    lines = [(bas + ' ' if bas else '') + f"“{card['etiket']}” paylaşımı:"]
    lines += [f"**{p['platform']}**" + (f" · {p['bicim_etiketi']}" if p['bicim_etiketi'] else '') + f"\n{p['body']}" for p in card['posts']]
    changed = db.execute(f"SELECT 1 FROM character_posts WHERE {yer_secimi.ANAHTAR}=? AND state='rejected'", (card_id,)).fetchone()
    notes = [card['why']] if card['why'] and not bas and not changed else []  # yer çıkınca seçimin nedeni eskir
    if card['gone']:
        notes.append(f"{_liste(card['gone'])} güvendiğin türden, kendiliğinden gitti.")
    if card['sensitivity'] != 'normal' and card['owner_reason']:
        notes.append(f"Sana sormamın nedeni: {card['owner_reason'].rstrip('.')}.")
    media = [p['platform'] for p in card['posts'] if p['media_asset_id']]
    if media:
        notes.append(f"{_liste(media)} gönderisinin görseli Bugün’deki kartta.")
    if _zaman(card['scheduled_for']):
        notes.append(f"Yayın zamanı: {_zaman(card['scheduled_for'])}.")
    if notes:
        lines.append(' '.join(notes))
    _yaz(db, act, 'share', [_secenek(card, metinler={p['id']: p['body'] for p in card['posts']}, cikan=list(cikan))])
    return '\n\n'.join([*lines, platform_metni.SORU])


def uygula(database, act, *, decide_post, model_call=None, root=None):
    """Eylemi yapar, Meczup'un cevabını döner. Modele, veritabanı kilidi tutulmadan sorulur."""
    try:
        with database() as db:
            return _uygula(db, act, dict(decide_post=decide_post, model_call=model_call, root=root))
    except ValueError as exc:
        return 'Olmadı: ' + str(exc)[:300]


def _uygula(db, act, arac):
    op = act['op']
    if op.startswith('takvim:'):
        return takvim_sohbet.uygula(db, act, arac)
    if op in ('hangisi', 'yok'):
        names = [f"“{c['etiket']}” ({', '.join(c['platforms'])})" for c in act['kartlar'][:anlama.COK]]
        if op == 'hangisi':
            act = {**act, 'message': act['note']}
        _yaz(db, act, 'hangisi', [_secenek(c) for c in act['kartlar'][:anlama.COK]]) if op == 'hangisi' else None
        if op == 'yok':
            return f"“{act['ad']}” diye bekleyen bir paylaşım bulamadım, bir şeye dokunmadım. Bekleyenler: {'; '.join(names)}."
        head = f"{len(act['kartlar'])} paylaşım takvimde: " if act['istek'].startswith('takvim:') else f"{len(act['kartlar'])} paylaşım onay bekliyor: " if act['istek'] == 'göster' else 'Hangi paylaşım: '
        return head + ', '.join(names[:-1]) + (' ve ' if act['istek'] == 'göster' else ' mı, yoksa ') + names[-1] + (
            '. Hangisini göstereyim?' if act['istek'] == 'göster' else ' mı?')
    if op == 'bırak':
        db.execute("UPDATE anlama_kaydi SET state='bırakıldı' WHERE id=?", (act['kayit']['id'],))
        return 'Tamam, dokunmadım; paylaşım Bugün’de bekliyor.'
    if op == 'geri':
        out = yer_secimi.karar(db, {'id': act['idler'][0], 'decision': 'geri', 'cikar': act['idler']}, **arac)
        if not out['posts']:
            return (f"{_liste(out['cikmis'])} gönderisi çıkmıştı; onu platformdan kaldırmak sende." if out['cikmis']
                    else 'Geri alınacak bir şey bulamadım.')
        note = f" {_liste(out['cikmis'])} gönderisi çıkmıştı; onu platformdan kaldırmak sende." if out['cikmis'] else ''
        return _goster(db, act, act['id'], f"{_liste(out['posts'])} geri geldi.{note}")
    card = act['kart']
    posts = {p['platform']: p for p in card['posts']}
    if op == 'sor':
        anlama.yeniden_sor(db, act['kayit'])
        return 'Paylaşayım mı? “Evet” demen yeter; istemezsen dokunmam.'
    if op == 'yalnız mı':
        only = [p for p in act['yerler'] if p in posts]
        rest = [p for p in posts if p not in only]
        if only and rest and act.get('kayit'):
            _yaz(db, act, 'share', [{**json.loads(act['kayit']['adaylar'])[0], 'yalniz': only}])
            return f"Yalnız {_liste(only)} {anlama._mi(only[-1])} gitsin? “Evet” dersen {_liste(rest)} bu paylaşımdan çıkar, {_liste(only)} metni gösterdiğim gibi gider."
        op = 'göster'
    if op == 'reddet' or op == 'çıkar' and set(posts) <= set(act['yerler']):
        ids = [p['id'] for p in card['posts']]
        neden = re.split(r'[,;:.!]|\bçünkü\b', act['note'], maxsplit=1)  # nedeni söylendiyse ondan öğrenir
        neden = neden[1].strip() if len(neden) > 1 and _RET_NEDENI.search(anlama.kucuk(neden[1])) else ''
        yer_secimi.karar(db, {'id': ids[0], 'decision': 'reject', 'note': (neden or act['note'])[:1000], 'komut': not neden}, **arac)
        _yaz(db, act, 'geri', [_secenek(card, cikan=ids)])
        return f"“{card['etiket']}” paylaşımını reddettim; hiçbir yere gitmeyecek. İstersen “geri al” de."
    if op == 'çıkar' or op == 'yalnız':
        out = [p for p in posts if (p in act['yerler']) == (op == 'çıkar')]
        absent = [p for p in act['yerler'] if p not in posts]
        if op == 'yalnız' and len(absent) == len(act['yerler']) or op == 'çıkar' and not out:
            return _goster(db, act, card['id'], f"Bu paylaşımda {_liste(absent)} yok; bir şeyi değiştirmedim.")
        ids = [posts[p]['id'] for p in out]
        same = op == 'yalnız' and act.get('metinler') == {p['id']: p['body'] for p in card['posts']}
        if ids:
            yer_secimi.karar(db, {'id': card['posts'][0]['id'], 'decision': 'cikar', 'cikar': ids}, **arac)
        if same:  # metinleri az önce gördü ve "yalnız X'e gitsin" dedi
            card = next(c for c in _kartlar(db) if c['id'] == card['id'])
            return _onayla(db, {**act, 'kart': card, 'metinler': {p['id']: p['body'] for p in card['posts']}}, arac, ids)
        return _goster(db, act, card['id'], f"{_liste(out)} bu paylaşımdan çıkarıldı." if out else '', ids)
    if op == 'düzelt':
        return _duzelt(db, act, card, posts, arac)
    if op == 'onay':
        if act['metinler'] != {p['id']: p['body'] for p in card['posts']}:
            return _goster(db, act, card['id'], 'Gösterdiğimden beri değişti, son hâline bir daha bak.')
        return _onayla(db, act, arac)
    if op == 'zaman':
        import yayin_vakti  # K2
        when, ask, _ = yayin_vakti.oku(act['message'], card['title'])
        if not when:
            return _goster(db, act, card['id'], ask or 'Yayın saatini anlamadım; “yarın akşam 8’de” gibi söyle.')
        db.executemany('UPDATE character_posts SET scheduled_for=? WHERE id=?', [
            (when.astimezone(timezone.utc).isoformat(timespec='microseconds'), p['id']) for p in card['posts']])
        return _goster(db, act, card['id'], 'Saatini not ettim.')
    return _goster(db, act, card['id'])  # 'göster' ve henüz gösterilmemiş karta "paylaş"


def _onayla(db, act, arac, cikan=()):
    card = act['kart']
    yer_secimi.karar(db, {'id': card['posts'][0]['id'], 'decision': 'approve', 'texts': act['metinler']}, **arac)
    _yaz(db, act, 'geri', [_secenek(card, cikan=[*act['metinler'], *cikan])])
    when = _zaman(card['scheduled_for'])
    elle = [r[0] for r in db.execute("SELECT p.platform FROM character_posts p JOIN publication b ON b.id=p.publication_id WHERE b.mode='manual' AND p.id IN ("
                                     + ','.join('?' * len(act['metinler'])) + ')', tuple(act['metinler']))]
    own = [p for p in card['platforms'] if p not in elle]
    line = f"“{card['etiket']}” paylaşımını onayladım."
    if own:
        line += f" {_liste(own)} " + (f'{when} için takvimde.' if when else 'birazdan yayına çıkar.')
    if elle:
        line += f" {_liste(elle)} için kendiliğinden yayın yolu yok; takvimde seni bekliyor."
    return line + ' Çıkmadan vazgeçersen “geri al” de.'


def _duzelt(db, act, card, posts, arac):
    absent = [p for p in act['yerler'] if p not in posts]
    places = [p for p in act['yerler'] if p in posts]
    if absent and not places:
        return _goster(db, act, card['id'], f"Bu paylaşımda {_liste(absent)} yok; bir şeyi değiştirmedim.")
    data = {'id': card['posts'][0]['id'], 'decision': 'revise', 'note': act['note'][:1000], 'yerler': places}
    if act['aynen']:
        places = places or list(posts)
        if len(places) > 1:
            return _goster(db, act, card['id'], f"Bu metin hangisi için: {_liste(places)}? “X’inki şöyle olsun: …” gibi söyle; şimdilik dokunmadım.")
        data = {**data, 'yerler': places, 'texts': {posts[places[0]]['id']: yayin_plani.body_for(places[0], '', act['aynen'])}}
        arac = {**arac, 'model_call': None}
    out = yer_secimi.karar(db, data, **arac)
    done = bool(act['aynen']) or out.get('rewritten')
    return _goster(db, act, card['id'], 'Düzelttim.' if done else 'Notunu aldım ama metni şimdi yeniden yazamadım; eskisi duruyor.')
