"""S25-a (7c) — Meczup'un oda seçimi, odalar arası bağımlılık ve eser seçimi (0 token, yerel).

Kullanıcı kararı (3 Aralık 2026, SON_HAL 6k + 6l):

* **Oda seçimi.** Meczup işe bakar ve yalnız gereken odaları seçer; anahtar kelimeyle tam
  şablon açılmaz ("klip" artık 6 odalı uçtan uca süreç değildir). Tam şablon yalnız açıkça
  bütün süreç istenince ("uçtan uca", "yayına kadar", "baştan sona", "bütün süreç") ya da bir
  ekran şablonu açıkça seçince açılır.
* **Bağımlılık.** Meczup "kim kimi bekler" bilgisini de üretir: ör. "klip hazırla, açıklamasını
  da yaz" → Müzik ve Yazı beklemeden başlar; Görsel ve Kurgu Müzik'in teslimini bekler (kurgu
  müziğin temposuna göre yapılır). Sahibin "önce …, sonra …" sırası varsayılan kuraldan önce
  gelir. Bekleyen oda yalnız beklediği odaların teslimini devralır.
* **Eser seçimi (tüm yollar).** Talimatta adı geçen eser → sohbet bağlamı (az önce konuşulan
  eser, ya da Meczup'un bir işin sonunda getirdiği pakete verilen cevap) → odak eser → tek eser;
  hâlâ belirsizse tek satır soru: "son eser · başka eser · yeni eser / araştırma". Sessizce en
  son esere bağlama yoktur.

Seçim tek satırla zincir kartına yazılır; yanlışsa "Geri al" zinciri durdurur.
"""
import json
import re
from datetime import datetime, timedelta, timezone

import work_context
import workspace_tools as studio

ROOM_LABELS = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}
# Bekleyen yoksa bu sırayla dizilir (Kahn sıralamasında öncelik).
CANONICAL = ('Tasarı', 'analysis', 'Müzisyen', 'Redaktör', 'Kurgu', 'marketing', 'mail', 'social',
             'ledger', 'finance')

# Oda → (aksansız kelime başı, ekranda görünen neden). İlk eşleşen neden olarak yazılır.
ROOM_SIGNALS = (
    ('Müzisyen', (
        ('muzik', 'müzik'), ('muzig', 'müzik'), ('sarki', 'şarkı'), ('beste', 'beste'), ('vokal', 'vokal'),
        ('aranj', 'aranjman'), ('suno', 'Suno'), ('master', 'master'), ('melodi', 'melodi'),
        ('nakarat', 'nakarat'), ('enstruman', 'enstrüman'), ('klip', 'klip müziği'), ('klib', 'klip müziği'),
    )),
    ('Redaktör', (
        ('aciklama', 'açıklama'), ('metin', 'metin'), ('metn', 'metin'), ('yazi', 'yazı'),
        ('baslik', 'başlık'), ('senaryo', 'senaryo'), ('ceviri', 'çeviri'), ('redaksiyon', 'redaksiyon'),
        ('mizanpaj', 'mizanpaj'), ('siir', 'şiir'), ('guft', 'güfte'), ('dis ses', 'dış ses'),
        ('hikaye', 'hikâye'), ('makale', 'makale'), ('blog', 'blog'), ('soz yaz', 'söz'),
        ('sozlerini yaz', 'söz'),
    )),
    ('Kurgu', (
        ('klip', 'klip'), ('klib', 'klip'), ('video', 'video'), ('kurgu', 'kurgu'), ('gorsel', 'görsel'), ('kapak', 'kapak'),
        ('kapag', 'kapak'), ('sahne', 'sahne'), ('2.5d', '2.5D'), ('thumbnail', 'kapak'), ('afis', 'afiş'),
        ('poster', 'afiş'), ('animasyon', 'animasyon'), ('storyboard', 'storyboard'), ('reels', 'Reels'),
        ('shorts', 'Shorts'), ('altyazi', 'altyazı'), ('kare', 'kare'), ('flow', 'Flow'),
    )),
    ('Tasarı', (
        ('arastir', 'araştırma'), ('tasari', 'tasarı'), ('fikir', 'fikir'), ('konsept', 'konsept'),
        ('yarisma', 'yarışma'), ('sartname', 'şartname'), ('kaynakca', 'kaynakça'),
        ('kaynak dogrula', 'kaynak'), ('kaynaklari', 'kaynak'),
        ('gundem', 'gündem'), ('trend', 'trend'),
    )),
    ('marketing', (
        ('tanitim', 'tanıtım'), ('pazarlama', 'pazarlama'), ('reklam', 'reklam'), ('kampanya', 'kampanya'),
        ('pr', 'PR'), ('piar', 'PR'), ('basin bulten', 'basın bülteni'), ('seo', 'SEO'),
        ('yayin plan', 'yayın planı'),
    )),
    ('social', (
        ('sosyal', 'sosyal medya'), ('paylasim', 'paylaşım'), ('paylas', 'paylaşım'), ('youtube', 'YouTube'),
        ('instagram', 'Instagram'), ('tiktok', 'TikTok'), ('gonderi', 'gönderi'), ('post', 'gönderi'),
        ('yayin takvim', 'yayın takvimi'), ('yayin plan', 'yayın planı'), ('yayinla', 'yayın'),
    )),
    ('mail', (
        ('e-posta', 'e-posta'), ('eposta', 'e-posta'), ('mail', 'e-posta'), ('yazisma', 'yazışma'),
        ('sponsor', 'sponsor'), ('is birlig', 'iş birliği'), ('isbirlig', 'iş birliği'),
        ('teklif', 'teklif'),
    )),
    ('analysis', (
        ('analiz', 'analiz'), ('olcum', 'ölçüm'), ('performans', 'performans'), ('rapor', 'rapor'),
        ('istatistik', 'istatistik'), ('izlenme', 'izlenme'),
        ('metrik', 'metrik'),
    )),
    ('ledger', (
        ('butce', 'bütçe'), ('maliyet', 'maliyet'), ('gider', 'gider'), ('muhasebe', 'muhasebe'),
        ('fatura', 'fatura'),
    )),
    ('finance', (
        ('piyasa', 'piyasa'), ('borsa', 'borsa'), ('portfoy', 'portföy'), ('faiz', 'faiz'), ('makro', 'makro'),
        ('hisse', 'hisse'), ('kripto', 'kripto'), ('doviz', 'döviz'), ('enflasyon', 'enflasyon'),
        ('backtest', 'backtest'),
    )),
)
# "klip" bütün bir şarkı klibi demektir: müzik gerekir (6l örneği). Klibin bir parçası
# ("klip girişi", "intro", "kesit") yalnız Görsel ve Kurgu'dur; müzik ayrıca geçiyorsa Müzik de.
_CLIP_PART = re.compile(r'\bklib\w*\s+(giris|intro|acilis|kesit|bolum|parca)|\bklip\s+(giris|intro|acilis|kesit|parca)'
                        r'|\b(giris|intro|acilis|kesit|parca)\w*\s+(klib|klip)')
