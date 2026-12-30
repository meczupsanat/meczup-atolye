"""0.87-test.6 (ADR-061) · Dışarıdan geleni önce Python tanır ve ayıklar (0 çağrı); model yalnız emin olunamayana, toplu sorulur.

Sahip (30 Aralık 2026): "işe yaramayacak şey için kota dahi harcanmamalı"; Meczup hezarfendir, hiçbir alan kapanmaz.

* **Kesin olan** (``kesin``). Aynı olayın ikinci haberi, bayat haber ve sürüm notu. Yeni bir şey söyleyen haber aynı olay sayılmaz.
* **Sahipten öğrenilen** (``Sayim``). Onayladığı kart, konusu yüzünden geri çevirdiği kart, kabul ettiği öneri ve sohbette bekleyen bir kart
  için söylediği yön (``sohbetten``). Kartın ve önerinin kararı kendi kaydından okunur, ikinci kez yazılmaz; geri alınca kendiliğinden
  unutulur. Sebepsiz ret konuya yorulmaz (``ret_dersi``). Kelimeye değil örneğe benzerliğe bakar: bir ad ya da alan toptan kapanmaz.
* **Denetim payı.** Öğrenerek elenenlerin her ``DENETIM``'incisi yine modele gider. Model seçerse Python o konuda emin olmaktan çıkar.
* **Toplu soru** (``bekleyen``). Emin olunamayanlar bir araya gelir: ``TOPLU`` haber olunca, ilki ``BEKLE`` dakikayı doldurunca ya da içinde
  finans haberi varsa sorulur. Bekleyen haber kaynağın listesinden düşse de kaybolmaz.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import work_context
import workspace_tools as studio

OLAY_GUN = 3      # aynı olay bu kadar günün kayıtlarıyla karşılaştırılır
DENETIM = 5
TOPLU = 8
BEKLE = 60        # dakika

# Her haberde geçebilen söz: benzerlik kurmaz.
_GENEL = frozenset('''yeni son dakika gelisme gelismeler aciklama aciklamasi aciklamalar karar karari haber haberi gundem gundemde mesaj mesaji iddia iddiasi
turkiye turk bakan bakani bakanligi baskan baskani cumhurbaskani buyuk kucuk ilk iki uc yuzde milyon milyar bin lira kisi yil yili gun gunu
hafta ay bugun dun yarin sonra once burada nasil neden hangi kadar daha cok icin ile gibi gore karsi uzerine hakkinda olan olarak tum her artik yine
yeniden dahil kritik flas onemli tarihi resmi ulusal yanit cevap uyari tepki bomba kim kimdir oldu'''.split())
_FIIL = re.compile(r'\w{2,}(?:[iu]yor(?:lar)?|[aeiu]c[ae]k(?:lar|ler)?|[dt][iu](?:lar|ler)?|m[iu]s(?:lar|ler)?|m[ae]kt[ae])')


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS ayiklama_bekleyen(anahtar TEXT PRIMARY KEY, haber TEXT NOT NULL, created TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS ayiklama_yon(id INTEGER PRIMARY KEY, baslik TEXT NOT NULL, yon INTEGER NOT NULL, soz TEXT NOT NULL, '
               'created TEXT NOT NULL)')  # yon: 1 istiyor, -1 istemiyor, 0 emin değil (denetimde model seçti)
    db.execute('CREATE TABLE IF NOT EXISTS ayiklama_sayac(id INTEGER PRIMARY KEY CHECK(id=1), elenen INTEGER NOT NULL)')
    db.execute('INSERT OR IGNORE INTO ayiklama_sayac VALUES(1,0)')


# ------------------------------------------------------------------ kelime

def sozler(text):
    """{kök: kelime}: "#SusuzYaz" → susuz, yaz; "Karaova'dan" → karao."""
    import meczup_sesi
    text = re.sub(r"(?<=\w)['’`´]\w+", ' ', str(text or ''))
    out = {}
    for word in re.findall(r'[a-z0-9]{3,}', work_context.folded(meczup_sesi._kelimeler(text))):
        out.setdefault(word[:6] if len(word) >= 8 else word[:5] if len(word) >= 6 else word, word)
    return out


def _var(stem, stems):
    """Kök ya da onun uzun/kısa hâli ("köprü" ile "köprüler")."""
    return stem in stems or len(stem) >= 4 and any(len(s) >= 4 and (s.startswith(stem) or stem.startswith(s)) for s in stems)


def _sayi(text):
    return set(re.findall(r'\d+', re.sub(r'(?<=\d)[.,](?=\d)', '', str(text or ''))))


def _belirgin(words):
    return {s for s, w in words.items() if w not in _GENEL and s not in _GENEL and not _FIIL.fullmatch(w) and not w.isdigit()}


# ------------------------------------------------------------------ kesin olan

def _hazir(item):
    """Karşılaştırmanın hazırlığı, haber başına bir kez: (başlık kökleri, bütün kökler, ilk dört harfleri, başlığın sayıları, bütün sayılar)."""
    head, body = set(sozler(item['title'])), str(item.get('body') or '')
    whole = head | set(sozler(body))
    return head, whole, {w[:4] for w in whole}, _sayi(item['title']), _sayi(item['title'] + ' ' + body)


def ayni_olay(yeni, eski):
    """``yeni`` haber ``eski``de olmayan hiçbir şey söylemiyor mu? İkisi de ``_hazir``. Emin değilse hayır: "indirdi" ile "artırdı",
    "101 imza" ile "940 imza" ayrı olaydır."""
    words, head, whole = yeni[0], eski[0], eski[1]
    return len(words) >= 4 and yeni[3] <= eski[4] and all(w[:4] in eski[2] for w in words) and all(_var(w, whole) for w in words) \
        and sum(_var(w, head) for w in words) >= max(4, len(words) * .6)


_SURUM = re.compile(r'(?:release\s+)?(?:[\w./@+-]+\s+){0,3}?[\w./@+-]*?[\s:=·-]*\bv?(\d{1,4})\.(\d{1,4})(?:\.(\d{1,4}))?(?:[.+-]?\w+)?(?:\s+(?:sürümü|release[d]?|yayınlandı|çıktı))?', re.I)


def surum_notu(item):
    """Yalnız ad ve sürüm numarası taşıyan ara sürüm. Büyük sürüm (2.0.0) ve sürümden söz eden haber değildir."""
    title = ' '.join(str(item['title']).split())
    release = item.get('esin') or '/releases/' in str(item.get('url') or '')
    found = _SURUM.fullmatch(title)
    if not found or not release and not re.search(r'\bv\d', title) and not (found[3] and len(found[3]) < 4 and re.search(r'[a-z]', title, re.I)):
        return False
    return bool(int(found[2]) or int(found[3] or 0))


def bayat(item, ref):
    """Yayın günü bilinen eski haber: gündemde birkaç gün, konusu aranan işte haberin raf ömrü. İzlenen projenin sürümü haber değildir."""
    import bilgi_kasasi
    import character_engine
    return not item.get('esin') and character_engine._eskimis(
        item.get('published'), ref, bilgi_kasasi.SHELF_DAYS['haber'] if item.get('arama') else character_engine.GUNDEM_GUN)


def _gun(value):
    """RSS'in "Wed, 16 Dec 2026…" günü de okunur."""
    import studio_automation
    return studio_automation._iso_published(value)


