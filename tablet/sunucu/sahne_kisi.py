"""C10a (ADR-049) · Sahneler arasında aynı kişi: tek tarif her sahnenin istemine girer, yerleşen klibin karesi sonrakine örnek olur.

Flow her klibi ayrı üretir ve önceki sahneyi bilmez; kişinin değişmemesi ancak her isteme aynı sözün ve aynı görselin girmesiyle olur.

* **Tarif.** Kurgu teslimindeki ``KARAKTER → ad · görünüş: …`` satırı esere kaydolur (0 token). Kişinin göründüğü FLOW satırı onu
  ``kişi: ad`` ile anar; anmıyorsa istemde adı aranır. Sahibin kaydettiği karakter görseli (``visual_references``) ve görünüş kararı
  önce gelir. Aynı serinin öteki eserinde tarif edilmiş kişi burada da aynıdır.
* **İstem.** Tarif, istemin sonuna kod tarafından aynen eklenir (``ekle``); eklenen satırlar ``yalin`` ile ayrılır, böylece sahnenin
  kendi istemi değişti mi sorusu (Keep + Split) bozulmaz.
* **Örnek kare.** Klip yerleşince ortasından bir kare JPEG olur: FFmpeg varsa onunla, tablette açık ekranla (``cizim`` kuyruğu).
  Bekleyen sahne, kendinden önceki en yakın sahnenin karesini alır. Görünüş değiştiyse eski kare örnek verilmez.
* **Değişiklik.** Tarif, sahip görünüşü ya da kişiyi anmadıkça değişmez: model aynı kişiyi başka sözlerle yeniden yazabilir.
"""
from __future__ import annotations

import hashlib
import json
import re

import anlama
import work_context
import workspace_tools as studio

TUR = 'klip-karesi'
EN_UZUN = 1280
SATIR = re.compile(r'^\s*[-*•]?\s*\**\s*KARAKTER\s*\**\s*(?:→|->|:)\s*(.+)$', re.I | re.M)
_GORUNUS_BASI = re.compile(r'(?:görünüşü?|gorunus|appearance|look)\s*:\s*', re.I)
# Sahibin sözü kişinin görünüşünü mü anlatıyor?
GORUNUS = re.compile(r'\b(?:karakter|kişi|adam|kadın|çocuk|genç|yaşlı|yaşın|saç|yüz|sakal|bıyık|gözlü|göz(?:ü|ler)|ten(?:i|li)|giy|giysi|kıyafet|elbise|gömlek|ceket|'
                     r'mont|palto|kazak|yağmurluk|pantolon|etek|ayakkabı|bot|şapka|bere|kasket|atkı|gözlük|küpe|kolye|yara|dövme|uzun boylu|kısa boylu|şişman|zayıf|görünüş|görünsün)\w*')