_FULL = re.compile(r'\b(uctan uca|yayina (kadar|dek)|bastan (sona|yayina|sonuna)|sarkiyi bastan|'
                   r'(butun|tum) (sureci|surec|asamalari)|surecin (tamami|hepsi)|komple|eksiksiz)\b')
_RESEARCH_FIRST = re.compile(r'\b(arastir|kaynak)')
_LYRIC_FIRST = re.compile(r'\b(guft\w*\s+yaz|soz\w*\s+yaz|siir\w*\s+yaz|guft\w*den|siirden|sozlerden)')
_TEXT_FOR_VISUAL = re.compile(r'\b(senaryo|altyazi|dis ses|storyboard|metne gore|metnine gore)')
_MEASURE = re.compile(r'\b(olcum|performans|izlenme|istatistik|metrik|takip)')
_THEN = re.compile(r'\b(sonra|ardindan|bitince|bittikten|tamamlaninca|uzerine)\b')
_SERIES = ('ses ve yanki', 'iz ve golge')

# Tam şablonlarda kim kimi bekler (şablon odaları ve sırası atelier_hierarchy'de).
TEMPLATE_WAITS = {
    'gufte_uctan_uca': {'Kurgu': ('Müzisyen',), 'Redaktör': ('Müzisyen',), 'marketing': ('Müzisyen',),
                        'social': ('Kurgu', 'Redaktör', 'marketing'), 'analysis': ('social',)},
    'siir_kitap': {'Tasarı': ('Redaktör',)},
    'iz_ve_golge': {'Redaktör': ('Tasarı',), 'Kurgu': ('Redaktör',), 'social': ('Kurgu',)},
    'arastirma_tasari': {'Tasarı': ('analysis',)},
}


_GENITIVE = re.compile(r'(s[iu])?n?[iu]n')


def _is_reference(folded, start, stem):
    """"videonun açıklaması", "şarkının paylaşım planı": ilgi eki almış ad işin nesnesi değil,
    başka işin dayanağıdır; o oda bu sözcük yüzünden seçilmez."""
    word = re.match(r'[a-z0-9.]*', folded[start:]).group(0)
    rest = word[len(stem):]
    if rest and _GENITIVE.fullmatch(rest):
        return True
    # "güfteyi bestele", "şiiri seslendir": metin yalnız müziğin girdisi, yazı işi değil.
    return stem in ('guft', 'siir', 'metin', 'metn') and bool(
        re.match(r'\s+(bestele|besteli|seslendir|vokalle)', folded[start + len(word):]))


def _find(folded, stem):
    if stem == 'pr':
        return re.search(r'(?<![a-z0-9])pr(?![a-z0-9])', folded)
    if stem == 'post':
        return re.search(r'(?<![a-z0-9])post(?!er)', folded)
    return re.search(r'(?<![a-z0-9])' + re.escape(stem), folded)


def _iter_find(folded, stem):
    if stem == 'pr':
        return re.finditer(r'(?<![a-z0-9])pr(?![a-z0-9])', folded)
    if stem == 'post':
        return re.finditer(r'(?<![a-z0-9])post(?!er)', folded)
    return re.finditer(r'(?<![a-z0-9])' + re.escape(stem), folded)


def _strip_names(folded, names=()):
    """Eser ve seri adlarını işaret sayılmaması için siler ("Kalan Ses", "Ses ve Yankı")."""
    for name in sorted({*_SERIES, *(work_context.folded(n).strip() for n in names if n)}, key=len, reverse=True):
        if len(name) >= 3:
            folded = re.sub(r'(?<![a-z0-9])' + re.escape(name) + r"(?![a-z0-9])", ' ', folded)
    return folded


# M2 (5 Aralık): "Eşik Bölüm 2'yi üret" bir bölümün tamamını üretmektir → bütün süreç (şablon eserin serisinden).
_EPISODE = re.compile(r"\bbolum(?:\s*\d+\S*|u|unu)\s+(uret|hazirla|tamamla|cikar)\w*")


def wants_full_process(goal_text):
    folded = work_context.folded(goal_text or '')
    return bool(_FULL.search(folded) or _EPISODE.search(folded))


def detect_rooms(goal_text, names=()):
    """Talimattaki işe göre odalar ve nedenleri: [(oda, neden)] (sıra: ilk görünüş)."""
    folded = _strip_names(work_context.folded(goal_text or ''), names)
    clip_part = bool(_CLIP_PART.search(folded))
    found = []
    for room, signals in ROOM_SIGNALS:
        best = None
        for stem, label in signals:
            if room == 'Müzisyen' and stem == 'klip' and clip_part:
                continue  # klibin bir parçası müzik istemez
            for hit in _iter_find(folded, stem):
                if _is_reference(folded, hit.start(), stem):
                    continue
                if best is None or hit.start() < best[0]:
                    best = (hit.start(), label)
                break
        if best:
            found.append((best[0], room, best[1]))
    found.sort()
    return [(room, label) for _, room, label in found]


def _reaches(waits, start, target):
    stack, seen = [start], set()
    while stack:
        node = stack.pop()
        if node == target:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(waits.get(node, ()))
    return False


def _add_wait(waits, room, needs):
    """``room`` ``needs``'i bekler; döngü yaratacaksa eklenmez."""
    if room == needs or needs in waits.get(room, []) or _reaches(waits, needs, room):
        return False
    waits.setdefault(room, []).append(needs)
    return True


def _segments(folded):
    parts, last = [], 0
    for match in _THEN.finditer(folded):
        parts.append(folded[last:match.start()])
        last = match.end()
    parts.append(folded[last:])
    return parts


