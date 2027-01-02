"""A9, A11, C6 · Kitap koruması sahibin kitabına ve metnine bakar, eserin adına değil (0 token).

Tek soru üç kapıda sorulur: **bu yazıda kitabın metni var mı?**
* modele giden istem (``atolye.ask_gemini``, ``model_gateway.call``): ücretsiz modele yalnız açık pay gider (``kisalt``, ADR-080),
* kamuya çıkan yazı (``autonomy_policy.check_sealed_book_leak``): hangi eserden çıkarsa çıksın dize sınırı,
* sohbete yapıştırılan şiir (``gelen``).

Kitabın metni nereden bilinir: kitap eserinin ve elle korunan eserlerin kayıtlı metni ile sahibin yüklediği dosyalar,
Ses ve Yankı eserlerindeki şiirler, bir de sahibin sohbette "evet, kitabımdan" dediği dizeler. Karşılaştırma dört
kelimelik parçalarla yapılır; satır kayması, büyük harf, noktalama ve aksan fark etmez.

Emin değilse Meczup sorar ve cevap gelene kadar metin korunur. "Hayır" yalnız sorulan metni açar; kitapta bulunan bir
metin hiçbir cevapla ve öğrenmeyle açılmaz.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

import work_context
import workspace_tools as studio

NEED = 'book_text'
PARCA = 4          # karşılaştırmanın birimi: art arda dört kelime
UZUN_SATIR = 24    # düzyazı satırı bundan uzunsa 12 kelimelik parçalara bölünür ("dize" sayılabilsin)
TAM_KITAP = 300    # kitabın bu kadar dizesi kayıtlıysa kitap biliniyor sayılır; bulunmayan şiir sorulmaz
GIZLI = '[kitap metni: verilmedi]'
# ADR-080 (sahip, 1 Ocak 2027: "eserlerimin tamamı çıkmadığı sürece sorun yok, örn. %20–30'u"): art arda her beş dizeden biri ücretsiz
# modele gidebilir. Hangisi olduğu dizelerin kendisinden belirlenir; kaç çağrı yapılırsa yapılsın aynı dizeler gider, toplamı büyümez.
ACIK_PAY = 5
KISA = '[…]'
KISA_KURAL = ('\n\nEserin metni sana kısaltılarak verildi: ' + KISA + ' yazan yerlerde sahibin dizeleri var. Anlatılanı ve üslubu gördüğün kadarından anla; '
              'eksik dizeleri tamamlama, uydurma, gördüğünü söyleme. İstenen iş metnin tamamı olmadan yapılamıyorsa (düzelti, çeviri, altyazı, '
              'mizanpaj gibi) başka hiçbir şey yazmadan yalnız TAM METİN GEREK yaz.')

YOK_KANAL = ('Kitap metni ücretsiz modele gitmez; yazamadım. Ücretli anahtar ya da yerel model bağlanınca '
             'kendim sürdürürüm.')
YOK_TAM = ('Kitap metninin tamamı ücretsiz modele gitmez; bu iş metnin tamamını istiyor. Ücretli anahtar ya da yerel model bağlanınca '
           'kendim sürdürürüm.')
TAM_SOZ = ('Bunun için metnin tamamını görmem gerekiyor; kitabından ücretsiz modele yalnız kısa bir bölüm gidiyor. Ücretli anahtar ya da yerel '
           'model bağlanınca yaparım.')
KISMEN = '(Kitabından bir bölüm gördüm, tamamını değil; ücretsiz modele hepsini göndermiyorum.)'
YOK_CEVAP = 'Kitap metni olabilir; ücretsiz modele göndermeden sana sordum. Cevabını bekliyorum.'
SORU = 'Bu dizeler kitabından mı?'

_KELIME = re.compile(r'[\w\u0300-\u036f]+')
_KACIS = re.compile(r'\\+[nrt]')
_METIN_TURU = ('.txt', '.md', '.docx', '.pdf', '.srt', '.vtt', '.csv')


# ------------------------------------------------------------------ karşılaştırma

def _kelimeler(text):
    """[(katlanmış kelime, başlangıç, bitiş)]. JSON içine yazılmış satır sonu (``\\n``) kelimeye yapışmaz."""
    text = _KACIS.sub(lambda m: ' ' * len(m.group()), text or '')
    return [(work_context.folded(m.group()), m.start(), m.end()) for m in _KELIME.finditer(text)]


class Dizin:
    """Bir metin kümesinin dizeleri ve dört kelimelik parçaları."""

    def __init__(self, texts, titles=()):
        self.acik, acik = [], {}  # dize ücretsiz modele gidebilir mi
        self.satir, self.uzunluk, self.parca = [], [], {}  # kelimenin dizesi · dizenin boyu · parça → başladığı yerler
        for text in texts:
            akis = []
            dizeler = []
            for line in re.split(r'[\n\r]+| / ', str(text or '')):
                words = [w for w, _, _ in _kelimeler(line)]
                if len(words) > 1 and ' '.join(words) in titles:
                    self._ekle(akis)  # eserin adı kitabın metni değildir: her istemde zaten geçer
                    akis = []
                    continue
                size = 12 if len(words) > UZUN_SATIR else max(1, len(words))
                parts = [words[at:at + size] for at in range(0, len(words), size)]
                akis += parts
                dizeler += [' '.join(p) for p in parts if p]
            self._ekle(akis)
            for at in range(0, len(dizeler), ACIK_PAY):
                block = dizeler[at:at + ACIK_PAY]
                pick = min(block, key=lambda d: hashlib.sha256(d.encode()).digest()) if len(set(block)) == ACIK_PAY else None
                for d in block:  # aynı dize başka sürümde kapalıysa kapalı kalır
                    acik[d] = acik.get(d, True) and d == pick
        self.acik = [acik.get(d, False) for d in self.acik]

    def _ekle(self, lines):
        base, words = len(self.satir), []
        for line in lines:
            self.satir += [len(self.uzunluk)] * len(line)
            self.uzunluk.append(len(line))
            self.acik.append(' '.join(line))
            words += line
        for k in range(len(words) - PARCA + 1):
            places = self.parca.setdefault(hash(tuple(words[k:k + PARCA])), [])
            if len(places) < 40:  # nakarat: aynı dize kitapta birkaç yerde
                places.append(base + k)

    def bul(self, text):
        """Metindeki izleri: (bulunan dize sayısı, kitap metni taşıyor mu, [(başlangıç, bitiş)] geçtiği yerler)."""
        words, yer = self._yerler(text)
        return self._say(words, yer) if yer else (0, False, [])

    def _yerler(self, text):
        """Metnin kelimeleri ve {kelimenin sırası: kitaptaki yeri}."""
        if not self.parca:
            return [], {}
        words = _kelimeler(text)
        yer, before = {}, None
        for k in range(len(words) - PARCA + 1):
            places = self.parca.get(hash(tuple(w for w, _, _ in words[k:k + PARCA])))
            if not places:
                before = None
                continue
            before = before + 1 if before is not None and before + 1 in places else places[0]
            for i in range(PARCA):
                yer.setdefault(k + i, before + i)
        return words, yer

    def kapali(self, text):
        """Ücretsiz modele gitmeyecek dizelerin yerleri: [(başlangıç, bitiş)]."""
        words, yer = self._yerler(text)
        spans, last = [], None
        for k in sorted(k for k, at in yer.items() if not self.acik[self.satir[at]]):
            if last is not None and k - last <= 2 and not any(i in yer and self.acik[self.satir[yer[i]]] for i in range(last + 1, k)):
                spans[-1] = (spans[-1][0], words[k][2], spans[-1][2] + 1)
            else:
                spans.append((words[k][1], words[k][2], 1))
            last = k
        return spans

    @staticmethod
    def _tasir(spans):
        return any(n >= 6 for _, _, n in spans) or sum(n for _, _, n in spans) >= 8

    def _say(self, words, yer):
        found, whole, spans, run, longest, last = 0, False, [], 0, 0, None
        line, count, at = None, 0, None
        for k in [*sorted(yer), None]:
            here = self.satir[yer[k]] if k is not None else None
            if here != line or (at is not None and k is not None and yer[k] <= at):
                if line is not None and count * 10 >= self.uzunluk[line] * 6:
                    found += 1
                    whole = whole or count >= self.uzunluk[line] >= 5
                line, count = here, 0
            if k is None:
                break
            count, at = count + 1, yer[k]
            run = run + 1 if last is not None and k == last + 1 else 1
            longest = max(longest, run)
            if last is not None and k - last <= 3:  # aradaki bir iki değişik kelime aynı dizedir
                spans[-1] = (spans[-1][0], words[k][2])
            else:
                spans.append((words[k][1], words[k][2]))
            last = k
        return found, bool(longest >= 6 or len(yer) >= 8 or whole), spans


# ------------------------------------------------------------------ kitabın metni

def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS kitap_sorusu(
        id TEXT PRIMARY KEY, work TEXT NOT NULL, metin TEXT NOT NULL, dosyalar TEXT NOT NULL,
        durum TEXT NOT NULL, created TEXT NOT NULL)""")  # durum: sorulu · kitap · degil


