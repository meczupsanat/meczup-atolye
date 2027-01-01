"""Anlama: sahibin sözü hangi işten, hangi eserden? (ADR-030; 23 Aralık 2026, sahibin onayladığı tek tasarım)

Bu soruya tek yer cevap verir; sohbet yolları buraya sorar (0 token).

* **Ad.** Söz, Atölye'nin kendi işlerinin ve eserlerinin adlarıyla karşılaştırılır; adın bir parçası yeter
  ("fener yazısını" → "Fener bekçileri üzerine kısa bir yazı"). Kelime listesi değil, kayıtlı adlar ve Türkçenin ekleri
  konuşur: iki kelime ortak kökten sonra yalnız çekim ekiyle ayrılıyorsa aynıdır (kedi/kedileri; değişiklik/değiştir
  değil). "Kedi yazısı**nı**" var olan bir şeyi anlatır; "kedi üzerine **bir** yazı" yeni iştir.
* **Emin değilse sorar.** Ad yoksa ve birden çok iş bekliyorsa, ad iki işe uyuyorsa ya da öyle bir iş yoksa.
* **Defter.** Sorunun cevabı ("fener" deyince hangisi) defterine yazılır, aynı söz bir daha sorulmaz. "Onu demedim"
  yapılanı geri alır ve defteri düzeltir. Kaç kez sorduğu ve yanıldığı sayılır (``sayim``).
* Dışarı çıkan yazı yalnız açık sözle ve belli bir işle gider; defter bunu gevşetmez.
"""
import json
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import chain_keeper
import chain_voice
import platform_metni
import meczup_routing
import work_context
import workspace_tools as studio

SORU_SAATI = timedelta(hours=12)
MODEL_NEDENI = 'Model iş istediğini düşündü.'
BELIRSIZ = 'belirsiz'  # sorunun nedeni: hangi iş değil, ne istendiği belli değildi
COK = 5  # soruda en çok bu kadar ad sayılır


# ------------------------------------------------------------------ kelime ve ek

_DUZ = str.maketrans('âîû', 'aiu')
_KELIME = re.compile(r"([a-zçğıöşü0-9]+)(?:['’]([a-zçğıöşü]+))?")
# Çekim ekleri: çoğul, iyelik, durum, "-ki". Yapım ekleri (-lik, -ci, -tir…) burada yoktur; onlar başka kelimedir.
_EK = (r'(?:l[ae]r|[ıiuü]m[ıiuü]z|[ıiuü]n[ıiuü]z|[ıiuü]m|n?[ıiuü]n|s?[ıiuü]|y[ıiuü]|n[ıiuü]|[yn]?[ae]|n?[dt][ae]n?|y?l[ae]|ki)')
_CEKIM = re.compile('(?:' + _EK + '){0,4}')
_YUMUSAK = str.maketrans('ğbcd', 'kpçt')
# İyelik + durum ("yazısını", "klibine", "metninin", "kapağından"): var olan, belli bir şey.
_BELLI = re.compile(r'\w+(?:s?[ıiuü])n(?:[ıiuü]n?|[ae]|d[ae]n?)')
_BELLI_YALIN = re.compile(r'\w+(?:[ıiuü]|[ae]|[ıiuü]n)')
_IYELIK = re.compile(r'\w+s?[ıiuü]')
_ILGEC = re.compile(r'(?:üzerin|hakkın|konusun|için|ile|gibi|dair|konulu)\w*')
_GOSTEREN = frozenset('bu şu o son en ilk bir her tüm bütün hepsi bana bize sana lütfen hemen şimdi artık ve ya da de '
                      'ama önce sonra yeni eski aynı bizim benim senin güzel kısa uzun'.split())
# İşe söylenen söz, işin adının parçası değildir ("fener yazısını düzelt").
_EMIR = re.compile(chain_keeper._REVISE.pattern + '|' + chain_keeper._SHARE.pattern + r'|^sil|^göster|^getir')
_HEPSI = re.compile(r'(?:hepsi|tümü|tamamı)(?:n[ıiuüea]\w*)?')


def kucuk(text):
    return str(text or '').replace('I', 'ı').replace('İ', 'i').lower().translate(_DUZ)


def kelimeler(text):
    """[(kelime, kesme ekinden sonrası, başlangıç, bitiş)] — Türkçe harfler korunur (önü ≠ onu, su ≠ şu)."""
    return [(m.group(1), m.group(2) or '', m.start(), m.end()) for m in _KELIME.finditer(kucuk(text))]


def ayni(a, b, en_az=3):
    """Aynı kelimenin iki çekimi mi? Ortak kök en az ``en_az`` harf; kalan yalnız çekim eki."""
    if a == b:
        return True
    for n in range(min(len(a), len(b)), en_az - 1, -1):
        x, y = a[:n], b[:n]
        if x == y or (x[:-1] == y[:-1] and x.translate(_YUMUSAK) == y.translate(_YUMUSAK)):
            if _CEKIM.fullmatch(a[n:]) and _CEKIM.fullmatch(b[n:]):
                return True
    return False


def _bicim(word):
    """İşin biçimi ya da parçası (yazı, klip, kapak…); konu değildir."""
    if _ILGEC.fullmatch(word):
        return False
    for n in range(len(word), 2, -1):  # "yazısını" → "yazı": ek düşünce de aynı biçimdir
        if _CEKIM.fullmatch(word[n:]):
            for root in {word[:n], word[:n - 1] + word[n - 1].translate(_YUMUSAK)}:  # klibi → klip, kapağı → kapak
                root = work_context.folded(root)
                if meczup_routing._GENERIC.fullmatch(root) or meczup_routing._PART.fullmatch(root):
                    return True
    return False


def _konu(text):
    return [w for w, _, _, _ in kelimeler(text) if len(w) >= 3 and w not in _GOSTEREN and not _ILGEC.fullmatch(w)
            and not _bicim(w)]


# ------------------------------------------------------------------ adıyla anılan

def _ad(title, goal=''):
    first = meczup_routing.new_work_title(goal) if str(goal or '').strip() else ''  # sondaki emir fiili ad değildir
    return {'ad': _konu(title), 'hedef': _konu(first), 'bicim': [w for w, _, _, _ in kelimeler(f'{title} {first}')
                                                                 if len(w) >= 3 and _bicim(w)]}


def an(message, items, *, sinir=None):
    """Söz hangi kayıtları anıyor? items: [{'title','goal'…}]. Döner: {'bulunan','belli','soz','kalan','bilinmeyen'}.

    ``belli``: "fener yazısını", "feneri", "Eşik'i" gibi var olan bir şeyi anlatan söz. ``soz``: sahibin o işi anarken
    kullandığı kelimeler (defterin anahtarı). ``kalan``: ad çıkarılınca geriye kalan, yani istek. ``bilinmeyen``:
    "balina yazısını" deyip karşılığı bulunmayan ad."""
    words = kelimeler(message)[:80]
    if sinir is not None:
        words = [w for w in words if w[2] < sinir]
    plain = not re.search('[çğıöşü]', kucuk(message))  # Türkçe harfsiz yazılmış: adlar da harfsiz karşılaştırılır

    def esit(a, b):
        return ayni(a, b) or (plain and ayni(a, work_context.folded(b)))
    said = work_context.folded(message)
    best, found, spans, anilan = 0, [], {}, []
    for item in items:
        name = _ad(item['title'], item.get('goal'))
        hits = [i for i, (w, _, _, _) in enumerate(words) if len(w) >= 3 and w not in _GOSTEREN and not _bicim(w)
                and not _yayin(w) and not _degisim(w)  # "paylaş" emirdir, "Paylaşım takvimi"nin adı değil
                and any(esit(w, n) for n in name['ad'] + name['hedef'])]
        full = work_context.folded(item['title']).strip()
        whole = len(full) >= 3 and re.search(r'(?<![a-z0-9])' + re.escape(full) + r'(?![a-z0-9])', said)
        if whole and not hits:  # adı yalnız biçim sözü olan eser ("Kapak")
            hits = [i for i, w in enumerate(words) if whole.start() <= w[2] < whole.end()]
        if not hits:
            continue
        own = {n for i in hits for n in name['ad'] if esit(words[i][0], n)}
        extra = {n for i in hits for n in name['hedef'] if esit(words[i][0], n) and not any(ayni(n, m) for m in name['ad'])}
        score = len(own) + .5 * len(extra)
        head = next((i + 1 for i in reversed(hits) if i + 1 < len(words) and _bicim(words[i + 1][0])
                     and not _EMIR.search(words[i + 1][0])), None)
        if whole:
            score += 2  # tam adı
        if own:
            anilan.append((item, set(hits)))
        if head and any(esit(words[head][0], b) for b in name['bicim']):
            score += .25  # "fener yazısı" / "fener klibi": biçimi de tutan öne geçer
        if score > best:
            best, found = score, []
        if score == best:
            found.append(item)
            spans[id(item)] = (hits, head)
    if found:
        hits, head = spans[id(found[0])]
        found = [f for f in found if set(spans[id(f)][0]) & set(hits)]  # başka kelimeyle anılan iş "diger"dedir
        last = hits[-1]
        word, suffix = words[last][0], words[last][1]
        belli = bool(suffix) or bool(head and (_BELLI.fullmatch(words[head][0]) or _IYELIK.fullmatch(words[head][0])))
        if not belli and not head:  # "feneri paylaş": adın kendisi belirtme/ilgi eki almış
            names = [n for f in found for n in _ad(f['title'], f.get('goal'))['ad']]
            belli = word not in names and bool(_BELLI_YALIN.fullmatch(word))
        durum = bool(suffix) or bool(head and _BELLI.fullmatch(words[head][0]))
        end = head if head is not None else last
        while end + 1 < len(words) and _bicim(words[end + 1][0]) and re.fullmatch(r'eser\w*|iş\w*', words[end + 1][0]):
            end += 1
            durum = durum or bool(re.fullmatch(r'(?:eser|iş)[ıi]n\w*', words[end][0]))  # "kedi yazısı eserinde"
        if head is None and end + 1 < len(words) and re.fullmatch(r'(?:eser|iş)[ıi]n\w*', words[end + 1][0]):
            end += 1
            belli = durum = True
        full = max((work_context.folded(f['title']).strip() for f in found), key=len)
        start, stop = words[hits[0]][2], words[end][3]
        at = said.find(full) if len(full) >= 3 and len(said) == len(str(message)) else -1
        if at >= 0:  # tam ad: adın bütünü çıkar, ardındaki "eserini" de
            start, stop = at, at + len(full)
            tail = re.match(r"(?:['’]\w+)?(?:\s+(?:eser|iş)\w*)?", kucuk(message)[stop:])
            belli = belli or bool(tail.group(0).strip())
            stop += tail.end()
        soz = ' '.join(words[i][0] for i in dict.fromkeys([*hits, *([head] if head is not None else [])]))
        # "fener ve balık yazılarını": ayrı ayrı adı söylenen işler. Yalnız biri seçilmez.
        diger = [(item, own) for item, own in anilan if not own & set(hits)]
        places = [i for _, own in diger for i in own] + list(hits)
        between = kucuk(message)[words[min(places)][3]:words[max(places)][2]]
        bagli = diger and re.search(r'(?:^|\s)(?:ve|ile)\s|,', between) and not any(
            _EMIR.search(w) for w, _, _, _ in kelimeler(between))
        if bagli:
            start, stop = words[min(places)][2], max(stop, words[max(places)][3])
        kalan = ' '.join((str(message)[:start] + ' ' + str(message)[stop:]).split())
        return {'bulunan': found, 'belli': belli, 'durum': durum, 'soz': soz, 'kalan': kalan, 'bilinmeyen': '',
                'diger': [item for item, _ in diger], 'birlikte': bool(bagli)}
    for i in range(1, len(words)):
        (before, _, _, end), (head, _, start, stop) = words[i - 1], words[i]
        compound = _BELLI.fullmatch(head) and not re.search(r'n[ıiuü]n$|[^aeıioöuü][ıiuü]n$', before)
        when = before.endswith('ki') and _BELLI_YALIN.fullmatch(head)
        if not (compound or when) or not _bicim(head) or _EMIR.search(head) or meczup_routing._PART.fullmatch(work_context.folded(head)):
            continue
        if len(before) < 3 or before in _GOSTEREN or _bicim(before) or str(message)[end:start].strip():
            continue
        kalan = ' '.join((str(message)[:words[i - 1][2]] + ' ' + str(message)[stop:]).split())
        return {'bulunan': [], 'belli': True, 'durum': True, 'soz': f'{before} {head}', 'kalan': kalan,
                'bilinmeyen': before, 'diger': [], 'birlikte': False}
    return {'bulunan': [], 'belli': False, 'durum': False, 'soz': '', 'kalan': str(message), 'bilinmeyen': '',
            'diger': [], 'birlikte': False}


def etiket(title, goal=''):
    """Sohbette söylenecek kısa ad: "Fener bekçileri üzerine kısa bir yazı" → "Fener bekçileri"."""
    title = ' '.join(str(title or '').split())
    short = re.split(r'\s+(?:üzerine|hakkında|konulu|ile ilgili)(?=\s|$)', title, maxsplit=1)[0].strip()
    return short if len(short) >= 3 else title or 'iş'