def dependencies(rooms, goal_text, names=(), template=''):
    """Seçilen odalar arasında kim kimi bekler: {oda: [beklediği odalar]} (döngüsüz)."""
    chosen = list(rooms)
    waits = {r: [] for r in chosen}
    folded = _strip_names(work_context.folded(goal_text or ''), names)
    # 1) Sahibin sırası ("önce kapak, sonra açıklama"): sonraki bölümdeki oda öncekileri bekler.
    segments = _segments(folded)
    if len(segments) > 1:
        seen = []
        for part in segments:
            here = [r for r, _ in detect_rooms(part) if r in chosen]
            for room in here:
                for earlier in seen:
                    if earlier not in here:
                        _add_wait(waits, room, earlier)
            seen.extend(r for r in here if r not in seen)
    if template in TEMPLATE_WAITS:
        for room, needs in TEMPLATE_WAITS[template].items():
            for need in needs:
                if room in chosen and need in chosen:
                    _add_wait(waits, room, need)
        return waits
    has = set(chosen).__contains__
    # 2) Varsayılan kurallar (0 token).
    if has('Kurgu') and has('Müzisyen'):
        _add_wait(waits, 'Kurgu', 'Müzisyen')  # kurgu müziğin temposuna göre yapılır
    if has('Kurgu') and has('Redaktör') and _TEXT_FOR_VISUAL.search(folded):
        _add_wait(waits, 'Kurgu', 'Redaktör')  # senaryo / altyazı / dış ses görsele girdi
    if has('Müzisyen') and has('Redaktör') and _LYRIC_FIRST.search(folded):
        _add_wait(waits, 'Müzisyen', 'Redaktör')  # önce güfte, sonra beste
    if has('Tasarı'):
        research_first = bool(_RESEARCH_FIRST.search(folded))
        for room in ('Redaktör',) + (('Müzisyen', 'Kurgu') if research_first else ()):
            if has(room):
                _add_wait(waits, room, 'Tasarı')
        if has('analysis') and not _MEASURE.search(folded):
            _add_wait(waits, 'Tasarı', 'analysis')  # ölçüm ve fırsat taraması tasarıya girdi
    if has('social'):
        for room in ('Müzisyen', 'Redaktör', 'Kurgu', 'marketing'):
            if has(room):
                _add_wait(waits, 'social', room)  # paylaşım hazır içerikle yapılır
    if has('mail') and has('marketing'):
        _add_wait(waits, 'mail', 'marketing')
    if has('ledger') and has('marketing'):
        _add_wait(waits, 'ledger', 'marketing')
    if has('analysis') and has('social') and _MEASURE.search(folded):
        _add_wait(waits, 'analysis', 'social')  # ölçüm yayından sonra
    return waits


def ordered(rooms, waits, first=''):
    """Bekleyenler beklediklerinden sonra gelecek biçimde sıralar (Kahn, kanonik öncelik)."""
    rank = {r: (0 if r == first else 1, CANONICAL.index(r) if r in CANONICAL else 99, i)
            for i, r in enumerate(rooms)}
    remaining, result = list(rooms), []
    while remaining:
        ready = [r for r in remaining if all(n in result for n in waits.get(r, ()))]
        if not ready:  # döngü olmamalı; yine de takılmasın
            ready = remaining[:1]
        pick = min(ready, key=rank.get)
        result.append(pick)
        remaining.remove(pick)
    return result


def _join(labels):
    labels = list(labels)
    if len(labels) <= 1:
        return ''.join(labels)
    return ', '.join(labels[:-1]) + ' ve ' + labels[-1]


def wait_line(stages, names=None):
    names = names or ROOM_LABELS
    label = lambda r: names.get(r, r)
    free = [label(s['room']) for s in stages if not s.get('waits_for')]
    parts = []
    if len(stages) > 1 and free:
        parts.append(_join(free) + (' beklemeden başlar' if len(free) > 1 else ' beklemeden başlar'))
    for s in stages:
        if s.get('waits_for'):
            needs = [label(r) for r in s['waits_for']]
            parts.append(f"{label(s['room'])}, {_join(needs)} teslim{'ler' if len(needs) > 1 else ''}"
                         f"{'ini' if len(needs) > 1 else 'ini'} bekler")
    return ' · '.join(parts)


def plan_line(plan, names=None):
    """Zincir kartındaki tek satır: seçilen odalar, nedenleri ve kim kimi bekler."""
    names = names or ROOM_LABELS
    stages = plan['stages']
    if plan['mode'] == 'template':
        head = f"Tam süreç ({plan.get('why') or 'açık istek'}): " + ' → '.join(names.get(s['room'], s['room']) for s in stages)
    elif plan['mode'] == 'direct':
        head = 'Doğrudan oda: ' + names.get(stages[0]['room'], stages[0]['room'])
    else:
        head = 'Seçilen odalar: ' + ', '.join(
            f"{names.get(s['room'], s['room'])}" + (f" ({s['why']})" if s.get('why') else '') for s in stages)
    tail = wait_line(stages, names)
    return head + (' · ' + tail if tail else '')


def reduce_waits(waits):
    """Dolaylı beklemeyi düşer: A, B'yi; B, C'yi bekliyorsa A'nın C'yi beklemesi yazılmaz."""
    reduced = {}
    for room, needs in waits.items():
        keep = []
        for need in needs:
            others = [n for n in needs if n != need]
            if not any(_reaches(waits, other, need) for other in others):
                keep.append(need)
        reduced[room] = keep
    return reduced


def apply_waits(stages, waits):
    """Aşamalara ``waits_for`` (oda) ve ``waits_positions`` (sıra) yazar (dolaylılar düşülür)."""
    waits = reduce_waits(waits)
    pos = {s['room']: i for i, s in enumerate(stages)}
    for s in stages:
        needs = [r for r in waits.get(s['room'], ()) if r in pos]
        s['waits_for'] = needs
        s['waits_positions'] = sorted(pos[r] for r in needs)
    return stages


# ---- Eser seçimi -------------------------------------------------------------------------------

CONTEXT_WINDOW = timedelta(hours=3)
CONTEXT_TURNS = 4


class WorkChoiceNeeded(ValueError):
    """Eser çıkarılamadı: tek satır soru (son eser · başka eser · yeni eser / araştırma)."""

    def __init__(self, choice):
        super().__init__(choice['question'])
        self.payload = {'work_choice': choice}


class WorkMentioned(WorkChoiceNeeded):
    """A12: söz birden çok esere uyuyor ("kedi yazısını" → sokak kedileri, ev kedileri); Meczup adlarıyla sorar."""

    def __init__(self, choice, works, said):
        super().__init__({**choice, 'question': 'Hangi eser için? · ' + ' · '.join(w['title'] for w in works)})
        self.works, self.said = works, said