_BOY_RENK = re.compile(r'\b(?:uzun|kısa|iri|ince|sarışın|esmer|kumral|kel|kırmızı|mavi|yeşil|sarı|siyah|beyaz|gri|mor|turuncu|kahverengi|lacivert|bordo|renkli?)\b')
_ISTEK_SONU = re.compile(r'(?:olsun|olmasın|görünsün|görünmesin|giysin|giymesin|taksın|takmasın|yap|değiştir|düzelt)(?:s[ae]n[ae]|y?[ıiuü]n)?\W*$')
_PLAN_SOZU = re.compile(r'\b(?:kli[pb]|sahne|çekim|flow)\w*')
_KURAL = re.compile(r'\bhep\b|her yerde|bundan sonra|bundan böyle|\bseri|\bkarar')  # iş değil, kural söyleniyor
_BASLAR = {'en': ('Same person in every scene — ', 'Match '), 'tr': ('Her sahnede aynı kişi — ', 'Ekli örnek kareye uy: ')}
_EKLENEN = re.compile(r'\n(?:' + '|'.join(re.escape(b) for bs in _BASLAR.values() for b in bs) + r')[^\n]*')
_ETIKET = re.compile(r'\n\[[^\]\n]*\]\s*$')


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS sahne_kisi(
        work TEXT NOT NULL, anahtar TEXT NOT NULL, ad TEXT NOT NULL, gorunus TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL,
        PRIMARY KEY(work, anahtar))""")
    have = {r[1] for r in db.execute('PRAGMA table_info(flow_requests)')}
    for column, empty in (('kisi', '[]'), ('kare', ''), ('ornek', '[]')):  # sahnedeki kişiler · klibinden alınan kare · ekli örnek kareler
        if column not in have:
            db.execute(f"ALTER TABLE flow_requests ADD COLUMN {column} TEXT NOT NULL DEFAULT '{empty}'")


def _duz(text, limit):
    return re.sub(r'\s+', ' ', str(text or '')).strip(' .·|*`"“”')[:limit].strip()


def _anahtar(ad):
    return ' '.join(w for w, _, _, _ in anlama.kelimeler(ad))


def oku(text):
    """Teslimdeki ``KARAKTER → Elif · görünüş: …`` satırları → [{'ad', 'gorunus'}]."""
    out = {}
    for match in SATIR.finditer(str(text or '')):
        body = match.group(1).strip()
        head = _GORUNUS_BASI.search(body)
        ad, look = (body[:head.start()], body[head.end():]) if head else (re.split(r'\s*[·|:–—]\s*', body, maxsplit=1) + [''])[:2]
        ad, look = _duz(ad, 60), _duz(look, 400)
        if ad and _anahtar(ad) and len(look) >= 8:
            out[_anahtar(ad)] = {'ad': ad, 'gorunus': look}
    return list(out.values())[:6]


def adlar(value):
    """``kişi: Elif, Nuri`` → ['Elif', 'Nuri']; "yok" kimse demektir."""
    names = [_duz(p, 60) for p in re.split(r'\s*(?:,|&|/|\bve\b|\band\b)\s*', str(value or ''))]
    return [n for n in names if n and work_context.folded(n) not in ('yok', 'none', 'kimse', '-')][:4]


def aniliyor(ad, text, oteki=()):
    """Metinde bu kişinin adı geçiyor mu? "Elif'in", "yaşlı balıkçıyı" da odur. Tek kelimelik özel ad büyük harfle aranır
    (Can ~ "you can see", Deniz ~ "denize bakar"); ekli hâli başka bir kişinin adıysa o kişidir (Ali ~ Aliye)."""
    want = [w for w, _, _, _ in anlama.kelimeler(ad)]
    if not want:
        return False
    raw, words = str(text or ''), anlama.kelimeler(text)
    ozel = len(want) == 1 and ad[:1].isupper() and len(raw) == len(anlama.kucuk(raw))
    others = {_anahtar(o) for o in oteki} - {_anahtar(ad)}
    for i in range(len(words) - len(want) + 1):
        part = words[i:i + len(want)]
        if any(w[0] != a for w, a in zip(part[:-1], want)) or part[-1][0] in others:
            continue
        last, whole = part[-1][0], want[-1]
        if (last == whole or len(whole) >= 2 and not (len(want) == 1 and part[-1][1]) and anlama.ayni(last, whole, en_az=len(whole))) \
                and not (ozel and not raw[part[0][2]].isupper()):
            return True
    return False


# ------------------------------------------------------------------ kim, nasıl görünüyor

def _seri_eserleri(db, work):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
        return []
    return [r[0] for r in db.execute("SELECT b.work FROM project_profiles a JOIN project_profiles b ON b.series=a.series AND b.work<>a.work "
                                     "WHERE a.work=? AND a.series<>''", (work,))]


def kisiler(db, work):
    """{anahtar: {'ad', 'gorunus', 'gorsel'}}: sahibin kaydettiği görsel ve kararı önce, sonra bu eserin, sonra serinin tarifi."""
    out = {}
    for one in [work, *_seri_eserleri(db, work)]:
        for r in db.execute('SELECT * FROM sahne_kisi WHERE work=? ORDER BY created', (one,)):
            out.setdefault(r['anahtar'], {'ad': r['ad'], 'gorunus': r['gorunus'], 'gorsel': ''})
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='visual_references'").fetchone():
        for r in db.execute("SELECT v.name,v.description,v.asset FROM visual_references v JOIN assets a ON a.id=v.asset WHERE v.work=? AND v.kind='character' AND v.version="
                            '(SELECT MAX(version) FROM visual_references WHERE work=v.work AND identity=v.identity) ORDER BY v.created', (work,)):
            key = _anahtar(r['name'])
            if key:
                own = out.setdefault(key, {'ad': _duz(r['name'], 60), 'gorunus': '', 'gorsel': ''})
                own.update(gorsel=r['asset'], gorunus=_duz(r['description'], 400) or own['gorunus'])
    if out:
        import memory_layers
        names = [p['ad'] for p in out.values()]
        for d in memory_layers.gecerli(db, work=work, room='Kurgu'):
            note = _duz(d['note'], 200)
            if d['scope_kind'] not in ('series', 'work') or not GORUNUS.search(anlama.kucuk(note)):
                continue
            for p in out.values():
                if aniliyor(p['ad'], note, names) and note not in p['gorunus']:
                    p['gorunus'] = (p['gorunus'] + '. ' if p['gorunus'] else '') + note
    return out


def kart(db, work):
    """Kurgu'nun istemine: bu eserde ya da serisinde tarif edilmiş kişiler (yeni işte de aynı kişi kullanılsın)."""
    return [{'ad': p['ad'], 'görünüş': p['gorunus']} for p in kisiler(db, work).values() if p['gorunus']][:6]