def _kok(db):
    """Eser dosyalarının klasörü (``atolye.asset_root`` ile aynı yer)."""
    path = next((r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main'), '')
    return Path(path).parent / 'eser-dosyalari' if path else None


_KILIT = threading.Lock()
_KURAN = threading.Lock()  # dizini tek iş parçacığı kurar, aynı anda soranlar onu bekler
_OKUNAN = {}   # dosya kimliği → metin (dosya değişmez, yalnız silinir)
_DIZIN = {}    # kaynak listesi → Dizin
_SON = {}      # son bakış: neyi → (veritabanının o anki hâli, an, Dizin); yüzlerce esere art arda bakılınca


def _dosya_metni(db, asset, name, size):
    with _KILIT:
        if asset in _OKUNAN:
            return _OKUNAN[asset]
    import bilgi_kasasi
    root = _kok(db)
    path = root / asset if root else None
    text = '\n'.join(t for _, t in bilgi_kasasi._read(path, name, size or 0)) if path and path.is_file() else ''
    with _KILIT:
        if len(_OKUNAN) > 400:
            _OKUNAN.clear()
        _OKUNAN[asset] = text
    return text


def sahip_dosyalari(db, work):
    """Sahibin esere koyduğu metin dosyaları; Atölye'nin kendi yazdıkları (ajan taslağı, teslim) sayılmaz."""
    import bilgi_kasasi
    if not _has(db, 'assets'):
        return []
    join, sign = (' LEFT JOIN room_files f ON f.asset=a.id', bilgi_kasasi._IMZA) if _has(db, 'room_files') else ('', "'belge'")
    rows = db.execute(f'SELECT a.id,a.name,a.size,{sign} AS imza FROM assets a{join} WHERE a.work=? AND a.url IS NULL '
                      'ORDER BY a.created', (work,)).fetchall()
    return [(r[0], r[1], r[2]) for r in rows if str(r[3]).endswith('belge') and
            str(r[1] or '').lower().endswith(_METIN_TURU) and not bilgi_kasasi._INTERNAL.match(r[1] or '')]


def _surumler(db, work):
    if not _has(db, 'document_versions'):
        return []
    return [(f'metin:{work}:{r[0]}', r[1]) for r in db.execute(
        'SELECT version,body FROM document_versions WHERE work=? ORDER BY version DESC LIMIT 5', (work,))]


@lru_cache(maxsize=8192)
def _ad(title):
    return ' '.join(w for w, _, _ in _kelimeler(title))


@lru_cache(maxsize=8192)
def _kat(title):
    return work_context.folded(title or '')


def _adlar(db):
    import autonomy_policy
    names = {_ad(r[0]) for r in db.execute('SELECT title FROM works')}
    return names | set(autonomy_policy.BOOK_TITLE_KEYS) | {'meczup bir asildan arta kalan', 'bir asildan arta kalan'}


def _kitap_eserleri(db):
    """{eser: 'book' | 'series' | 'manual' | 'said'}: metni kitabın metni sayılan eserler (yalnız adında "şiir" geçen
    eser burada yoktur)."""
    import autonomy_policy
    import memory_layers
    out = {}
    profiles = {r[0] for r in db.execute("SELECT work FROM project_profiles WHERE COALESCE(series,'')!='' OR "
                                         "COALESCE(parent,'')!=''")} if _has(db, 'project_profiles') else set()
    manual = {r[0] for r in db.execute('SELECT work FROM work_ai_permissions WHERE sealed_book_shield=1 OR '
                                       'allow_full_text_ai=0')} if _has(db, 'work_ai_permissions') else set()
    said = {r[0] for r in db.execute("SELECT work FROM kitap_sorusu WHERE durum='kitap' AND work!=''")} \
        if _has(db, 'kitap_sorusu') else set()
    for w in db.execute('SELECT id,title FROM works'):
        title = _kat(w[1])
        if any(k in title for k in autonomy_policy.BOOK_TITLE_KEYS):
            out[w[0]] = 'book'
        elif any(k in title for k in autonomy_policy.BOOK_SERIES_KEYS) or (w[0] in profiles and any(
                k in n for n in memory_layers.work_lineage(db, w[0])[0] for k in autonomy_policy.BOOK_SERIES_KEYS)):
            out[w[0]] = 'series'
        elif w[0] in manual:
            out[w[0]] = 'manual'
        elif w[0] in said:
            out[w[0]] = 'said'
    return out


def _dizin(key, texts, titles=()):
    key = (key, hashlib.sha256('\0'.join(sorted(titles)).encode()).hexdigest())
    with _KILIT:
        if key in _DIZIN:
            return _DIZIN[key]
    with _KURAN:
        with _KILIT:
            if key in _DIZIN:
                return _DIZIN[key]
        made = Dizin(texts(), titles)
        with _KILIT:
            if len(_DIZIN) >= 6:
                _DIZIN.clear()
            _DIZIN[key] = made
    return made


def _yer(db):
    return str(next((r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main'), ''))


def kitap(db, neyi='hepsi'):
    """Korunan metnin dizini. ``kesin``: henüz sorulan (kitaptan mı bilinmeyen) dizeler olmadan · ``kitap``: yalnız
    kitabın kendisi (tamamı kayıtlı mı diye bakmak için)."""
    now = _hal(db)
    held = _SON.get(neyi)
    if held and held[0] == now and time.monotonic() - held[1] < 2:
        return held[2]
    made = _kur(db, neyi)
    _SON[neyi] = (now, time.monotonic(), made)
    return made


def _hal(db):
    """Veritabanı değişti mi: dosyanın ve günlüğünün damgası, bu bağlantının henüz işlenmemiş yazmaları."""
    path, marks = _yer(db), []
    for name in (path, path + '-wal'):
        try:
            found = os.stat(name)
            marks.append((found.st_mtime_ns, found.st_size))
        except OSError:
            marks.append(None)
    return path, marks, id(db), db.total_changes


def _kur(db, neyi):
    sources = []
    for work, kind in _kitap_eserleri(db).items():
        if neyi == 'kitap' and kind != 'book':
            continue
        sources += [(ref, kind, body, None) for ref, body in _surumler(db, work)]
        sources += [('dosya:' + a, kind, a, (name, size)) for a, name, size in sahip_dosyalari(db, work)]
    if neyi != 'kitap' and _has(db, 'kitap_sorusu'):
        sources += [('soz:' + r[0], 'said', r[1], None) for r in db.execute(
            "SELECT id,metin FROM kitap_sorusu WHERE durum IN ('kitap',?) AND metin!=''",
            ('sorulu' if neyi == 'hepsi' else 'kitap',))]

    def texts():
        for ref, kind, body, asset in sources:
            text = _dosya_metni(db, body, *asset) if asset else body
            if kind == 'series':  # seri eserinde yalnız şiir; sahne planı, açıklama kitap metni değildir
                text = '\n'.join(siir(text, en_az=1))
            if text:
                yield text
    return _dizin((_yer(db), neyi, tuple(s[0] for s in sources)), texts, _adlar(db)) if sources else Dizin(())


def tasiyor(db, text):
    """Bu yazıda kitabın metni var mı?"""
    if not text or not _has(db, 'works'):
        return False
    return kitap(db).bul(_coz(text))[1]


def dize_sayisi(db, text):
    return kitap(db).bul(text)[0] if text and _has(db, 'works') else 0


def _coz(text):
    r"""JSON'da ``\u00fc`` diye yazılmış harfler açılır."""
    return re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), text) if '\\u0' in text else text


def gizle(db, text):
    """İstemden kitabın dizelerini çıkarır; yerine verilmediğini yazar. Çıkaramıyorsa istem gitmez."""
    index = kitap(db)
    if not index.bul(_coz(text))[1]:
        return text
    for start, end in reversed(index.bul(text)[2]):
        text = text[:start] + GIZLI + text[end:]
    if index.bul(_coz(text))[1]:
        raise RuntimeError(YOK_KANAL)
    return text


def fazla(db, text):
    """Yazıda, kitabın ücretsiz modele gidebilecek payından fazlası var mı?"""
    return bool(text) and _has(db, 'works') and Dizin._tasir(kitap(db).kapali(_coz(text)))


def kisalt(db, text):
    """Ücretsiz modele giden istem: kitabın dizelerinden yalnız açık pay kalır, kalanının yerine ``KISA`` yazılır. Döner: (istem, kısaldı mı)."""
    if not fazla(db, text):
        return text, False
    index = kitap(db)
    text = _coz(text)
    for start, end, _ in reversed(index.kapali(text)):
        text = text[:start] + KISA + text[end:]
    text = re.sub(r'\[…\](?:(?:\s|\\[nrt]|[,.;:!?/’-])*\[…\])+', KISA, text)
    if fazla(db, text):
        raise RuntimeError(YOK_KANAL)
    return text + KISA_KURAL, True


def tam_istedi(answer):
    return 'TAM METİN GEREK' in str(answer or '')[:200]


# ------------------------------------------------------------------ eser

def eser(db, work):
    """Kitabın kendisi ve serisi dışındaki eser: 'text' (kitabın metnini taşıyor) · 'name' (adı kitaba benziyor ve
    içinde sahibin metni var; kitaptan mı bilinmiyor) · 'none'."""
    import autonomy_policy
    row = db.execute('SELECT title,kind FROM works WHERE id=?', (work,)).fetchone()
    if not row:
        return 'none'
    files, versions = sahip_dosyalari(db, work), _surumler(db, work)
    said = _cevap(db, work, files)
    if said == 'kitap':
        return 'text'
    index = kitap(db)
    if index.parca and any(index.bul(t)[1] for t in _metinler(db, work, files, versions)):
        return 'text'
    if (files or versions) and said != 'degil' and autonomy_policy._legacy_is_book(row[0], row[1]) and not tamam(db):
        return 'name'
    return 'none'


def ucretsiz_olur(db, work):
    """ADR-080: korunan eserin işi ücretsiz modelde de yürür (metni kısaltılır). Kitaptan mı bilinmeyen metin önce sorulur."""
    import autonomy_policy
    return not work or not autonomy_policy.text_protected(db, work) or eser(db, work) != 'name' and bekleme_nedeni(db, work) != YOK_CEVAP


def _metinler(db, work, files, versions):
    """Eserdeki sahibin sözü: verdiği talimatlar, son metin, yüklediği dosyalar."""
    if _has(db, 'autonomous_goals'):
        yield from (r[0] for r in db.execute('SELECT goal FROM autonomous_goals WHERE work=?', (work,)))
    yield from (body for _, body in versions[:1])
    yield from (_dosya_metni(db, *f) for f in files)


def tamam(db):
    """Kitabın tamamı kayıtlı sayılır mı: o zaman bulunmayan metin kitaptan değildir."""
    return len(kitap(db, 'kitap').uzunluk) >= TAM_KITAP


def _cevap(db, work, files):
    """Sahibin bu eser için verdiği cevap; sonradan yeni dosya geldiyse "hayır" onu kapsamaz."""
    if not _has(db, 'kitap_sorusu'):
        return ''
    row = db.execute("SELECT durum,dosyalar FROM kitap_sorusu WHERE work=? AND durum!='sorulu' "
                     'ORDER BY created DESC,rowid DESC LIMIT 1', (work,)).fetchone()
    if not row or (row[0] == 'degil' and {f[0] for f in files} - set(json.loads(row[1]))):
        return ''
    return row[0]


def bekleme_nedeni(db, work):
    """Korunan eserin işi modelsiz kaldı: neden (ve emin değilse Meczup'un sorusu)."""
    if eser(db, work) != 'name':
        import autonomy_policy
        sure = kitap(db, 'kesin')
        asked = autonomy_policy.work_permission(db, work)['scope'] == 'text' and _cevap(
            db, work, sahip_dosyalari(db, work)) != 'kitap' and not any(
            sure.bul(t)[1] for t in _metinler(db, work, sahip_dosyalari(db, work), _surumler(db, work)))
        return YOK_CEVAP if asked else YOK_KANAL  # sohbete yazılan dizeler soruldu, cevap gelmedi
    initialize(db)
    row = db.execute("SELECT id FROM kitap_sorusu WHERE work=? AND durum='sorulu'", (work,)).fetchone()
    if not row:
        title = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()[0]
        identity = studio.identifier()
        db.execute("INSERT INTO kitap_sorusu VALUES(?,?,'',?,'sorulu',?)",
                   (identity, work, json.dumps([f[0] for f in sahip_dosyalari(db, work)]), studio.stamp()))
        text = (f'“{title}” eserindeki metin kitabından mı? Kitabındansa ücretsiz modele göndermem; '
                'değilse hemen sürdürürüm.')
        import chain_voice
        _sor(db, identity, work, text, 'meczup', chain_voice.say(db, 'meczup', 'kitap:' + identity, text))
    return YOK_CEVAP


# ------------------------------------------------------------------ sohbete yapıştırılan şiir

_LISTE = re.compile(r'^\s*(?:[-*•▪·+>#]|\d+\s*[.):\-]|[a-zçğıöşü]\))')


def siir(text, en_az=4):
    """Yazıdaki şiir gibi duran dizeler (art arda kısa satırlar); yoksa boş. Liste, komut dökümü ve düzyazı değildir."""
    lines = str(text or '').splitlines()
    if len([ln for ln in lines if ln.strip()]) < 3 and len(re.findall(r'\s/\s', str(text or ''))) >= 3:
        lines = [part for ln in lines for part in re.split(r'\s/\s', ln.rsplit(': ', 1)[-1])]
    best, held = [], []
    for line in [*lines, 'http://son']:
        words = _KELIME.findall(line)
        if not line.strip():
            continue
        if (1 <= len(words) <= 10 and len(line.strip()) <= 80 and not line.rstrip().endswith(':')
                and not _LISTE.match(line) and not re.search(r'\d|https?:|www\.|@', line)):
            held.append(line.strip())
            continue
        if len(held) > len(best):
            best = held
        held = []
    if len(best) < en_az or sum(len(_KELIME.findall(ln)) for ln in best) < 2.5 * len(best):
        return []
    if en_az > 1:
        if all(re.search(r'[.!?…]$', ln) for ln in best):
            return []  # her satırı biten cümleler: düz konuşma
        import anlama
        if sum(anlama.is_emri(ln) == 'kesin' for ln in best) * 4 >= len(best) * 3:
            return []  # alt alta yazılmış işler
    return best


def gelen(db, message):
    """Sahibin sohbete yazdığı söz: '' · 'kitap' (kitabın metni) · 'sorulu' (şiir gibi, kitaptan mı bilinmiyor; metin
    cevap gelene kadar korunur)."""
    if tasiyor(db, message):
        return 'kitap' if kitap(db, 'kesin').bul(message)[1] else 'sorulu'
    lines = siir(message)
    if not lines:
        return ''
    if re.search(r'\bkitab(?:im|imin|imdan|imdaki)\b', work_context.folded(message)):
        durum = 'kitap'  # sahip kendisi söyledi
    elif tamam(db) or _degil(db, lines):
        return ''
    else:
        durum = 'sorulu'
    initialize(db)
    db.execute("INSERT INTO kitap_sorusu VALUES(?,'',?,'[]',?,?)",
               (studio.identifier(), '\n'.join(lines), durum, studio.stamp()))
    return durum


def _sozler(db, durum):
    return [tuple(r) for r in db.execute("SELECT id,metin FROM kitap_sorusu WHERE durum=? AND metin!='' "
                                         'ORDER BY created DESC,rowid DESC', (durum,))] if _has(db, 'kitap_sorusu') else []


def _degil(db, lines):
    """Sahibin "kitaptan değil" dediği metin mi (dizelerin neredeyse hepsi)?"""
    return any(Dizin([text]).bul('\n'.join(lines))[0] * 10 >= len(lines) * 8 for _, text in _sozler(db, 'degil'))


def sohbet_cevabi():
    """Kitaptan mı bilinmeyen şiir: Meczup'un cevabı (0 token)."""
    return 'Bunu ücretsiz modele göndermeden önce sorayım: kitabındaki şiirlerin tamamı oraya gitmiyor. ' + SORU


def soruldu(db, conversation, turn):
    """Soru sohbette soruldu: aynı satır Bugün'e de düşer, cevabı buraya gelir."""
    row = next(iter(_sozler(db, 'sorulu')), None)
    if not row:
        return
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    if db.execute("UPDATE run_needs SET notice=? WHERE kind=? AND generation=? AND state='waiting'",
                  (turn, NEED, row[0])).rowcount:
        return
    first = row[1].splitlines()[0][:60]
    _sor(db, row[0], '', f'“{first}…” diye başlayan dizeler kitabından mı?', conversation, turn)


def _sor(db, identity, work, text, conversation, notice):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,generation,room,agent,text,conversation,notice,state,"
               "answer,created,updated) VALUES(?,?,?,?,-1,?,'','',?,?,?,'waiting','',?,?)",
               (need, NEED, need, work, identity, text, conversation, notice or '', now, now))


# ------------------------------------------------------------------ meczup_ihtiyac.OTHER arayüzü

def live(db, need):
    return need['state'] == 'waiting' and _has(db, 'kitap_sorusu') and bool(db.execute(
        "SELECT 1 FROM kitap_sorusu WHERE id=? AND durum='sorulu'", (need['generation'],)).fetchone())


def explicit(text):
    """Soru son söz değilken de cevabı: "kitabımdan", "kitaptan değil"."""
    low = work_context.folded(text)
    return len(low.split()) <= 5 and bool(re.search(r'\bkita(?:pt|b\w*d)an\b', low))


def _anla(text):
    """'kitap' · 'degil' · '' (cevap değil)."""
    low = work_context.folded(text).strip(' .!')
    if len(low.split()) > 10 or low.endswith('?'):
        return ''
    if re.search(r'\bdegil|^(hayir|yok|yoo)\b', low):
        return 'degil'
    if re.search(r'^(evet|aynen|tabii?|elbette|oyle|dogru)\b|\bkita(?:pt|b\w*d)an\b', low):
        return 'kitap'
    return ''


def _bitir(db, need_id, durum):
    import meczup_ihtiyac
    import stopped_runs
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, NEED)).fetchone()
    if not need or not live(db, dict(need)):
        raise ValueError('Bu soru artık cevap beklemiyor.')
    db.execute('UPDATE kitap_sorusu SET durum=? WHERE id=?', (durum, need['generation']))
    meczup_ihtiyac._finish(db, dict(need), 'answered' if durum == 'kitap' else 'declined', durum)
    stopped_runs.wake_model_waits(db)
    return dict(need)


def reply(database, need_id, text, *, via='sohbet', **_):
    import autonomy_policy
    durum = _anla(text) or ('kitap' if via != 'sohbet' and not str(text or '').strip() else '')  # düğme: "Evet, kitabımdan"
    if not durum:
        return None if via == 'sohbet' else '“Evet” ya da “hayır” demen yeter.'
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _bitir(db, need_id, durum)
        ready = autonomy_policy.book_text_channel_ready(db)
    if via == 'sohbet' and not need['work'] and (durum == 'degil' or ready):
        return None  # Meczup artık dizeleri görebilir; sohbet kendisi sürer
    if durum == 'degil':
        return 'Tamam, kitabından değil; sürdürüyorum.'
    return ('Tamam, kitabından; ' + ('yalnız ücretli anahtarla sürdürüyorum.' if ready else
                                     'ücretsiz modele yalnız az bir bölümünü veririm. Tamamını isteyen iş, ücretli anahtar ya da yerel model bağlanınca sürer.'))


def decline(database, need_id, *, via='sohbet'):
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        _bitir(db, need_id, 'degil')
    return 'Tamam, kitabından değil; sürdürüyorum.'