def is_adi(db, run):
    """İşin sohbette söylenecek adı. Eserin birden çok işi varsa işin kendisi söylenir ("Eşik · Kapak"); eserin adını
    Atölye verdiyse yalnız işinki ("Deniz feneri")."""
    row = db.execute('SELECT c.work,c.goal,w.title FROM hierarchy_chains c JOIN works w ON w.id=c.work WHERE c.run=?',
                     (run,)).fetchone()
    if not row:
        return 'iş'
    name = etiket(row['title'])
    if db.execute('SELECT COUNT(*) FROM hierarchy_chains WHERE work=?', (row['work'],)).fetchone()[0] > 1:
        goal = ' '.join(chain_voice._goal_text(db, row['goal']).split()).strip(' .,;:!…')
        title = meczup_routing.new_work_title(goal)
        own = etiket(title) if etiket(title) != title else goal  # "Deniz feneri" ya da sahibin sözü: "kapak hazırla"
        auto = bool(meczup_routing.auto_named(db, [row['work']]))
        if not auto:  # "Eşik · kapak hazırla": eserin adı bir kez söylenir
            own = re.sub(rf"^{re.escape(name)}(?:['’]\w+)?(?:\s+için)?\s+", '', own)
        own = own if len(own) <= 50 else own[:50].rsplit(' ', 1)[0].rstrip(' ,;') + '…'
        if own != name:
            return own if auto else f'{name} · {own}'
    return name


# ------------------------------------------------------------------ işler

def isler(db, conversation='meczup'):
    """Sahibe sonucu gelmiş ya da süren işler, en yenisi başta."""
    if not (chain_keeper._has(db, 'chain_results') and chain_keeper._has(db, 'hierarchy_chains')):
        return []
    since = chain_keeper._iso(datetime.now(timezone.utc) - timedelta(days=chain_keeper.REPLY_DAYS))
    klipte = {r[0] for r in db.execute("SELECT DISTINCT work FROM flow_requests WHERE source='kurgu' AND state IN ('bekliyor','uyumsuz') AND created>=?", (since,))} \
        if chain_keeper._has(db, 'flow_requests') else set()
    rows = db.execute("""SELECT c.run,c.work,c.goal,c.state,c.revision_round,w.title,r.round,r.created
        FROM hierarchy_chains c JOIN works w ON w.id=c.work
        LEFT JOIN chain_results r ON r.run=c.run AND r.round=(SELECT MAX(round) FROM chain_results x WHERE x.run=c.run)
        WHERE c.state NOT IN ('removed','cancelled') ORDER BY COALESCE(r.created,c.created) DESC LIMIT 200""").fetchall()
    out = []
    for row in rows:
        place = chain_keeper.conversation_of(db, row['run'])
        if place != conversation and conversation != 'meczup':
            continue
        fresh = row['round'] is not None and row['round'] == row['revision_round']
        out.append({'run': row['run'], 'round': row['round'], 'work': row['work'], 'goal_id': row['goal'],
                    'goal': chain_voice._goal_text(db, row['goal']), 'title': row['title'], 'state': row['state'],
                    'created': row['created'] or '', 'etiket': is_adi(db, row['run']),
                    'planda': row['state'] == 'product' and row['work'] in klipte and place == conversation,  # C10a: Flow kliplerini bekleyen sahne planı düzeltilebilir
                    'hazir': fresh and row['state'] in (*chain_keeper.AWAITING, 'approved', 'product'),
                    'bekliyor': fresh and row['state'] in chain_keeper.AWAITING and row['created'] >= since
                    and place == conversation})
    return out


def _eserler(db, works):
    """Eserler, içlerinde verilmiş işlerin sözleriyle (bir eser birkaç işle birkaç kez geçer)."""
    goals = {}
    if db is not None and chain_keeper._has(db, 'hierarchy_chains'):
        for row in db.execute("SELECT work,goal FROM hierarchy_chains WHERE state!='removed' ORDER BY updated DESC LIMIT 400"):
            goals.setdefault(row['work'], []).append(chain_voice._goal_text(db, row['goal']))
    return [{'run': '', 'work': w['id'], 'title': w['title'], 'goal': g, 'etiket': etiket(w['title'])}
            for w in works for g in dict.fromkeys(goals.get(w['id']) or [''])]


def eser(db, goal, works, now=None):
    """A12: "sokak kedileri yazısını İngilizceye çevir" — üstünden kaç gün geçmiş olursa olsun, az çok adıyla anılan
    eser(ler). Yalnız var olan bir şeyi anlatan söz sayılır ("yazısını"); "kediler üzerine bir yazı" yeni iştir.
    Birden çok eser uyuyorsa az önce konuşulan, yoksa defterdeki; o da yoksa hepsi döner (Meczup sorar)."""
    found = an(goal, _eserler(db, works))
    if not found['bulunan'] or not found['durum']:
        return {'eserler': [], 'soz': ''}
    both = found['diger'] if found['birlikte'] else []
    hits = list({i['work']: i for i in found['bulunan'] + both}.values())
    if len(hits) > 1 and not both:
        recent = (meczup_routing.conversation_work(db, now=now, works=works) or {}).get('work')
        hits = [i for i in hits if i['work'] == recent] or _defterden(db, found['soz'], hits) or hits
    return {'eserler': hits, 'soz': found['soz']}


def adiyla(db, soz, works, *, ad=False, now=None):
    """A10: karar ya da kayıt hangi esere? → {'eserler','belki','soz','bilinmeyen'}.

    ``ad=False``: sahibin cümlesi ("Sokak kedileri eserinde yazılar kısa olsun"). ``eserler``: adıyla ya da "yazısında"
    gibi var olan bir şeyi anlatan sözle anılan; ``belki``: konusu tutan ama eser diye anılmayan. ``ad=True``: söz eserin
    adının kendisidir (Meczup'un yazdığı ad, "hangi esere?" sorusunun cevabı); sözün konusunun **bütünü** eserde geçmeli
    ("Deniz Otel", "Deniz feneri" değildir)."""
    works = list(works)
    items = _eserler(db, works)
    empty = {'eserler': [], 'belki': [], 'soz': '', 'bilinmeyen': ''}

    def tek(hits, said):
        hits = list({i['work']: i for i in hits}.values())
        if len(hits) > 1 and db is not None:
            recent = (meczup_routing.conversation_work(db, now=now, works=works) or {}).get('work')
            hits = [i for i in hits if i['work'] == recent] or _defterden(db, said, hits) or hits
        return hits
    exact = [w['id'] for w in meczup_routing._named(work_context.folded(soz), works) if ad or not w.get('auto') or _konu(w['title'])]
    if exact:
        hits = tek([i for i in items if i['work'] in exact], '')
        joined = not ad and len(hits) == 1 and re.search(
            r'(?:^|\W)' + re.escape(kucuk(hits[0]['title'])) + r"(?:['’]\w+)?\s*(?:,|ve\s|ile\s)(.*)", kucuk(soz))
        if joined:  # "Eşik ve bültende": ikincisi de anılıyor; yalnız birine yazılmaz
            other = adiyla(db, joined.group(1), [w for w in works if w['id'] != hits[0]['work']])
            hits += other['eserler'] or other['belki']
        return {**empty, 'eserler': hits}
    if ad:
        words = [w for w in _konu(soz) if w not in _DOLGU and w not in _BELIRTEC and not _DEGISIM.match(w)]
        plain = not re.search('[çğıöşü]', kucuk(soz))
        hits = [i for i in items if words and all(
            any(ayni(w, n) or plain and ayni(w, work_context.folded(n)) for n in name['ad'] + name['hedef'])
            for name in [_ad(i['title'], i['goal'])] for w in words)]
        forms = [w for w, _, _, _ in kelimeler(soz) if _bicim(w)]
        shaped = [i for i in hits if any(ayni(f, b) for f in forms for b in _ad(i['title'], i['goal'])['bicim'])]
        return {**empty, 'eserler': tek(shaped or hits, ' '.join(words)), 'soz': ' '.join(words)}
    found = an(soz, items)
    if found['bulunan'] and found['durum']:
        both = found['diger'] if found['birlikte'] else []
        hits = tek(found['bulunan'], found['soz']) if not both else list({i['work']: i for i in found['bulunan'] + both}.values())
        return {**empty, 'eserler': hits, 'soz': found['soz']}
    nameless = {w['id'] for w in works if w.get('auto') and not _konu(w['title'])}  # Atölye'nin "Kapak" dediği iş
    maybe = list({i['work']: i for i in found['bulunan'] if i['work'] not in nameless}.values())
    said = [w for w, _, _, _ in kelimeler(soz)]
    if len(maybe) == 1 and any(
            re.search(r'[dt][ae]$', w) for w in found['soz'].split() if not _bicim(w)) and all(
            any(ayni(w, n) for w in said) for n in _konu(maybe[0]['title'])):
        return {**empty, 'eserler': maybe, 'soz': found['soz']}  # "Eşikte", "taş ocaklarında": adın bütünü, "-de" ile
    return {**empty, 'belki': maybe, 'soz': found['soz'],
            'bilinmeyen': found['bilinmeyen']}


# ------------------------------------------------------------------ defter