def kaydet(db, work, text, soz=''):
    """Teslimdeki tarifleri esere yazar → görünüşü değişen kişilerin anahtarları. Eldeki tarif yalnız sahip (``soz``) kişiyi ya da
    görünüşünü andıysa değişir."""
    rows, changed, now = oku(text), set(), studio.stamp()
    if not rows:
        return changed
    known = kisiler(db, work)
    said = anlama.kucuk(soz)
    for r in rows:
        key = _anahtar(r['ad'])
        old = db.execute('SELECT gorunus FROM sahne_kisi WHERE work=? AND anahtar=?', (work, key)).fetchone()
        before = old['gorunus'] if old else (known.get(key) or {}).get('gorunus', '')
        same = work_context.folded(before) == work_context.folded(r['gorunus'])
        if before and (same or not (GORUNUS.search(said) or aniliyor(r['ad'], soz))):
            continue
        db.execute('INSERT INTO sahne_kisi VALUES(?,?,?,?,?,?) ON CONFLICT(work,anahtar) DO UPDATE SET gorunus=excluded.gorunus,updated=excluded.updated',
                   (work, key, r['ad'], r['gorunus'], now, now))
        if before:
            changed.add(key)
    return changed


def sahnedekiler(row, people):
    """İstekteki kişiler (anahtar): satırda adı verilenler; verilmediyse istemde ya da tarifte adı geçenler."""
    given = json.loads(row['kisi'] or '[]')
    if given:
        return [k for k in dict.fromkeys(_anahtar(n) for n in given) if k in people]
    names = [p['ad'] for p in people.values()]
    text = f"{yalin(row['prompt'])}\n{row['description']}"
    return [k for k, p in people.items() if aniliyor(p['ad'], text, names)]