def works_for(db):
    if not _table(db, 'meczup_auto_named'):
        return [dict(r) for r in db.execute('SELECT id,title,kind FROM works ORDER BY created DESC')]
    # ``auto``: adını Atölye verdi (yol haritası 8); ad eşleşmesinde sahibin verdiği ad önce gelir.
    return [dict(r) for r in db.execute(
        'SELECT w.id,w.title,w.kind,(a.work IS NOT NULL) AS auto FROM works w '
        'LEFT JOIN meczup_auto_named a ON a.work=w.id AND a.renamed=0 ORDER BY w.created DESC')]


def match_work(folded_message, works):
    best = None
    for work in works:
        title = work_context.folded(work['title']).strip()
        if len(title) < 3:
            continue
        if re.search(r'(?<![a-z0-9])' + re.escape(title) + r'(?![a-z0-9])', folded_message):
            rank = (not work.get('auto'), len(title))  # sahibin verdiği ad, Atölye'ninkinden önce
            if best is None or rank > (not best.get('auto'), len(work_context.folded(best['title']))):
                best = work
    return best


def _named(folded, works):
    """Metinde adı geçen eserler (iç içe adlarda uzun olan kalır)."""
    hits = []
    for work in works:
        title = work_context.folded(work['title']).strip()
        if len(title) >= 3 and re.search(r'(?<![a-z0-9])' + re.escape(title) + r'(?![a-z0-9])', folded):
            hits.append((title, work))
    kept = [w for t, w in hits if not any(t != other and t in other for other, _ in hits)]
    owners = [w for w in kept if not w.get('auto')]
    return owners or kept  # "Eşik için kapak" → Eşik; Atölye'nin verdiği "Kapak" adı araya girmez


_FOR = re.compile(r"(.+?)\s+(?:(?:kitabı|eseri|şarkısı|videosu|klibi|bölümü|serisi)\s+)?(için|üzerine|hakkında)\s", re.I)
_TITLE_FORM = re.compile(r'(?:tanitim|klip|klib|video|sarki|kapa|afis|yazi|metn|bolum|kitab|kitap|fragman|reklam|duyuru|bulten)\w*')


def _for_part(goal, works):
    """"Bir Asıldan Arta Kalan için arka kapak yaz": adı eksik söylenen eser → (adın bütün bir parçası tutanlar, yalnız
    birkaç sözü tutanlar). İlki o eserdir, ikincisi sorulur. Yalnız sahibin ad verdiği eserler ve en az iki söz: "otel
    için", "Meczup için" bir eseri göstermez."""
    if re.search(r'\bkitabim(?!iz)\w*', work_context.folded(goal or '')):  # "kitabım için": tek kitabı varsa odur
        books = [w for w in works if w['kind'] == 'Kitap' and not w.get('auto')]
        return (books, []) if len(books) == 1 else ([], books)
    found = _FOR.match(re.sub(r'["“”«»]', '', str(goal or '')).strip() + ' ')
    if not found:
        return [], []
    words = re.findall(r'\w+', work_context.folded(found.group(1)))
    whole, part = [], []
    for work in works:
        if work.get('auto'):
            continue
        sides = [re.findall(r'\w+', work_context.folded(side)) for side in re.split(r'\s[-–—·|]\s|[:|()]', work['title'])]
        size = max((n for side in sides for n in range(2, len(side) + 1) if words[-n:] == side[:n]
                    and all(_TITLE_FORM.fullmatch(w) for w in side[n:])), default=0)
        if size:
            whole.append((size, work))
        elif found.group(2).lower() == 'için' and len(words) >= 2 and any(side[i:i + len(words)] == words for side in sides for i in range(len(side))):
            part.append(work)
    longest = max((n for n, _ in whole), default=0)
    return [w for n, w in whole if n == longest], part


def _parse(ts):
    try:
        value = datetime.fromisoformat(str(ts))
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def _table(db, name):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def conversation_work(db, now=None, works=None):
    """Sohbet bağlamındaki eser: son Meczup sohbet turlarında konuşulan eser.

    Son turlardan en yenisi karar verir: o tura bağlı işin eseri, yoksa metinde adı geçen tek eser. Pencere 3 saat;
    en yeni tur birden çok eser anıyorsa bağlam belirsiz sayılır. Dönüş: {'work','why'} ya da None.

    L6 (K4, K9): eskiden Meczup'un getirdiği son onay paketinin eseri de "son getirdiğim paketin eseri" olarak
    bağlama geçiyordu. Paket sohbet dışından da gelir (ajana doğrudan verilen iş, rutin); sahip o eseri konuşmadığı
    hâlde sonraki talimatlar ve sohbetin eser satırı ona kayıyordu. Sohbetten verilen işin eseri zaten o turun
    bağlantısından (``meczup_chat_launches``) bulunur."""
    now = now or datetime.now(timezone.utc)
    works = works if works is not None else works_for(db)
    by_id = {w['id']: w for w in works}
    free = set()
    if _table(db, 'meczup_free_turns'):
        free = {r[0] for r in db.execute('SELECT turn FROM meczup_free_turns')}
    if not _table(db, 'meczup_conversation'):
        return None
    import anlama
    rows = db.execute("SELECT id,message,answer,created,model FROM meczup_conversation WHERE mode!='bildirim' "
                      'ORDER BY created DESC,id DESC LIMIT ?', (CONTEXT_TURNS,)).fetchall()
    for row in rows:
        when = _parse(row['created'])
        if not when or now - when > CONTEXT_WINDOW or row['id'] in free:
            continue
        ids = []
        if _table(db, 'meczup_chat_launches'):
            linked = db.execute("SELECT work FROM meczup_chat_launches WHERE turn=? AND work!=''",
                                (row['id'],)).fetchone()
            if linked and linked['work'] in by_id:
                ids = [linked['work']]
        if not ids and row['model'] == 'sonuc':  # A7: "göster" denen işin eseri; gösterilen metindeki adlar değil
            ids = [w for w in [anlama.gosterilen(db, row['created'])] if w in by_id]
        elif not ids:
            ids = [w['id'] for w in _named(work_context.folded(row['message'] + ' ' + row['answer']), works)]
        if ids:
            return {'work': ids[0], 'why': 'az önce konuştuğumuz eser'} if len(set(ids)) == 1 else None
    return None