def _sade(item):
    import studio_automation
    title, body, _ = studio_automation.split_publisher(item['title'], item.get('body', ''), item.get('publisher', ''))
    return {'title': title, 'body': body}


def kesin(db, items, ref):
    """Yeni gelenler → (kalanlar, [(haber, neden)]). Aynı olayda en çok şey söyleyen haber kalır."""
    since = (ref - timedelta(days=OLAY_GUN)).isoformat()
    known = [_hazir(dict(r)) for r in db.execute('SELECT title,body FROM source_events WHERE updated>=? ORDER BY updated DESC LIMIT 400', (since,))]
    known += [_hazir(dict(r)) for r in db.execute(
        "SELECT title FROM source_rejections WHERE rejected>=? AND key LIKE 'u:%' ORDER BY rejected DESC LIMIT 600", (since,))]
    left, out, sade = [], [], []  # sade: yayıncının adı ayrılmış hâli, yalnız karşılaştırmak için
    for item in items:
        item = {**item, 'published': _gun(item.get('published', ''))}
        plain = _hazir(_sade(item))
        if surum_notu(item):
            out.append((item, 'Sürüm notu.'))
        elif bayat(item, ref):
            out.append((item, 'Eski haber.'))
        elif any(ayni_olay(plain, k) for k in known):
            out.append((item, 'Aynı olay daha önce geldi.'))
        else:
            left.append(item)
            sade.append(plain)
    kept = []
    for n, item in enumerate(left):
        if any(ayni_olay(sade[n], o) and (m < n or not ayni_olay(o, sade[n])) for m, o in enumerate(sade) if m != n):
            out.append((item, 'Aynı olayın öteki haberi alındı.'))
        else:
            kept.append(item)
    return kept, out