def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS anlama_defteri(
        soz TEXT PRIMARY KEY, work TEXT NOT NULL, hedef TEXT NOT NULL DEFAULT '', kez INTEGER NOT NULL DEFAULT 1,
        created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS anlama_kaydi(
        id TEXT PRIMARY KEY, conversation TEXT NOT NULL, kind TEXT NOT NULL, message TEXT NOT NULL,
        soz TEXT NOT NULL DEFAULT '', adaylar TEXT NOT NULL DEFAULT '[]', run TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL, created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS anlama_istek(
        tur TEXT NOT NULL, soz TEXT NOT NULL, istek TEXT NOT NULL, kez INTEGER NOT NULL DEFAULT 1,
        created TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(tur,soz));
    ''')


def _ogren(db, soz, work, hedef=''):
    """Sahip bu sözle bu eseri (eserde birden çok iş varsa hedefiyle o işi) kastediyor. Son söz geçer."""
    if not soz or not work:
        return
    now = studio.stamp()
    db.execute('INSERT INTO anlama_defteri(soz,work,hedef,kez,created,updated) VALUES(?,?,?,1,?,?) '
               'ON CONFLICT(soz) DO UPDATE SET kez=CASE WHEN work=excluded.work THEN kez+1 ELSE 1 END,'
               'work=excluded.work,hedef=excluded.hedef,updated=excluded.updated', (soz, work, hedef, now, now))


def _defterden(db, soz, items):
    """Bu sözle daha önce hangisi kastedilmişti? ("fener yazısını" ile "fener yazısı" aynı sözdür) → kayıtlar"""
    if not soz or not chain_keeper._has(db, 'anlama_defteri'):
        return []
    said = soz.split()
    for row in db.execute('SELECT soz,work,hedef FROM anlama_defteri ORDER BY updated DESC LIMIT 400'):
        known = row['soz'].split()
        if len(known) == len(said) and all(ayni(a, b) for a, b in zip(known, said)):
            hits = [i for i in items if i.get('work') == row['work']]
            return [i for i in hits if row['hedef'] and i.get('goal') == row['hedef']] or hits
    return []


def _kayit(db, conversation, kind, message, *, soz='', adaylar=(), run='', state='yapıldı'):
    initialize(db)
    db.execute('INSERT INTO anlama_kaydi VALUES(?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), conversation, kind, str(message)[:4000], soz,
                json.dumps(list(adaylar), ensure_ascii=False), run, state, studio.stamp()))


def sayim(db):
    """Öğreniyor mu? Kaç kez sordu, kaç kez yanıldı, kaç sözü defterinde."""
    if not chain_keeper._has(db, 'anlama_kaydi'):
        return {'sordu': 0, 'yanıldı': 0, 'defter': 0, 'istek': 0}
    one = lambda sql: db.execute(sql).fetchone()[0]
    return {'sordu': one("SELECT COUNT(*) FROM anlama_kaydi WHERE adaylar!='[]'"),
            'yanıldı': one("SELECT COUNT(*) FROM anlama_kaydi WHERE state='yanlış'"),
            'defter': one('SELECT COUNT(*) FROM anlama_defteri'),
            'istek': one('SELECT COUNT(*) FROM anlama_istek') if chain_keeper._has(db, 'anlama_istek') else 0}


def _son_kayit(db, conversation):
    """Sohbetin bir önceki turunda bırakılan kayıt; araya başka söz girdiyse yok sayılır."""
    if not chain_keeper._has(db, 'anlama_kaydi'):
        return None
    row = db.execute('SELECT * FROM anlama_kaydi WHERE conversation=? ORDER BY created DESC,rowid DESC LIMIT 1',
                     (conversation,)).fetchone()
    if not row or row['created'] < chain_keeper._iso(datetime.now(timezone.utc) - SORU_SAATI):
        return None
    if conversation == 'meczup':
        after = db.execute("SELECT COUNT(*) FROM meczup_conversation WHERE mode!='bildirim' AND created>?",
                           (row['created'],)).fetchone()[0]
    else:
        after = db.execute("SELECT COUNT(*) FROM conversation WHERE work=? AND room=? AND agent=? AND "
                           "id NOT LIKE 'bildirim:%' AND created>?",
                           (*conversation.split(':', 3)[1:], row['created'])).fetchone()[0]
    return dict(row) if after <= 1 else None


# ------------------------------------------------------------------ soru

def _mi(name):
    vowel = next((c for c in reversed(kucuk(name)) if c in 'aeıioöuü'), 'i')
    return {'a': 'mı', 'ı': 'mı', 'o': 'mu', 'u': 'mu', 'ö': 'mü', 'ü': 'mü'}.get(vowel, 'mi')


def _adlar(options):
    names = [f"“{o['etiket']}”" for o in options]
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' ve ' + names[-1]


_FIIL = {'share': 'paylaşayım', 'revise': 'düzelteyim', 'delete': 'sileyim', 'show': 'göstereyim',
         'approve': 'kapatayım'}


def sor(db, act):
    """Meczup'un sorusu (0 token); cevabı ``cevap`` okur."""
    options = act['adaylar'][:COK]
    _kayit(db, act['conversation'], act['istek'], act['message'], soz=act.get('soz', ''), state='soruldu',
           run=BELIRSIZ if act.get('belirsiz') or act.get('yeni') else '',
           adaylar=[{k: o.get(k, '') for k in ('run', 'work', 'title', 'goal', 'etiket')} for o in options])
    verb = _FIIL.get(act['istek'].removeprefix('hepsi:'), 'yapayım')
    head = f"Elimde “{act['bilinmeyen']}” diye bir iş bulamadım. " if act.get('bilinmeyen') else ''
    if act.get('hepsi'):
        return f"{_adlar(options)}: {len(options)} işin hepsini {verb} mı?"
    fresh = ', yoksa yeni bir iş mi?' if act.get('yeni') else '?'
    if len(options) == 1 and act['istek'] == 'launch':
        return f"Bu {_adlar(options)} için mi, yoksa yeni bir iş mi?"
    if len(options) == 1:
        return f"{head}{_adlar(options)} işini mi {verb}{fresh}"
    names = [f"“{o['etiket']}”" for o in options]
    listed = ', '.join(f"{n} {_mi(n)}" for n in names)
    if act['istek'] == 'launch':
        return f'Hangi eserden söz ediyorsun: {listed}, yoksa yeni bir iş mi?'
    return f'{head}Hangisini {verb}: {listed}{fresh}'


def vakit_sor(db, act):
    """K2: yayın zamanı söylendi ama saati belli değil; cevabı ``cevap`` okur."""
    _kayit(db, act['conversation'], 'share', act['message'], soz=act.get('soz', ''), state='soruldu', run=platform_metni.VAKIT,
           adaylar=[{'run': act['run'], 'work': act['work'], 'title': act['etiket'], 'goal': act.get('hedef', ''), 'etiket': act['etiket'],
                     'platformlar': act['extra'] or []}])


def metin_sor(db, act, isler_):
    """B7: platform metinleri gösterildi, "böyle paylaşayım mı?" soruldu. ``isler_``: [(eylem, gösterilen platformlar)]."""
    _kayit(db, act['conversation'], 'share' if len(isler_) == 1 else 'hepsi:share', act['message'], soz=act.get('soz', ''), state='soruldu',
           run=platform_metni.METIN,
           adaylar=[{'run': a['run'], 'work': a['work'], 'title': a['etiket'], 'goal': a.get('hedef', ''), 'etiket': a['etiket'],
                     'platformlar': plats, 'vakit': a.get('vakit') or ''} for a, plats in isler_])


_HAYIR_BASI = re.compile(r'^\s*(?:hayır|hayir|yok|olmaz)[\s,.!]+', re.I)


def yeniden_sor(db, last):
    _kayit(db, last['conversation'], last['kind'], last['message'], soz=last['soz'], adaylar=json.loads(last['adaylar']), run=last['run'], state='soruldu')


_EVET = re.compile(r'(?:evet|olur|tamam|aynen|hepsi\w*|hepsini \w+)(?:[\s,!.]+\w+){0,2}[\s!.]*')
_ONAY_SOZU = frozenset('evet olur tamam aynen peki hepsi hepsini ikisini onu bunu onları bunları işi işini yazıyı yap yapalım yapabilirsin olsun et edelim '
                       'lütfen lutfen hemen hadi haydi artık artik şimdi simdi meczup'.split())
_CEVAP_FIILI = {'share': lambda w: _yayin(w), 'revise': lambda w: _degisim(w), 'delete': lambda w: re.fullmatch(r'sil' + _KISI2 + r'|sil(?:elim|ebilirsin)', w),
                'show': lambda w: re.fullmatch(r'(?:göster|goster|getir|oku)\w{0,4}', w), 'approve': lambda w: re.fullmatch(r'(?:kapat|onayla|bitir)' + _KISI2, w)}
_VAZGEC = re.compile(r'(?:evet|tamam|olur|aynen|peki)[\s,!.]+(?:(?:o zaman|şimdilik|simdilik|bence|böyle)[\s,]+)*(?=(?:kals[ıi]n|dursun|vazge[çc]|de[ğg]il|istemi|gerek yok|bo[şs] ?ver))')
_HAYIR = re.compile(r'(?:hayır|hayir|yok|vazgeç\w*|vazgec\w*|hiçbiri\w*|bo[şs] ?ver|gerek yok|kalsın|istemiyorum)(?:[\s,!.]+\w+){0,3}[\s!.]*')
_YANLIS = re.compile(r'^(?:yok|hayır|hayir)?[\s,]*(?:(?:onu|bunu|o işi|o yazıyı)\s+(?:demedim|söylemedim|kastetmedim|demiyorum|istemedim)'
                     r'|yanlış (?:iş|yazı|eser)\w*|o değil)\b')


def _evet_mi(text, istek, options):
    """Meczup'un "… işini mi paylaşayım?" sorusuna açık evet mi? Yayın geri alınamaz: "tamam kalsın", "evet değil", "olur mu öyle",
    "hepsine teşekkürler" evet değildir. Evetin yanında yalnız istenen fiil, işin adı ve dolgu sözü durabilir."""
    if not _EVET.fullmatch(text) or _VAZGEC.match(text):  # işin adında "kalsın" geçse de "tamam kalsın" evet değildir
        return False
    if istek == 'launch':
        return True
    words, verb = [w for w, _, _, _ in kelimeler(text)], _CEVAP_FIILI.get(istek)
    names = [n for o in options for n, _, _, _ in kelimeler(o.get('etiket') or o.get('title') or '')]
    first = words[0] in ('evet', 'olur', 'tamam', 'aynen')
    return (first or words[0] in ('hepsi', 'hepsini')) and all(
        w in _ONAY_SOZU or (verb and verb(w)) or first and _KESIN_TESEKKUR.fullmatch(w) or any(ayni(w, n) for n in names) for w in words)


def _sec(message, options):
    """"ikincisi", "fener", "köprü olan" → seçenek; anlaşılmazsa None."""
    import sohbet_eylem
    words = kelimeler(message)
    if len(words) > 8:
        return None
    picked = sohbet_eylem._pick(message, [{**o, 'name': o['title']} for o in options])
    if picked:
        return next(o for o in options if (o['run'], o['work']) == (picked['run'], picked['work']))
    found = an(message, options)['bulunan']
    return found[0] if len(found) == 1 else None


def _son_is(db, text):
    """Az önce sohbetten başlayan işe "onu demedim", sorulan işe "hayır"."""
    if not chain_keeper._has(db, 'meczup_chat_launches'):
        return None
    row = db.execute("SELECT l.turn,l.state,l.goal,l.reason FROM meczup_chat_launches l JOIN (SELECT id FROM meczup_conversation "
                     "WHERE mode!='bildirim' ORDER BY created DESC,id DESC LIMIT 1) t ON t.id=l.turn").fetchone()
    if row and row['state'] in ('launched', 'waiting') and _YANLIS.match(text):
        return {'kind': 'yanlis_is', 'turn': row['turn'], 'message': row['goal'], 'conversation': 'meczup'}
    if row and row['state'] == 'offered' and _HAYIR.fullmatch(text):
        return {'kind': 'birak_is', 'turn': row['turn'], 'message': row['goal'], 'neden': row['reason'],
                'conversation': 'meczup'}
    return None


def cevap(db, message, conversation='meczup'):
    """Bir önceki turda Meczup sorduysa cevabı; yanlış anladıysa düzeltmesi. Değilse None."""
    last = _son_kayit(db, conversation)
    text = kucuk(message).strip()
    if not last:
        return _son_is(db, text) if conversation == 'meczup' else None
    if last['state'] == 'yapıldı' and last['run'] and _YANLIS.match(text):
        rest = _YANLIS.sub('', text)
        others = [i for i in isler(db, conversation) if i['run'] != last['run'] and i['hazir']]
        hit = an(rest, others)['bulunan']
        return {'kind': 'yanlis', 'kayit': last, 'conversation': conversation, 'message': last['message'],
                'dogru': hit[0] if len(hit) == 1 else None, 'adaylar': [i for i in others if i['bekliyor']] or others}
    if last['state'] != 'soruldu' or last['run'] == 'kart':  # paylaşım kartının sorusunu ``kart_sohbet`` okur
        return None
    options = json.loads(last['adaylar'])
    whole = last['kind'].startswith('hepsi:')
    if last['run'] in (platform_metni.METIN, platform_metni.VAKIT):  # K2: "evet ama yarın akşam 9'da", "20:30"
        import yayin_vakti
        when, ask, rest = yayin_vakti.oku(message, serbest=last['run'] == platform_metni.VAKIT)
        now = {i['run']: i for i in isler(db, conversation)}
        if (when or ask) and options[0]['run'] in now and all(
                w in _ONAY_SOZU or w in platform_metni._BAG or w in platform_metni._BOYLE or w in ('çıksın', 'gitsin', 'peki', 'saat') or _yayin(w) == 'emir'
                for w, _, _, _ in kelimeler(rest)):
            vakit = when.astimezone(timezone.utc).isoformat(timespec='microseconds') if when else ''
            acts = [{**_eylem(db, 'share', last['message'], now[o['run']], conversation, soz=last['soz'], extra=o['platformlar'] or None), 'vakit': vakit,
                     'saat_sorulsun': ask, 'gosterilsin': last['run'] == platform_metni.METIN} for o in options if o['run'] in now]
            return acts[0] if len(acts) == 1 else {'kind': 'toplu', 'isler': acts}
    paylas = last['run'] == platform_metni.METIN and platform_metni.paylas_mi(message)
    if last['run'] == platform_metni.METIN and not paylas and not _evet_mi(text, 'share', options):
        found = platform_metni.cevap(message, options[0]['platformlar'])
        now = {i['run']: i for i in isler(db, conversation)}
        if found and found[0] == 'düzelt' and not re.search(r'emoji|etiket|hashtag', text) and (options[0]['run'] not in now or soylendi(db, 'revise', _HAYIR_BASI.sub('', message), [now[options[0]['run']]]) is not True):
            found = None  # "bugün daha iyi hissediyorum", "listeye ekmek ekle"
        if found and options[0]['run'] in now:
            one = _eylem(db, 'share', last['message'], now[options[0]['run']], conversation, soz=last['soz'], kayit=last, extra=found[1] or None)
            return {**one, 'kind': 'metin', 'op': 'sor' if whole else found[0], 'note': str(message).strip(), 'platformlar': options[0]['platformlar']}
    if _HAYIR.fullmatch(text) or _YANLIS.fullmatch(text.rstrip(' .!')) or _VAZGEC.match(text):
        return {'kind': 'birak', 'kayit': last}
    if (last['kind'] == 'launch' or last['run'] == BELIRSIZ) and re.match(r'(?:(?:yok|hayır),? )?yeni\b', text):
        return {'kind': 'launch', 'kayit': last, 'message': last['message'], 'work': '', 'conversation': conversation}
    if whole or len(options) == 1 or _HEPSI.match(text):
        if paylas or _evet_mi(text, last['kind'].removeprefix('hepsi:'), options):
            chosen = options
        else:
            one = _sec(message, options) if len(options) > 1 else None
            chosen = [one] if one else []
    else:
        one = _sec(message, options)
        chosen = [one] if one else []
    if not chosen:
        return None
    if last['kind'] == 'launch':
        return {'kind': 'launch', 'kayit': last, 'message': last['message'], 'work': chosen[0]['work'],
                'soz': last['soz'], 'conversation': conversation}
    now = {i['run']: i for i in isler(db, conversation)}
    acts = [_eylem(db, last['kind'].removeprefix('hepsi:'), last['message'], now[o['run']], conversation,
                   soz=last['soz'], kayit=last) for o in chosen if o['run'] in now]
    return acts[0] if len(acts) == 1 else {'kind': 'toplu', 'isler': acts} if acts else None


# ------------------------------------------------------------------ ne isteniyor (1b: A1–A3, A13)
#
# İçinde hangi kelimenin geçtiğine değil, cümlenin kurulmasına bakılır: yüklemin kipi (emir mi, haber mi?) ve
# neye söylendiği (elindeki işe mi, başka bir şeye mi?). Kural üç cevap verir: evet · hayır · emin değilim.

# Yüklemden sonra gelebilen, anlamı değiştirmeyen sözler.
_DOLGU = frozenset('lütfen lutfen hemen artık artik bakalım bakalim şimdi simdi bugün bugun ya da de hadi haydi bence '
                   'bana bize mümkünse gitsin sana zahmet'.split())
# Sözün neye söylendiğini değiştirmeyen belirteçler (kapalı küme: zaman, derece, ünlem, bağ).
_BELIRTEC = frozenset(
    'bir biraz daha çok az en gayet pek bayağı baya gerçekten cidden aynen böyle öyle şöyle hâliyle haliyle olduğu gibi '
    'tamam peki evet olur oldu olmuş olsun hiç tekrar yeniden baştan kez kere defa şimdilik sonra önce ama fakat '
    'ancak ve veya ile de da ki ya hadi haydi bence artık lütfen hemen şimdi işte yani hâlâ bile sadece yalnız '
    'ayrıca meczup ederim ederiz ediyorum çoktan nihayet '
    'mi mı mu mü ben sen biz siz güzel iyi tam bana bize sana senin benim bizim'.split())
_ZAMAN = frozenset('bugün yarın akşam akşama sabah sabaha gece öğlen haftaya saat gün hafta günü'.split())
_BELIRTEC, _ZAMAN = (_k | {work_context.folded(w) for w in _k} for _k in (_BELIRTEC, _ZAMAN))  # harfsiz yazılan da
_ISARET = re.compile(r'(?:bu|şu|o)(?:n[ıiua]\w*|nlar\w*)?|hep\w{1,3}|hepsi\w*|aynı\w*|kendisi\w*|şura\w*|bura\w*')
_PLATFORM = re.compile(r'x|(?:twitter|youtube|[ıi]nsta|tiktok|threads|facebook|story|platform|hesab)\w*')
_SONEKLI_ILGEC = frozenset('kadar göre gibi diye rağmen doğru dek beri'.split())
# Bir metnin / klibin / şarkının parçaları: elindeki işin içinden söz eder.
_PARCALAR = ('paragraf', 'cümle', 'kelime', 'satır', 'madde', 'bölüm', 'sahne', 'kısım', 'kısmı', 'başlık', 'giriş',
             'sonuç', 'final', 'son', 'baş', 'orta', 'ara', 'yer', 'ton', 'dil', 'üslup', 'renk', 'kapak', 'görsel', 'müzik',
             'anlatım', 'örnek', 'soru', 'yüz', 'kare', 'arka', 'ilk', 'ikinci', 'üçüncü')
_GENEL = ('yazı', 'metin', 'iş', 'eser', 'sonuç', 'içerik', 'hal', 'teslim', 'gönderi', 'paylaşım', 'çalışma', 'taslak')

_KISI2 = r'(?:y?[ıiuü]n(?:[ıiuü]z)?|s[ae]n[ae]|(?:y?[ıiuü])?ver(?:in)?)?'
_IZIN = r'y?[ae]bil[ıi]rs[ıi]n(?:[ıi]z)?'
_DILEK = r'(?:y?[ae]l[ıi]m|s[ıiuü]n(?:l[ae]r)?|s[ae][kmn](?:[ıi]z)?)'
_YAYIN = re.compile(r'(?:paylaş|paylas|yayınla|yayinla|gönder|gonder)(?P<ek>\w*)')
_DEGISIM = re.compile(r'(?:düzelt|duzelt|değiştir|degistir|kısalt|kisalt|uzat|sadeleştir|sadelestir|ekle|çıkar|cikar|yaz)'
                      r'(?P<ek>\w*)')
_HAL = re.compile(r'\bdaha \w+|\bolsun\b|\byerine\b|\bbe[ğg]enmedim\b|\bolmam[ıi][şs]\b|\b(?:[şs]u|bu)ray[ıi]\b')
_BASTAN = re.compile(r'(?:yeniden|baştan|bastan|tekrar|bir daha)\s+yaz')

# Bildiren (haber) kipler ve ad çekimleri; aksansız kelimenin sonunda aranır.
_HABER = re.compile(r'(?:[dt][iu](?:m|n|k|niz|nuz|lar|ler)?|m[iu]s(?:im|sin|iz|siniz|lar|ler|t[iu]\w*)?|[iu]yor\w*|'
                    r'(?:[ae]ca|ece)[kg]\w*|m[ae]l[iu]\w*|r(?:[iu]m|[iu]z|d[iu]\w*|s[ae]\w*)|(?<=\w\w)s[ae](?:m|n|k|niz|lar)?|'
                    r'[iu]m|ken|m[ae]k)$')
_OLUMSUZ = re.compile(r'\w{2,}m[ae](?:y[iu]n(?:[iu]z)?|s[iu]n\w*|y[ae]l[iu]m)?$')
_AD_CEKIMI = re.compile(r'\w{3,}(?:[dt][ae]n?|n[iu]n|l[ae]r|l[iu]k|s[iu]z|l[iu]|c[iu]|[aeiou]yl[ae])$')
# Eylem türeten ekler: -la, -lat, -laş, -laştır (listele, hesapla, hatırlat, karşılaştır…).
_TUREV = re.compile(r'\w{2,}l[ae](?:s|t|st[iu]r|nd[iu]r)?(?:y?[iu]n(?:[iu]z)?|s[ae]n[ae])?$')
_TUREV_DEGIL = frozenset('hala asla fazla mesela ile boyle soyle oyle bile aile kale mahalle'.split())
_ET = re.compile(r'(?:et|edin|ediniz|etsene)$')
_BELIRTME = re.compile(r'\w{2,}[ıiuü]$')  # belirtme ya da iyelik eki: "raporunu", "metni", "firmalarını"
_KESIN_BELIRTME = re.compile(r'\w{3,}[aeıioöuü]y[ıiuü]|\w+[aeıioöuü]s[ıiuü]n[ıiuü]|\w+l[ae]r[ıi]n[ıi]')
_KESIN_YONELME = re.compile(r'\w{2,}[aeıioöuü]y[ae]|\w+s[ıiuü]n[ae]|\w+l[ae]r(?:[ıi]n)?[ae]|\w{3,}[ıiuü]m[ae]')
_KIBAR = re.compile(r'\w{2,}(?:[ae]bil[iu]r|[aeiu]r)\s+m[iu]s[iu]n(?:[iu]z)?\s*[?.!]*$')
_MEVSIM = re.compile(r'(?:bu|geçen|gelecek|önümüzdeki|her|mevsim\w*|kış|bahar|ve)')
_KESIN_TESEKKUR = re.compile(r'te[şs]ekk[üu]r\w*|sa[ğg] ?ol(?:un|as[ıi]n)?(?!\w)|el(?:ler)?ine sa[ğg]l[ıi]k|eyvallah')


def _parcala(text):
    """Söz → cümlecikler: noktalama her zaman, "ve / ama / sonra" yalnız bir yüklemden sonra böler."""
    low, out, current, at = kucuk(text), [], [], 0
    for word in kelimeler(text):
        gap = low[at:word[2]]
        previous = current[-1][0] if current else ''
        if current and (re.search(r'[.,;:!?…\n]', gap)
                        or word[0] in ('ama', 'fakat', 'ancak')
                        or word[0] in ('ve', 'sonra', 'ardından') and (
                            yuklem_mi(previous) or _KESIN_TESEKKUR.fullmatch(previous))):
            out.append(current)
            current = []
        if not (not current and out and word[0] in ('ve', 'sonra', 'ardından', 'ama', 'fakat', 'ancak')):
            current.append(word)
        at = word[3]
    return out + [current] if current else out


def _bilinen_fiil(word):
    """Atölye'nin baştan bildiği iş fiili, 2. kişi emrinde ("hazırla", "hazırlayın")."""
    import meczup_intent
    return bool(re.fullmatch(meczup_intent._STEMS + meczup_intent._IMPERATIVE, work_context.folded(word)))


def yuklem_mi(word):
    plain = work_context.folded(word)
    return bool(_bilinen_fiil(word) or _HABER.search(plain) or _TUREV.fullmatch(plain) and plain not in _TUREV_DEGIL
                or _degisim(word) or _yayin(word))


def _kip(match):
    if not match:
        return ''
    ek = match.group('ek')
    if re.fullmatch(_KISI2, ek) or re.fullmatch(_IZIN, ek):
        return 'emir'
    return 'dilek' if re.fullmatch(_DILEK, ek) else ''


def _yayin(word):
    """"paylaş", "paylaşabilirsin" → emir · "paylaşalım" → dilek · "paylaşım", "gönderdim", "yayınların" → ''."""
    return _kip(_YAYIN.fullmatch(word))


def _degisim(word):
    return _kip(_DEGISIM.fullmatch(word))


def _fiil(words):
    """Yüklemin yeri: sondaki dolgu sözleri atlanır."""
    i = len(words) - 1
    while i > 0 and (words[i][0] in _DOLGU):
        i -= 1
    return i


_KAYIT_FIILI = re.compile(r'(?:bagla|eslestir|kaydet|isaretle|baslat|durdur)(?:y?[iu]n(?:[iu]z)?)?')


def _kayit_isi(before, plain):
    """Atölye'nin kendi kaydı ("bu sonucu Kurgu işine bağla", "son kararı değiştir", "Google'ı bağla"): iş değil,
    sohbette yapılır (M17). Hangisi olduğuna kural değil model karar verir."""
    import sohbet_eylem
    return bool(_KAYIT_FIILI.fullmatch(plain)) or any(
        ayni(w[0], k) for w in before for k in sohbet_eylem.KINDS if ' ' not in k)


_UCUNCU = re.compile(r'(\w{2,}?)y?s[ıiuü]n(?:l[ae]r)?')
_BASKASI = frozenset('bir hangi her o bu şu öbür başka benim bizim'.split())


@lru_cache(maxsize=1)
def _calisanlar():
    """Atölye'de işi yapanların adları, kelime kelime: ajanlar (katılmış olanların eski adları da), odalar ve Meczup."""
    import room_files
    names = {a for agents in studio.ROOMS.values() for a in agents} | set(studio.BIRLESEN) | {'Meczup'}
    for key in studio.ROOMS:
        room = room_files.ROOM_NAMES[key]
        names |= {room, room + ' odası'}
    return sorted((tuple(w for w, _, _, _ in kelimeler(n)) for n in names), key=len, reverse=True)


def ajana(words):
    """"Aşure tarifini Yazar yazsın" → Meczup'a söylenmiş hâli ("aşure tarifini yaz"); işi yapacak olan Atölye'den değilse None.
    "Kardeşim yazsın", "bir ressam boyasın", "ressam arkadaşım çizsin", "Yazar yazmasın" başkasıyla ilgilidir."""
    at = _fiil(words)
    verb = _UCUNCU.fullmatch(words[at][0])
    if not verb or words[at][1] or not (_bilinen_fiil(verb.group(1)) or _degisim(verb.group(1)) == 'emir' or _yayin(verb.group(1)) == 'emir'
                                      or verb.group(1) in ('yap', 'çiz', 'bestele', 'seslendir', 'kurgula', 'tara')):
        return None
    for name in _calisanlar():
        for i in range(at - len(name) + 1):
            after = words[i + len(name)][0]
            if tuple(w for w, k, _, _ in words[i:i + len(name)] if not k) == name and (not i or words[i - 1][0] not in _BASKASI) \
                    and not re.fullmatch(r'\w{3,}[ıiuü]m(?:[ıiuü]z)?', after):
                return [*words[:i], *words[i + len(name):at], (verb.group(1), '', *words[at][2:]), *words[at + 1:]]
    return None


def emir(words, ogrenilen=()):
    """Cümlecik 2. kişiye bir iş emri mi? 'kesin' · 'belki' · '' (değil). ``ogrenilen``: sahibin iş dediği fiiller."""
    if len(words) < 2:
        return ''
    at = _fiil(words)
    word, plain = words[at][0], work_context.folded(words[at][0])
    yapan = ajana(words)
    if yapan:
        return emir(yapan, ogrenilen)
    before = words[:at]
    if not before or words[at][1]:  # kesme ekli son söz addır ("İstanbul'da")
        return ''
    nesne = any(_BELIRTME.fullmatch(w) or _BELIRTME.fullmatch(k or '-') or re.fullmatch(r'y?[ıiuü]|n[ıiuü]', k or '-')
                for w, k, _, _ in before)
    if _bilinen_fiil(word):
        return 'belki' if plain == 'yaz' and _MEVSIM.fullmatch(before[-1][0]) else 'kesin'
    if any(re.fullmatch(re.escape(f) + r'(?:y?[iu]n(?:[iu]z)?|s[ae]n[ae])?', plain) for f in ogrenilen):
        return 'kesin'
    if _kayit_isi(before, plain) and (_KAYIT_FIILI.fullmatch(plain) or _ET.fullmatch(plain) or _TUREV.fullmatch(plain)
                                      or _degisim(word) == 'emir'):
        return 'belki'
    if re.search(r'l[ae]s[ıi]n(?:l[ae]r)?$', word):
        return ''  # "başlasın", "söylesin": 3. kişi
    if _ET.fullmatch(plain):
        return '' if _AD_CEKIMI.fullmatch(work_context.folded(before[-1][0])) else 'kesin' if nesne else 'belki'
    if _degisim(word) == 'emir':
        return 'kesin' if nesne or any(re.fullmatch('[bş]unu|onu', w[0]) for w in before) else 'belki'
    if _yayin(word) == 'emir':
        return 'kesin' if any(_KESIN_BELIRTME.fullmatch(w[0]) for w in before) else 'belki'
    if _HABER.search(plain) or _OLUMSUZ.fullmatch(plain):
        return ''
    if _TUREV.fullmatch(plain) and plain not in _TUREV_DEGIL and not re.search(r'[aeiou]yl[ae]$', plain):
        return 'kesin' if nesne else 'belki'
    if _AD_CEKIMI.fullmatch(plain) and word != 'söyle':
        return ''
    return 'belki'


def is_emri(message, ogrenilen=()):
    """Sözün bütünü: içinde iş emri var mı? 'kesin' · 'belki' · ''. Emirden sonra başka bir şey anlatılıyorsa
    ("raporu güncelle, bekliyorum") emin değildir; ayrıntı ekleniyorsa ("…yaz, sade olsun") emirdir."""
    best = ''
    text = re.sub(r'\S+@\S+|(?:https?://|www\.)\S+', ' ', str(message or ''))  # adres söz değildir
    for sentence in re.split(r'(?<=[.!?…])\s+|\n+', text):
        if '?' in sentence:
            if _KIBAR.search(work_context.folded(sentence)):
                best = best or 'belki'
            continue
        if _KIBAR.search(work_context.folded(sentence)):
            best = best or 'belki'
            continue
        parts = _parcala(sentence)
        for i, part in enumerate(parts):
            found = emir(part, ogrenilen)
            if found == 'kesin' and i + 1 < len(parts):
                last = parts[-1][_fiil(parts[-1])][0]
                if _HABER.search(work_context.folded(last)) and not _degisim(last):
                    found = 'belki'
            if found == 'kesin':
                return 'kesin'
            if found and i + 1 == len(parts):
                best = 'belki'
    return best


# -------- elindeki işe mi söylendi?

def _kendi(db, items, parca=True, icerik=True):
    """Bekleyen işin kendi sözleri: biçimi, ``parca``: başlığı, girişi…; ``icerik``: adı ve metninde geçen kelimeler."""
    names, text = [], set()
    for item in items:
        name = _ad(item['title'], item.get('goal'))
        names += name['bicim']
        if not icerik:
            continue
        names += name['ad'] + name['hedef']
        found = chain_keeper.result(db, item['run'], item['round']) if item.get('run') and item.get('round') else None
        text |= {w for w, _, _, _ in kelimeler((found or {}).get('text', '')) if len(w) >= 4}

    names += [*_GENEL, *(_PARCALAR if parca else ())]
    names += [work_context.folded(n) for n in names]  # Türkçe harfsiz yazılan söz

    def kendi(word):
        if any(ayni(word, n) for n in names):
            return True
        return len(word) >= 4 and any(t[:3] == word[:3] and ayni(word, t) for t in text)
    return kendi


def _kalan_sozler(part, kendi, *, at=None, atla=(), zaman=True):
    """Cümlecikte işe ait olmayan sözler: [(kelime, tür)]; tür: 'nesne' (belirtme eki kesin), 'yer' (yönelme eki
    kesin), 'için', ''. ``at``: yüklemin yeri. ``atla``: sayılmayan aralıklar. ``zaman``: "yarın" yabancı sayılmaz."""
    out = []
    for i, (word, suffix, start, end) in enumerate(part):
        after = part[i + 1][0] if i + 1 < len(part) else ''
        if i == at or word in _BELIRTEC or word in _DOLGU - _ZAMAN or zaman and word in _ZAMAN or word.isdigit() \
                or _ISARET.fullmatch(word) or _PLATFORM.fullmatch(word) or any(a <= start < b for a, b in atla) \
                or after in _SONEKLI_ILGEC or word in _SONEKLI_ILGEC:
            continue
        if _ILGEC.fullmatch(word) or kendi(word) or {word, part[i - 1][0] if i else ''} & {'son', 'ilk'}:  # "son geleni"
            continue
        if after and _ILGEC.fullmatch(after) and after not in ('ile', 'gibi'):
            out.append((word, 'için'))
        elif re.fullmatch(r'y?[ıiuü]|n[ıiuü]', suffix) or _KESIN_BELIRTME.fullmatch(word):
            out.append((word, 'nesne'))
        elif re.fullmatch(r'[yn]?[ae]', suffix) or _KESIN_YONELME.fullmatch(word):
            out.append((word, 'yer'))
        else:
            out.append((word, ''))
    return out


def soylendi(db, istek, message, items):
    """Söz gerçekten bekleyen sonuca mı söylendi? True · False (günlük söz ya da başka iş) · None (emin değil)."""
    kendi, parts = _kendi(db, items, parca=istek != 'share'), _parcala(message)
    if istek == 'share':
        return _paylas_mi(parts, kendi)
    if istek == 'revise':
        return _duzelt_mi(message, parts, kendi)
    if istek == 'approve':
        return _onay_mi(message, parts, kendi, _kendi(db, items, icerik=False))
    if istek == 'undo':
        return not [w for p in parts for w in _kalan_sozler(p, kendi)
                    if not re.search(r'vazgeç|vazgec|geri|getir|gelsin|silme|^al$', w[0])] or None
    return True


def _kendinden(part, kendi, at, atla=()):
    """Cümlecik elindeki işten söz ediyor mu? ("bunu", "yazıyı", "girişi"; "bu dönemin" değil)"""
    return any(w[0] not in _BELIRTEC and w[0] not in _ZAMAN and w[0] not in _GOSTEREN
               and (kendi(w[0]) or _ISARET.fullmatch(w[0])) for i, w in enumerate(part)
               if i != at and not any(x <= w[2] < y for x, y in atla)) or any(w[0] in ('son', 'ilk') for w in part)


def _paylas_mi(parts, kendi):
    """Dışarı çıkan yazı: açık emir ve nesnesi bu iş. En ufak kuşkuda None (Meczup sorar)."""
    found = False
    for part in parts:
        for i, (word, _, _, _) in enumerate(part):
            mood, after = _yayin(word), [w[0] for w in part[i + 1:]]
            if not mood and _YAYIN.match(word) and re.search(r'r$', word) and after and re.match(r'm[ıi]s[ıi]n', after[0]):
                mood, after = 'dilek', after[1:]  # "paylaşır mısın"
            if not mood or any(_HABER.search(work_context.folded(w)) for w in after):
                continue  # "paylaşım", "gönderdim", "paylaş dedi"
            rest = _kalan_sozler(part, kendi, at=i)
            if any(kind in ('nesne', 'için') for _, kind in rest):
                continue  # "kargoyu gönder": başka bir şey
            near = part[i - 1][0] if i and (part[i - 1][0], '') in rest else ''
            if i > 1 and part[i - 2][0] in ('bir', 'yeni') and kendi(part[i - 1][0]):
                continue  # "bugün için bir gönderi paylaş"
            if near and not _BELIRTME.fullmatch(near) and not re.search(r'(?:[yn][ae]|[dt][ae]|l[ae])$', near):
                continue  # "fotoğraf paylaş": yeni bir şey istiyor
            if mood == 'emir' and not rest:
                return True
            found = None
    return found


def _duzelt_mi(message, parts, kendi):
    text = kucuk(message)
    if chain_keeper._REVISE_HEAD.match(text):
        return True
    for part in parts:  # "… üzerine bir yazı yaz ve sonuna … ekle": yeni işin ayrıntısı
        at = _fiil(part)
        if emir(part) == 'kesin' and not _BASTAN.search(text) \
                and any(kind == 'için' for _, kind in _kalan_sozler(part, kendi, at=at)):
            return False
    answers = []
    for part in parts:
        start, stop = part[0][2], part[-1][3]
        verbs = [i for i, w in enumerate(part) if _degisim(w[0]) and (not w[0].startswith('yaz') or _BASTAN.search(text[start:stop]))]
        if verbs:
            answers.append(_degisim_mi(part, verbs[-1], kendi))
            continue
        spans = [(start + m.start(), start + m.end()) for m in _HAL.finditer(text[start:stop])]
        if not spans:
            continue
        at = _fiil(part)
        word = part[at][0]
        if _HABER.search(work_context.folded(word)) and not _HAL.fullmatch(word):
            answers.append(False)  # "bugün daha iyi hissediyorum"
            continue
        rest = _kalan_sozler(part, kendi, at=at, atla=spans, zaman=False)
        own = _kendinden(part, kendi, at, spans)
        answers.append(True if not rest or own and not any(k for _, k in rest) else
                       False if any(k == 'nesne' for _, k in rest) else None)
    return True if True in answers else False if not answers or None not in answers else None


def _degisim_mi(part, at, kendi):
    word = part[at][0]
    rest = _kalan_sozler(part, kendi, at=at)
    kinds = {k for _, k in rest if k}
    own = _kendinden(part, kendi, at)
    if 'için' in kinds:
        return False
    if word.startswith('ekle'):  # nereye? yeri söylenmediyse elindeki işe
        places = [kendi(w[0]) for w in part[:at] if _KESIN_YONELME.fullmatch(w[0])]
        return True if any(places) or not kinds else False if 'yer' in kinds else None
    if kinds & {'nesne', 'yer'}:
        return None if own else False
    if not rest:
        return True
    if word.startswith(('çıkar', 'cikar')) and not own:
        return False  # "altyazı çıkar", "özet çıkar": yeni bir şey üretmek
    return True if own else None


def _onay_mi(message, parts, icerik, bicim):
    """Övgü ya da teşekkür bu işe mi? "yazı harika", "kediler çok güzel anlatılmış" bu işe; "kediler çok güzel" değil."""
    text = kucuk(message)
    clear, foreign = False, False
    for part in parts:
        start, stop = part[0][2], part[-1][3]
        spans = [(start + m.start(), start + m.end()) for m in chain_keeper._THANKS.finditer(text[start:stop])]
        spans += [(start + m.start(), start + m.end()) for m in _KESIN_TESEKKUR.finditer(text[start:stop])]
        kendi = icerik if any(re.search(r'm[ıiuü][şs]$', w[0]) for w in part) else bicim
        rest = [] if re.search(r'gerek yok|kalsın|kalsin', text[start:stop]) else _kalan_sozler(
            part, kendi, atla=spans, zaman=False)  # "başka değişikliğe gerek yok, teşekkürler"
        if _kendinden(part, kendi, None):
            rest = [w for w in rest if not re.search(r'm[ıiuü][şs]$', w[0])]  # "kediler çok güzel anlatılmış"
        thanks = _KESIN_TESEKKUR.search(text[start:stop])
        if thanks and len(rest) == 1 and rest[0][0].endswith('m') and not re.match(r'et|ed', rest[0][0]):
            rest = []  # "teşekkürler dostum"
        if rest:
            foreign = True
        elif spans:
            clear = True
    return True if clear and not foreign else None


# -------- öğrenilen istek

def _cumle(message):
    return ' '.join(w for w, _, _, _ in kelimeler(message)[:40])


def bilinen_istek(db, message):
    """Bu söz daha önce ne demekti? 'revise' · 'approve' · 'sohbet' · 'yeni' (iş, yeni eser) · 'süren' (iş, süren eser)
    · ''. Çekimi değişen aynı söz de tanınır."""
    if not chain_keeper._has(db, 'anlama_istek'):
        return ''
    said = _cumle(message).split()
    for row in db.execute("SELECT soz,istek FROM anlama_istek WHERE tur='söz' ORDER BY updated DESC LIMIT 400"):
        known = row['soz'].split()
        if len(known) == len(said) and all(ayni(a, b) for a, b in zip(known, said)):
            return row['istek']
    return ''


def defter(db, message):
    """Niyet sınıflamasının (``meczup_intent.classify``) kullandığı öğrenilenler."""
    return {'fiiller': ogrenilen_fiiller(db), 'istek': bilinen_istek(db, message)}


def ogrenilen_fiiller(db):
    if not chain_keeper._has(db, 'anlama_istek'):
        return ()
    return tuple(r[0] for r in db.execute("SELECT soz FROM anlama_istek WHERE tur='fiil' AND istek='iş'"))


def ogren_istek(db, message, istek):
    """Sahibin cevabından: 'iş' ise fiili ("bul"), değilse sözün kendisi deftere yazılır. Paylaşma ve silme
    öğrenilmez; yalnız "sohbetti" diye daralır (ADR-031, madde 5). Kesin komut ("teşekkürler") anlam değiştirmez."""
    initialize(db)
    if istek in ('share', 'delete') or istek != 'iş' and (chain_keeper.command(message) or len(_cumle(message).split()) < 2):
        return
    parts = [p for p in _parcala(message) if len(p) > 1]
    learned = []
    if istek == 'iş':
        db.execute("DELETE FROM anlama_istek WHERE tur='söz' AND soz=?", (_cumle(message),))
        for part in parts:
            if emir(part) == 'belki':
                learned.append(('fiil', work_context.folded(part[_fiil(part)][0])))
    else:
        learned.append(('söz', _cumle(message)))
    now = studio.stamp()
    for tur, soz in learned:
        db.execute('INSERT INTO anlama_istek(tur,soz,istek,kez,created,updated) VALUES(?,?,?,1,?,?) '
                   'ON CONFLICT(tur,soz) DO UPDATE SET kez=CASE WHEN istek=excluded.istek THEN kez+1 ELSE 1 END,'
                   'istek=excluded.istek,updated=excluded.updated', (tur, soz, istek, now, now))


# -------- modele sorma (zaten yapılan sohbet çağrısında, gizli satırla)

_NIYET = re.compile(r'[⟦\[]{1,2}\s*istek\s*\|\s*([^⟧\]\n]{0,40})[⟧\]]{1,2}', re.I)
_NIYET_ADI = {'iş': 'iş', 'is': 'iş', 'düzelt': 'revise', 'duzelt': 'revise', 'paylaş': 'share', 'paylas': 'share',
              'sil': 'delete', 'teşekkür': 'approve', 'tesekkur': 'approve'}


def niyet_kurali(db, message, conversation='meczup'):
    """Kural emin değilse sohbet istemine eklenen satır; eminse ya da söz açıkça sohbetse ''."""
    import meczup_intent
    text = str(message or '').strip()
    if not text or len(text) > 600 or meczup_intent._GREETING.match(work_context.folded(text)) and len(text.split()) <= 4 \
            and not _KESIN_TESEKKUR.search(kucuk(text)) or bilinen_istek(db, text) == 'sohbet':
        return ''
    asking = text.endswith('?') and not _KIBAR.search(work_context.folded(text))
    pending = [] if asking else [i for i in isler(db, conversation) if i['bekliyor']]
    order = is_emri(text, ogrenilen_fiiller(db)) == 'belki'
    if not order and not pending:
        return ''
    rule = ('İstek (gizli satır): Sahibin YENİ MESAJI senden bir iş mi istiyor, yoksa sohbet mi, Atölye emin olamadı; '
            'sen karar ver. Yeni bir iş istiyorsa (ör. “slogan bul”) yanıtın en sonuna ⟦istek|iş⟧ ekle.')
    if pending:
        rule += (' Getirdiğin ve cevabını beklediğin iş (' + ', '.join(f"“{i['etiket']}”" for i in pending[:COK]) + ') için '
                 'söylüyorsa: düzeltilmesini istiyorsa ⟦istek|düzelt⟧, yayımlanmasını ⟦istek|paylaş⟧, kaldırılmasını '
                 '⟦istek|sil⟧, işi beğenip bitirdiyse ⟦istek|teşekkür⟧.')
    return rule + (' Günlük söz, haber, soru ya da fikirse satır ekleme. Satırı açıklama; işi yaptığını, başlattığını ya da '
                   'başlatıp başlatmayacağını yazma: Atölye sahibe kendisi sorar.')


# ------------------------------------------------------------------ ADR-075: model bağlıyken ne istendiğine Meczup karar verir, işi kendisi başlatır

_YAP = re.compile(r'⟦{1,2}\s*yap\s*\|([^⟧]*)(⟧{1,2}|\Z)|\[{1,2}\s*yap\s*\|([^\]\n]*)\]{1,2}', re.I)  # tarif birkaç satır olabilir, cevap yarıda kesilebilir
_YAP_ADI = {'iş': 'launch', 'is': 'launch', 'düzelt': 'revise', 'duzelt': 'revise', 'paylaş': 'share', 'paylas': 'share', 'sil': 'delete',
            'bitti': 'approve', 'göster': 'show', 'goster': 'show', 'ayar': 'settings'}
ELLER = ('ELLERİN (gizli satır): Sahip senden bir iş istiyorsa ya da teklif ettiğin işe evet diyorsa işi SEN başlatırsın. Bunu sözün kalıbından değil, '
         'konuşmanın bütününden anla: kısa, dolaylı, sinirli, yarım söylenmiş olabilir; söylediğini daha önce yapmadığın için kızıyorsa o işi '
         'şimdi yap. Yanıtın en sonuna tek satır ekle:\n'
         '⟦yap|iş|eser adı|ne yapılacak⟧ yeni iş başlatır. Ne yapılacağını odaların konuşmayı bilmeden anlayacağı açıklıkta yaz: konu, biçim, yer, '
         'konuşmada kararlaştırılan her ayrıntı. Eser eserlerin_adları’ndan biriyse adını aynen yaz, yeni bir işse yeni yaz; '
         'hangisi olduğu belli değilse sor.\n'
         '⟦yap|düzelt|no|ne değişecek⟧ elimdeki_işler’den birini düzelttirir. ⟦yap|bitti|no|⟧ sahip onu beğenip kapattıysa. '
         '⟦yap|göster|no|⟧ metnini görmek istiyorsa; metni Atölye ekler, sen yazma.\n'
         '⟦yap|paylaş|no|nerede, ne zaman⟧ ve ⟦yap|sil|no|⟧ ancak istenince; bunların onayını Atölye sorar, sen ayrıca sorma.\n'
         '⟦yap|ayar|platform|ne istediği⟧ bağlı sosyal hesabının profil ayarlarına (tanıtım, açıklama, site) bakıp öneri hazırlatır; değişikliği Bugün’de '
         'onaylatırsın.\n'
         'Satırı eklediğinde sahibe kendi cümlenle ne yaptığını söyle. Satırı eklemediysen hiçbir şey başlamaz; o zaman başlattığını, verdiğini, '
         'hazırlandığını söyleme. Ne istediği gerçekten belli değilse kendi cümlenle tek soru sor; belliyse “başlatayım mı” diye sorma. '
         'Sohbetse, dertleşiyorsa, yalnız fikrini soruyorsa satır ekleme. Satırı ve biçimini sahibe anlatma.')


def elimdekiler(db, conversation='meczup'):
    """Meczup'un numarasıyla söyleyebileceği işler: cevabını beklediği hepsi, ardından son birkaç iş."""
    rows = isler(db, conversation)
    return ([i for i in rows if i['bekliyor']] + [i for i in rows if not i['bekliyor']][:4])[:8]


def eller_kurali(db, conversation='meczup', rows=None):
    rows = elimdekiler(db, conversation) if rows is None else rows
    listed = [f"{n}. {i['etiket']} (eser: {i['title']}; " + ('sahibin cevabını bekliyor' if i['bekliyor'] else 'sürüyor' if not i['hazir'] else 'bitti') + ')'
              for n, i in enumerate(rows, 1)]
    eserler = [r[0] for r in db.execute('SELECT title FROM works ORDER BY created DESC,rowid DESC LIMIT 30')]
    return ELLER + '\nelimdeki_işler: ' + ('; '.join(listed) or 'yok') + '\neserlerin_adları: ' + ('; '.join(eserler) or 'yok')


def eller_oku(answer):
    """Modelin yanıtı → (ekrana çıkan metin, [(ne, hedef, içerik)])."""
    found = []

    def take(match):
        fields = [f.strip() for f in (match.group(1) or match.group(3) or '').split('|')]
        kind = _YAP_ADI.get(kucuk(fields[0]))
        if kind != 'launch' and match.group(2) == '':
            return ''  # yarıda kesilmiş düzeltme uygulanmaz
        if kind and not (kind == 'launch' and not any(fields[2:])):
            found.append((kind, fields[1] if len(fields) > 1 else '', ' | '.join(fields[2:]).strip()[:2400]))
        return ''
    text = re.sub(r'\n{3,}', '\n\n', _YAP.sub(take, str(answer or ''))).strip()
    return text, found[:3]


def modelden(answer):
    """Modelin yanıtı → (ekrana çıkan metin, niyet). Niyet yalnız sahibe sorulacak sorudur, eylem değildir."""
    answer = _YAP.sub('', answer).strip() if isinstance(answer, str) and _YAP.search(answer) else answer  # uygulanmayan yolda da ekrana çıkmaz
    found = _NIYET.search(str(answer or ''))
    if not found:
        return answer, ''
    text = re.sub(r'\n{3,}', '\n\n', _NIYET.sub('', answer)).strip()
    return text or 'Anladım.', _NIYET_ADI.get(kucuk(found.group(1)).strip(), '')


def modele_gore(db, message, istek, conversation='meczup'):
    """Model "bu söz elindeki işe" dediyse Meczup'un soracağı soru; bekleyen iş yoksa None."""
    pending = [i for i in isler(db, conversation) if i['bekliyor']]
    if istek not in ('revise', 'share', 'delete', 'approve') or not pending:
        return None
    return {'kind': 'sor', 'istek': istek, 'message': message, 'conversation': conversation, 'soz': '',
            'adaylar': list(reversed(pending[:COK])), 'belirsiz': True}


# ------------------------------------------------------------------ Atölye'nin taraması mı, araştırma işi mi? (A4)

_TARA = re.compile(r'tara(?:s[ıi]n(?:lar)?|y[ıi]n|s[ae]na)?|tarama\w*')
_TARASIN = re.compile(r'(?:tara|araştır|arastir|yap)s[ıi]n(?:lar)?')
_TARAYAN = re.compile(r'oda(?:s[ıi]\w*|lar\w*)?|atölyesi\w*|atolyesi\w*|masas[ıi]\w*|araştırmac[ıi]\w*|arastirmaci\w*|radar\w*')
_BEN = re.compile(r'(?:[dt][iu]|yoru|[aeiu]r[iu]|c[ae]g[iu]|m[iu]s[iu])m$')  # "taradım", "gideceğim"
_GUNDEM = re.compile(r'(?:gündem|gundem|haber|gelişme|gelisme)\w*')


def tarama_mi(message, *, oda=False, oda_adi=False):
    """Atölye'nin kendi taramasına (Araştırmacı, odalar, radar) söylenmiş söz mü? "Şunu araştır" ve "şu şikâyetleri
    tara" iştir, "tarafından" ve "taradım" sohbettir. ``oda_adi``: sözde bir oda anılıyor; ``oda``: oda sohbeti."""
    parts = _parcala(message)
    words = [w for part in parts for w, _, _, _ in part]
    if not words or not any(_TARASIN.fullmatch(w) for w in words) and any(_HABER.search(w) and (not w.endswith('m') or _BEN.search(w)) for w in (
            work_context.folded(part[_fiil(part)][0]) for part in parts)):
        return False
    rest = [(w, k) for part in parts for w, k in _kalan_sozler(part, lambda word: False) if not _TARA.fullmatch(w)
            and not _TARAYAN.fullmatch(w) and not _GUNDEM.fullmatch(w)]
    tarama = [w for w in words if _TARA.fullmatch(w)]
    tarayan = any(_TARAYAN.fullmatch(w) for w in words)
    if any(_TARASIN.fullmatch(w) for w in words):
        return bool(tarayan or tarama and (oda_adi or oda) and not any(k == 'nesne' for _, k in rest))
    if any(w.startswith('radar') for w in words):
        return True
    if any(w.startswith('tarama') for w in tarama):  # "taramaya çık", "taramasını kapat"
        return True
    if not tarama:
        return False
    return not rest or any(_GUNDEM.fullmatch(w) for w in words) or oda and tarayan


# ------------------------------------------------------------------ söz mü, parola mı? (A6)

_SOZ_EKI = re.compile(r'(?:s[iu]n(?:[iu]z)?|[ae]l[iu]m|[iu]z|m[ae]|l[ae]|k[iu]|[cn][ae])$')


def parola_mi(text):
    """Tek parça uzun söz parola mı? True (rakam, simge ya da karışık büyük harf taşıyor) · False (çekimli söz, adres,
    dosya adı, tarih) · None (düz harf ya da yalnız rakam: "mavikelebek"; emin olunamaz)."""
    raw = str(text or '').strip()
    if not re.fullmatch(r'\S{10,256}', raw) or re.match(r'(?i)(?:https?://|www\.)', raw) \
            or re.fullmatch(r'[^\s@]+@[\w-]+(?:\.[\w-]+)+', raw) or re.search(r'\w\.[a-z][a-z0-9]{1,3}$', raw):
        return False
    core = re.sub(r'[^\w]+$', '', raw)
    if re.fullmatch(r"\d+['’]\w+", core):  # "2026’dakiler"
        return False
    if not re.search(r'[^\W\d_]', core):
        return None if re.fullmatch(r'\d{10,}', core) else False  # telefon, tarih
    if re.search(r'\d', core) or re.search(r'[#$%&*+=@^_~|\\<>{}\[\]!?]\w', core) or len(re.findall(r'(?<=[a-zçğıöşü])[A-ZÇĞİÖŞÜ]', core)) > 1:
        return True
    if re.search(r'[^\w]', core):  # "ne-güzel-olmuş", "Atölye'dekiler"
        return False
    plain = work_context.folded(core)
    return False if any(p.search(plain) for p in (_HABER, _OLUMSUZ, _AD_CEKIMI, _TUREV, _SOZ_EKI)) else None


# ------------------------------------------------------------------ yeni konu mu, süren iş mi? (A5)

_YAKIN_ISARET = re.compile(r'(?:bu|şu)(?:n[ıiua]\w*|nlar\w*)')          # bunu, bunun, buna, şunları
_UZAK_ISARET = re.compile(r'o(?:nu\w*|na|nda|ndan|nlar\w*)')          # onu, onun, ona: işten çok bir insan olabilir
_SUREN = re.compile(r'devam\w*|kaldığımız|kaldigimiz')
_BAGLI_SOZ = re.compile(r'(?:bölüm|bolum|sahne|eser|konu|tarz|şekil|biçim|sekil|bicim)\w*')
_PARCA_SOZU = re.compile(r'(?:bolum|sahne|paragraf|cumle)\w*')
_SAYI = re.compile(r'(?:iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|\d+)(?:nci|ncü|ncı|inci|üncü|ıncı|er|şer)?')
_NASIL = re.compile(r'(?:dille|tonla|üslupla|tarzda|tarzla|şekilde|biçimde)')  # "daha resmî bir dille yaz"
_DONEM = re.compile(r'(?:ay|yıl|dönem|hafta|mevsim|sezon|gün)(?:[ıiuü]n?|k[ıi]|l[ıi]k)?')
# "… anlatan / inceleyen / veren bir yazı": yazının konusu ondan öncekidir ("üzerine" gibi).
_KONU_ORTACI = re.compile(r'(?:anlat|tanıt|incele|açıkla|özetle|değerlendir|karşılaştır|yorumla|eleştir|işle|irdele|araştır|sorgula|göster|öğret|ver|al|edin|öv)(?:y?[ae]n)')
_KONU_EDATI = re.compile(r'(?:üzerin|üstün|hakkın|konusun|için|dair|konulu|ilgili)\w*')
_YAPIM = re.compile(r'(?:m[ae]n|[cç][ıiuü](?:l[ıiuü]k)?|l[ıiuü]k?|s[ıiuü]z|d[ae]ş|s[ae]l)')  # göç → göçmen, arı → arıcı


def _ailesi(word, name):
    """"göçmenlerin" göç'ün, "arıcılık" arının sözüdür; "zeytinyağı" zeytinin değil."""
    if len(name) < 3 or not word.startswith(name):
        return False
    rest = _YAPIM.match(word[len(name):])
    return bool(rest and _CEKIM.fullmatch(word[len(name) + rest.end():]))


def gosteriyor(message):
    """Söz elindeki işi gösteriyor mu: "bunun için", "bu iş için", "şu klibe"."""
    words = [w for w, _, _, _ in kelimeler(message)]
    return any(_YAKIN_ISARET.fullmatch(w) for w in words) or any(
        a in ('bu', 'şu') and (_BAGLI_SOZ.fullmatch(b) or _bicim(b) or re.fullmatch(r'iş\w*', b)) for a, b in zip(words, words[1:]))


def ayni_is(db, goal, work, recent=''):
    """Verilen iş süren eserin işi mi? True · False (yeni konu, yeni eser) · None (emin değil, Meczup sorar).

    Eserin adı ya da "yazısını" gibi bir sözle anılması bundan önce ``choose_work``'te yakalanır. Burada: sözün
    kendi konusu yoksa ("kapağını hazırla", "devam et", "İngilizceye çevir") süren iştir; konusu varsa o konu
    eserin adında ya da talimatında geçmiyorsa yeni iştir. ``recent``: sahibin son sözleri."""
    import memory_layers
    words = [w for part in _parcala(goal) for w in part]
    known = bilinen_istek(db, goal)
    if not words or known in ('yeni', 'süren'):
        return known != 'yeni'
    names = [work.get('title') or '']
    try:
        names += list(memory_layers.work_lineage(db, work['id'])[0])
    except Exception:
        pass
    if chain_keeper._has(db, 'hierarchy_chains'):
        names += [chain_voice._goal_text(db, row['goal']) for row in db.execute(
            "SELECT goal FROM hierarchy_chains WHERE work=? AND state!='removed' ORDER BY updated DESC LIMIT 3", (work['id'],))]
    own = {w for name in names for w, _, _, _ in kelimeler(name) if len(w) >= 3 and not _bicim(w) and w not in _GOSTEREN}
    forms = {w for name in names for w, _, _, _ in kelimeler(name) if _bicim(w)}
    plain = not re.search('[çğıöşü]', kucuk(goal))
    paylasir = lambda w, pool: any(ayni(w, n) or plain and ayni(w, work_context.folded(n)) for n in pool)

    konu, parca, edat, uzak, sayili = [], None, None, False, False
    for i, (word, suffix, _, _) in enumerate(words):
        after = words[i + 1][0] if i + 1 < len(words) else ''
        flat = work_context.folded(word)
        if _YAKIN_ISARET.fullmatch(word) or _SUREN.fullmatch(word) or _NASIL.fullmatch(word):
            return True
        if word in ('bu', 'şu', 'aynı', 'önceki', 'sonraki') and after and (_BAGLI_SOZ.fullmatch(after) or _bicim(after)):
            return True
        if _UZAK_ISARET.fullmatch(word):
            uzak = True
            continue
        if _KONU_EDATI.fullmatch(word) or _KONU_ORTACI.fullmatch(word):
            before = words[i - 1][0] if i else ''
            if konu and konu[-1][1] == i - 1 and not paylasir(before, own):
                edat = i  # "kahve dükkânı için", "aşk üzerine": sözün kendi konusu
            continue
        if word in _BELIRTEC or word in _DOLGU or word in _GOSTEREN or word in _ZAMAN or _SAYI.fullmatch(word) \
                or _PLATFORM.fullmatch(word) or _DONEM.fullmatch(word) or _ILGEC.fullmatch(word) or len(word) < 2:
            continue
        if _bilinen_fiil(word) or _degisim(word) or _yayin(word) or _ET.fullmatch(flat) or after and _ET.fullmatch(
                work_context.folded(after)) or i and not after:
            continue  # yüklem ("listele", "kontrol et")
        if meczup_routing._PART.fullmatch(flat) or _PARCA_SOZU.fullmatch(flat):
            parca = parca or (i, word, suffix)
            continue
        if _bicim(word) or any(ayni(word, g) for g in _GENEL):
            if paylasir(word, forms) or not re.search(r'l[ae]r[ıi]', word):
                if _BELLI.fullmatch(word) and (not konu or konu[-1][1] != i - 1):
                    return True  # "kısa hâlini", "özetini": elindekinin
                sayili = sayili or bool(i and _SAYI.fullmatch(words[i - 1][0]) and not paylasir(word, forms))
                continue
        konu.append((word, i))
    if not konu:
        return None if sayili else True  # "üç kitap öner"
    mine = [n for w, n in konu if paylasir(w, own) or any(_ailesi(w, x) for x in own)]
    if mine and not edat or len(mine) == len(konu):
        # "İtalya'da zeytinyağı müzelerini gezen bir ailenin öyküsünü yaz": uzun adlı eserle tek ortak söz, gerisi başka bir iş.
        # "etikete altın yaldız ekle", "şişenin arkasını da tasarla", "Eşik için şiir yaz" ise o işindir.
        ad = {w for w, _, _, _ in kelimeler(work.get('title') or '') if w in own}
        yeri = any(_KESIN_YONELME.fullmatch(w) or re.fullmatch(r'\w{3,}(?:[ae]|[dt][ae]n?)', w) for w, n in konu if n in mine)
        baska = len(mine) == 1 and len(konu) >= 3 and len(ad) >= 2 and _bilinen_fiil(words[-1][0]) and not yeri \
            and not any(w in ('de', 'da', 'yerine') for w, _, _, _ in words)
        return None if baska else True
    if mine and mine[0] < edat:
        return None  # "kedi maması markaları üzerine": konu bir ucundan tutuyor
    if edat:  # "çocuklar için uyarla": nesnesi söylenmemiş, elindeki iş
        return bool(edat == len(words) - 2 and len(konu) == 1 and not uzak and not parca)
    yersiz = not any(_KESIN_YONELME.fullmatch(w) for w, _ in konu)
    if not uzak and (all(_KESIN_YONELME.fullmatch(w) or re.fullmatch(r'\w{3,}[dt][ae]n', w) for w, _ in konu)
                     or words[-1][0].startswith('ekle') and yersiz):
        return True  # "İngilizceye çevir", "gözden geçir", "bir de grafik ekle"
    if parca and not uzak:
        at, word, suffix = parca
        if konu[0][1] > at or not _IYELIK.fullmatch(word) and not any(
                _KESIN_BELIRTME.fullmatch(w) or re.search(r'l[ae]r[ıi]$|\w{3,}[ae]n$', w) for w, _ in konu):
            return True  # "kapağı mavi yap", "mavi bir kapak yap"
        return None if suffix or any(n == at - 1 for _, n in konu) or not _BELLI.fullmatch(word) else True
    if any(paylasir(w, [x for x, _, _, _ in kelimeler(recent) if len(x) >= 4 and not _bicim(x)]) for w, _ in konu):
        return None
    return False


# ------------------------------------------------------------------ istek

_GOSTER = re.compile(r'\b(?:göster|goster|getir|oku)(?:sene|ir misin|er misin|)\b(?:\s+\w+){0,2}[\s.!?]*$')


_SIRA = re.compile(r'\b(son|ilk) (\w+)')  # "en son geleni", "son yazıyı", "ilk yazıyı"


def _gosterilecek(text):
    """"yazıyı", "sonucu", "son hâlini": adı söylenmeden istenen şey."""
    return [w for w, _, _, _ in kelimeler(text) if _BELLI_YALIN.fullmatch(w)
            and (_bicim(w) or re.fullmatch(r'sonu[cç]\w*|hal\w*', w))]


def goster_mi(kalan, adli):
    """"yazıyı buraya getir", "son hâlini göster": elindeki sonucu istiyor. Adı geçmiyorsa istenen, işin biçimiyle
    ya da "sonucu / hâlini" diye söylenmiş olmalı ("altın fiyatını göster" değil)."""
    text = kucuk(kalan)
    if chain_keeper._UNDO.search(text) or not _GOSTER.search(text):
        return False
    return adli or bool(_gosterilecek(text))


_KISA_GOSTER = re.compile(r'(?:(?:hadi|tamam|bana|sana|bunu|onu|şunu|sonucu|bir|de) )*(?:göster|goster|getir|oku)(?:sene|ir misin|er misin)?(?: (?:bakalım|bakalim|bana|hadi|artık|artik|şunu|onu|bunu))*[\s.!?]*')


def kisa_goster(db, message, conversation='meczup'):
    """Model kapalıyken yalnız "göster" / "getir": gösterilecek metin kayıtta duruyor → son gelen sonuç."""
    if not _KISA_GOSTER.fullmatch(' '.join(kucuk(message).split())) or conversation == 'meczup' and _alinti_gosterildi(db, conversation):
        return None
    items = [i for i in isler(db, conversation) if i['round'] and i['hazir']]
    item = next((i for i in items if i['bekliyor']), items[0] if items else None)
    return _eylem(db, 'show', message, item, conversation, extra='') if item else None


def _iste(db, message, found, kesin, pending):
    """Ad çıkınca geriye kalan sözün istediği: (tür, ayrıntı, emin) ya da None (bu işe söylenmemiş)."""
    kalan = found['kalan']
    if goster_mi(kalan if found['bulunan'] else message, bool(found['bulunan']) and found['belli']):
        return ('show', None, True)
    named = bool(found['bulunan'] or found['bilinmeyen']) and found['belli']
    read = chain_keeper.read(kalan if named else message) or chain_keeper.read(
        ' '.join(re.sub(r'(?:\ben )?\b(?:son|ilk) \w+', ' ', kucuk(message)).split()))  # "ilk yazıyı sil"
    words = [w for w, _, _, _ in kelimeler(message)]
    if not read and len(words) == 2 and any(ayni(words[0], g) for g in _GENEL):  # "yazıyı sil"
        read = chain_keeper.read(words[1])
    if not read:
        return None
    if read[0] == 'share' and chain_keeper._PAST_SHARE.search(kucuk(message)):
        return None  # "paylaştım", "gönderdim": haber veriyor, istemiyor
    if kesin and not named and not chain_keeper.command(message):
        return None
    emin = soylendi(db, read[0], kalan if named else message, found['bulunan'] if named else pending)
    if emin is False:
        return None
    return (read[0], str(message).strip() if read[0] == 'revise' else read[1], bool(emin))


def _eylem(db, istek, message, item, conversation, *, soz='', kayit=None, extra=None):
    if extra is None:
        read = chain_keeper.read(an(message, [item])['kalan']) or chain_keeper.read(message) or (istek, None)
        extra = str(message).strip() if istek == 'revise' else read[1] if read[0] == istek else None
    return {'kind': istek, 'extra': extra, 'message': message, 'run': item['run'], 'round': item['round'] or 1,
            'work': item['work'], 'goal': item['goal_id'], 'hedef': item.get('goal', ''), 'etiket': item['etiket'],
            'conversation': conversation, 'soz': soz, 'kayit': kayit, 'hazir': item['hazir'] or istek == 'revise' and item.get('planda', False), 'state': item['state']}


def _araya_soz_girdi(db, pending, conversation):
    """Sonuç geldikten (ya da ona dokunulduktan) sonra Meczup'la başka bir şey konuşuldu mu?"""
    if conversation != 'meczup' or not pending:
        return False
    when, own = max(i['created'] for i in pending), 0
    touched = db.execute("SELECT MAX(created) FROM anlama_kaydi WHERE conversation='meczup'").fetchone()[0] or ''
    if touched > when:
        when, own = touched, 1  # o kaydı bırakan turun kendisi sayılmaz
    # "yalnız bunda" / "hep böyle olsun" da bekleyen işe söylenmiştir (defterler.soz)
    same = "AND id NOT IN (SELECT turn FROM chat_actions WHERE kind='defter')" if chain_keeper._has(db, 'chat_actions') else ''
    return db.execute(f"SELECT COUNT(*) FROM meczup_conversation WHERE mode='gemini' AND created>? {same}", (when,)).fetchone()[0] > own


def _alinti_gosterildi(db, conversation):
    """Meczup son sözünde haber, yayın ya da eski bir yazımızı mı gösterdi? O zaman "bunu paylaş" bekleyen iş olmayabilir."""
    import modelsiz
    last = db.execute("SELECT answer FROM meczup_conversation WHERE answer!='' ORDER BY created DESC,rowid DESC LIMIT 1").fetchone() \
        if conversation == 'meczup' else None
    return bool(last and (last[0].startswith((modelsiz.HABERLER, modelsiz.YAYIN, modelsiz.YAZIMIZ)) or re.search(r'(?m)^Kaynak: |^https?://', last[0])))


def _son_gosterilen(db, items, conversation):
    """Son turda gösterilen iş ("son hâli: …"): adı söylenmeden denen "düzelt", "paylaş" ona söylenmiştir; bekleyen
    başka bir işe gitmez."""
    last = _son_kayit(db, conversation)
    return [i for i in items if i['run'] == last['run']] if last and last['kind'] == 'show' and last['state'] == 'yapıldı' else []


def karar(db, message, conversation='meczup', *, kesin=False):
    """Söz, sohbete gelmiş bir sonuca mı? Hangisine? (0 token) ``kesin``: açık bir soru beklerken yalnız adı söylenen
    iş ya da kesin komut (L10). Döner: uygulanacak eylem · {'kind': 'sor'} · {'kind': 'belirsiz'} (iş emri değilse modele
    danışılır) · None (sohbet)."""
    text = str(message or '').strip()
    if not text or len(text) > 600:
        return None
    known = bilinen_istek(db, text)
    if known in ('sohbet', 'yeni'):
        return None
    known = known if known in ('revise', 'approve') else ''
    if (chain_keeper.read(text) or ('',))[0] == 'undo':
        return {'kind': 'undo', 'conversation': conversation} if (
            not kesin and chain_keeper.last_removal(db, conversation) and soylendi(db, 'undo', text, [])) else None
    items = isler(db, conversation)
    if not items:
        return None
    pending = _son_gosterilen(db, items, conversation) or [i for i in items if i['bekliyor']]
    low = kucuk(text)
    # B7: "Threads'teki daha kısa olsun", o işin gösterilmiş platform metnine söylenmiştir (araya söz girse de).
    if platform_metni.platformlar(text):
        for item in pending:
            shown = [p for p, row in platform_metni.oku(db, item['run'], item['round']).items() if row['metin']]
            said = platform_metni.cevap(text, shown) if shown else None
            if said and (said[0] == 'düzelt' or said[0] == 'çıkar' and platform_metni.yonler(text)[1]):
                return {**_eylem(db, 'share', 'paylaş', item, conversation, extra=platform_metni.platformlar(text) if said[0] == 'düzelt' else said[1]),
                        'kind': 'metin', 'op': said[0], 'note': text, 'platformlar': shown}
    # Ad isteğin söylendiği yere kadar aranır: "düzelt, fenerin ışığını da anlat" → "fener" ad değil, düzeltmenin içi.
    head = chain_keeper._REVISE.search(low)
    limit = None
    if head and not chain_keeper._SHARE.search(low[:head.start()]):
        stop = re.search(r'[,;:.\n]', low[head.end():])
        limit = head.end() + stop.start() if stop else None
    found = an(text, items, sinir=limit)
    if found['bulunan'] and not found['belli'] and all(not i['bekliyor'] for i in found['bulunan']):
        found = {**found, 'bulunan': [], 'soz': '', 'kalan': text}  # kapanmış iş ancak açıkça anılınca
    import usta  # GEL-026-C3: Meczup'un önerdiği yola "dene"
    for item in (found['bulunan'] if found['belli'] else []) or pending:
        bold = usta.reply(db, {'run': item['run'], 'round': item['round']}, text, conversation) if item['bekliyor'] else None
        if bold:
            return None if kesin else {**_eylem(db, 'revise', text, item, conversation, extra=bold['extra']),
                                       'room': bold.get('room', '')}
    want = (known, text if known == 'revise' else None, True) if known and pending else _iste(db, text, found, kesin, pending)
    if not known and not found['bulunan'] and not (want and want[2]):  # C10a: sahne planına ya da sahnedeki kişiye söylenen
        import sahne_kisi
        to = {i['run']: sahne_kisi.plana_mi(db, i['work'], text) for i in items if i.get('planda') or i['bekliyor']}
        kisi = [i for i in items if to.get(i['run']) == 'kisi'] or [i for i in items if not pending and to.get(i['run']) == 'sahne']
        plan = [i for i in items if to.get(i['run'])]
        if kisi:  # "Nuri daha genç olsun", "üçüncü sahne gece olsun"
            want, pending = ('revise', text, True), kisi
        elif not pending and plan:  # "klibi düzelt, …": klipler beklenirken yeni iş açılmaz, plan düzelir
            asked = _iste(db, text, found, kesin, plan)
            if asked and asked[0] == 'revise' and asked[2]:
                want, pending = asked, plan
    if not want:
        return None
    istek, extra, emin = want
    if len(pending) > 1 and not found['bulunan'] and istek != 'share':  # "kapağı beğenmedim": yazıyla kapağı beklerken kapağa söylenmiştir; yayın yine sorulur
        said = [w for w, _, _, _ in kelimeler(text) if _bicim(w)]
        ofkind = [i for i in pending if any(ayni(w, b) for w in said for b in _ad(i['title'], i['goal'])['bicim'])]
        pending = ofkind if len(ofkind) == 1 else pending
    ask = {'kind': 'sor', 'istek': istek, 'message': text, 'conversation': conversation, 'soz': found['soz']}
    if emin and istek == 'approve' and not found['bulunan'] and not known and 'hep' not in low \
            and not any(_bicim(w) for w, _, _, _ in kelimeler(text)) and _araya_soz_girdi(db, pending, conversation):
        emin = False  # "teşekkürler" son cevaba mı, bekleyen işe mi?
    if emin and istek == 'share' and not found['bulunan'] and _alinti_gosterildi(db, conversation):
        emin = False  # "bunu paylaş": gösterdiği haberi mi, bekleyen işi mi?
    if not emin:
        options = (found['bulunan'] if found['belli'] else []) or pending
        if kesin or not options:
            return None
        ask = {**ask, 'adaylar': list(reversed(options[:COK])), 'belirsiz': True}
        return {**ask, 'yeni': True} if istek == 'share' else {**ask, 'kind': BELIRSIZ}
    if any(_HEPSI.fullmatch(w) for w, _, start, _ in kelimeler(text) if limit is None or start < limit) \
            and not found['bulunan'] and len(pending) > 1 and istek != 'show':
        if istek == 'share':  # yayın geri alınamaz: adları sayıp bir kez sorar
            return {**ask, 'istek': 'hepsi:share', 'adaylar': pending, 'hepsi': True}
        return {'kind': 'toplu', 'isler': [_eylem(db, istek, text, i, conversation, extra=extra) for i in reversed(pending)]}
    hits = found['bulunan']
    if found['diger'] and (found['birlikte'] or istek == 'share'):
        together = hits + found['diger']
        clear = found['birlikte'] and len(hits) == 1 and len({(i['work'], i['goal']) for i in together}) == len(together)
        if not clear or istek == 'show':
            return {**ask, 'soz': '', 'adaylar': list(reversed(together[:COK]))}
        if istek == 'share':
            return {**ask, 'soz': '', 'istek': 'hepsi:share', 'adaylar': together, 'hepsi': True}
        return {'kind': 'toplu', 'isler': [_eylem(db, istek, text, i, conversation, extra=extra) for i in together]}
    if len(hits) > 1:
        hits = _defterden(db, found['soz'], hits) or hits
        if istek != 'show':
            hits = [i for i in hits if i['bekliyor']] or hits
    if hits:
        same = {(i['work'], i['goal']) for i in hits}
        if len(same) > 1:
            return {**ask, 'adaylar': list(reversed(hits[:COK]))}
        if istek == 'share' and not found['belli'] and len(pending) > 1:
            return {**ask, 'adaylar': [hits[0]]}
        return _eylem(db, istek, text, hits[0], conversation, soz=found['soz'], extra=extra)
    if found['bilinmeyen']:
        known = _defterden(db, found['soz'], items)
        if known:
            return _eylem(db, istek, text, known[0], conversation, soz=found['soz'], extra=extra)
        options = pending or ([i for i in items if i['hazir']] if istek in ('show', 'share') else [])
        return {**ask, 'adaylar': list(reversed(options[:COK])), 'bilinmeyen': found['bilinmeyen']} if options else None
    if istek == 'show':  # "kitabı oku" yazıyı getirmez: istenen, işin biçimiyle tutmalı
        asked = [w for w in _gosterilecek(text) if _bicim(w)]
        recent = [i for i in pending or [i for i in items if i['round']] if not asked
                  or any(ayni(w, b) for w in asked for b in _ad(i['title'], i['goal'])['bicim'] + ['metin'])]
        return _eylem(db, 'show', text, recent[0], conversation, extra='') if recent else None
    order = _SIRA.search(low if limit is None else low[:limit])
    if order and pending and (order.group(2).startswith('gelen') or any(
            ayni(order.group(2), b) for i in pending for b in _ad(i['title'], i['goal'])['bicim'])):
        return _eylem(db, istek, text, pending[-1 if order.group(1) == 'ilk' else 0], conversation, extra=extra)
    if len(pending) == 1:
        return _eylem(db, istek, text, pending[0], conversation, extra=extra)
    if pending:
        return {**ask, 'adaylar': list(reversed(pending[:COK]))}
    if istek == 'delete':  # L10 (K5): "paylaş"tan sonra "sil"
        old = chain_keeper.recent_decided(db, conversation)
        item = next((i for i in items if old and i['run'] == old['run']), None)
        return _eylem(db, istek, text, item, conversation, extra=extra) if item else None
    return None


def uygulandi(db, act):
    """Eylemden sonra: sorunun cevabıysa defterine yazılır; "onu demedim" için iz bırakılır."""
    initialize(db)
    if act.get('kayit'):
        db.execute("UPDATE anlama_kaydi SET state='cevaplandı' WHERE id=?", (act['kayit']['id'],))
        _ogren(db, act.get('soz', ''), act.get('work', ''), act.get('hedef', ''))
        if act['kind'] == 'launch' and not act.get('soz'):  # "bu eser için mi, yeni bir iş mi?" sorusunun cevabı
            ogren_istek(db, act['kayit']['message'], 'süren' if act.get('work') else 'yeni')
        elif act['kayit']['run'] == BELIRSIZ:
            ogren_istek(db, act['kayit']['message'], act['kind'])
    if act.get('run') and act['kind'] in _FIIL:
        _kayit(db, act.get('conversation', 'meczup'), act['kind'], act['message'], soz=act.get('soz', ''), run=act['run'])


def yanildi(db, act):
    """Yanlış anlama kaydı; defterdeki yanlış karşılık silinir."""
    row = act['kayit']
    db.execute("UPDATE anlama_kaydi SET state='yanlış' WHERE id=?", (row['id'],))
    db.execute('DELETE FROM anlama_defteri WHERE soz=?', (row['soz'],))
    if not act['adaylar']:  # başka iş yok: yanlış anlaşılan iş değil, istek
        ogren_istek(db, row['message'], 'sohbet')


def birakildi(db, act):
    db.execute("UPDATE anlama_kaydi SET state='bırakıldı' WHERE id=?", (act['kayit']['id'],))
    if act['kayit']['run'] == BELIRSIZ:
        ogren_istek(db, act['kayit']['message'], 'sohbet')


def is_degildi(db, act):
    """Başlayan ya da sorulan iş istenmemişti: aynı söz bir daha iş sayılmaz; o sözden öğrenilen fiil de düşer.
    Açık rica ("yazabilir misin?") bir kez geri çevrilince anlamı değişmez; öğrenilen, emin olunamayan sözdür."""
    if act['kind'] == 'birak_is' and act.get('neden') != MODEL_NEDENI:
        return
    ogren_istek(db, act['message'], 'sohbet')
    for part in _parcala(act['message']):
        if len(part) > 1:
            db.execute("DELETE FROM anlama_istek WHERE tur='fiil' AND soz=?", (work_context.folded(part[_fiil(part)][0]),))


# ------------------------------------------------------------------ getirdiği işin metni (A7)

SOHBET_KURALI = ("Getirdiğin iş: 'getirdiğim_sonuç' senin getirdiğin işin metnidir; sahip onu sorarsa ona dayanarak "
                 'cevap ver, metni baştan yazma. Metin yoksa nedeni oradadır, içeriğini uydurma.')
YAKIN = timedelta(hours=6)
YAKIN_TUR = 4


def gosterilen(db, created):
    """O turda "göster" denen işin eseri."""
    if not chain_keeper._has(db, 'anlama_kaydi'):
        return ''
    row = db.execute("SELECT c.work FROM anlama_kaydi k JOIN hierarchy_chains c ON c.run=k.run WHERE k.kind='show' "
                     'AND k.created<=? ORDER BY k.created DESC LIMIT 1', (created,)).fetchone()
    return row[0] if row else ''


def _az_once(db, items):
    """Adı söylenmeyen sözün konusu: az önce gelen sonuç ya da az önce üzerinde konuşulan iş."""
    limit = chain_keeper._iso(datetime.now(timezone.utc) - YAKIN)
    last = [(row['created'], row['run']) for row in db.execute(
        "SELECT run,created FROM anlama_kaydi WHERE conversation='meczup' AND run!='' AND created>=? "
        'ORDER BY created DESC LIMIT 1', (limit,))] if chain_keeper._has(db, 'anlama_kaydi') else []
    newest = next((i for i in items if i['round'] and i['created'] >= limit), None)
    if newest:
        last.append((newest['created'], newest['run']))
    if not last:
        return None
    when, run = max(last)
    turns = db.execute("SELECT COUNT(*) FROM meczup_conversation WHERE mode!='bildirim' AND created>?", (when,)).fetchone()[0]
    return next((i for i in items if i['run'] == run), None) if turns <= YAKIN_TUR else None


def sohbet_metni(db, message, sinir=6000):
    """Sohbet isteminin ``getirdiğim_sonuç`` bölümü: adıyla anılan ya da az önce getirilen işin metni. Kitap metni
    taşıyan (korunan) eserin metni sohbet modeline verilmez; sahibe "göster" deyince kayıttan gelir."""
    import meczup_intent
    if meczup_intent._GREETING.match(work_context.folded(message)) and len(str(message).split()) <= 4:
        return None  # selama metin taşınmaz
    items = [i for i in isler(db) if i['round']]
    if not items:
        return None
    found = an(message, items)
    hits = found['bulunan'] if found['belli'] else []
    if len({(i['work'], i['goal']) for i in hits}) > 1:
        # Aynı eserin iki işi (yazı ve çevirisi): sözün kendisinde geçtiği iş; ayrı eserlerse defterdeki, yoksa hiçbiri.
        own = [i for i in hits if an(message, [{'title': meczup_routing.new_work_title(i['goal'])}])['bulunan']]
        hits = _defterden(db, found['soz'], hits)[:1] or (
            (own or hits)[:1] if len({i['work'] for i in hits}) == 1 else [])
    item = hits[0] if hits else _az_once(db, items)
    result = item and chain_keeper.result(db, item['run'], item['round'])
    if not result:
        return None
    out = {'iş': item['etiket'], 'talimat': item['goal']}
    import autonomy_policy
    if autonomy_policy.text_protected(db, item['work']):
        return {**out, 'metin': '', 'not': 'Bu eserin metni korunuyor, sana verilmedi. Sahip görmek isterse “göster” '
                                           'demesi yeter; Atölye kayıttan getirir.'}
    if result['files']:
        out['dosyalar'] = result['files'][:8]
    return {**out, 'metin': chain_keeper._cut(result['text'], sinir)}
