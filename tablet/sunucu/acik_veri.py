"""L23 (GEL-027 C-Ek) · Açık veri kapıları: Vikipedi / Wikidata, OpenAlex, Crossref, arXiv (0 token, 0 $).

Oda bir işe başlarken konusunu bu kaynaklarda modelsiz arar; bulunanlar bilgi kasasına kart olarak yazılır ve oradan
gelir. Hangi kartın işe yaradığını okuyup süzmek modelin (odanın ajanı, Araştırmacı, Meczup) işidir. Dışarıya yalnız
sahibin talimatındaki konu kelimeleri (en çok altı) gider; dosya, metin ya da eser içeriği gitmez.

**İstek sınırları** (kaynakların kendi kuralları, 22 Aralık 2026'da bakıldı) bütün yürütücüler için ortaktır:

* arXiv: üç saniyede bir istek, tek bağlantı (info.arxiv.org/help/api/tou.html);
* Crossref: liste sorgusunda saniyede bir istek, tek bağlantı; iletişim adresi verilir (nazik havuz);
* Vikipedi ve Wikidata: tanıtan bir User-Agent zorunlu; ikisi tek sırada, saniyede bir istek;
* OpenAlex: Şubat 2026'dan beri anahtarsız günlük pay çok küçük; günde on arama, dolunca ertesi gün.

"Yavaşla" (429, 403, 5xx) diyen kaynak, istediği süre kadar (yoksa bir saatten başlayıp katlanarak) dinlendirilir.

**Refleks.** Başlangıçta araştıran odalar bütün kapılara, ötekiler yalnız ansiklopediye bakar. Odanın son sekiz işinde
kartları hiç kullanılmayan kapı o odada atlanır, her beş atlamada bir yeniden denenir.
"""
from __future__ import annotations

import html
import http.client
import json
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

import bilgi_kasasi
import build_info
import work_context
import workspace_tools as studio

CONTACT = 'destek@meczup.org'
AGENT = f'MeczupAtolye/{build_info.VERSION} ({CONTACT})'
TIMEOUT = 12
MAX_BYTES = 1024 * 1024

# kapı: (ortak sıra, istekler arası saniye, günlük istek sınırı)
KAPILAR = {
    'wikipedia': ('wikimedia', 1.0, 600),
    'wikidata': ('wikimedia', 1.0, 300),
    'openalex': ('openalex', 1.0, 10),
    'crossref': ('crossref', 1.0, 300),
    'arxiv': ('arxiv', 3.0, 300),
    'commons': ('wikimedia', 1.0, 200),  # B8: serbest görsel
    'met': ('met', 1.0, 200),
}
ANSIKLOPEDI = ('wikipedia', 'wikidata')
AKADEMIK = ('openalex', 'crossref', 'arxiv')
ARASTIRAN = ('Tasarı', 'analysis', 'finance')
# Başlangıç davranışı; sonrasını ölçüm belirler (``kapilar``).
ODA_KAPILARI = {room: ANSIKLOPEDI + AKADEMIK for room in ARASTIRAN}
ODA_KAPILARI['Redaktör'] = ANSIKLOPEDI + ('openalex', 'crossref')
YARATICI = ('Müzisyen', 'Kurgu')
_KURMACA = re.compile(r'\b(siir\w*|guft\w*|sarki\w*|beste\w*|soz(?:u|ler\w*)?|oyku\w*|hikaye\w*|masal\w*|roman\w*)\b')

FOUND_DAYS = 30           # aynı konu bu süre içinde aynı kapıda yeniden aranmaz
EMPTY_DAYS = 3            # sonuç çıkmadıysa daha erken yeniden denenir
WINDOW = 8                # refleks: odanın bu kapıdan kart aldığı son iş sayısı
EXPLORE_EVERY = 5
BUDGET_SECONDS = 25       # bir işin başında açık veriye ayrılan en çok süre


