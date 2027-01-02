"""B8'in görsel kısmı ve C8 (ADR-046) · Ressam çizer: kapak, afiş, paylaşım kartı → JPEG (önce kotasız).

Sıra (sahip, 22 Aralık 2026): **kendi kütüphanesi → açık arşiv → üç boyutlu çizim → en son model.** Sahne, basit üç boyutlu
parçaların listesidir. Birkaç başlangıç sahnesi buradadır (refleks); bilinmeyen konu için model bir kez sahne tarif eder, tarif
``cizim_sahne``'de kalır, benzer işte yeniden sorulmaz. Açık arşivden yalnız CC0 / kamu malı görsel, yalnız sanat dışı işe girer;
kaynağı ``asset_rights``'a yazılır.

Çizim açık ekranda yapılır (``web/cizim.js``): burada bir istek kuyruğu vardır, ekran isteği alır, JPEG'i geri yollar. Ekran
kapalıysa iş "Ekran açılınca çizerim" diye bekler ve ekran açılınca kendiliğinden sürer. Serinin (Ses ve Yankı, İz ve Gölge) ve
kitabın görseli buraya girmez; onlar kendi süreciyle yürür.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import threading
import time

import anlama
import work_context
import workspace_tools as studio

EKRAN = 'Ekran açılınca çizerim'  # ``stopped_runs`` bu nedeni vazgeçmeden bekletir
EN_COK_BAYT = 2 * 1024 * 1024     # kapak.LIMIT ile aynı: YouTube küçük resim sınırı
PARCA = 160
DENEME = 3
MODEL = None                      # atölye başlarken kurar: (istem) → metin ya da ''
_EKRAN_GORULDU = 0.0

# ------------------------------------------------------------------ ne isteniyor

_NESNE = re.compile(r'(?:kapa[kğ]|afiş|poster|görsel|illüstrasyon|pankart|banner|resim|resm|çizim|davetiye|kartpostal)[a-zçğıöşü]*')
_FIIL = re.compile(r'(?:tasarla|çiz|hazırla|yap|oluştur|üret|resmet)(?:y?[ıiuü]n(?:[ıiuü]z)?|s[ae]n[ae]|[ıiuü]?ver)?')
_ARA_SOZ = frozenset('bir güzel yeni sade hoş kısa küçük büyük lütfen hemen bana bize yeniden baştan'.split())
# Bunlar üç boyutlu parçayla yapılamaz ya da başka bir ustalıktır; eski yoluyla yürür.
_BASKA = re.compile(r'\b(?:yağlı ?boya|sulu ?boya|kara ?kalem|foto\w*|gerçekçi\w*|portre\w*|karikatür\w*|logo\w*|amblem\w*|maskot\w*|animasyon\w*|video\w*|klip\w*|klib\w*|film\w*|'
                    r'flow|sahne\w*|metn\w*|metin\w*|fik[ir]\w*|öneri\w*|liste\w*|takvim\w*|plan\w*|brief\w*|tarifi|istem\w*|satıl\w*|sat|baskı\w*|mağaza\w*|siluet\w*|arka kapa\w*)\b')
_STIL = re.compile(r'\b(?:başlı[kğ]\w*|üst\w*|alt\w*|ren[kg]\w*|zemin\w*|arka ?plan\w*|olsun|olmasın|dikey|yatay|kare)\b')
_ORAN = ((r'story|hikâye(?:ye| için)|hikaye(?:ye| için)|reels', (1080, 1920)), (r'dikey', (1080, 1350)), (r'kare\b|podcast|albüm|instagram|plak', (1080, 1080)),
         (r'yatay|youtube|video', (1280, 720)), (r'kitap kapa|e-?kitap|dergi', (1200, 1800)))
_SANAT = re.compile(r'\b(?:siir\w*|sarki\w*|album\w*|beste\w*|gufte\w*|roman\w*|oyku\w*|hikaye kitab\w*|sergi\w*|tablo\w*|turku\w*|konser\w*|meczup\w*)\b')


def istek(goal):
    """İş, bir resim çizdirmek mi ("zeytinyağı markası için kapak tasarla")? {'tur', 'konu'} ya da None. Emrin nesnesi görselin kendisi
    olmalı; yanında başka bir iş istenmişse ("… ve tanıtım yazısı yaz") çizim o işin yalnız parçasıdır, buraya girmez."""
    low = anlama.kucuk(goal)
    if len(low) > 300 or _BASKA.search(re.sub(r'[“"][^”"]*[”"]', ' ', low).replace('youtube videosu', '').replace('küçük resmi', 'resmi')):
        return None
    found = None
    for part in anlama._parcala(goal):
        words = [w[0] for w in part]
        at = next((i for i, w in enumerate(words) if _FIIL.fullmatch(w)), None)
        back = [w for w in words[:at] if w not in _ARA_SOZ] if at is not None else []
        if back and _NESNE.fullmatch(back[-1]) and not found:
            found = back
        elif anlama.emir(part) == 'kesin' and not _STIL.search(' '.join(words)):
            return None
    if not found:
        return None
    noun = found[-1]
    name = 'kapak' if noun.startswith('kapa') else 'davetiye' if noun.startswith('davet') else 'görsel' if re.match('görsel|res|çiz|illü', noun) else noun if noun in ('poster', 'pankart', 'banner', 'kartpostal') else 'afiş'
    return {'tur': name, 'konu': konu(goal)}


_KONU_DEGIL = re.compile(r'(?:kapa[kğ]|afiş|poster|görsel|illüstrasyon|pankart|banner|resim|resm|çizim|davetiye|kartpostal|başlı[kğ]|tema|konu|marka|için|adlı|olan|youtube|instagram|video|story|reels)\w*'
                         r'|dikey|yatay|kare|tasarım\w*|' + _FIIL.pattern)


def konu(text):
    """Çizilecek şeyin sözleri: biçim, renk, emir ve ekler dışında kalanlar."""
    text = re.sub(r'(?:başlığı|üstüne|üzerine|altına)\s*[“"][^”"]*[”"]', ' ', str(text))
    return [w for w in anlama._konu(text) if not _KONU_DEGIL.fullmatch(w) and w not in _RENK and w not in _ARA_SOZ][:6]


def baslik(goal, title=''):
    """Üstüne basılacak yazı: sahibin tırnak içinde söylediği; yoksa işin konusu, kendi yazdığı sözlerle; o da yoksa eserin adı."""
    said = re.search(r'[“"]([^”"]{1,80})[”"]', str(goal))
    if said:
        return said.group(1).strip()
    m = re.match(r'\s*(.{3,60}?)\s+(?:için|üzerine|hakkında|konulu|temalı|adlı)\b', str(goal), re.I)
    text = m.group(1) if m else ''
    if not text:
        words = [w for w, _, _, _ in anlama.kelimeler(goal)]
        at = next((i for i, w in enumerate(words) if _NESNE.fullmatch(w)), 0)
        text = ' '.join(re.findall(r"[\w’']+", str(goal))[:at]) if at and konu(' '.join(words[:at])) else anlama.etiket(title)
    text = re.sub(r'^(?:bana|bize|bir|yeni|lütfen)\s+', '', text.strip(' ,.'), flags=re.I)
    if re.match(r'(?:bu|şu)\b', text, re.I):
        text = anlama.etiket(title)
    first = {'i': 'İ', 'ı': 'I'}.get(text[:1], text[:1].upper())
    return (first + text[1:])[:70]


def benim(db, goal, work=''):
    """Bu işi Ressam kendi eliyle mi çizer? Seri, kitap ve metni korunan eser kendi süreciyle yürür."""
    want = istek(goal)
    if not want or not want['konu'] and not (work and konu(studio.work_row(db, work)['title'])):
        return None  # "kapak hazırla": neyin kapağı belli değilse ajan sorar
    if work:
        import autonomy_policy
        import sanat
        if sanat.seri(db, work) != sanat.GENEL or autonomy_policy.text_protected(db, work):
            return None
    return want


def plan(db, goal, work=''):
    """Meczup'un planı (0 token): Görsel ve Kurgu odası, Ressam."""
    if not work:  # adıyla ya da sohbetin gidişiyle anılan eser serininse işi kendi süreci yapar
        import meczup_routing
        try:
            work = meczup_routing.choose_work(db, goal).get('work') or ''
        except (ValueError, KeyError):
            work = ''
    return benim(db, goal, work) and {'rooms': ['Kurgu'], 'reasons': {'Kurgu': 'çizim; Ressam kendi eliyle yapar'}, 'agents': {'Kurgu': 'Ressam'},
                                      'notes': {}, 'waits': {}, 'skipped': [], 'summary': '', 'model': '', 'model_label': 'Ressam’ın kendi çizimi', 'reused': False}