def last_work(db, works=None):
    """"Son eser": en son üzerinde iş yürütülen eser (zincir), yoksa en son açılan eser."""
    works = works if works is not None else works_for(db)
    by_id = {w['id']: w for w in works}
    if _table(db, 'hierarchy_chains'):
        for row in db.execute('SELECT work FROM hierarchy_chains ORDER BY updated DESC LIMIT 5'):
            if row['work'] in by_id:
                return by_id[row['work']]
    return works[0] if works else None


def choice_payload(db, works=None):
    works = works if works is not None else works_for(db)
    last = last_work(db, works)
    return {
        'question': 'Hangi eser için? · son eser' + (f" ({last['title']})" if last else '')
                    + ' · başka eser · yeni eser / araştırma',
        'last': {'id': last['id'], 'title': last['title']} if last else None,
        'works': [{'id': w['id'], 'title': w['title']} for w in works[:60]],
    }


def choose_work(db, goal, *, focus='', context=True, now=None):
    """Eser seçimi: ad (tam ya da bir parçası, A12) → sohbet bağlamı → odak → tek eser → (eser yoksa yeni) → soru.

    Dönüş {'work': id|'', 'source': named|conversation|focus|single|new, 'why': str}; belirsizse
    ``WorkChoiceNeeded``. Boş ``work`` "yeni eser aç" demektir (hiç eser yokken).

    Yol haritası 8 (sahibin kararı, 14 Aralık 2026): eser belirsizse artık sorulmaz ve son esere de
    bağlanmaz; Atölye yeni bir eser açıp ona işe göre kendisi ad verir (``NAMED_WHY``), sahibe adını ve
    nerede göreceğini söyler, ad tek dokunuşla değişir. Serbest sohbet (sahibin elle seçimi) yine sorar."""
    works = works_for(db)
    folded = work_context.folded(goal or '')
    named = _named(folded, works)
    if len(named) == 1:
        return {'work': named[0]['id'], 'source': 'named', 'why': 'talimatta adı geçiyor'}
    if len(named) > 1:
        best = match_work(folded, named)
        return {'work': best['id'], 'source': 'named', 'why': 'talimatta adı geçiyor'}
    import anlama
    mentioned = anlama.eser(db, goal, works, now)  # A12: adının bir parçasıyla anılan eser (süre sınırı yok)
    if len(mentioned['eserler']) == 1:
        return {'work': mentioned['eserler'][0]['work'], 'source': 'mentioned', 'why': 'sözünden tanıdım'}
    if mentioned['eserler']:
        raise WorkMentioned(choice_payload(db, works), mentioned['eserler'], mentioned['soz'])
    whole, part = _for_part(goal, works)
    if len(whole) == 1:
        return {'work': whole[0]['id'], 'source': 'mentioned', 'why': 'sözünden tanıdım'}
    if whole or part:
        raise WorkMentioned(choice_payload(db, works), [{'work': w['id'], 'title': w['title'], 'goal': '', 'etiket': w['title']}
                                                        for w in whole or part], '')
    manual = manual_context(db, now) if context else None
    if manual and manual['mode'] == 'work':
        return {'work': manual['work'], 'source': 'chat_context', 'why': 'kaldığımız yer'}
    if manual and manual['mode'] == 'new':
        return {'work': '', 'source': 'new', 'why': 'yeni eser seçildi'}
    if manual and manual['mode'] == 'free':
        # Serbest sohbet: hiçbir esere kendiliğinden bağlanmaz (tek eser olsa da sorar).
        raise WorkChoiceNeeded(choice_payload(db, works))
    by_id = {w['id']: w for w in works}
    if context:
        found = conversation_work(db, now=now, works=works)
        if found and same_work(db, goal, by_id[found['work']], works, recent=recent_text(db, now)):
            return {'work': found['work'], 'source': 'conversation', 'why': found['why']}
    if focus and focus in by_id and same_work(db, goal, by_id[focus], works):
        return {'work': focus, 'source': 'focus', 'why': 'odak eser'}
    if len(works) == 1 and same_work(db, goal, works[0], works):
        return {'work': works[0]['id'], 'source': 'single', 'why': 'tek eser'}
    if not works:
        return {'work': '', 'source': 'new', 'why': 'henüz eser yok'}
    return {'work': '', 'source': 'new', 'why': NAMED_WHY}


# ---- Konu kopuşu (GEL-027 C-Ek 1, sahibin onayı 15 Aralık 2026; L6, 16 Aralık 2026) ------------------
# "Tek eser var", "az önce Göç konuşuldu" ya da "odak Eşik" diye yeni bir iş eski esere yamanmaz (0 token).
# Yeni iş eski esere yalnız şu durumlarda bağlanır:
#   - eserin adı geçiyor ya da adının bir parçasıyla anılıyor (``choose_work`` bunu en başta yakalar);
#   - ``anlama.ayni_is`` "süren iş" diyor (A5, 23 Aralık 2026): söz "bunu / bu yazıyı / devam" diyor, kendi konusunu
#     söylemiyor ("kapak hazırla", "araştır") ya da konusu eserin adında, soyunda ya da talimatında geçiyor.
# Emin olunamazsa Meczup eserin adını söyleyip sorar. Tür karar vermez: aynı türden iki ayrı konu ayrı eserdir (K4).

_ART_KINDS = frozenset(('Video', 'Şarkı', 'Kitap'))
# Bir eserin parçası: konusu olmayan talimatta bağlamdaki esere aittir ("kapağı mavi yap").
_PART = re.compile(
    r'\b(kapa[gk]\w*|afis\w*|altyazi\w*|altlig\w*|altlik\w*|fragman\w*|tanitim\w*|aciklama\w*|baslig\w*|'
    r'baslik\w*|etiket\w*|kucuk resm\w*|thumbnail\w*|final\w*|giris(i|ini|te)?|sonsoz\w*|onsoz\w*|miks\w*|'
    r'master\w*|seslendirme\w*|dublaj\w*|ceviri\w*|kurgu\w*|nakarat\w*|kita(yi|si|sini|lar\w*)?|dize(si|yi|ler\w*)?)\b')