class Dinlen(RuntimeError):
    """Kaynak "yavaşla" dedi; ``seconds``: istediği bekleme (söylemediyse None)."""

    def __init__(self, seconds=None):
        super().__init__('Kaynak istek sınırına ulaştı.')
        self.seconds = seconds


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS acik_veri_sinir(
        kapi TEXT PRIMARY KEY, gun TEXT NOT NULL, istek INTEGER NOT NULL, dinlen TEXT NOT NULL DEFAULT '',
        pespese INTEGER NOT NULL DEFAULT 0)""")
    db.execute("""CREATE TABLE IF NOT EXISTS acik_veri_atlama(
        oda TEXT NOT NULL, kapi TEXT NOT NULL, atlanan INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(oda, kapi))""")


# ------------------------------------------------------------------ ağ

class AgYok(RuntimeError):
    """Ağa ulaşılamadı; öteki kapılar da beklemesin, arama sonra yeniden denenir."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _retry_after(headers):
    value = str((headers or {}).get('Retry-After') or '').strip()
    if value.isdigit():
        return int(value)
    try:
        return max(0, int((parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()))
    except (TypeError, ValueError):
        return None


def getir(url, limit=MAX_BYTES):
    """Sabit açık veri adreslerinden bayt okur. Testler bunu taklit eder; gerçek ağa yalnız buradan çıkılır."""
    request = urllib.request.Request(url, headers={'User-Agent': AGENT, 'Accept': 'application/json, application/atom+xml' if limit == MAX_BYTES else 'image/jpeg, image/png'})
    try:
        with urllib.request.build_opener(_NoRedirect()).open(request, timeout=TIMEOUT) as response:
            raw = response.read(limit + 1)
    except urllib.error.HTTPError as exc:
        with exc:
            if exc.code in (403, 409, 429) or exc.code >= 500:
                raise Dinlen(_retry_after(exc.headers)) from None
        raise ValueError(f'Açık veri kaynağı HTTP {exc.code}') from None
    if len(raw) > limit:
        raise ValueError('Açık veri yanıtı çok büyük.')
    return raw


_SIRA = {lane: [threading.Lock(), 0.0] for lane, _, _ in KAPILAR.values()}


def _izin(db, kapi, now):
    """Günlük pay ve dinlenme: istek gönderilebilir mi; gönderilecekse sayar."""
    today = now.date().isoformat()
    row = db.execute('SELECT * FROM acik_veri_sinir WHERE kapi=?', (kapi,)).fetchone()
    if row and row['dinlen'] > now.isoformat():
        return False
    used = row['istek'] if row and row['gun'] == today else 0
    if used >= KAPILAR[kapi][2]:
        return False
    db.execute('INSERT INTO acik_veri_sinir(kapi,gun,istek) VALUES(?,?,1) ON CONFLICT(kapi) DO UPDATE SET '
               'gun=excluded.gun,istek=?', (kapi, today, used + 1))
    return True


def _dinlendir(database, kapi, seconds, now):
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT pespese FROM acik_veri_sinir WHERE kapi=?', (kapi,)).fetchone()
        run = (row['pespese'] if row else 0) + 1
        if kapi == 'openalex' and not seconds:  # günlük pay UTC gece yarısı yenilenir
            until = (now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
        else:
            until = now + timedelta(seconds=seconds or min(24, 2 ** (run - 1)) * 3600)
        # Kaynağın dinlenmesi ortak sıradaki öteki kapıyı da kapsar (Vikipedi ve Wikidata aynı kurumun).
        for name, (lane, _, _) in KAPILAR.items():
            if lane == KAPILAR[kapi][0]:
                db.execute('INSERT INTO acik_veri_sinir(kapi,gun,istek,dinlen,pespese) VALUES(?,?,0,?,?) '
                           'ON CONFLICT(kapi) DO UPDATE SET dinlen=excluded.dinlen,pespese=excluded.pespese',
                           (name, now.date().isoformat(), until.isoformat(), run))


def _iste(database, kapi, url, **ek):
    """Kapının sırasına girer, aralığı bekler, ister. Döner: bayt (b'' = kaynak sorguyu reddetti) ya da None (günlük
    pay dolu ya da kaynak dinleniyor). Ağ yoksa ``AgYok``."""
    lane, gap, _ = KAPILAR[kapi]
    lock, _ = _SIRA[lane]
    with lock:  # aynı anda tek bağlantı
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            if not _izin(db, kapi, datetime.now(timezone.utc)):
                return None
        wait = _SIRA[lane][1] + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            raw = getir(url, **ek)
        except Dinlen as exc:
            _dinlendir(database, kapi, exc.seconds, datetime.now(timezone.utc))
            return None
        except ValueError:
            return b''
        except (OSError, http.client.HTTPException) as exc:
            raise AgYok(str(exc)) from None
        finally:
            _SIRA[lane][1] = time.monotonic()
        with database() as db:
            db.execute("UPDATE acik_veri_sinir SET pespese=0,dinlen='' WHERE kapi=? AND pespese>0", (kapi,))
        return raw


# ------------------------------------------------------------------ kapılar: yanıt → kart

def _duz(text):
    text = re.sub(r'<[^>]+>', ' ', str(text or ''))
    return ' '.join(html.unescape(text).split())


def _json(raw):
    found = json.loads(raw)
    if not isinstance(found, dict):
        raise ValueError('beklenmeyen yanıt')
    return found


def wikipedia_url(q, dil):
    return f'https://{dil}.wikipedia.org/w/api.php?' + urlencode({
        'action': 'query', 'format': 'json', 'formatversion': 2, 'generator': 'search', 'gsrsearch': q, 'gsrlimit': 3,
        'gsrnamespace': 0, 'prop': 'extracts|info|langlinks|pageprops', 'exintro': 1, 'explaintext': 1, 'exlimit': 'max',
        'inprop': 'url', 'lllang': 'en' if dil == 'tr' else 'tr', 'lllimit': 10, 'ppprop': 'disambiguation', 'maxlag': 5})


def wikipedia(raw, dil='tr'):
    data = _json(raw)
    if (data.get('error') or {}).get('code') in ('maxlag', 'ratelimited'):
        raise Dinlen(60)
    out = []
    for page in sorted((data.get('query') or {}).get('pages') or [], key=lambda p: p.get('index', 99)):
        text = _duz(page.get('extract'))
        if len(text) < 40 or 'disambiguation' in (page.get('pageprops') or {}):
            continue
        links = page.get('langlinks') or []
        out.append({'id': f"{dil}-{page['pageid']}", 'ad': page['title'], 'url': str(page.get('fullurl') or ''),
                    'metin': text[:1800], 'en': (links[0].get('title') or '') if links and dil == 'tr' else ''})
    return out


def wikidata_url(q):
    return 'https://www.wikidata.org/w/api.php?' + urlencode({
        'action': 'wbsearchentities', 'format': 'json', 'search': q, 'language': 'tr', 'uselang': 'tr', 'type': 'item',
        'limit': 2, 'maxlag': 5})


def wikidata(raw):
    data = _json(raw)
    if (data.get('error') or {}).get('code') in ('maxlag', 'ratelimited'):
        raise Dinlen(60)
    return [{'id': r['id'], 'ad': r['label'], 'url': 'https://www.wikidata.org/wiki/' + r['id'],
             'metin': f"{r['label']}: {_duz(r['description'])}"}
            for r in data.get('search') or [] if r.get('label') and r.get('description') and re.fullmatch(r'Q\d+', r.get('id', ''))]


def openalex_url(q):
    return 'https://api.openalex.org/works?' + urlencode({
        'search': q, 'per_page': 4, 'mailto': CONTACT,
        'select': 'id,doi,display_name,publication_year,cited_by_count,abstract_inverted_index'})


def _ozet(index):
    places = [(at, word) for word, spots in (index or {}).items() for at in spots]
    return ' '.join(word for _, word in sorted(places))


def _yayin(title, year, extra, abstract):
    head = _duz(title) + (f' ({year})' if year else '') + (f' · {extra}' if extra else '')
    return head + ('\n' + _duz(abstract)[:1400] if abstract else '')


def openalex(raw):
    return [{'id': str(r['id']).rsplit('/', 1)[-1], 'ad': _duz(r['display_name'])[:240], 'url': r.get('doi') or r['id'],
             'metin': _yayin(r['display_name'], r.get('publication_year'),
                             f"{r.get('cited_by_count') or 0} atıf", _ozet(r.get('abstract_inverted_index')))}
            for r in _json(raw).get('results') or [] if r.get('id') and r.get('display_name')]


def crossref_url(q):
    return 'https://api.crossref.org/works?' + urlencode({
        'query.bibliographic': q, 'rows': 4, 'mailto': CONTACT,
        'select': 'title,DOI,published,container-title,abstract'})


def crossref(raw):
    out = []
    for r in (_json(raw).get('message') or {}).get('items') or []:
        doi, titles = str(r.get('DOI') or ''), r.get('title') or []
        if not titles or not re.fullmatch(r'10\.\d{4,9}/[^\s?#]+', doi):
            continue
        year = ((r.get('published') or {}).get('date-parts') or [[None]])[0][0]
        out.append({'id': doi, 'ad': _duz(titles[0])[:240], 'url': 'https://doi.org/' + doi,
                    'metin': _yayin(titles[0], year, _duz((r.get('container-title') or [''])[0]), r.get('abstract'))})
    return out


def arxiv_url(q):
    words = re.findall(r'\w{3,}', q)[:5]
    return 'https://export.arxiv.org/api/query?' + urlencode({
        'search_query': ' AND '.join('all:' + w for w in words), 'max_results': 3, 'sortBy': 'relevance'})


def arxiv(raw):
    if b'<!DOCTYPE' in raw[:2000].upper():
        raise ValueError('beklenmeyen yanıt')
    atom, out = '{http://www.w3.org/2005/Atom}', []
    for entry in ET.fromstring(raw).findall(atom + 'entry'):
        link, title = (entry.findtext(atom + 'id') or '').strip(), _duz(entry.findtext(atom + 'title'))
        if '/abs/' not in link or not title:
            continue
        out.append({'id': link.rsplit('/abs/', 1)[1], 'ad': title[:240], 'url': link.replace('http://', 'https://', 1),
                    'metin': _yayin(title, (entry.findtext(atom + 'published') or '')[:4], 'ön baskı',
                                    entry.findtext(atom + 'summary'))})
    return out


# ------------------------------------------------------------------ arama

def _uyan(cards, *queries, title=False):
    """Aranan konuyu gerçekten anan kartlar (akademik dizinler hep bir şey döndürür). ``title``: ansiklopedi
    maddesinde konunun bir kelimesi başlıkta geçiyorsa da yeter ("Zeytinyağı" maddesi)."""
    kept = []
    for card in cards:
        words = re.findall(r'[a-z0-9_]+', work_context.folded(card['ad'] + ' ' + card['metin']))
        for query in queries:
            stems = bilgi_kasasi.kokler(query)
            hit = sum(any(w.startswith(s) for w in words) for s in stems)
            head = re.findall(r'[a-z0-9_]+', work_context.folded(card['ad'])) if title else []
            if stems and (hit >= min(2, len(stems)) or any(w.startswith(s) for s in stems for w in head)):
                kept.append(card)
                break
    return kept


def _yeni_mi(db, key, kapi, now):
    row = db.execute('SELECT * FROM kasa_arama WHERE anahtar=? AND kapi=?', (key, kapi)).fetchone()
    if not row:
        return True
    days = FOUND_DAYS if row['bulunan'] else EMPTY_DAYS
    return row['created'] < (now - timedelta(days=days)).isoformat()


def _cevir(kapi, raw, *args):
    try:
        return globals()[kapi](raw, *args)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, ET.ParseError):
        return []


def ara(database, kapilar, words, *, seconds=BUDGET_SECONDS, force=False):
    """Konuyu verilen kapılarda arar, uyan kartları kasaya yazar. Döner: yazılan kart sayısı."""
    if not words or not bilgi_kasasi.AG.is_set():
        return 0
    deadline = time.monotonic() + seconds
    query, key, now = ' '.join(words), bilgi_kasasi.anahtar(words), datetime.now(timezone.utc)
    total = 0
    with database() as db:
        due = [k for k in kapilar if force or _yeni_mi(db, key, k, now)]
        row = db.execute("SELECT bulunan,ceviri FROM kasa_arama WHERE anahtar=? AND kapi='wikipedia'", (key,)).fetchone()
    # Konunun İngilizce adı Vikipedi'nin dil bağlantısından gelir: çeviri için model gerekmez.
    english, article = (row['ceviri'], row['bulunan']) if row else ('', 0)
    for kapi in due:
        if time.monotonic() > deadline or not bilgi_kasasi.AG.is_set():
            break
        cards, asked = [], False
        try:
            if kapi == 'wikipedia':
                for q in dict.fromkeys((query, ' '.join(words[:2]), words[0])):  # bütün konu → ilk sözleri
                    raw = _iste(database, kapi, wikipedia_url(q, 'tr'))
                    asked = asked or raw is not None
                    cards = _uyan(_cevir(kapi, raw, 'tr'), query, title=True) if raw else []
                    if cards or raw is None:
                        break
                english = next((c['en'] for c in cards if c['en']), english)
                if not cards and raw is not None:  # Türkçe madde yoksa İngilizcesi
                    raw = _iste(database, kapi, wikipedia_url(query, 'en'))
                    cards = _uyan(_cevir(kapi, raw, 'en'), query, title=True) if raw else []
                article = len(cards)
            elif kapi == 'wikidata' and article:
                continue  # maddesi var; kısa tanım ayrıca istenmez
            elif kapi == 'arxiv' and not english:
                continue  # arXiv İngilizce; konunun İngilizce adı bulunmadan aranmaz
            else:
                q = {'wikidata': words[0], 'arxiv': english,
                     'openalex': english or query}.get(kapi, query)
                raw = _iste(database, kapi, globals()[kapi + '_url'](q))
                asked = raw is not None
                cards = (_uyan(_cevir(kapi, raw), query, *([english] if english else []), title=kapi == 'wikidata')
                         if raw else [])
        except Dinlen as exc:
            _dinlendir(database, kapi, exc.seconds, datetime.now(timezone.utc))
            continue
        except AgYok:
            break
        if not asked:
            continue  # günlük pay dolu ya da kaynak dinleniyor: "arandı" sayılmaz
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            for card in cards:
                bilgi_kasasi.yaz(db, f"acik:{kapi}:{card['id']}", kapi, [('', card['metin'])], ad=card['ad'],
                                 url=card['url'], konu=query, imza='1')
            db.execute('INSERT OR REPLACE INTO kasa_arama(anahtar,kapi,bulunan,created,ceviri) VALUES(?,?,?,?,?)',
                       (key, kapi, len(cards), studio.stamp(), english))
        total += len(cards)
    return total


# ------------------------------------------------------------------ açık arşiv görseli (B8, ADR-046)

GORSEL_BYTES = 6 * 1024 * 1024
GORSEL_EN = 1280
GORSEL_YERI = re.compile(r'https://(?:upload\.wikimedia\.org|images\.metmuseum\.org)/')


def commons_url(q):
    return 'https://commons.wikimedia.org/w/api.php?' + urlencode({
        'action': 'query', 'format': 'json', 'formatversion': 2, 'generator': 'search', 'gsrnamespace': 6, 'gsrlimit': 12,
        'gsrsearch': q + ' filetype:bitmap haslicense:unrestricted', 'prop': 'imageinfo', 'iiprop': 'url|mime|size|extmetadata',
        'iiurlwidth': GORSEL_EN, 'iiextmetadatafilter': 'License|LicenseShortName|Copyrighted|Restrictions|ObjectName|Artist', 'maxlag': 5})


def _serbest(meta):
    """Yalnız CC0 ya da kamu malı; kişilik hakkı, marka gibi başka bir sınır yazıyorsa alınmaz. Döner: lisans adı ya da ''."""
    read = lambda key: _duz((meta.get(key) or {}).get('value')).strip().lower()
    code = read('License')
    if read('Restrictions') or read('Copyrighted') == 'true' and not code.startswith('cc0'):
        return ''
    return 'CC0' if re.fullmatch(r'cc0|cc-zero', code) else 'Kamu malı' if re.fullmatch(r'pd(?:-.*)?|public domain', code) else ''


def commons(raw):
    data = _json(raw)
    if (data.get('error') or {}).get('code') in ('maxlag', 'ratelimited'):
        raise Dinlen(60)
    out = []
    for page in sorted((data.get('query') or {}).get('pages') or [], key=lambda p: p.get('index', 99)):
        info = (page.get('imageinfo') or [{}])[0]
        meta, link = info.get('extmetadata') or {}, str(info.get('thumburl') or info.get('url') or '')
        licence = _serbest(meta)
        if not licence or info.get('mime') not in ('image/jpeg', 'image/png') or min(info.get('width') or 0, info.get('height') or 0) < 700 or not GORSEL_YERI.match(link):
            continue
        name = re.sub(r'^File:|\.\w{3,4}$', '', page['title']).replace('_', ' ')
        out.append({'ad': _duz(name)[:160], 'gorsel': link, 'url': str(info.get('descriptionurl') or ''), 'lisans': licence, 'kaynak': 'Wikimedia Commons',
                    'yapan': _duz((meta.get('Artist') or {}).get('value'))[:80]})
    return out


def met_url(q):
    return 'https://collectionapi.metmuseum.org/public/collection/v1/search?' + urlencode({'hasImages': 'true', 'isPublicDomain': 'true', 'title': 'true', 'q': q})


def met(raw):
    """The Met'in tek eser kaydı; yalnız müzenin "kamu malı" dediği."""
    r = _json(raw)
    link = str(r.get('primaryImageSmall') or '')
    if r.get('isPublicDomain') is not True or not GORSEL_YERI.match(link):
        return []
    return [{'ad': _duz(r.get('title'))[:160], 'gorsel': link, 'url': str(r.get('objectURL') or ''), 'lisans': 'CC0', 'kaynak': 'The Met',
             'yapan': _duz(r.get('artistDisplayName'))[:80]}]


def _gorsel_mi(raw):
    return raw[:3] == b'\xff\xd8\xff' or raw[:8] == b'\x89PNG\r\n\x1a\n'


def gorsel(database, words, *, atla=(), seconds=BUDGET_SECONDS):
    """Konunun açık arşivde serbest (CC0 / kamu malı) görseli: {'ad', 'url', 'lisans', 'kaynak', 'yapan', 'bayt'} ya da None. Dışarıya yalnız
    konu sözleri gider. Konunun İngilizce adı Vikipedi'den; görselin adında o söz geçmiyorsa alınmaz. ``atla``: beğenilmeyen adresler."""
    if not words or not bilgi_kasasi.AG.is_set():
        return None
    ara(database, ('wikipedia',), words, seconds=seconds)
    with database() as db:
        row = db.execute("SELECT ceviri FROM kasa_arama WHERE anahtar=? AND kapi='wikipedia'", (bilgi_kasasi.anahtar(words),)).fetchone()
    english = re.sub(r'\s*\([^)]*\)', '', row['ceviri']) if row else ''
    deadline = time.monotonic() + seconds
    for q in dict.fromkeys(x for x in (english, ' '.join(words)) if x):
        stems = bilgi_kasasi.kokler(q)
        uyar = lambda name: stems and all(any(w.startswith(s) for w in re.findall(r'[a-z0-9_]+', work_context.folded(name))) for s in stems)
        try:
            raw = _iste(database, 'commons', commons_url(q))
            cards = [c for c in _cevir('commons', raw) if uyar(c['ad'])] if raw else []
            if not cards and q == english:
                raw = _iste(database, 'met', met_url(q))
                try:
                    ids = [int(i) for i in (_json(raw).get('objectIDs') or [])[:3]] if raw else []
                except (ValueError, TypeError):
                    ids = []
                for identity in ids:
                    raw = _iste(database, 'met', f'https://collectionapi.metmuseum.org/public/collection/v1/objects/{identity}')
                    cards += [c for c in _cevir('met', raw) if uyar(c['ad'])] if raw else []
            for card in cards:
                if card['url'] in atla or time.monotonic() > deadline:
                    continue
                raw = _iste(database, 'commons' if card['kaynak'] == 'Wikimedia Commons' else 'met', card['gorsel'], limit=GORSEL_BYTES)
                if raw and _gorsel_mi(raw):
                    return {**card, 'bayt': raw}
        except Dinlen as exc:
            _dinlendir(database, 'commons', exc.seconds, datetime.now(timezone.utc))
        except AgYok:
            return None
    return None


# ------------------------------------------------------------------ hangi oda, hangi kapı

def gerekli(room, goal):
    """Bu işte ansiklopedi ya da makale işe yarar mı: kurmaca metin ve müzik/görüntü üretimi, talimat araştırma
    istemedikçe açık veriye çıkmaz (şiire ansiklopedi sokulmaz)."""
    import character_engine
    asks = character_engine.wants_live_research('', goal) or bool(re.search(r'\b(kaynak|makale|nedir|tarih\w*)\b', work_context.folded(goal)))
    if asks:
        return True
    return room not in YARATICI and not _KURMACA.search(work_context.folded(goal))


def kapilar(db, room, *, count=True):
    """Odanın kapıları: başlangıç davranışı, ölçülen kullanımla ayarlanır. ``count=False``: yalnız bakar."""
    out = []
    for kapi in ODA_KAPILARI.get(room, ANSIKLOPEDI):
        runs = db.execute('SELECT run,MAX(kullanildi) AS ok FROM kasa_kullanim WHERE oda=? AND tur=? AND olculdu=1 '
                          'GROUP BY run ORDER BY MAX(created) DESC LIMIT ?', (room, kapi, WINDOW)).fetchall()
        if len(runs) >= WINDOW and not any(r['ok'] for r in runs):
            if not count:
                continue
            db.execute('INSERT INTO acik_veri_atlama VALUES(?,?,1) ON CONFLICT(oda,kapi) DO UPDATE SET '
                       'atlanan=atlanan+1', (room, kapi))
            skipped = db.execute('SELECT atlanan FROM acik_veri_atlama WHERE oda=? AND kapi=?', (room, kapi)).fetchone()[0]
            if skipped % EXPLORE_EVERY:
                continue
        out.append(kapi)
    return out


def oda_icin(database, room, work, goal, words, *, count=True):
    """Oda işe başlarken (ya da sırasını beklerken) konusunu kendi kapılarında arar."""
    import autonomy_policy
    if not words or not bilgi_kasasi.AG.is_set() or not gerekli(room, goal):
        return 0
    with database() as db:
        if autonomy_policy.text_protected(db, work):
            return 0  # kitap işinin kelimeleri dışarı çıkmaz
        chosen = kapilar(db, room, count=count)
    return ara(database, chosen, words)


def tur(database, stop=None):
    """Arka plan (model yok): yürüyen işlerde sırasını bekleyen odaların konusu önceden aranır; bir işte verilmiş ve
    tarihi geçmiş kart yenilenir. Bir turda en çok bir konu; sınırlar yukarıdakiyle aynı."""
    if not bilgi_kasasi.AG.is_set():
        return 0
    import autonomy_policy
    now, job = datetime.now(timezone.utc), None
    with database() as db:
        for r in db.execute("SELECT p.work,p.contract,w.title FROM personal_runs p JOIN hierarchy_chains c ON c.run=p.id "
                            "JOIN works w ON w.id=p.work WHERE c.state='running' ORDER BY p.created DESC LIMIT 12").fetchall():
            try:
                contract = json.loads(r['contract'])
            except ValueError:
                continue
            goal = str(contract.get('goal') or '')
            words = bilgi_kasasi.konu_kelimeleri(goal, r['title'])
            key = bilgi_kasasi.anahtar(words)
            for stage in contract.get('stages') or []:
                room = stage.get('room', '')
                # Yalnız her zaman kayıt bırakan kapılara bakılır (Wikidata ve arXiv koşullu aranır); yoksa aynı konu
                # her turda "bekliyor" görünür.
                if words and gerekli(room, goal) and not autonomy_policy.text_protected(db, r['work']) and any(
                        _yeni_mi(db, key, k, now) for k in kapilar(db, room, count=False) if k in ('wikipedia', 'crossref')):
                    job = (room, r['work'], goal, words)
                    break
            if job:
                break
        stale = None if job else db.execute(
            f"SELECT k.ref,k.tur,k.konu FROM kasa_kaynak k WHERE k.tur IN ({','.join('?' * len(KAPILAR))}) "
            "AND k.gecerli!='' AND k.gecerli<? AND EXISTS(SELECT 1 FROM kasa_kullanim u WHERE u.ref=k.ref) "
            "AND NOT EXISTS(SELECT 1 FROM kasa_arama t WHERE t.anahtar=k.ref AND t.created>?) LIMIT 1",
            (*KAPILAR, now.date().isoformat(), (now - timedelta(days=EMPTY_DAYS)).isoformat())).fetchone()
    if stop is not None and stop.is_set():
        return 0
    if job:
        return oda_icin(database, *job, count=False)
    if stale:
        with database() as db:  # kaynakta artık çıkmayan kart üç gün sonra yeniden denenir, her turda değil
            db.execute("INSERT OR REPLACE INTO kasa_arama(anahtar,kapi,bulunan,created) VALUES(?,'yenile',0,?)",
                       (stale['ref'], studio.stamp()))
        return ara(database, [stale['tur']], stale['konu'].split(), force=True)
    return 0
