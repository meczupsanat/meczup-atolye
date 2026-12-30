"""L23 (GEL-027 §3) · Yaşayan iş sınıfları: benzer işler birikince sınıf kendiliğinden belirginleşir (0 token).

Atölye'ye önceden iş şablonu çizilmez. Yeni konu bağımsız bir çalışma olarak başlar; sahibin onayladığı işlerden
birkaçı aynı konuyu (zeytinyağı…) ya da aynı biçimi (deneme, bülten…) paylaşınca o işler bir **iş sınıfı** olur:

* sınıfın eserleri birbirinin dosyalarını ve onaylı sonuçlarını kasada görür (``bilgi_kasasi``);
* sahibin bir işte verdiği düzeltme sınıfın sıradaki işinde baştan uygulanır;
* aynı planla düzeltmesiz onaylanmış işler birikmişse yeni işin planı da modele sorulmadan kurulur (M2c eşiği aynı);
* sonraki benzer iş sınıfa kendiliğinden katılır.

**Refleks.** Başlangıç eşiği üç iştir. Bugün'de tek satır çıkar; "Geri al" sınıfı dağıtır, aynı sınıf bir daha
kurulmaz ve eşik bir yükselir. Üç sınıf bir ay bozulmadan durursa eşik ikiye iner. Hafıza → Seri bağları'ndan tek tek
çıkarılan işler sınıftakilerin çoğunluğuna ulaşırsa sınıf yeni iş almaz.

Seri değildir: seri sahibin sanat kararıdır (ses, görüntü ve kitap kuralları ona bağlı). Seride, bir üst eserde ya da
Video / Şarkı / Kitap türünde olan eser ve metni korunan eser sınıfa alınmaz; eserin profili ve tercihleri değişmez.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import work_context
import workspace_tools as studio

START = 3
LOW, HIGH = 2, 6
SETTLED_DAYS = 30
SCAN = 400

# Sınıf adı olabilecek iş biçimleri (konu kopuşunda "biçim sözü" sayılıp atılanlardan ayırt edici olanlar).
_FORM = re.compile(r'(deneme|makale|hikaye|oyku|tweet|bulten|sunum|teklif|rapor|ozet|ceviri)'
                   r'(ler\w*|lar\w*|si|i|u|yi|yu|sini|sunu|ini|unu)?')
_DULL = re.compile(r'(karsilastir\w*|hesapla\w*|anlat\w*|acikla\w*|degerlendir\w*|guncel\w*|haftalik|aylik|gunluk|yillik|'
                   r'turkce\w*|ingilizce\w*|turkiye\w*|meczup\w*|atolye\w*|proje\w*|konu\w*|bilgi\w*|detay\w*|ornek\w*|'
                   r'onemli|genel|sadece|yalniz|bugun\w*|yarin\w*|baslik\w*|cumle\w*|sayfa\w*|kelime\w*)')
_NITELIK = frozenset('gelen giden olan yapilan kalan bekleyen ilgili gereken istenen'.split())  # sınıfa ad olmaz


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS is_siniflari(
        id TEXT PRIMARY KEY, kok TEXT NOT NULL UNIQUE, ad TEXT NOT NULL, state TEXT NOT NULL,
        seen INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT '')""")
    db.execute("""CREATE TABLE IF NOT EXISTS is_sinifi_uyeleri(
        sinif TEXT NOT NULL, work TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL,
        PRIMARY KEY(sinif, work))""")
    for r in db.execute('SELECT id,kok,ad FROM is_siniflari').fetchall():  # C13: eski anahtar sözün ilk beş harfiydi
        word = _anahtar(r['ad'].removesuffix(' işleri'))
        if r['kok'] != word and not db.execute('SELECT 1 FROM is_siniflari WHERE kok=?', (word,)).fetchone():
            db.execute('UPDATE is_siniflari SET kok=? WHERE id=?', (word, r['id']))


# ------------------------------------------------------------------ benzerlik

def _anahtar(word):
    import anlama
    return anlama.kucuk(word)


def _es(a, b):
    """Aynı sözün iki çekimi mi ("geleneği" = "gelenek", ama "gelen" ≠ "geleneği")? Türkçe harfsiz yazılan da tanınır.
    Kök en az dört harftir: "altı" ile "altın", "bakım" ile "bağla" ayrı sözdür."""
    import anlama
    return anlama.ayni(a, b, 4) or (a.isascii() != b.isascii() and anlama.ayni(work_context.folded(a), work_context.folded(b), 4))