# Biçim, eylem ve dolgu sözleri: konu kelimesi sayılmaz (kökün ilk harfleri; work_context.terms sonrası).
_GENERIC = re.compile(
    r'(uzerine|hakkinda|konulu|dair|ustune|ilgili|kisa|uzun|yeni|eski|kucuk|buyuk|guzel|daha|biraz|tane|adet|'
    r'deneme\w*|yazi(yi|si|lar\w*|ya|da|nin)?|metin\w*|metn\w*|paragraf\w*|makale\w*|icerik\w*|post(u|lar\w*|a|ta)?|'
    r'gonderi\w*|tweet\w*|twit\w*|hikaye\w*|oyku\w*|siir\w*|sarki\w*|beste\w*|muzik\w*|gufte\w*|'
    r'soz(u|unu|ler\w*|leri\w*)?|vokal\w*|klip\w*|video\w*|reels?|shorts?|animasyon\w*|kitap\w*|kitab\w*|'
    r'redaksiyon\w*|mizanpaj\w*|arastir\w*|incele\w*|tarama\w*|kaynak\w*|yarisma\w*|fikir\w*|fikr\w*|'
    r'rapor\w*|ozet\w*|notu\w*|notlar\w*|liste\w*|plan\w*|taslak\w*|taslag\w*|calisma\w*|veri(ler\w*|yi|si)?|'
    r'yazin\w*|hazirla\w*|uret\w*|olustur\w*|tasarla\w*|duzenle\w*|duzelt\w*|ikinci|ucuncu|cikar\w*|bestele\w*|baslat\w*|'
    r'getir\w*|topla(yin\w*)?|cevir\w*|derle\w*|lutfen|hemen|simdi|bana|sana|bize|birkac|bircok|olan|olarak|gibi|ayrica|sonra|once)')


def goal_kind(folded_goal):
    for kind, pattern in _KIND_HINTS:
        if pattern.search(folded_goal):
            return kind
    return ''


def _subject_words(folded_goal):
    """Talimatın konu kelimeleri: biçim, eylem, parça ve dolgu sözleri atılır (iş sınıfları kullanır)."""
    words = [t for t in work_context.terms(folded_goal) if not t.startswith('@') and len(t) >= 4]
    return {t for t in words if not _GENERIC.fullmatch(t) and not _PART.fullmatch(t)}


def recent_text(db, now=None):
    """Bağlam penceresinde sahibin son sözleri. Meczup'un cevapları sayılmaz: hazır cümleleri ("adı uymadıysa
    değiştir") yeni işin konusuyla karışıyordu (A5)."""
    if not _table(db, 'meczup_conversation'):
        return ''
    now = now or datetime.now(timezone.utc)
    parts = []
    for row in db.execute("SELECT message,created FROM meczup_conversation WHERE mode!='bildirim' "
                          'ORDER BY created DESC,id DESC LIMIT ?', (CONTEXT_TURNS,)):
        when = _parse(row['created'])
        if when and now - when <= CONTEXT_WINDOW:
            parts.append(row['message'])
    return ' '.join(parts)


def same_work(db, goal, work, works, recent=''):
    """Talimat süren esere mi? Emin olunamazsa ``WorkMentioned``: Meczup "o eser mi, yeni bir iş mi?" diye sorar."""
    import anlama
    same = anlama.ayni_is(db, goal, work, recent)
    if same is None:
        raise WorkMentioned(choice_payload(db, works), [{'work': work['id'], 'title': work['title'], 'goal': '',
                                                         'etiket': anlama.etiket(work['title'])}], '')
    return same


_KIND_HINTS = (
    ('Araştırma', re.compile(r'\b(arastir|incele|tara|kaynak|yarisma|fikir)')),
    ('Video', re.compile(r'\b(klip|video|kurgu|reels|shorts|animasyon)')),
    ('Şarkı', re.compile(r'\b(sarki|beste|muzik|guft|vokal)')),
    ('Kitap', re.compile(r'\b(kitap|siir|redaksiyon|mizanpaj)')),
)


_IMPERATIVE_TAIL = re.compile(
    r'(?:\s+(?:bana|lütfen|lutfen|hemen|şimdi|simdi))*\s+(?:yaz|hazırla|hazirla|üret|uret|yap|çıkar|cikar|oluştur|olustur|'
    r'çiz|ciz|bestele|araştır|arastir|incele|çevir|cevir|düzenle|duzenle|kur|planla|başlat|baslat|tasarla|derle|'
    r'özetle|ozetle|ver|getir|bul|topla)(?:ın|in|un|ün|ınız|iniz)?(?:\s+(?:bana|lütfen|lutfen))*\s*[.!]*$',
    re.IGNORECASE)


NAMED_WHY = 'adını Atölye verdi'


def mark_auto_named(db, work):
    """Yol haritası 8: adı talimattan Atölye'nin verdiği eser; sahip adı değiştirene kadar işaretli kalır."""
    db.execute('INSERT OR IGNORE INTO meczup_auto_named(work,created) VALUES(?,?)', (work, studio.stamp()))


def auto_named(db, works):
    """Verilen eserlerden adı hâlâ Atölye'nin verdiği (sahibin değiştirmediği) olanlar."""
    works = [w for w in dict.fromkeys(works) if w]
    if not works or not _table(db, 'meczup_auto_named'):
        return set()
    marks = ','.join('?' * len(works))
    return {r[0] for r in db.execute(f'SELECT work FROM meczup_auto_named WHERE renamed=0 AND work IN ({marks})',
                                     tuple(works))}


def marker_names(db):
    """Oda seçiminde silinecek eser adları. Atölye'nin talimattan verdiği ad ("kapak hazırla" → "Kapak")
    işin kendisini anlatır; ad diye silinirse iş işaretsiz kalır (yol haritası 8). Sahip adı değiştirince
    ad sayılır."""
    if db is None:
        return []
    if not _table(db, 'meczup_auto_named'):
        return [r[0] for r in db.execute('SELECT title FROM works')]
    return [r[0] for r in db.execute(
        'SELECT w.title FROM works w LEFT JOIN meczup_auto_named a ON a.work=w.id AND a.renamed=0 '
        'WHERE a.work IS NULL')]


def rename_work(db, work, title):
    """Sahip Atölye'nin verdiği adı tek dokunuşla değiştirir; türe ve odalara dokunulmaz."""
    title = ' '.join(str(title or '').split())[:110]
    if not title:
        raise ValueError('Yeni adı yaz.')
    studio.work_row(db, work)
    db.execute('UPDATE works SET title=? WHERE id=?', (title, work))
    db.execute('UPDATE meczup_auto_named SET renamed=1 WHERE work=?', (work,))
    return title


_SELAM = (r'(?:merhaba(?:lar)?|selam(?:lar)?|sel[aâ]m[uü]n\s?aleyk[uü]m|g[uü]nayd[ıi]n|[iİ]yi\s+(?:ak[sş]amlar|geceler|g[uü]nler|sabahlar)|hey|alo|'
          r'nas[ıi]ls[ıi]n(?:[ıi]z)?|naber|ne\s+haber)')