# ------------------------------------------------------------------ renk

_RENK = {'mavi': '#2f6f9f', 'lacivert': '#1d2f57', 'turkuaz': '#2a9d8f', 'yeşil': '#4d7c4a', 'sarı': '#d9a521', 'turuncu': '#d4752c',
         'kırmızı': '#b23a34', 'bordo': '#6e2233', 'pembe': '#cf7f98', 'mor': '#6b4a86', 'kahverengi': '#6b4630', 'bej': '#cdb894', 'krem': '#e6dcc3', 'gri': '#7a828a',
         'siyah': '#20232a', 'beyaz': '#eceae4'}
_PALET = ('turkuaz', 'turuncu', 'mavi', 'yeşil', 'kırmızı', 'mor', 'sarı')


def _hex(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def _karis(a, b, share):
    return '#' + ''.join(f'{round(x + (y - x) * share):02x}' for x, y in zip(_hex(a), _hex(b)))


def palet(ana, *, koyu=False):
    """Tek renkten bütün kare: zemin, yer, vurgu ve yazı. ``koyu``: koyu zemin, açık yazı."""
    lum = sum(c * k for c, k in zip(_hex(ana), (.299, .587, .114)))
    koyu = koyu or lum < 70
    if koyu:
        base = ana if lum < 70 else _karis(ana, '#101418', .62)
        return {'ust': _karis(base, '#0c0f14', .45), 'alt': _karis(base, '#ffffff', .10), 'yer': _karis(base, '#000000', .25), 'vurgu': '#e8c07a' if lum < 70 else _karis(ana, '#ffffff', .35), 'yazi': '#f6f2ea'}
    return {'ust': _karis(ana, '#ffffff', .86), 'alt': _karis(ana, '#ffffff', .62), 'yer': _karis(ana, '#ffffff', .52), 'vurgu': ana, 'yazi': _karis(ana, '#101418', .78)}


_ISTEMEZ = re.compile(r'(?:kullanma|olmasın|olmaz|istemiyorum|istemem|sevmiyorum|koyma|değil|yerine)\w*')


def _renkler(text):
    """Sözün istediği renk ve istemediği renkler: "kırmızı yerine mavi olsun" → ('#…mavi', {'kırmızı'})."""
    want, no, last = '', set(), ''
    for w, _, _, _ in anlama.kelimeler(re.sub(r'[“"][^”"]*[”"]', ' ', str(text or ''))):
        name = next((x for x in (w, re.sub(r'(?:y?[ıi]|ya|ye|l[ıi])$', '', w)) if x in _RENK), '')
        if name:
            want, last = want or name, name
        elif last and _ISTEMEZ.fullmatch(w):
            no.add(last)
            want, last = '' if want == last else want, ''
    return _RENK.get(want, ''), no


def _renk(text):
    low = anlama.kucuk(text)
    return _renkler(text)[0] or (_RENK['turuncu'] if re.search(r'\bsıcak (?:bir )?(?:renk|ton|olsun)|(?:reng|renk|ton)\w* (?:daha )?sıcak', low) else _RENK['mavi'] if re.search(r'\bsoğuk (?:bir )?(?:renk|ton|olsun)|(?:reng|renk|ton)\w* (?:daha )?soğuk', low)
                                 else _RENK['lacivert'] if re.search(r'\b(?:daha koyu|koyu (?:renk|olsun|zemin))', low) else '')


def _ana_renk(seed, yasak=()):
    left = [n for n in _PALET if n not in yasak] or ['gri']
    return _RENK[left[seed % len(left)]]


def _ogrenilen_renk(db, work):
    """Defterindeki dersler ve eserin kararları çizimde de geçerlidir ("bundan sonra görsellerde kırmızı kullanma")."""
    import defterler
    want, no = '', set()
    for key, rows in defterler.okut(db, work, 'Kurgu', 'Ressam').items():
        for row in rows if key != 'kural' and isinstance(rows, list) else ():
            one, never = _renkler(re.sub(r'\([^)]*\)\s*$', '', str(row)))
            want, no = want or one, no | never
    return '' if want in {_RENK[n] for n in no} else want, no


# ------------------------------------------------------------------ sahneler: üç boyutlu parçalar

def _p(s, renk, k=(0, 0, 0), **ek):
    return {'s': s, 'renk': renk, 'k': [round(v, 3) for v in k], **ek}


def _dal(x, y, yon=1):
    """Yapraklı, meyveli dal."""
    out = [_p('tup', '#6a5636', n=[[x, y, .3], [x + .7 * yon, y + .25, .35], [x + 1.5 * yon, y + .2, .3], [x + 2.1 * yon, y - .1, .3]], r=.035)]
    for i in range(9):
        t = i / 8
        px, py = x + 2.0 * yon * t, y + .28 * math.sin(math.pi * min(1, t * 1.1))
        out.append(_p('yaprak', '#7d8a4e' if i % 2 else '#66763d', (px, py + (.17 if i % 2 else -.17), .33), b=[.52, .14], d=[0, 0, (38 if i % 2 else -42) * yon]))
    return out + [_p('kure', c, (x + dx * yon, y + dy, .5), r=.13, parlak=.55) for dx, dy, c in ((.45, -.05, '#4b5a25'), (1.0, .06, '#2f3420'), (1.45, -.08, '#59692d'))]


def _zeytin():
    sise = [[0, 0], [.52, 0], [.56, .08], [.56, 1.5], [.5, 1.78], [.2, 2.1], [.17, 2.65], [.22, 2.68], [.22, 2.78], [0, 2.78]]
    return [_p('torna', '#8f8a24', n=sise, parlak=.85, saydam=.82), _p('torna', '#c0a92c', n=[[0, .06], [.47, .06], [.47, 1.35], [0, 1.35]], parlak=.4), _p('silindir', '#5b4630', (0, 2.88, 0), r1=.17, r2=.17, h=.24),
            _p('kutu', '#f2ead6', (0, .82, .53), b=[.66, .72, .12]), _p('kutu', 'vurgu', (0, .98, .6), b=[.44, .06, .02]), *_dal(.62, .5), *[_p('kure', c, (x, .16, z), r=.16, parlak=.55) for x, z, c in ((-.95, .5, '#4b5a25'), (-1.25, .15, '#2f3420'), (-.8, .95, '#6b7a34'))]]


def _fincan(sivi='#3a2115'):
    buhar = [_p('tup', '#ffffff', n=[[x, 1.25, 0], [x + .13, 1.6, 0], [x - .1, 1.95, 0], [x + .08, 2.4, 0]], r=.03, saydam=.35) for x in (-.22, .05, .3)]
    return [_p('torna', '#f4efe6', n=[[0, .1], [.35, .1], [.42, .16], [.72, .62], [.82, 1.05], [.76, 1.05], [.66, .64], [.36, .24], [0, .22]], parlak=.5), _p('silindir', sivi, (0, .9, 0), r1=.73, r2=.7, h=.03, parlak=.7),
            _p('halka', '#f4efe6', (.9, .66, 0), r=.25, kalin=.065, parlak=.5), _p('torna', '#f4efe6', n=[[0, 0], [.7, 0], [1.25, .14], [1.22, .18], [.68, .07], [0, .07]], parlak=.5), _p('halka', 'vurgu', (0, .15, 0), r=1.2, kalin=.02, d=[90, 0, 0]), *buhar]


def _agac(x=0, z=0, o=1.0, renk='#5c7f45'):
    return [_p('silindir', '#6b4d35', (x, .55 * o, z), r1=.09 * o, r2=.15 * o, h=1.1 * o), *[_p('kure', renk if i % 2 else _karis(renk, '#ffffff', .12), (x + dx * o, dy * o, z + dz * o), r=r * o, kaba=1) for i, (dx, dy, dz, r) in enumerate(
        ((0, 1.65, 0, .62), (-.42, 1.4, .1, .45), (.44, 1.42, .05, .47), (.1, 2.05, -.05, .42)))]]


def _agaclar():
    return [*_agac(0, 0, 1.25), *_agac(-1.35, -.7, .85, '#6f9152'), *_agac(1.4, -.5, .95, '#4c6f3d'), *[_p('kure', '#86a765', (x, .08, z), r=.16) for x, z in ((-.7, .8), (.9, .9), (.2, 1.1))]]


def _dag():
    out = []
    for x, z, r, h in ((0, -.4, 1.5, 2.5), (-1.5, -1, 1.2, 1.8), (1.55, -.9, 1.3, 2.0)):
        out += [_p('silindir', '#6f7f8f', (x, h / 2, z), r1=0, r2=r, h=h, kenar=6), _p('silindir', '#f6f8fa', (x, h * .84 + .01, z), r1=0, r2=r * .34, h=h * .34, kenar=6)]
    return out + [_p('silindir', '#3f5f50', (x, .32, z), r1=0, r2=.2, h=.65, kenar=8) for x, z in ((-1.2, .8), (-.8, 1.05), (.9, .9), (1.3, .65), (.35, 1.15))]


def _deniz(fener=False):
    su = _p('su', '#2f7393', (0, .02, 3.5), b=[40, 13], parlak=.6)
    if fener:
        kule = [_p('silindir', '#f4f1ea' if i % 2 else '#b9463c', (.1, .55 + i * .42, 0), r1=.36 - i * .035, r2=.395 - i * .035, h=.42) for i in range(5)]
        return [su, _p('kure', '#7d7466', (.1, .02, 0), r=.9, o=[1.3, .42, 1]), *kule, _p('silindir', '#3a3f45', (.1, 2.5, 0), r1=.32, r2=.32, h=.06), _p('silindir', '#ffe9a8', (.1, 2.68, 0), r1=.17, r2=.17, h=.3, isik=1), _p('silindir', '#b9463c', (.1, 2.98, 0), r1=0, r2=.27, h=.3)]
    tekne = [_p('torna', '#a5532f', n=[[0, 0], [.35, .02], [.62, .3], [.66, .42], [.58, .42], [0, .3]], o=[1.7, 1, .62]), _p('silindir', '#6b4d35', (0, 1.35, 0), r1=.035, r2=.045, h=2.0), _p('ucgen', '#f7f3ea', n=[[.08, .6], [1.05, .65], [.08, 2.25]]), _p('ucgen', 'vurgu', n=[[-.08, .7], [-.75, .72], [-.08, 1.95]])]
    return [su, *tekne]


def _sehir():
    rnd = random.Random(7)
    out = []
    for i in range(11):
        x, z, h = -2 + i * .4 + rnd.uniform(-.05, .05), rnd.choice((-.7, -.1, .4)), rnd.uniform(.8, 2.7)
        out.append(_p('kutu', rnd.choice(('#8a97a3', '#a9b3bb', '#6f7d8a', 'vurgu')), (x, h / 2, z), b=[.34, h, .34]))
        out += [_p('kutu', '#fbe6b0', (x + dx, .3 + j * .32, z + .175), b=[.07, .1, .01], isik=.6) for j in range(int((h - .35) / .32)) for dx in (-.08, .08) if rnd.random() < .7]
    return out


def _ev():
    return [_p('kutu', '#f0e7d6', (0, .65, 0), b=[1.7, 1.3, 1.2]), _p('silindir', '#a8503a', (0, 1.72, 0), r1=0, r2=1.4, h=.85, kenar=4, d=[0, 45, 0]), _p('kutu', '#6b4630', (0, .42, .61), b=[.36, .84, .04]),
            *[_p('kutu', '#ffe6a6', (x, .8, .61), b=[.32, .32, .03], isik=.5) for x in (-.52, .52)], *_agac(-1.6, -.1, .8), *_agac(1.65, .2, .65)]


def _kitap():
    out, y = [], 0
    for i, (w, h, c) in enumerate(((1.9, .3, '#8c3b34'), (1.75, .24, 'vurgu'), (1.8, .34, '#2f4a63'), (1.55, .22, '#b98a2f'))):
        out += [_p('kutu', c, (0, y + h / 2, 0), b=[w, h, 1.25], d=[0, (-6, 9, -3, 14)[i], 0]), _p('kutu', '#f5efdf', (.03, y + h / 2, .03), b=[w - .08, h * .72, 1.25], d=[0, (-6, 9, -3, 14)[i], 0])]
        y += h
    return out + [_p('kutu', '#f7f2e6', (dx, y + .07, .05), b=[.76, .1, 1.05], d=[0, 0, dz]) for dx, dz in ((-.38, 4), (.38, -4))] + [_p('kutu', '#7a2f2a', (0, y + .02, .05), b=[1.62, .04, 1.12])]


def _cicek():
    out = [_p('torna', 'vurgu', n=[[0, 0], [.34, 0], [.5, .35], [.42, .8], [.26, 1.0], [.32, 1.12], [.27, 1.12], [0, .9]], parlak=.5)]
    for x, y, z, c in ((0, 2.25, 0, '#d9566b'), (-.55, 1.95, .1, '#f0b84a'), (.58, 2.0, .05, '#e98ba0'), (-.2, 1.7, .4, '#f3e9dc'), (.3, 1.62, .42, '#d9566b')):
        out += [_p('tup', '#5a7a45', n=[[x * .2, 1.05, z * .3], [x * .7, (y + 1) / 2, z * .7], [x, y, z]], r=.025), _p('kure', '#e5b53c', (x, y, z + .1), r=.09)]
        out += [_p('yaprak', c, (x + .17 * math.cos(a), y + .17 * math.sin(a), z + .05), b=[.3, .17], d=[0, 0, math.degrees(a)]) for a in (i * math.pi / 3 for i in range(6))]
    return out


def _kutu():
    return [_p('kutu', 'vurgu', (-.1, .6, 0), b=[1.4, 1.2, 1.2], d=[0, 18, 0]), _p('kutu', '#f5ead2', (-.1, .6, 0), b=[.2, 1.215, 1.215], d=[0, 18, 0]), _p('kutu', 'vurgu', (-.1, 1.28, 0), b=[1.52, .2, 1.32], d=[0, 18, 0]), _p('kutu', '#f5ead2', (-.1, 1.285, 0), b=[.21, .205, 1.33], d=[0, 18, 0]),
            _p('halka', '#f5ead2', (-.33, 1.58, 0), r=.2, kalin=.05, d=[0, 18, 28]), _p('halka', '#f5ead2', (.13, 1.58, 0), r=.2, kalin=.05, d=[0, 18, -28]), _p('kutu', '#c9a26a', (1.15, .35, .5), b=[.7, .7, .7], d=[0, -20, 0]), _p('kutu', '#f5ead2', (1.15, .35, .5), b=[.12, .71, .71], d=[0, -20, 0])]


def _grafik():
    out = [_p('kutu', 'vurgu' if i == 4 else _karis('#8fa3b3', '#ffffff', .1 * i), (-1.4 + i * .62, h / 2, 0), b=[.42, h, .42]) for i, h in enumerate((.6, .95, .8, 1.45, 2.05))]
    out.append(_p('tup', '#3a4650', n=[[-1.4, .95, .3], [-.78, 1.3, .3], [-.16, 1.15, .3], [.46, 1.8, .3], [1.08, 2.45, .3]], r=.03))
    return out + [_p('silindir', '#d8b04a', (1.75, .06 + i * .11, .55), r1=.33, r2=.33, h=.09, parlak=.9) for i in range(5)] + [_p('silindir', '#d8b04a', (1.2, .06 + i * .11, .95), r1=.33, r2=.33, h=.09, parlak=.9) for i in range(2)]


def _ekran():
    return [_p('kutu', '#2a3038', (-.35, 1.05, 0), b=[2.3, 1.45, .08]), _p('kutu', 'vurgu', (-.35, 1.05, .045), b=[2.14, 1.29, .01], isik=.35), _p('kutu', '#aeb6bd', (-.35, .04, .75), b=[2.5, .07, 1.4]),
            *[_p('kutu', '#ffffff', (-1.28 + (.9 + (i % 2) * .5) / 2, 1.42 - i * .24, .056), b=[.9 + (i % 2) * .5, .08, .01], saydam=.85) for i in range(4)], _p('kutu', '#2a3038', (1.4, .72, .6), b=[.68, 1.35, .07], d=[0, -16, 0]), _p('kutu', '#f3f5f6', (1.41, .72, .642), b=[.6, 1.2, .01], d=[0, -16, 0], isik=.3)]


def _petek():
    out = []
    for sira in range(4):
        for i in range(5 - sira % 2):
            dolu = (sira * 3 + i) % 4
            out.append(_p('silindir', ('#e0a02a', '#f0bd4c', '#c9861c', '#f5cf74')[dolu], (-1.2 + i * .62 + (sira % 2) * .31, .42 + sira * .54, 0), r1=.34, r2=.34, h=.3 + .08 * dolu, kenar=6, d=[90, 0, 0], parlak=.6))
    for x, y in ((1.75, 2.0), (1.45, .7)):
        out += [_p('kure', '#e8b02e', (x, y, .5), r=.17, o=[1.4, 1, 1]), *[_p('halka', '#2b241c', (x + dx, y, .5), r=.155, kalin=.035, d=[0, 90, 0]) for dx in (-.08, .08)], *[_p('yaprak', '#ffffff', (x + dx, y + .22, .5), b=[.32, .14], d=[0, 0, a], saydam=.6) for dx, a in ((-.06, 62), (.1, 48))]]
    return out


def _gece():
    rnd = random.Random(3)
    return [_p('kure', '#f3ead0', (.3, 2.0, -.6), r=.72, isik=.5), *[_p('kure', '#ffffff', (rnd.uniform(-3, 3), rnd.uniform(.9, 3.3), rnd.uniform(-1.6, -.8)), r=rnd.uniform(.015, .04), isik=1) for _ in range(46)],
            *[_p('silindir', '#26364a', (x, h / 2 - .1, -.2), r1=0, r2=r, h=h, kenar=7) for x, r, h in ((-1.5, 1.3, 1.0), (.2, 1.6, .85), (1.8, 1.2, 1.1))]]


def _tabak():
    taneler = [_p('kure', c, (.62 * math.cos(a) * (.4 + .6 * (i % 3) / 2), .62, .62 * math.sin(a) * (.4 + .6 * (i % 3) / 2)), r=.13, parlak=.3) for i, (a, c) in enumerate((j * 2.4, ('#c2452f', '#e3b04b', '#6f8f3c', '#7a3b2a')[j % 4]) for j in range(15))]
    return [_p('torna', '#f4efe6', n=[[0, 0], [.4, 0], [.5, .06], [1.05, .62], [.98, .64], [.46, .14], [0, .14]], parlak=.5), _p('silindir', '#e9cf9c', (0, .5, 0), r1=.86, r2=.7, h=.12), *taneler, _p('halka', 'vurgu', (0, .63, 0), r=1.01, kalin=.022, d=[90, 0, 0]),
            _p('kutu', '#b7bec4', (1.5, .05, .3), b=[.07, .04, 1.5], parlak=.9), _p('kure', '#b7bec4', (1.5, .06, -.5), r=.16, o=[1, .3, 1.4], parlak=.9)]


def _soyut():
    return [_p('kure', 'vurgu', (0, 1.05, 0), r=.78, parlak=.5), _p('halka', '#f5efe2', (0, 1.05, 0), r=1.3, kalin=.05, d=[68, 14, 0]), _p('kutu', '#d9d2c3', (-1.45, .4, .3), b=[.8, .8, .8], d=[0, 28, 0]), _p('silindir', '#3a4650', (1.4, .7, .1), r1=0, r2=.5, h=1.4, kenar=40), _p('kure', '#e8c07a', (.95, .22, 1), r=.22, parlak=.6)]


# Başlangıç refleksi: konunun sözü → sahne. Burada olmayan konuyu model bir kez tarif eder ve tarif kalır.
SAHNELER = (
    ('zeytin', r'zeytin\w*|sabun\w*|sirke\w*|parfum\w*|sise\w*', _zeytin), ('çay', r'cay(?:i|lar\w*|in|ci\w*|hane\w*)?', lambda: _fincan('#9c3b14')), ('kahve', r'kahve\w*|kafe\w*|fincan\w*', _fincan),
    ('fener', r'fener\w*', lambda: _deniz(True)), ('deniz', r'deniz\w*|sahil\w*|tekne\w*|yelken\w*|kiyi\w*|ada(?:lar\w*|si)?|liman\w*|balik\w*|tatil\w*|plaj\w*|su(?:yu\w*)?', _deniz),
    ('petek', r'ari(?:lar\w*|ci\w*)?|kovan\w*|bal(?:i|lar\w*)?|petek\w*', _petek), ('kitap', r'kitap\w*|kitab\w*|okuma\w*|kutuphane\w*|okul\w*|ders\w*|egitim\w*|dergi\w*|sozluk\w*', _kitap),
    ('çiçek', r'cicek\w*|cice[gk]\w*|bahar\w*|gul(?:ler\w*)?|dugun\w*|anneler|vazo\w*', _cicek), ('kutu', r'hediye\w*|kargo\w*|paket\w*|kampanya\w*|indirim\w*|lokum\w*|kutu\w*|dogum|yilbasi\w*|urun\w*', _kutu),
    ('grafik', r'finans\w*|altin\w*|faiz\w*|borsa\w*|ekonomi\w*|enflasyon\w*|doviz\w*|dolar\w*|butce\w*|satis\w*|yatirim\w*|banka\w*|para\w*', _grafik),
    ('ekran', r'teknoloji\w*|yazilim\w*|uygulama\w*|yapay|zeka\w*|telefon\w*|bilgisayar\w*|internet\w*|sifre\w*|web|robot\w*|dijital\w*', _ekran),
    ('gece', r'gece\w*|ay(?:in)?|yildiz\w*|uzay\w*|uyku\w*|ruya\w*|gokyuzu\w*|ramazan\w*', _gece), ('tabak', r'yemek\w*|tarif\w*|mutfak\w*|asure\w*|corba\w*|lokanta\w*|restoran\w*|kahvalti\w*|tatli\w*|ekmek\w*', _tabak),
    ('dağ', r'dag\w*|kis(?:in)?|kar(?:li)?|kayak\w*|kamp\w*|doga\w*|yayla\w*', _dag), ('ağaç', r'agac\w*|agac\w*|orman\w*|bahce\w*|cevre\w*|fidan\w*|park\w*|iklim\w*|yaprak\w*|cinar\w*', _agaclar),
    ('şehir', r'sehir\w*|sehr\w*|kent\w*|istanbul\w*|bina\w*|mimari\w*|sokak\w*|belediye\w*|trafik\w*', _sehir), ('ev', r'ev(?:i|ler\w*|im\w*)?|emlak\w*|konut\w*|pansiyon\w*|otel\w*|kira\w*|oda\w*', _ev))


KOYU = ('gece', 'fener')


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS cizim_istek(
        id TEXT PRIMARY KEY, tur TEXT NOT NULL, hedef TEXT NOT NULL, work TEXT NOT NULL, tarif TEXT NOT NULL, state TEXT NOT NULL,
        asset TEXT NOT NULL DEFAULT '[]', hata INTEGER NOT NULL DEFAULT 0, neden TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS cizim_sahne(konu TEXT PRIMARY KEY, parcalar TEXT NOT NULL, created TEXT NOT NULL);
    """)  # state: hazirlanacak · kesilecek (klibin karesi, FFmpeg'le) · bekliyor · cizildi · cizilemedi


def _anahtar(words):
    return ' '.join(sorted({work_context.folded(w)[:6] for w in words}))


def ogrenilen(db, words):
    row = words and db.execute('SELECT parcalar FROM cizim_sahne WHERE konu=?', (_anahtar(words),)).fetchone()
    return json.loads(row[0]) if row else None


def sahne(db, words):
    """Konunun sahnesi: öğrenilen, yoksa başlangıç sahnesi; bilinmiyorsa (None, '')."""
    known = ogrenilen(db, words)
    if known:
        return known, 'öğrenilen'
    folded = [work_context.folded(w) if w != 'su' else 'suyu' for w in words]
    for word in folded[::-1]:  # Türkçede asıl ad sondadır: "kahve dükkânı kitabı" kitaptır
        for name, pattern, make in SAHNELER:
            if re.fullmatch(pattern, word):
                return make(), name
    return None, ''


# ------------------------------------------------------------------ modelin tarifi (en son yol, konu başına bir kez)

_SAYILI = {'kure': ('r',), 'kutu': ('b',), 'silindir': ('r1', 'r2', 'h'), 'halka': ('r', 'kalin'), 'torna': ('n',), 'tup': ('n', 'r'), 'yaprak': ('b',), 'su': ('b',), 'ucgen': ('n',)}
_BOY = {'b': {'kutu': 3, 'yaprak': 2, 'su': 2}, 'n': {'torna': 2, 'tup': 3, 'ucgen': 2}}


def _sayi(value, low=-6.0, high=6.0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('sayı değil')
    return round(max(low, min(high, float(value))), 3)


def dogrula(parts):
    """Dışarıdan gelen tarifin yalnız bilinen parçaları ve sınır içindeki sayıları kalır (çizen yer hiçbir metni kod saymaz)."""
    out = []
    for p in parts if isinstance(parts, list) else ():
        try:
            s = p['s']
            one = {'s': s, 'renk': p['renk'] if p.get('renk') == 'vurgu' or re.fullmatch(r'#[0-9a-fA-F]{6}', str(p.get('renk'))) else 'vurgu', 'k': [_sayi(v) for v in (p.get('k') or [0, 0, 0])[:3]]}
            for key in _SAYILI[s]:
                value = p[key]
                if key == 'n':
                    one[key] = [[_sayi(v) for v in row[:_BOY['n'][s]]] for row in value[:24]]
                    if len(one[key]) < (3 if s == 'ucgen' else 2) or any(len(row) != _BOY['n'][s] for row in one[key]):
                        raise ValueError('nokta')
                elif key == 'b':
                    one[key] = [_sayi(v, .01) for v in value[:_BOY['b'][s]]]
                    if len(one[key]) != _BOY['b'][s]:
                        raise ValueError('boy')
                else:
                    one[key] = _sayi(value, 0)
            for key, low, high in (('parlak', 0, 1), ('saydam', .05, 1), ('isik', 0, 1), ('kaba', 0, 1), ('kenar', 3, 48)):
                if key in p:
                    one[key] = _sayi(p[key], low, high)
            for key in ('d', 'o'):
                if key in p:
                    one[key] = [_sayi(v, -360, 360) for v in p[key][:3]]
            if len(one['k']) == 3 and all(len(one[k]) == 3 for k in ('d', 'o') if k in one):
                out.append(one)
        except (KeyError, TypeError, ValueError, IndexError):
            continue
    return out[:PARCA]


def _tarif_ettir(words, note='', onceki=None):
    """Modele bir kısa çağrı. Döner: parçalar · [] (cevap geldi, işe yaramadı) · None (modele ulaşılamadı)."""
    if MODEL is None:
        return None
    raw = str(MODEL(
        'ÇİZİM TARİFİ. Bir ressam için sade, tanınır bir üç boyutlu sahne kur. Yalnız şu parçalar var (JSON): '
        '{"s":"kure","r":1} · {"s":"kutu","b":[en,boy,derinlik]} · {"s":"silindir","r1":üst,"r2":alt,"h":boy,"kenar":32} · {"s":"halka","r":1,"kalin":0.1} · '
        '{"s":"torna","n":[[yarıçap,yükseklik],…]} (dönel gövde: şişe, vazo) · {"s":"tup","n":[[x,y,z],…],"r":0.05} · {"s":"yaprak","b":[boy,en]}. '
        'Her parçada "renk":"#rrggbb", "k":[x,y,z] (yer y=0; sahne x −2…2, y 0…3), istenirse "d":[derece,derece,derece], "parlak":0-1, "saydam":0-1. '
        '8–40 parça. Yazı, marka, gerçek kişi, bilinen karakter çizme.\n'
        f'Konu: {" ".join(words)}\n' + (f'Sahibin notu: {note}\nÖnceki sahne: {json.dumps(onceki, ensure_ascii=False)[:5000]}\n' if note else '')
        + 'ÇIKTI: yalnız {"parcalar":[…]}') or '')
    if not raw.strip():
        return None
    found = re.search(r'\{.*\}', raw, re.S)
    try:
        parts = dogrula(json.loads(found.group(0)).get('parcalar')) if found else []
    except (ValueError, AttributeError):
        parts = []
    return parts if len(parts) >= 3 else []


# ------------------------------------------------------------------ tarif: sırayla dene

def _kendi_gorseli(db, root, work, words):
    """Eserin (ya da aynı sınıfın) adı konuyu anan kendi fotoğrafı; Atölye'nin çizdikleri yazılıdır, zemin olmaz."""
    import kutuphane
    drawn = {a['asset'] for r in db.execute("SELECT asset FROM cizim_istek WHERE asset!='[]'") for a in json.loads(r[0])}
    for hit in kutuphane.search(db, work, text=' '.join(words), limit=12, islevler=('görsel', 'kapak', 'sahne', 'tanıtım')):
        name = [w for w, _, _, _ in anlama.kelimeler(re.sub(r'[-_.]', ' ', hit['ad']))]
        if hit['asset'] not in drawn and hit['ad'].lower().endswith(('.jpg', '.jpeg', '.png')) and any(anlama.ayni(w, n) for w in words for n in name) and (root / hit['asset']).is_file():
            return {'asset': hit['asset'], 'ad': hit['ad'], 'kaynak': 'kendi'}
    return None


def _arsivden(database, root, work, words, atla):
    import acik_veri
    import hak_kapisi
    import project_center
    found = acik_veri.gorsel(database, words, atla=atla)
    if not found:
        return None
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        ext = 'png' if found['bayt'][:4] == b'\x89PNG' else 'jpg'
        name = f"arsiv-{re.sub(r'[^a-z0-9]+', '-', work_context.folded(' '.join(words))).strip('-')[:40] or 'gorsel'}.{ext}"
        if work:
            saved = project_center.save_file(db, root, work, name, found['bayt'], 'Kurgu', 'Ressam')['asset']
        else:  # paylaşım kartının eseri yoktur
            saved = studio.identifier()
            (root / saved).write_bytes(found['bayt'])
            db.execute('INSERT INTO assets(id,work,name,size,url,created) VALUES(?,?,?,?,?,?)', (saved, '', name, len(found['bayt']), None, studio.stamp()))
        hak_kapisi.initialize(db)
        _hak(db, saved, work, found)
    return {'asset': saved, 'ad': found['ad'], 'kaynak': found['kaynak'], 'lisans': found['lisans'], 'url': found['url'], 'yapan': found['yapan']}


def _hak(db, asset, work, found):
    db.execute('INSERT OR REPLACE INTO asset_rights VALUES(?,?,?,?,?,?,?)', (asset, work or '', 'dis', f"{found['kaynak']} · {found['url']}"[:300], found['lisans'],
                                                                             ' · '.join(x for x in (found['ad'], found.get('yapan', '')) if x)[:300], studio.stamp()))


def tarif(database, root, work, words, title, *, oran, renk='', arsiv=True, atla=(), tohum=0, yasak=()):
    """Bir ya da iki kare: varsa görselli (kendi ya da arşiv) ve çizilen. Kilit tutulmadan çağrılır (ağ ve model burada)."""
    seed = int(hashlib.sha256(' '.join(words or [title]).encode()).hexdigest()[:6], 16) + tohum
    ortak = {'en': oran[0], 'boy': oran[1], 'baslik': title, 'punto': 1, 'tohum': seed, 'palet': palet(renk or _ana_renk(seed, yasak))}
    kareler, photo, parts, ad = [], None, None, ''
    if words:
        with database() as db:
            photo = _kendi_gorseli(db, root, work, words) if work and not atla else None
            parts, ad = sahne(db, words)
        if not photo and arsiv:
            photo = _arsivden(database, root, work, words, atla)
    if ad in KOYU:
        ortak['palet'] = palet(renk or _RENK['lacivert'], koyu=True)
    if photo:
        kareler.append({**ortak, 'gorsel': photo, 'parcalar': [], 'palet': palet(renk or _ana_renk(seed, yasak), koyu=True)})
    if parts is None and not photo and words:
        parts = _tarif_ettir(words)
        if parts:
            with database() as db:
                db.execute('INSERT OR REPLACE INTO cizim_sahne VALUES(?,?,?)', (_anahtar(words), json.dumps(parts, ensure_ascii=False), studio.stamp()))
    if not parts and not photo:
        parts = _soyut()
        ortak['soyut'] = True
    if parts:
        kareler.append({**ortak, 'parcalar': parts})
    return {'konu': list(words), 'arsiv': arsiv, 'atla': [*atla, *([photo['url']] if photo and photo.get('url') else [])], 'renk': renk, 'yasak': sorted(yasak), 'kareler': kareler}


_KALDIR = re.compile(r'\b(?:başlı[kğ]|yazı)\w*\s+(?:olmasın|kaldır|sil|çıkar|istemiyorum)')
_BASKA_OLSUN = re.compile(r'\b(?:başka|farklı|yeni(?:den|si\w*)?|baştan|beğenmedim|olmamış)\b')


def duzelt(database, root, work, onceki, note):
    """Sahibin düzeltmesi: renk, başlık, boy, "başka olsun", bilinen bir nesne kuralla; anlaşılmayan not modele bir kez sorulur.
    Döner: yeni tarif ya da None (model de yoksa iş modeli bekler)."""
    low, known = anlama.kucuk(note), False
    first = onceki['kareler'][0]
    title, punto, oran, renk = first['baslik'], first['punto'], (first['en'], first['boy']), onceki['renk']
    said = re.search(r'[“"]([^”"]{1,80})[”"]', str(note))
    if said:
        title, known = said.group(1).strip(), True
    elif _KALDIR.search(low):
        title, known = '', True
    if re.search(r'\b(?:başlı[kğ]|yazı|punto|harf)\w*.*\b(?:büyü\w*|iri)', low):
        punto, known = min(1.7, punto * 1.25), True
    elif re.search(r'\b(?:başlı[kğ]|yazı|punto|harf)\w*.*\b(?:küçü\w*|ufak)', low):
        punto, known = max(.55, punto * .8), True
    color, never = _renk(note), _renkler(note)[1]
    yasak = set(onceki.get('yasak') or ()) | never
    if color:
        yasak -= {n for n, c in _RENK.items() if c == color}
    elif never:  # "kırmızı olmasın": sırada başka renk
        color = _ana_renk(first['tohum'] + 1, yasak)
    if color:
        renk, known = color, True
    shape = next((size for pattern, size in _ORAN if re.search(r'\b(?:' + pattern + ')', low)), None)
    if shape:
        oran, known = shape, True
    arsiv = onceki['arsiv']
    if re.search(r'\b(?:fotoğraf|foto|arşiv)\w*\s+(?:olmasın|istemiyorum|kullanma|kaldır)|\bçizim olsun', low):
        arsiv, known = False, True
    words = [w for w in konu(re.sub(r'[“"][^”"]*[”"]', ' ', low)) if re.fullmatch('|'.join(f'(?:{p})' for _, p, _ in SAHNELER), work_context.folded(w))]
    again = bool(_BASKA_OLSUN.search(low)) and not (color or shape or said)
    if again:
        known = True
    if words or again or arsiv != onceki['arsiv']:
        new = tarif(database, root, work, words or onceki['konu'], title, oran=oran, renk=renk, arsiv=arsiv, atla=onceki['atla'] if again else (), tohum=first['tohum'] % 7 + 1 if again else 0, yasak=yasak)
    elif known:
        new = {**onceki, 'renk': renk, 'yasak': sorted(yasak), 'kareler': [{**k, 'palet': palet(color, koyu=bool(k.get('gorsel'))) if color else k['palet']} for k in onceki['kareler']]}
    else:
        parts = _tarif_ettir(onceki['konu'], note, onceki['kareler'][-1]['parcalar'])
        if parts is None:
            return None
        new = {**onceki, 'kareler': [{**onceki['kareler'][-1], 'parcalar': parts}]} if parts else {**onceki, 'anlasilmadi': True}
    for k in new['kareler']:
        k.update(baslik=title, punto=punto, en=oran[0], boy=oran[1])
    return new


# ------------------------------------------------------------------ iş: Ressam'ın adımı

def _kimlik(run, position, round_no):
    return hashlib.sha256(f'cizim:{run}:{position}:{int(round_no or 1)}'.encode()).hexdigest()[:32]


def _oran(goal, tur):
    low = anlama.kucuk(goal)
    return next((size for pattern, size in _ORAN if re.search(r'\b(?:' + pattern + ')', low)), (1280, 720) if tur in ('kapak', 'banner', 'pankart', 'görsel') else (1080, 1350))


def yap(database, root, run, position, args, agent='Ressam'):
    """Adımı yürütür: isteği bir kez kurar, ekran çizdiyse teslimi yazar. Döner: (sonuç ya da None, beklenen neden)."""
    goal, note, work = args.get('goal_text', ''), args.get('note', ''), run['work']
    with database() as db:
        chain = db.execute('SELECT revision_round FROM hierarchy_chains WHERE run=?', (run['id'],)).fetchone()
        identity = _kimlik(run['id'], position, chain[0] if chain else 1)
        row = db.execute('SELECT * FROM cizim_istek WHERE id=?', (identity,)).fetchone()
        title = studio.work_row(db, work)['title']
        old = db.execute("SELECT tarif FROM cizim_istek WHERE hedef=? AND state='cizildi' ORDER BY created DESC LIMIT 1", (f"{run['id']}:{position}",)).fetchone() if note else None
    if not row:
        want = istek(goal) or {'tur': 'görsel', 'konu': konu(goal)}
        with database() as db:
            learned, never = _ogrenilen_renk(db, work)
        asked, not_now = _renk(goal), _renkler(goal)[1]
        recipe = duzelt(database, root, work, json.loads(old[0]), note) if old else tarif(
            database, root, work, want['konu'] or konu(title), baslik(goal, title), oran=_oran(goal, want['tur']), renk=asked or learned, yasak=never | not_now, arsiv=not _SANAT.search(work_context.folded(f'{goal} {title}')))
        if recipe is None:
            import atelier_hierarchy
            return None, atelier_hierarchy.NO_MODEL
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            now = studio.stamp()
            db.execute("INSERT OR IGNORE INTO cizim_istek(id,tur,hedef,work,tarif,state,created,updated) VALUES(?,?,?,?,?,'bekliyor',?,?)",
                       (identity, want['tur'], f"{run['id']}:{position}", work, json.dumps(recipe, ensure_ascii=False), now, now))
    until = time.monotonic() + 45
    while True:  # ekran açıksa birkaç saniyede çizer; değilse iş bekler, ekran açılınca kendiliğinden sürer
        with database() as db:
            row = dict(db.execute('SELECT * FROM cizim_istek WHERE id=?', (identity,)).fetchone())
        if row['state'] != 'bekliyor' or time.monotonic() > until or time.monotonic() - _EKRAN_GORULDU > 60:
            break
        import local_studio_tools
        local_studio_tools.check_control()
        time.sleep(.4)
    if row['state'] == 'cizilemedi':
        raise ValueError('Çizim ekranda yapılamadı: ' + (row['neden'] or 'nedeni bilinmiyor'))
    if row['state'] != 'cizildi':
        return None, EKRAN
    return _teslim_yaz(database, root, row, position, agent), ''


_IS_NOTU = re.compile(r'(?:“[^”\n]*” )?(?:kapağı|görseli|afişi|pankartı|posteri|bannerı|kartpostalı|davetiyeyi) çizdim \(\d+×\d+, JPEG\)\.')


def is_notu(text):
    """Ressam'ın sahibe yazdığı teslim notu mu ("… kapağı çizdim (1280×720, JPEG). …")? Not işin metni değildir, paylaşılmaz (K1)."""
    return bool(_IS_NOTU.match(str(text or '').strip()))


def _teslim_yaz(database, root, row, position, agent):
    import project_center
    recipe, files = json.loads(row['tarif']), json.loads(row['asset'])
    first = recipe['kareler'][0]
    name = {'kapak': 'kapağı', 'görsel': 'görseli', 'afiş': 'afişi', 'pankart': 'pankartı', 'poster': 'posteri', 'banner': 'bannerı', 'kartpostal': 'kartpostalı', 'davetiye': 'davetiyeyi'}[row['tur']]
    lines = [f"{f'“{first["baslik"]}” ' if first['baslik'] else ''}{name} çizdim ({first['en']}×{first['boy']}, JPEG)." + (' İki hâli var.' if len(files) > 1 else '')]
    for f in files:
        k = recipe['kareler'][f['no']]
        photo = k.get('gorsel')
        if photo and photo['kaynak'] != 'kendi':
            why = f"açık arşiv görseliyle ({photo['kaynak']}, {photo['lisans']})"
            lines.append(f"- {f['name']}: zemindeki görsel “{photo['ad']}”, {photo['kaynak']}, {photo['lisans']}: {photo['url']}")
        elif photo:
            why = f"kendi görselinle ({photo['ad']})"
            lines.append(f"- {f['name']}: {why}.")
        else:
            why = 'sıfırdan çizim'
            lines.append(f"- {f['name']}: {why}." + (' Bu konunun sahnesini bilmiyordum, sade bir kompozisyon kurdum; ne görmek istediğini söylersen onu çizerim.' if k.get('soyut') else ''))
        if row['tur'] == 'kapak' and len(files) > 1:  # son seçim sahibin (GEL-026-C4)
            lines.append(f"KAPAK: {f['name']} — {why}")
    if recipe.get('anlasilmadi'):
        lines.insert(1, 'Notunu çizime çeviremedim, kare aynı kaldı. Rengini, başlığını, boyunu ya da ne çizileceğini söylersen yaparım.')
    text = '\n'.join(lines)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        md = project_center.save_file(db, root, row['work'], f'oda-teslimi-{position + 1}.md', text.encode(), 'Kurgu', agent)
    return {'outputs': [{**md, 'deliverable': True}, *[{k: f[k] for k in ('asset', 'name', 'sha256', 'bytes')} | {'deliverable': True} for f in files]], 'summary': text[:400]}


# ------------------------------------------------------------------ paylaşım kartı

def kart_iste(db, asset, title, body, platform, look, *, work='', sanat_mi=False, boy=1920, yalin=False):
    """FFmpeg olmayan cihazda (tablet) hazırlanan SVG kart, ekranda JPEG'e çizilir; dosyanın kimliği değişmez. `yalin`: takipçinin göreceği
    görsel; iç başlık ("günlük not") ve platform adı yazılmaz, yalnız söz."""
    now = studio.stamp()
    recipe = {'kart': {'baslik': ' '.join(str(title or '').split())[:140], 'metin': ' '.join(str(body or '').split())[:420], 'ad': f"{look['ad']} · {str(platform).upper()}", 'vurgu': look['vurgu'], 'zemin': list(look['zemin']), 'yalin': yalin},
              'arsiv': not sanat_mi, 'boy': boy, 'kareler': []}
    db.execute("INSERT OR REPLACE INTO cizim_istek(id,tur,hedef,work,tarif,state,created,updated) VALUES(?,'kart',?,?,?,'hazirlanacak',?,?)", (asset, asset, work or '', json.dumps(recipe, ensure_ascii=False), now, now))


_HAZIRLIK = threading.Lock()


def hazirla(database, root):
    """Kartı bir işçi hazırlar: üçü aynı anda arşive çıkarsa fazla görsel sahipsiz kalır."""
    if not _HAZIRLIK.acquire(blocking=False):
        return False
    try:
        return _hazirla(database, root)
    finally:
        _HAZIRLIK.release()


def _hazirla(database, root):
    """Arka plan turu: sırası gelen kartın görselini bulur (ağ, kilit dışında). Kartın sahnesi bilinmiyorsa kart yazıyla kalır, model çağrılmaz."""
    with database() as db:
        row = db.execute("SELECT * FROM cizim_istek WHERE state='hazirlanacak' AND tur='kart' ORDER BY created LIMIT 1").fetchone()
    if not row:
        return False
    recipe = json.loads(row['tarif'])
    card = recipe['kart']
    words = konu(card['baslik'])
    with database() as db:
        parts, _ = sahne(db, words)
    photo = None
    if words and recipe['arsiv']:
        photo = _arsivden(database, root, '', words[:3], ()) if parts is None else None  # sahnesi bilinen konu için arşive çıkılmaz: kart yüzlercedir
    recipe['kareler'] = [{'en': 1080, 'boy': recipe.get('boy', 1920), 'kart': card, 'tohum': int(row['id'][:6], 16), 'gorsel': photo, 'parcalar': [] if photo else parts or [],
                          'palet': {**palet(card['vurgu'], koyu=True), 'ust': card['zemin'][0], 'alt': card['zemin'][1], 'yer': card['zemin'][2], 'vurgu': card['vurgu']}}]
    with database() as db:
        db.execute("UPDATE cizim_istek SET tarif=?,state='bekliyor',updated=? WHERE id=? AND state='hazirlanacak'", (json.dumps(recipe, ensure_ascii=False), studio.stamp(), row['id']))
    return True


# ------------------------------------------------------------------ ekran: isteği alır, JPEG'i getirir

def siradaki(db):
    """Açık ekranın çizeceği sıradaki kare ya da None. Çağrı, ekranın açık olduğunu da bildirir."""
    global _EKRAN_GORULDU
    _EKRAN_GORULDU = time.monotonic()
    for row in db.execute("SELECT id,tarif,asset FROM cizim_istek WHERE state='bekliyor' ORDER BY tur='kart',created LIMIT 5"):
        done = {a['no'] for a in json.loads(row['asset'])}
        for no, one in enumerate(json.loads(row['tarif'])['kareler']):
            if no not in done:
                return {'id': row['id'], 'no': no, 'kare': one}
    return None


def _jpeg_olcusu(raw):
    """JPEG başlığındaki (en, boy); JPEG değilse None."""
    if raw[:3] != b'\xff\xd8\xff' or raw[-2:] != b'\xff\xd9':
        return None
    at = 2
    while at + 9 < len(raw) and raw[at] == 0xFF:
        kind, size = raw[at + 1], int.from_bytes(raw[at + 2:at + 4], 'big')
        if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(raw[at + 7:at + 9], 'big'), int.from_bytes(raw[at + 5:at + 7], 'big')
        at += 2 + size
    return None


def teslim(database, root, identity, no, raw):
    """Ekranın çizdiği kare: biçimi ve ölçüsü denetlenir, esere yazılır; işin bütün kareleri bitince iş sürer. İki ekran aynı kareyi yollarsa ilki kalır."""
    import project_center
    if len(raw) > EN_COK_BAYT:
        raise ValueError('Çizim 2 MB’tan büyük.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("SELECT * FROM cizim_istek WHERE id=? AND state='bekliyor'", (identity,)).fetchone()
        if not row:
            return {'ok': True, 'eski': True}
        recipe, files = json.loads(row['tarif']), json.loads(row['asset'])
        if not 0 <= no < len(recipe['kareler']):
            raise ValueError('Çizilecek kare bulunamadı.')
        if any(f['no'] == no for f in files):
            return {'ok': True, 'eski': True}
        one = recipe['kareler'][no]
        if _jpeg_olcusu(raw) != (one['en'], one['boy']):
            raise ValueError('Çizim beklenen ölçüde bir JPEG değil.')
        photo = one.get('gorsel')
        if row['tur'] == 'kart':
            saved = _karti_degistir(db, root, row['hedef'], raw)
        elif one.get('video'):  # C10a: yerleşen klibin karesi
            saved = project_center.save_file(db, root, row['work'], re.sub(r'[^a-z0-9]+', '-', work_context.folded(one['baslik'])).strip('-') + '.jpg', raw, 'Kurgu', 'Video Kurgucusu')
        else:
            stem = re.sub(r'[^a-z0-9]+', '-', work_context.folded(one['baslik'] or ' '.join(recipe['konu']))).strip('-')[:40] or 'cizim'
            turn = db.execute('SELECT COUNT(*) FROM cizim_istek WHERE hedef=? AND created<?', (row['hedef'], row['created'])).fetchone()[0]
            saved = project_center.save_file(db, root, row['work'], f"{stem}-{work_context.folded(row['tur'])}{f'-{turn + 1}' if turn else ''}{f'-{"ab"[no]}' if len(recipe['kareler']) > 1 else ''}.jpg", raw, 'Kurgu', 'Ressam')
        if saved and photo and photo.get('lisans'):
            import hak_kapisi
            hak_kapisi.initialize(db)
            _hak(db, saved['asset'], row['work'], photo)
            if row['tur'] == 'kart':  # görsel kartın içinde; kaynağı kartın kaydında, ayrı dosyası kalmaz
                db.execute('DELETE FROM assets WHERE id=? AND work=?', (photo['asset'], ''))
                db.execute('DELETE FROM asset_rights WHERE asset=?', (photo['asset'],))
                (root / photo['asset']).unlink(missing_ok=True)
        files = sorted([*files, {**(saved or {}), 'no': no}], key=lambda f: f['no'])
        done = len(files) == len(recipe['kareler'])
        db.execute('UPDATE cizim_istek SET asset=?,state=?,updated=? WHERE id=?', (json.dumps(files, ensure_ascii=False), 'cizildi' if done else 'bekliyor', studio.stamp(), identity))
        if done and one.get('video'):
            import sahne_kisi
            sahne_kisi.geldi(db, row, saved['asset'])
        elif done and row['tur'] != 'kart':
            _surdur(db, row['hedef'].partition(':')[0])
    return {'ok': True}


def _karti_degistir(db, root, asset, raw):
    row = db.execute('SELECT name FROM assets WHERE id=?', (asset,)).fetchone()
    if not row:
        return None  # kart o arada yenilendi
    name = re.sub(r'\.svg$', '.jpg', row['name'])
    temp = root / f'{asset}.yeni'
    temp.write_bytes(raw)
    os.replace(temp, root / asset)
    db.execute('UPDATE assets SET name=?,size=? WHERE id=?', (name, len(raw), asset))
    db.execute("UPDATE character_posts SET media_kind='jpeg' WHERE media_asset_id=? AND media_kind='svg_card'", (asset,))
    return {'asset': asset, 'name': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def hata(database, identity, reason):
    """Ekran çizemedi: birkaç denemeden sonra iş nedeniyle durur; kart SVG olarak kalır."""
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute("SELECT * FROM cizim_istek WHERE id=? AND state='bekliyor'", (identity,)).fetchone()
        if not row:
            return {'ok': True}
        db.execute('UPDATE cizim_istek SET hata=hata+1,neden=?,state=?,updated=? WHERE id=?',
                   (' '.join(str(reason).split())[:160], 'cizilemedi' if row['hata'] + 1 >= DENEME else 'bekliyor', studio.stamp(), identity))
        if row['hata'] + 1 >= DENEME and row['tur'] != 'kart':
            _surdur(db, row['hedef'].partition(':')[0])
    return {'ok': True}


def _surdur(db, run, tool='cizim'):
    """Çizimi (ya da ekrandaki kaydı) bekleyen iş hemen sürer."""
    changed = db.execute("UPDATE personal_tool_operations SET state='pending',error='',attempt=0 WHERE run=? AND state='blocked' AND tool=?", (run, tool)).rowcount
    if changed:
        db.execute("UPDATE personal_runs SET state='running',error='',owner='',lease_until='' WHERE id=? AND state='blocked'", (run,))
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='stopped_runs'").fetchone():
            db.execute("UPDATE stopped_runs SET state='resumed',updated=? WHERE run=? AND state='waiting'", (studio.stamp(), run))


def bekleyeni_soyle(db):
    """Ekran kapalıyken (iş telefondan ya da zamanla verildi) sohbete bir kez: "Ekran açılınca çizerim"."""
    import chain_keeper
    import chain_voice
    said = 0
    for r in db.execute("SELECT c.run,g.goal FROM hierarchy_chains c JOIN personal_runs p ON p.id=c.run JOIN autonomous_goals g ON g.id=p.goal WHERE c.state='running' AND p.state='blocked' AND p.error=?", (EKRAN,)).fetchall():
        said += bool(chain_voice.say(db, chain_keeper.conversation_of(db, r['run']), 'cizim:' + r['run'], f"“{studio.clip(' '.join(r['goal'].split()), 90)}”: çizimi tabletin ekranında yapıyorum. Ekran açılınca çizer, buraya getiririm."))
    return said


def gorselleri(db, turns):
    """Sohbetteki sonuç mesajlarının çizimleri: {mesaj isteği: [{'asset', 'name'}]}. Her tur kendi karesini gösterir."""
    if not turns or not db.execute("SELECT 1 FROM sqlite_master WHERE name='chain_results'").fetchone():
        return {}
    out, wanted = {}, set(turns)
    for r in db.execute("SELECT DISTINCT c.run,c.round FROM chain_results c JOIN cizim_istek i ON substr(i.hedef,1,32)=c.run WHERE i.state='cizildi' ORDER BY c.created DESC LIMIT 60"):
        marker = 'bildirim:' + hashlib.sha256(f"paket:{r['run']}:{r['round']}".encode()).hexdigest()[:40]
        row = marker in wanted and db.execute('SELECT asset FROM cizim_istek WHERE id=?', (_kimlik(r['run'], 0, r['round']),)).fetchone()
        if row:
            out[marker] = [{'asset': f['asset'], 'name': f['name']} for f in json.loads(row[0]) if f.get('asset')]
    return out