def plana_mi(db, work, message):
    """Söz, klipleri bekleyen sahne planına mı söylendi: 'sahne' ("üçüncü sahne gece olsun"), 'plan' ("klibi kısalt"),
    'kisi' ("Nuri daha genç olsun") ya da ''. Plan günlerce bekleyebilir; sahne ya da kişi anılmadan söylenen "başlık kısa olsun" ona sayılmaz."""
    low = anlama.kucuk(message).strip()
    if _KURAL.search(low) or low.endswith('?'):
        return ''
    if _ISTEK_SONU.search(low) and (GORUNUS.search(low) or _BOY_RENK.search(low)):
        names = [p['ad'] for p in kisiler(db, work).values()]
        if any(aniliyor(n, message, names) for n in names):
            return 'kisi'
    if re.search(r'\bsahne\w*', low) and _ISTEK_SONU.search(low):
        return 'sahne'
    return 'plan' if _PLAN_SOZU.search(low) else ''


# ------------------------------------------------------------------ istem

def yalin(prompt):
    """İstemin kendisi: Atölye'nin eklediği kişi satırları çıkarılmış."""
    return _EKLENEN.sub('', str(prompt or ''))


def ekle(prompt, people, frames, dil='en'):
    base = yalin(prompt)
    tag = _ETIKET.search(base)
    head, tail = (base[:tag.start()], base[tag.start():]) if tag else (base, '')
    same, match = _BASLAR[dil]
    lines = [f"{same}{p['ad']}: {p['gorunus'].rstrip('.')}." + (' Keep face, hair and clothing identical.' if dil == 'en' else ' Yüzü, saçı ve giysisi aynı kalsın.')
             for p in people if p['gorunus']]
    if frames:
        lines.append(match + (', '.join(f['ad'] for f in frames)) + (' to the attached reference image.' if dil == 'en' else '.'))
    return head.rstrip() + ''.join('\n' + line for line in lines) + tail


def _sira(label):
    found = re.search(r'\d+', label or '')
    return int(found.group()) if found else 0


def _ornekler(row, keys, people, rows):
    """Sahnedeki her kişi için tek örnek: sahibin görseli, yoksa kendinden önceki en yakın sahnenin karesi, o da yoksa sonrakinin."""
    out = []
    for key in keys:
        p = people[key]
        if p['gorsel']:
            out.append({'asset': p['gorsel'], 'ad': p['ad'], 'sahne': ''})
            continue
        found = [r for r in rows if r['kare'] and r['id'] != row['id'] and key in r['_kisi'] and (not p['gorunus'] or p['gorunus'] in r['prompt'])]
        found.sort(key=lambda r: (r['storyboard'] != row['storyboard'], _sira(r['label']) > _sira(row['label']), abs(_sira(r['label']) - _sira(row['label']))))
        if found:
            out.append({'asset': found[0]['kare'], 'ad': p['ad'], 'sahne': found[0]['label']})
    merged = {}
    for o in out:  # iki kişi aynı karedeyse tek görsel
        if o['asset'] in merged:
            merged[o['asset']]['ad'] += ', ' + o['ad']
        else:
            merged[o['asset']] = o
    return list(merged.values())[:3]


def tazele(db, work):
    """Bekleyen isteklerin istemi güncel tarife ve kareye uyar; gereken kare sıraya girer. Değişen bir şey yoksa yazmaz."""
    people = kisiler(db, work)
    rows = [dict(r) for r in db.execute("SELECT * FROM flow_requests WHERE work=? AND state<>'iptal' ORDER BY created", (work,))]
    waiting = [r for r in rows if r['state'] in ('bekliyor', 'uyumsuz')]
    if not waiting or not people and not any(yalin(r['prompt']) != r['prompt'] for r in waiting):
        return 0
    for r in rows:
        r['_kisi'] = sahnedekiler(r, people)
        r['kare'] = r['kare'] if r['state'] == 'yerlesti' else ''
    changed = 0
    for r in waiting:
        frames = _ornekler(r, r['_kisi'], people, rows)
        prompt = ekle(r['prompt'], [people[k] for k in r['_kisi']], frames, 'tr' if r['prompt_origin'].startswith('yerel') else 'en')
        example = json.dumps(frames, ensure_ascii=False)
        if (prompt, example) != (r['prompt'], r['ornek']):
            db.execute('UPDATE flow_requests SET prompt=?,ornek=?,updated=? WHERE id=?', (prompt, example, studio.stamp(), r['id']))
            changed += 1
    wanted = {k for r in waiting for k in r['_kisi'] if not people[k]['gorsel']}
    for r in rows:
        if r['state'] == 'yerlesti' and not r['kare'] and wanted & set(r['_kisi']):
            _kare_iste(db, r)
    return changed