_SELAMLA = re.compile(r'\s*' + _SELAM + r'(?:\s+(?:meczup|hocam|dostum|karde[sş]im|abi))?(?=\s*(?:[,.!?;:…\n]|$)|\s+(?:bana|bize|l[uü]tfen)\b|\s+' + _SELAM + r'\b)[\s,.!?;:…]*',
                      re.IGNORECASE)


def selamsiz(text):
    """Baştaki selam çıkar: "Merhaba\\nKuş evleri…" → "Kuş evleri…". "Merhaba Anadolu belgeseli" selam değildir."""
    text = str(text or '')
    while _SELAMLA.match(text):
        text = text[_SELAMLA.match(text).end():]
    return text


_ADLI_ESER = re.compile(r'["“‘\']?([^\W\d_][^"“”,.;:!?\n]{1,38}?)["”’\']?\s+(?:adlı |isimli )?eseri(?:nin|ne|nde)?\b(?=\s)')
_AD_DEGIL = re.compile(r'(?:bir|bu|şu|o|her|yeni|son|sanat|edebi\w*|edebiyat|müzik|bilim|tiyatro|halk|türk|dünya|el|mimar\w*)\b|.*[ıiuü]n$', re.I)


def soylenen_ad(goal):
    """"Merhaba eseri için iki taslak yaz" → "Merhaba": sahip eserin adını kendisi söyledi. "Sanat eseri için" ad değildir."""
    line = (str(goal or '').strip().splitlines() or [''])[0].strip()
    found = _ADLI_ESER.match(line)
    return found.group(1).strip() if found and found.group(1)[0].isupper() and not _AD_DEGIL.match(found.group(1)) else ''


def yeni_eser_adi(goal):
    return soylenen_ad(goal) or new_work_title(goal)


def new_work_title(goal):
    """Yeni eserin adı talimatın kendisi olmasın: "antropoloji üzerine kısa bir yazı yaz" → "Antropoloji üzerine
    kısa bir yazı" (sondaki emir fiili ve nezaket sözcükleri atılır, baş harf büyür; 0 token)."""
    line = ' '.join((selamsiz(goal).strip().splitlines() or [''])[0].split())
    import anlama
    words = anlama.kelimeler(line)
    yapan = anlama.ajana(words) if len(words) > 2 else None
    if yapan:  # "Aşure tarifini Yazar yazsın" → "Aşure tarifini"
        kalan = {w[2] for w in yapan if w in words}
        for w in reversed([w for w in words if w[2] not in kalan]):
            line = line[:w[2]] + line[w[3]:]
        line = ' '.join(line.split())
    title = _IMPERATIVE_TAIL.sub('', line).strip(' .,:;!-') or line
    if not title:
        return 'Yeni Çalışma'
    first = 'İ' if title[0] == 'i' else 'I' if title[0] == 'ı' else title[0].upper()
    title = first + title[1:]
    return title if len(title) <= 70 else title[:71].rsplit(' ', 1)[0].rstrip(' ,;:')


def new_work_kind(goal, choice=''):
    if choice == 'research':
        return 'Araştırma'
    folded = work_context.folded(goal or '')
    for kind, pattern in _KIND_HINTS:
        if pattern.search(folded):
            return kind
    return 'Diğer'


# ---- "Kaldığımız yer" satırı ve serbest sohbet ---------------------------------------------------
# Kullanıcı kararı (3 Aralık 2026, gece): sohbet açılışında soru yok; Meczup sohbetinde cevap
# beklemeyen tek satır/çip: "Kaldığımız yer: Eşik · değiştir". Seçenekler: son eser · başka eser ·
# yeni eser / araştırma · serbest sohbet (eser yok) · Meczup seçsin. Elle seçim sahip başka bir şey
# seçene kadar sürer; Meczup sohbetinde MANUAL_IDLE kadar konuşulmazsa kendiliğinden düşer.
# Serbest sohbette konuşulanlar "az önce konuşulan eser" sayılmaz ve günlük notu etkilemez.