def etiket_mi(item):
    """Tek başına ne olduğunu söylemeyen platform sözü: "#QwzTmr", bir kişi adı. Cümle kuran söz etiket değildir."""
    return item.get('platform') == 'X' and (str(item['title']).startswith('#') or len(str(item['title']).split()) <= 3)


# ------------------------------------------------------------------ sahipten öğrenilen

class Sayim:
    """Sahibin kararları, bir tur için bir kez okunur."""

    def __init__(self, db, ref=None):
        import ret_dersi
        ref = (ref or datetime.now(timezone.utc)).astimezone(timezone.utc)
        since, rows = (ref - timedelta(days=ret_dersi.ARA)).isoformat(), []
        has = lambda t: db.execute('SELECT 1 FROM sqlite_master WHERE name=?', (t,)).fetchone()
        if has('kart_ret'):
            rows += [(r['konu'], -1, r['created']) for r in db.execute("SELECT konu,created FROM kart_ret WHERE yon IN ('konu','ikisi') AND created>=?", (since,))]
        if has('character_posts'):
            rows += [(r['title'], 1, r['updated']) for r in db.execute(
                "SELECT title,updated FROM character_posts WHERE state='approved' AND source_kind='gundem_otomatik' AND updated>=?", (since,))]
        if has('trend_project_pitches'):
            rows += [(r['source_says'].split(' — ')[0], 2, r['decided']) for r in db.execute(
                "SELECT source_says,decided FROM trend_project_pitches WHERE state='approved' AND signal_key LIKE 'agenda:%' AND decided>=?", (since,))]
        if has('ayiklama_yon'):
            rows += [(r['baslik'], r['yon'], r['created']) for r in db.execute('SELECT * FROM ayiklama_yon WHERE created>=?', (since,))]
        last = {}
        for title, way, _ in sorted(rows, key=lambda r: str(r[2])):  # aynı haberde son söz geçerlidir
            last[' '.join(sorted(sozler(title)))] = (title, way)
        self.ornek = [(title, way, _belirgin(sozler(title))) for title, way in last.values()]
        self.sik = self._siklar(db, since) if self.ornek else set()

    @staticmethod
    def _siklar(db, since):
        """Son haberlerin çoğunda geçen söz ayırt etmez (yerel sayım)."""
        titles = [r[0] for r in db.execute('SELECT title FROM source_events WHERE updated>=? ORDER BY updated DESC LIMIT 1000', (since,))]
        titles += [r[0] for r in db.execute("SELECT title FROM source_rejections WHERE rejected>=? AND key LIKE 'u:%' ORDER BY rejected DESC LIMIT 1000", (since,))]
        if len(titles) < 100:
            return set()
        count = {}
        for title in titles:
            for stem in sozler(title):
                count[stem] = count.get(stem, 0) + 1
        return {s for s, n in count.items() if n * 20 > len(titles)}

    def karar(self, title):
        """('ele' | 'al' | '', benzediği haber, 'is' ya da 'paylasim'). Emin olmak için: bir örnekle en az iki belirgin söz ortak, haberin belirgin
        sözlerinin en az yarısı öğrenilmiş ve ters yönde (ya da "emin değil" diye işaretli) hiçbir örnek ona değmiyor."""
        words = _belirgin(sozler(title)) - self.sik
        if not words:
            return '', '', ''
        near = {}
        for name, way, stems in self.ornek:
            hit = {w for w in words if _var(w, stems)}
            if hit:
                near.setdefault((way > 0) - (way < 0), []).append((len(hit), name, way, hit))
        if len(near) != 1 or 0 in near:
            return '', '', ''
        way, found = next(iter(near.items()))
        best = max(found, key=lambda f: f[0])
        if best[0] < 2 or len(set().union(*(f[3] for f in found))) * 2 < len(words):
            return '', '', ''
        return 'al' if way > 0 else 'ele', best[1], 'is' if best[2] == 2 else 'paylasim'


def ogrenilen(db, items, ref):
    """(modele sorulacaklar, [(haber, karar)] seçilenler, [(haber, neden)] elenenler). Denetim payına düşen, ``denetim`` işaretiyle sorulur."""
    initialize(db)
    count, ask, take, drop = Sayim(db, ref), [], [], []
    for item in items:
        way, like, target = count.karar(_sade(item)['title']) if not item.get('denetim') else ('', '', '')
        if way == 'ele':
            seen = db.execute('SELECT elenen FROM ayiklama_sayac').fetchone()[0] + 1
            db.execute('UPDATE ayiklama_sayac SET elenen=?', (seen % DENETIM,))
            if seen < DENETIM:
                drop.append((item, f'Benzerini istememiştin: “{studio.clip(like, 120)}”.'))
                continue
            item = {**item, 'denetim': True}
        if way == 'al':
            take.append((item, target, f'Benzerini onaylamıştın: “{studio.clip(like, 120)}”.'))
        else:
            ask.append(item)
    return ask, take, drop