def _bul(word, keys):
    return word if word in keys else next((k for k in keys if _es(k, word)), None)


def sozler(goal):
    """Talimatın konu ve biçim sözleri, sahibin yazdığı hâliyle. Emir fiili ve dolgu sözleri atılır."""
    import meczup_routing
    out = []
    text = re.sub(r"['’`´]\w+", '', str(goal or ''))
    for sentence in re.split(r'[.!?;\n]+', text):
        words = re.findall(r'\w+', sentence)
        subject = meczup_routing._subject_words(work_context.folded(sentence))
        for at, word in enumerate(words):
            low = work_context.folded(word)
            form = _FORM.fullmatch(low)
            if not form and (at == len(words) - 1 or low not in subject or low.isdigit() or _DULL.fullmatch(low)):
                continue  # Türkçede emir cümlenin sonundadır: "… araştır"
            out.append(word)
    return out


@lru_cache(maxsize=1024)  # arka plan her turda aynı talimatlara bakar
def kelimeler(goal):
    """Talimatın sınıf olabilecek sözleri: {söz: sahibin yazdığı en yalın biçim}; aynı sözün çekimleri birdir."""
    return _topla({}, {_anahtar(w): w for w in sozler(goal) if work_context.folded(w) not in _NITELIK})


def _topla(out, more):
    for key, word in more.items():
        same = _bul(key, out)
        if same is None:
            out[key] = word
        elif len(word) < len(out[same]):  # en yalın biçim anahtar olur
            del out[same]
            out[_anahtar(word)] = word
    return out


def _ad(surfaces):
    """Sınıfın adı: sözün en yalın biçimi + "işleri" ("Zeytinyağı işleri")."""
    word = min(surfaces, key=lambda w: (len(w), w))
    first = {'i': 'İ', 'ı': 'I'}.get(word[0], word[0].upper())
    return first + word[1:] + ' işleri'


def _uygun(db, work):
    import agent_skills
    import autonomy_policy
    import meczup_routing
    row = db.execute('SELECT kind FROM works WHERE id=?', (work,)).fetchone()
    if not row or row['kind'] in meczup_routing._ART_KINDS or agent_skills.series_of(db, work):
        return False
    if db.execute("SELECT 1 FROM project_profiles WHERE work=? AND COALESCE(parent,'')!=''", (work,)).fetchone():
        return False
    return not autonomy_policy.text_protected(db, work)


def esik(db, now=None):
    now = now or datetime.now(timezone.utc)
    undone = db.execute("SELECT COUNT(*) FROM is_siniflari WHERE state='geri_alindi'").fetchone()[0]
    kept = db.execute("SELECT COUNT(*) FROM is_siniflari WHERE state='etkin' AND created<?",
                      ((now - timedelta(days=SETTLED_DAYS)).isoformat(),)).fetchone()[0]
    return LOW if not undone and kept >= START else min(HIGH, START + undone)


# ------------------------------------------------------------------ belirginleşme

def _onayli_isler(db):
    """{eser: {kök: söz}} — sahibin onayladığı işlerin talimatlarından."""
    out = {}
    if not (_has(db, 'hierarchy_chains') and _has(db, 'autonomous_goals')):
        return out
    for r in db.execute("SELECT c.work,g.goal FROM hierarchy_chains c JOIN autonomous_goals g ON g.id=c.goal "
                        "JOIN works w ON w.id=c.work WHERE c.state='approved' ORDER BY c.updated DESC LIMIT ?", (SCAN,)):
        _topla(out.setdefault(r['work'], {}), kelimeler(r['goal']))
    return out


def _katil(db, sinif, work):
    """Eseri sınıfa ekler; sahibin çıkardığı eser geri alınmaz."""
    return db.execute("INSERT OR IGNORE INTO is_sinifi_uyeleri VALUES(?,?,'etkin',?)",
                      (sinif, work, studio.stamp())).rowcount


def _alir_mi(db, sinif):
    counts = {r['state']: r['n'] for r in db.execute(
        'SELECT state,COUNT(*) AS n FROM is_sinifi_uyeleri WHERE sinif=? GROUP BY state', (sinif,))}
    removed = counts.get('cikarildi', 0)
    return not (removed >= 2 and removed >= counts.get('etkin', 0))