# ------------------------------------------------------------------ klibin karesi

def _kare_iste(db, r):
    checks = json.loads(r['checks'] or '{}')
    en, boy = int(checks.get('width') or 0), int(checks.get('height') or 0)
    if not (en and boy and r['asset']):
        return
    import cinecode_studio
    share = min(1, EN_UZUN / max(en, boy))
    en, boy = (max(2, round(x * share / 2) * 2) for x in (en, boy))
    length = min(int(checks.get('clip_ms') or r['scene_ms']), int(r['scene_ms'])) / 1000
    recipe = {'konu': [], 'kareler': [{'en': en, 'boy': boy, 'video': r['asset'], 'an': round(length / 2, 2), 'baslik': r['label'] + ' karesi'}]}
    now = studio.stamp()
    db.execute("INSERT OR IGNORE INTO cizim_istek(id,tur,hedef,work,tarif,state,created,updated) VALUES(?,?,?,?,?,?,?,?)",
               (hashlib.sha256(f"kare:{r['id']}:{r['asset']}".encode()).hexdigest()[:32], TUR, r['id'], r['work'], json.dumps(recipe, ensure_ascii=False),
                'kesilecek' if cinecode_studio.ffmpeg_available() else 'bekliyor', now, now))


def geldi(db, row, asset):
    """Kare kaydoldu: klip hâlâ o sahnedeyse isteğe bağlanır, bekleyen sahnelere örnek olur."""
    video = json.loads(row['tarif'])['kareler'][0]['video']
    if db.execute("UPDATE flow_requests SET kare=? WHERE id=? AND asset=? AND state='yerlesti'", (asset, row['hedef'], video)).rowcount:
        tazele(db, row['work'])


def cikar(database, root):
    """FFmpeg'li cihazda sıradaki kareyi keser (kilit dışında). Kesemezse kare açık ekrana kalır."""
    import tempfile
    from pathlib import Path

    import cizim
    import local_studio_tools as tools
    with database() as db:
        row = db.execute("SELECT * FROM cizim_istek WHERE state='kesilecek' ORDER BY created LIMIT 1").fetchone()
    if not row:
        return False
    one = json.loads(row['tarif'])['kareler'][0]
    raw = b''
    try:
        with tempfile.TemporaryDirectory(prefix='meczup-kare-') as tmp:
            out = Path(tmp) / 'kare.jpg'
            tools.native(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', f"{one['an']:.2f}", '-i', str(root / one['video']), '-frames:v', '1',
                          '-vf', f"scale={one['en']}:{one['boy']}", '-q:v', '3', str(out)], timeout=60)
            raw = out.read_bytes()
    except (OSError, ValueError, RuntimeError):
        pass
    with database() as db:
        db.execute("UPDATE cizim_istek SET state='bekliyor',updated=? WHERE id=? AND state='kesilecek'", (studio.stamp(), row['id']))
    if raw:
        try:
            cizim.teslim(database, root, row['id'], 0, raw)
        except ValueError:
            pass  # ölçüsü tutmadı: açık ekran çıkarır
    return True


def tur(database, root):
    """Arka plan turu: kesilecek kareler, sonra bekleyen istekler (bu arada karar, görsel ya da seri değişmiş olabilir)."""
    while cikar(database, root):
        pass
    with database() as db:
        works = [r[0] for r in db.execute("SELECT DISTINCT work FROM flow_requests WHERE state IN ('bekliyor','uyumsuz')")]
    for work in works:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            tazele(db, work)