def denetlendi(db, item, keep, now_iso):
    """Python'un elediğini model seçti: o konuda artık emin değil."""
    if item.get('denetim') and keep:
        initialize(db)
        db.execute('INSERT INTO ayiklama_yon(baslik,yon,soz,created) VALUES(?,0,?,?)', (item['title'][:200], 'denetim', now_iso))


# ------------------------------------------------------------------ sohbette söylenen yön

_YON = re.compile(r'\b(?:yorum\w* (?:getir|yap|yaz)\w*|konus\w*|yaz(?:abil|al)\w*|deg[ie]n\w*|soz (?:soyle|et)\w*|gir\w*|bulas\w*|ilgilendir\w*|ilgimi cek\w*|umurumda\w*|bana ne)\b')
_ISTEMEZ = re.compile(r'\b(?:(?:getir|yap|yaz|konus|degin|soyle|et|gir|bulas)m[ae]y?(?:elim|alim|yelim|yalim|sin|z)?|ilgilendirm\w*|cekm\w*|umurumda degil|bana ne|gerek yok|girilmez)\b')
_ISTER = re.compile(r'\b(?:(?:getir|yap|yaz|konus|degin|soyle|ed)\w*?(?:ebiliriz|abiliriz|elim|alim)|ilgilendiriyor|cek(?:iyor|ti))\b')
_KARTIN_KENDISI = re.compile(r'\b(?:kart\w*|metin\w*|metn\w*|cumle\w*|paylasim\w*|gonderi\w*|kisa\w*|uzat\w*|duzelt\w*)\b')


def sohbetten(db, message, ref=None):
    """"Kooperatif meselesinde yorum getirebiliriz": bekleyen kartlardan yalnız birinin konusu anılıyor ve yön belliyse sayılır. Söz sohbetin
    kendisidir, burada tüketilmez. Döner: kartın başlığı ya da ''."""
    import modelsiz
    import yer_secimi
    low = work_context.folded(message or '').strip()
    if len(low) > 200 or '?' in low or not _YON.search(low) or _KARTIN_KENDISI.search(low) or modelsiz.soru_mu(message):
        return ''
    way = -1 if _ISTEMEZ.search(low) else 1 if _ISTER.search(low) else 0
    words = _belirgin(sozler(_YON.sub(' ', low)))
    hits = [c['title'] for c in yer_secimi.kartlar(db) if any(len(w) >= 4 and _var(w, _belirgin(sozler(c['title']))) for w in words)] if way and words else []
    if len(hits) != 1:
        return ''
    initialize(db)
    now = (ref or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat()
    db.execute('INSERT INTO ayiklama_yon(baslik,yon,soz,created) VALUES(?,?,?,?)', (hits[0][:200], way, studio.clip(message, 200), now))
    return hits[0]


# ------------------------------------------------------------------ toplu soru

def _anahtar(item):
    import studio_automation
    return (studio_automation.source_keys(item) or ['b:' + str(item['title'])[:200]])[0]


def bekleyenler(db):
    initialize(db)
    return [json.loads(r[0]) for r in db.execute('SELECT haber FROM ayiklama_bekleyen ORDER BY created,rowid')]


def beklet(db, items, now_iso):
    """Sorulacaklar listesi baştan yazılır; önceden bekleyenin günü korunur."""
    initialize(db)
    keys = {_anahtar(i): i for i in items}
    old = {r[0]: r[1] for r in db.execute('SELECT anahtar,created FROM ayiklama_bekleyen')}
    db.execute('DELETE FROM ayiklama_bekleyen')
    db.executemany('INSERT INTO ayiklama_bekleyen VALUES(?,?,?)', [(k, json.dumps(i, ensure_ascii=False), old.get(k, now_iso)) for k, i in keys.items()])


def sorulsun(db, ref):
    """Toplu sorunun vakti geldi mi?"""
    import finance_desk
    rows = db.execute('SELECT haber,created FROM ayiklama_bekleyen ORDER BY created').fetchall()
    return bool(rows) and (len(rows) >= TOPLU or rows[0]['created'] <= (ref - timedelta(minutes=BEKLE)).astimezone(timezone.utc).isoformat(timespec='microseconds')
                           or any(finance_desk.gundem_sozu(json.loads(r['haber'])['title']) for r in rows))
