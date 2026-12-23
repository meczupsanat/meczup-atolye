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

import chain_keeper
import chain_voice
import meczup_routing
import work_context
import workspace_tools as studio

SORU_SAATI = timedelta(hours=12)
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


def ayni(a, b):
    """Aynı kelimenin iki çekimi mi? Ortak kök en az üç harf; kalan yalnız çekim eki."""
    if a == b:
        return True
    for n in range(min(len(a), len(b)), 2, -1):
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
        if head is None and end + 1 < len(words) and re.fullmatch(r'(?:eser|iş)[ıi]n\w*', words[end + 1][0]):
            end += 1
            belli = True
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
                    'hazir': fresh and row['state'] in (*chain_keeper.AWAITING, 'approved', 'product'),
                    'bekliyor': fresh and row['state'] in chain_keeper.AWAITING and row['created'] >= since
                    and place == conversation})
    return out


def eser(db, goal, works, now=None):
    """A12: "sokak kedileri yazısını İngilizceye çevir" — üstünden kaç gün geçmiş olursa olsun, az çok adıyla anılan
    eser(ler). Yalnız var olan bir şeyi anlatan söz sayılır ("yazısını"); "kediler üzerine bir yazı" yeni iştir.
    Birden çok eser uyuyorsa az önce konuşulan, yoksa defterdeki; o da yoksa hepsi döner (Meczup sorar)."""
    goals = {}
    if chain_keeper._has(db, 'hierarchy_chains'):
        for row in db.execute("SELECT work,goal FROM hierarchy_chains WHERE state!='removed' ORDER BY updated DESC LIMIT 400"):
            goals.setdefault(row['work'], []).append(chain_voice._goal_text(db, row['goal']))
    items = [{'work': w['id'], 'title': w['title'], 'goal': g, 'etiket': etiket(w['title'])}
             for w in works for g in dict.fromkeys(goals.get(w['id']) or [''])]
    found = an(goal, items)
    if not found['bulunan'] or not found['durum']:
        return {'eserler': [], 'soz': ''}
    both = found['diger'] if found['birlikte'] else []
    hits = list({i['work']: i for i in found['bulunan'] + both}.values())
    if len(hits) > 1 and not both:
        recent = (meczup_routing.conversation_work(db, now=now, works=works) or {}).get('work')
        hits = [i for i in hits if i['work'] == recent] or _defterden(db, found['soz'], hits) or hits
    return {'eserler': hits, 'soz': found['soz']}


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
        return {'sordu': 0, 'yanıldı': 0, 'defter': 0}
    one = lambda sql: db.execute(sql).fetchone()[0]
    return {'sordu': one("SELECT COUNT(*) FROM anlama_kaydi WHERE adaylar!='[]'"),
            'yanıldı': one("SELECT COUNT(*) FROM anlama_kaydi WHERE state='yanlış'"),
            'defter': one('SELECT COUNT(*) FROM anlama_defteri')}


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
           adaylar=[{k: o.get(k, '') for k in ('run', 'work', 'title', 'goal', 'etiket')} for o in options])
    verb = _FIIL.get(act['istek'].removeprefix('hepsi:'), 'yapayım')
    head = f"Elimde “{act['bilinmeyen']}” diye bir iş bulamadım. " if act.get('bilinmeyen') else ''
    if act.get('hepsi'):
        return f"{_adlar(options)}: {len(options)} işin hepsini {verb} mı?"
    if len(options) == 1:
        return f"{head}{_adlar(options)} işini mi {verb}?"
    names = [f"“{o['etiket']}”" for o in options]
    listed = ', '.join(f"{n} {_mi(n)}" for n in names)
    if act['istek'] == 'launch':
        return f'Hangi eserden söz ediyorsun: {listed}, yoksa yeni bir iş mi?'
    return f'{head}Hangisini {verb}: {listed}?'


_EVET = re.compile(r'(?:evet|olur|tamam|aynen|hepsi\w*|hepsini \w+)(?:[\s,!.]+\w+){0,2}[\s!.]*')
_HAYIR = re.compile(r'(?:hayır|hayir|yok|vazgeç\w*|vazgec\w*|hiçbiri\w*|boşver|gerek yok|kalsın|istemiyorum)(?:[\s,!.]+\w+){0,3}[\s!.]*')
_YANLIS = re.compile(r'^(?:yok|hayır|hayir)?[\s,]*(?:(?:onu|bunu|o işi|o yazıyı)\s+(?:demedim|söylemedim|kastetmedim|demiyorum)'
                     r'|yanlış (?:iş|yazı|eser)\w*|o değil)\b')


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