def tur(db, now=None):
    """Onaylı işlere bakar: var olan sınıfa uyan katılır, yeterince benzer iş birikmişse yeni sınıf kurulur.
    Döner: kurulan sınıfların adları."""
    works = _onayli_isler(db)
    # Dağıtılan sınıfın işleri başka bir ortak söz bulunup hemen yeniden toplanmaz.
    placed = {r['work'] for r in db.execute(
        "SELECT u.work FROM is_sinifi_uyeleri u JOIN is_siniflari s ON s.id=u.sinif WHERE s.state='geri_alindi' OR u.state='etkin'")}
    free = {w: words for w, words in works.items() if w not in placed and words and _uygun(db, w)}
    if not free:
        return []
    known = {r['kok']: dict(r) for r in db.execute('SELECT * FROM is_siniflari')}
    for work in list(free):
        match = next((known[k] for k in (_bul(s, known) for s in free[work]) if k and known[k]['state'] == 'etkin' and _alir_mi(db, known[k]['id'])), None)
        if match and _katil(db, match['id'], work):
            free.pop(work)
    made, need = [], esik(db, now)
    while True:
        groups = {}
        for work, words in free.items():
            for word in words:
                if _bul(word, known) is None:
                    groups.setdefault(_bul(word, groups) or word, []).append(work)
        stem = max(groups, key=lambda s: (len(groups[s]), len(s), s), default='')
        if not stem or len(groups[stem]) < need:
            return made
        members = groups[stem]
        identity, name = studio.identifier(), _ad([free[w][_bul(stem, free[w])] for w in members])
        stem = _anahtar(name.removesuffix(' işleri'))
        db.execute("INSERT INTO is_siniflari(id,kok,ad,state,created) VALUES(?,?,?,'etkin',?)",
                   (identity, stem, name, studio.stamp()))
        for work in members:
            _katil(db, identity, work)
            free.pop(work)
        known[stem] = {'id': identity, 'state': 'etkin'}
        made.append(name)


def _uyan(db, goal):
    if not _has(db, 'is_siniflari'):
        return None
    words = kelimeler(goal)
    rows = [dict(r) for r in db.execute(
        "SELECT s.id,s.kok,s.ad,COUNT(u.work) AS n FROM is_siniflari s JOIN is_sinifi_uyeleri u ON u.sinif=s.id AND "
        "u.state='etkin' WHERE s.state='etkin' GROUP BY s.id ORDER BY n DESC,s.created")]
    return next((r for r in rows if _bul(r['kok'], words) and _alir_mi(db, r['id'])), None)


def yerlestir(db, work, goal):
    """Yeni açılan eser, talimatı bir sınıfa uyuyorsa ona katılır. Döner: sınıfın adı ya da ''."""
    found = _uyan(db, goal)
    return found['ad'] if found and _uygun(db, work) and _katil(db, found['id'], work) else ''


# ------------------------------------------------------------------ sınıfın hafızası

def _sinifi(db, work):
    if not work or not _has(db, 'is_siniflari'):
        return None
    return db.execute("SELECT s.* FROM is_siniflari s JOIN is_sinifi_uyeleri u ON u.sinif=s.id WHERE u.work=? AND "
                      "u.state='etkin' AND s.state='etkin' ORDER BY s.created LIMIT 1", (work,)).fetchone()


def _uyeler(db, sinif):
    return {r['work'] for r in db.execute("SELECT work FROM is_sinifi_uyeleri WHERE sinif=? AND state='etkin'", (sinif,))}


def kardesler(db, work):
    """Eserin sınıfındaki eserler (kendisi dahil); sınıfı yoksa boş."""
    found = _sinifi(db, work)
    return _uyeler(db, found['id']) if found else set()


def benzer_isler(db, goal):
    """Henüz eseri açılmamış yeni iş için: talimatın uyduğu sınıfın eserleri."""
    found = _uyan(db, goal)
    return _uyeler(db, found['id']) if found else set()