MANUAL_IDLE = timedelta(hours=6)
DAILY_WINDOW = timedelta(days=3)
CONTEXT_MODES = ('auto', 'work', 'free', 'new')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS meczup_chat_context(
        id INTEGER PRIMARY KEY CHECK(id=1), mode TEXT NOT NULL DEFAULT 'auto',
        work TEXT NOT NULL DEFAULT '', set_at TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS meczup_free_turns(turn TEXT PRIMARY KEY, created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS meczup_auto_named(
        work TEXT PRIMARY KEY, created TEXT NOT NULL, renamed INTEGER NOT NULL DEFAULT 0);
    ''')


def manual_context(db, now=None):
    """Elle seçilmiş ve süresi dolmamış bağlam: {'mode','work'} ya da None (Meczup seçer)."""
    if not _table(db, 'meczup_chat_context'):
        return None
    row = db.execute('SELECT mode,work,set_at FROM meczup_chat_context WHERE id=1').fetchone()
    if not row or row['mode'] == 'auto':
        return None
    now = now or datetime.now(timezone.utc)
    last = _parse(row['set_at'])
    if not last:
        return None
    # Altı saat konuşulmadıysa seçim düşmüştür; ertesi gün söylenen söz onu geri getirmez.
    turns = [_parse(r[0]) for r in db.execute("SELECT created FROM meczup_conversation WHERE mode!='bildirim' AND created>? ORDER BY created", (row['set_at'],))] \
        if _table(db, 'meczup_conversation') else []
    for when in [*(t for t in turns if t and t <= now), now]:
        if when - last > MANUAL_IDLE:
            return None
        last = when
    if row['mode'] == 'work' and not db.execute('SELECT 1 FROM works WHERE id=?', (row['work'],)).fetchone():
        return None
    return {'mode': row['mode'], 'work': row['work']}


def set_context(db, mode, work=''):
    if mode not in CONTEXT_MODES:
        raise ValueError('Bağlam seçimi geçersiz.')
    if mode == 'work':
        if not work or not db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone():
            raise ValueError('Geçilecek eseri seç.')
    else:
        work = ''
    initialize(db)
    db.execute('INSERT INTO meczup_chat_context(id,mode,work,set_at) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE '
               'SET mode=excluded.mode,work=excluded.work,set_at=excluded.set_at', (mode, work, studio.stamp()))


def note_turn(db, turn):
    """Serbest sohbette tamamlanan tur işaretlenir: sonradan da eser bağlamı sayılmaz."""
    manual = manual_context(db)
    if manual and manual['mode'] == 'free':
        db.execute('INSERT OR IGNORE INTO meczup_free_turns VALUES(?,?)', (turn, studio.stamp()))


def adopt_new_work(db, work):
    """"Yeni eser" seçiliyken ilk talimat eseri açınca satır o esere geçer."""
    manual = manual_context(db)
    if manual and manual['mode'] == 'new' and work:
        set_context(db, 'work', work)


def context_state(db, focus='', now=None):
    """Sohbet çipinin durumu: Meczup bir sonraki eseri belirsiz talimatı nereye bağlar."""
    works = works_for(db)
    by_id = {w['id']: w for w in works}
    manual = manual_context(db, now)
    last = last_work(db, works)
    base = {'choice': choice_payload(db, works), 'manual': bool(manual)}
    if manual and manual['mode'] == 'free':
        return {**base, 'mode': 'free', 'work': '', 'chip': 'Serbest sohbet',
                'line': 'Serbest sohbet (eser yok): hiçbir esere bağlanmıyorum'}
    if manual and manual['mode'] == 'new':
        return {**base, 'mode': 'new', 'work': '', 'chip': 'Yeni eser',
                'line': 'Yeni eser / araştırma: ilk talimatınla açılır'}
    if manual and manual['mode'] == 'work':
        title = by_id[manual['work']]['title']
        return {**base, 'mode': 'work', 'work': manual['work'], 'chip': title, 'line': f'Kaldığımız yer: {title}'}
    found = conversation_work(db, now=now, works=works)
    if found:
        title = by_id[found['work']]['title']
        return {**base, 'mode': 'auto', 'work': found['work'], 'chip': title,
                'line': f"Kaldığımız yer: {title} ({found['why']})"}
    if focus and focus in by_id:
        return {**base, 'mode': 'auto', 'work': focus, 'chip': by_id[focus]['title'],
                'line': f"Kaldığımız yer: {by_id[focus]['title']} (odak)"}
    if len(works) == 1:
        return {**base, 'mode': 'auto', 'work': works[0]['id'], 'chip': works[0]['title'],
                'line': f"Kaldığımız yer: {works[0]['title']}"}
    return {**base, 'mode': 'auto', 'work': '', 'chip': 'Eser seçilmedi',
            'line': 'Eser seçilmedi: talimat verirsen hangi eser için olduğunu sorarım'
                    + (f" (son eser: {last['title']})" if last else '')}


def _dolu(db, work):
    """Eserin içinde söz edilecek bir şey var mı: dosya, not ya da verilmiş bir iş. Yalnız adı olan eser üzerine not yazılmaz."""
    return any(_table(db, table) and db.execute(f'SELECT 1 FROM {table} WHERE work=? LIMIT 1', (work,)).fetchone()
               for table in ('assets', 'memory', 'hierarchy_chains'))


def daily_topic_work(db, now=None):
    """Günlük not konusu: elle seçilen eser; yoksa son 3 günde en son konuşulan ya da üzerinde
    çalışılan eser (hangisi daha yeniyse); yoksa en son açılan eser. Serbest sohbet, içi boş eser ve adı selam olan eser sayılmaz."""
    now = now or datetime.now(timezone.utc)
    works = [w for w in works_for(db) if selamsiz(w['title']).strip() and _dolu(db, w['id'])]
    by_id = {w['id']: w for w in works}
    manual = manual_context(db, now)
    if manual and manual['mode'] == 'work' and manual['work'] in by_id:
        return by_id[manual['work']]
    events = []
    free = set()
    if _table(db, 'meczup_free_turns'):
        free = {r[0] for r in db.execute('SELECT turn FROM meczup_free_turns')}
    if _table(db, 'meczup_conversation'):
        for row in db.execute('SELECT id,message,answer,created FROM meczup_conversation '
                              'ORDER BY created DESC LIMIT 30'):
            when = _parse(row['created'])
            if not when or now - when > DAILY_WINDOW or row['id'] in free:
                continue
            ids = []
            if _table(db, 'meczup_chat_launches'):
                linked = db.execute("SELECT work FROM meczup_chat_launches WHERE turn=? AND work!=''",
                                    (row['id'],)).fetchone()
                if linked and linked['work'] in by_id:
                    ids = [linked['work']]
            if not ids:
                ids = [w['id'] for w in _named(work_context.folded(row['message'] + ' ' + row['answer']), works)]
            if len(set(ids)) == 1:
                events.append((when, ids[0]))
                break
    if _table(db, 'hierarchy_chains'):
        row = db.execute('SELECT work,updated FROM hierarchy_chains ORDER BY updated DESC LIMIT 1').fetchone()
        when = _parse(row['updated']) if row else None
        if when and now - when <= DAILY_WINDOW and row['work'] in by_id:
            events.append((when, row['work']))
    if events:
        return by_id[max(events)[1]]
    return works[0] if works else None


def chat_binding(db, now=None, message=None, focus=''):
    """Meczup sohbetindeki niyet sınıflaması için bağlam: serbest / yeni eser / bağlam eseri.

    ``message`` verilirse (L6, K4) eser ``choose_work``'ün kuralıyla seçilir: bağlamdaki, odaktaki ya da tek eser
    ancak talimat ondan kopmuyorsa bağlam eseri olur; kopuyorsa ``new`` (Atölye yeni esere ad verir)."""
    manual = manual_context(db, now)
    if manual and manual['mode'] == 'free':
        return {'free': True, 'new': False, 'context_work': '', 'why': ''}
    if manual and manual['mode'] == 'new':
        return {'free': False, 'new': True, 'context_work': '', 'why': ''}
    if manual and manual['mode'] == 'work' and message is None:
        return {'free': False, 'new': False, 'context_work': manual['work'], 'why': 'kaldığımız yer'}
    if message is not None:
        try:
            picked = choose_work(db, message, focus=focus, now=now)
        except WorkMentioned as unclear:  # iş emriyse Meczup sorar, sohbetse hiçbir esere bağlanmaz
            return {'free': False, 'new': False, 'context_work': '', 'why': '', 'unclear': unclear}
        if picked['source'] == 'named':
            return {'free': False, 'new': False, 'context_work': '', 'why': ''}  # sınıflama adı kendisi bulur
        return {'free': False, 'new': not picked['work'], 'context_work': picked['work'], 'why': picked['why']}
    found = conversation_work(db, now=now)
    return {'free': False, 'new': False, 'context_work': found['work'] if found else '',
            'why': found['why'] if found else ''}