def cevap(db, message, conversation='meczup'):
    """Bir önceki turda Meczup sorduysa cevabı; yanlış anladıysa düzeltmesi. Değilse None."""
    last = _son_kayit(db, conversation)
    if not last:
        return None
    text = kucuk(message).strip()
    if last['state'] == 'yapıldı' and last['run'] and _YANLIS.match(text):
        rest = _YANLIS.sub('', text)
        others = [i for i in isler(db, conversation) if i['run'] != last['run'] and i['hazir']]
        hit = an(rest, others)['bulunan']
        return {'kind': 'yanlis', 'kayit': last, 'conversation': conversation, 'message': last['message'],
                'dogru': hit[0] if len(hit) == 1 else None, 'adaylar': [i for i in others if i['bekliyor']] or others}
    if last['state'] != 'soruldu':
        return None
    options = json.loads(last['adaylar'])
    whole = last['kind'].startswith('hepsi:')
    if _HAYIR.fullmatch(text):
        return {'kind': 'birak', 'kayit': last}
    if last['kind'] == 'launch' and re.match(r'(?:yok,? )?yeni\b', text):
        return {'kind': 'launch', 'kayit': last, 'message': last['message'], 'work': '', 'conversation': conversation}
    if whole or len(options) == 1 or _HEPSI.match(text):
        if _EVET.fullmatch(text):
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


def _iste(message, found, kesin):
    """Ad çıkınca geriye kalan sözün istediği: (tür, ayrıntı) ya da None."""
    kalan = found['kalan']
    if goster_mi(kalan if found['bulunan'] else message, bool(found['bulunan']) and found['belli']):
        return ('show', None)
    named = bool(found['bulunan'] or found['bilinmeyen']) and found['belli']
    read = chain_keeper.read(kalan if named else message) or chain_keeper.read(
        ' '.join(re.sub(r'(?:\ben )?\b(?:son|ilk) \w+', ' ', kucuk(message)).split()))  # "ilk yazıyı sil"
    if not read:
        return None
    if read[0] == 'share' and chain_keeper._PAST_SHARE.search(kucuk(message)):
        return None  # "paylaştım", "gönderdim": haber veriyor, istemiyor
    if kesin and not named and not chain_keeper.command(message):
        return None
    return (read[0], str(message).strip() if read[0] == 'revise' else read[1])


def _eylem(db, istek, message, item, conversation, *, soz='', kayit=None, extra=None):
    if extra is None:
        read = chain_keeper.read(an(message, [item])['kalan']) or chain_keeper.read(message) or (istek, None)
        extra = str(message).strip() if istek == 'revise' else read[1] if read[0] == istek else None
    return {'kind': istek, 'extra': extra, 'message': message, 'run': item['run'], 'round': item['round'] or 1,
            'work': item['work'], 'goal': item['goal_id'], 'hedef': item.get('goal', ''), 'etiket': item['etiket'],
            'conversation': conversation, 'soz': soz, 'kayit': kayit, 'hazir': item['hazir'], 'state': item['state']}


def karar(db, message, conversation='meczup', *, kesin=False):
    """Söz, sohbete gelmiş bir sonuca mı? Hangisine? (0 token) ``kesin``: açık bir soru beklerken yalnız adı söylenen
    iş ya da kesin komut (L10). Döner: uygulanacak eylem · {'kind': 'sor'} · None (sohbet)."""
    text = str(message or '').strip()
    if not text or len(text) > 600:
        return None
    if (chain_keeper.read(text) or ('',))[0] == 'undo':
        return {'kind': 'undo', 'conversation': conversation} if (
            not kesin and chain_keeper.last_removal(db, conversation)) else None
    items = isler(db, conversation)
    if not items:
        return None
    pending = [i for i in items if i['bekliyor']]
    low = kucuk(text)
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
    want = _iste(text, found, kesin)
    if not want:
        return None
    istek, extra = want
    ask = {'kind': 'sor', 'istek': istek, 'message': text, 'conversation': conversation, 'soz': found['soz']}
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
    if act.get('run') and act['kind'] in _FIIL:
        _kayit(db, act.get('conversation', 'meczup'), act['kind'], act['message'], soz=act.get('soz', ''), run=act['run'])


def yanildi(db, act):
    """Yanlış anlama kaydı; defterdeki yanlış karşılık silinir."""
    row = act['kayit']
    db.execute("UPDATE anlama_kaydi SET state='yanlış' WHERE id=?", (row['id'],))
    db.execute('DELETE FROM anlama_defteri WHERE soz=?', (row['soz'],))


def birakildi(db, act):
    db.execute("UPDATE anlama_kaydi SET state='bırakıldı' WHERE id=?", (act['kayit']['id'],))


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