def kart(db, work, room, limit=4):
    """Oda istemine giren sınıf kartı: sınıfın öteki işlerinde sahibin bu odaya verdiği düzeltmeler."""
    found = _sinifi(db, work)
    if not found:
        return None
    others = _uyeler(db, found['id']) - {work}
    marks = ','.join('?' * len(others))
    notes = []
    if others and _has(db, 'work_lessons'):
        for r in db.execute(f"SELECT note FROM work_lessons WHERE kind='human_feedback' AND room=? AND work IN ({marks}) "
                            "AND note LIKE 'Kullanıcı düzeltme talebi: %' ORDER BY created DESC LIMIT 20", (room, *others)):
            note = r['note'].split(': ', 1)[1][:240]
            if note not in notes:
                notes.append(note)
    if not notes:
        return None
    return {'ad': found['ad'], 'sahibin_onceki_duzeltmeleri': notes[:limit],
            'kural': 'Bu iş aynı sınıftaki işlerin devamıdır: sahibin orada verdiği düzeltmelerden bu işe uyanı baştan '
                     'uygula, uymayanı yok say.'}


# ------------------------------------------------------------------ Bugün satırı ve geri alma

def notices(db, limit=2):
    if not _has(db, 'is_siniflari'):
        return []
    out = []
    for r in db.execute("SELECT * FROM is_siniflari WHERE state='etkin' AND seen=0 ORDER BY created DESC LIMIT ?", (limit,)):
        titles = [t['title'] for t in db.execute(
            "SELECT w.title FROM is_sinifi_uyeleri u JOIN works w ON w.id=u.work WHERE u.sinif=? AND u.state='etkin' "
            'ORDER BY u.created,w.created', (r['id'],))]
        if len(titles) < 2:
            continue
        shown = ', '.join('“' + t[:40].rstrip() + '”' for t in titles[:3]) + (f' ve {len(titles) - 3} iş daha' if len(titles) > 3 else '')
        out.append({'kind': 'learning', 'id': r['id'], 'undo': True,
                    'text': f"Benzer işlerini “{r['ad']}” altında topladım: {shown}. Kaynakları ve düzeltmelerin bu işlerde ortak kullanılır."})
    return out


def owns(db, identity):
    return _has(db, 'is_siniflari') and bool(db.execute('SELECT 1 FROM is_siniflari WHERE id=?', (identity,)).fetchone())


def decide(db, identity, action):
    """Bugün satırı: 'seen' kapatır; 'undo' sınıfı dağıtır (bir daha kendiliğinden kurulmaz)."""
    row = db.execute('SELECT * FROM is_siniflari WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Bu iş sınıfı bulunamadı.')
    if action != 'undo':
        db.execute('UPDATE is_siniflari SET seen=1 WHERE id=?', (identity,))
        return {'ok': True}
    if row['state'] != 'etkin':
        raise ValueError('Bu sınıf zaten dağıtılmış.')
    db.execute("UPDATE is_siniflari SET state='geri_alindi',seen=1,decided=? WHERE id=?", (studio.stamp(), identity))
    return {'ok': True, 'undone': True,
            'text': f"Geri alındı: “{row['ad']}” dağıtıldı; bu işleri bir daha kendiliğimden toplamam."}


def baglar(db):
    """Hafıza → Seri bağları listesi için: sınıfa kendiliğinden katılmış eserler."""
    if not _has(db, 'is_siniflari'):
        return []
    return [{'work': r['work'], 'title': r['title'], 'series': r['ad'], 'automatic': True} for r in db.execute(
        "SELECT u.work,w.title,s.ad FROM is_sinifi_uyeleri u JOIN is_siniflari s ON s.id=u.sinif JOIN works w ON w.id=u.work "
        "WHERE u.state='etkin' AND s.state='etkin' ORDER BY s.created,u.created")]


def cikar(db, work):
    """Tek eseri sınıftan çıkarır (bir daha katılmaz). Döner: sınıfın adı ya da ''. Tek iş kalan sınıf dağılır."""
    found = _sinifi(db, work)
    if not found:
        return ''
    db.execute("UPDATE is_sinifi_uyeleri SET state='cikarildi' WHERE sinif=? AND work=?", (found['id'], work))
    if len(_uyeler(db, found['id'])) < 2:
        db.execute("UPDATE is_siniflari SET state='geri_alindi',seen=1,decided=? WHERE id=?", (studio.stamp(), found['id']))
    return found['ad']
