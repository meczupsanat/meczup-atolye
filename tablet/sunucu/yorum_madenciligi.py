"""GEL-026-D2 (b): Yorum madenciliği — izleyici sorusu / itirazı / talebi kümelenir, kanıtlı öneri olur (0 token).

Önce (kodda doğrulandı): ``community_sync`` her yorumu tek tek sınıflayıp yanıt taslağı yazıyordu; aynı soruyu soran
on kişi on ayrı satırdı, Tasarı'ya hiçbir şey gitmiyordu. Şimdi:

* **Küme** — son 60 günün yorumları yerelde türüne ayrılır (soru · itiraz · talep) ve ortak içerik sözcükleriyle
  kümelenir (Türkçe ek için 5 harflik kök; en az 2 ortak kök).
* **Soğuk başlangıç (§6.2)** — yalnız kayıt + öneri: en az ``MIN_PEOPLE`` farklı kişinin dile getirdiği küme Bugün'e
  tek "bağımsız öneri" olarak düşer (``trend_project_pitches``; onaylanırsa Tasarı'da yeni bölüm/ürün işi açılır).
  Kanıt olarak yorumlardan kısa alıntılar öneride durur. Aynı küme ikinci kez önerilmez; büyürse sayı güncellenir.
  Eşik ilk gerçek kullanımdan sonra bir kez ayarlanır."""
import json
import re
from datetime import datetime, timedelta, timezone

import owner_waiting
import workspace_tools as studio

MIN_PEOPLE = 3
DAYS = 60
STOP = {'bunu', 'bunun', 'şunu', 'sunu', 'neden', 'niye', 'nasıl', 'nasil', 'ne zaman', 'olsa', 'olur', 'olmuş',
        'olmus', 'gibi', 'kadar', 'daha', 'çok', 'cok', 'için', 'icin', 'ama', 'fakat', 'çünkü', 'cunku', 'bence',
        'şarkı', 'video', 'videoyu', 'videonun', 'kanal', 'teşekkür', 'tesekkur', 'harika', 'güzel', 'guzel', 'emeğine',
        'lütfen', 'lutfen', 'keşke', 'keske', 'merhaba', 'selam', 'abi', 'hocam', 'acaba', 'yapın', 'yapin', 'gerçekten',
        'gercekten', 'şimdi', 'simdi', 'sonra', 'önce', 'once', 'hangi', 'nerede', 'nedir', 'midir', 'misiniz', 'musunuz'}
KIND_LABEL = {'soru': 'soruyor', 'itiraz': 'itiraz ediyor', 'talep': 'istiyor'}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS yorum_kumeleri(key TEXT PRIMARY KEY, kind TEXT NOT NULL, people INTEGER '
               'NOT NULL, words TEXT NOT NULL, sample TEXT NOT NULL, pitch TEXT NOT NULL DEFAULT \'\', '
               'updated TEXT NOT NULL)')


def kind_of(body):
    import community_sync
    import teklif
    low = _fold(body)
    if community_sync.QUESTION_RE.search(low):
        return 'soru'
    if any(c in low for c in community_sync.NEGATIVE_CUES):
        return 'itiraz'
    if any(c in low for c in teklif._ASK):
        return 'talep'
    return ''


def stems(body):
    words = re.findall(r'[a-zçğıöşü0-9]{4,}', _fold(body))
    return {w[:5] for w in words if w not in STOP}


def clusters(comments):
    """[{'author','body'}] → [{'kind','stems','items'}] (açgözlü; ≥2 ortak kök)."""
    out = []
    for c in comments:
        kind = kind_of(c['body'])
        if not kind:
            continue
        own = stems(c['body'])
        if len(own) < 2:
            continue
        best = None
        for cl in out:
            if cl['kind'] == kind and len(cl['core'] & own) >= 2:
                best = cl
                break
        if best:
            best['items'].append(c)
            best['core'] = best['core'] | own if len(best['items']) < 3 else best['core']
            best['count'].update(own)
        else:
            out.append({'kind': kind, 'core': set(own), 'items': [c], 'count': _Counter(own)})
    for cl in out:
        cl['people'] = len({(i.get('platform'), i['author'] or i['body'][:20]) for i in cl['items']})
        cl['stems'] = [w for w, n in cl['count'].most_common() if n >= 2][:4]
    return out


class _Counter(dict):
    def __init__(self, words):
        super().__init__()
        self.update(words)

    def update(self, words):
        for w in words:
            self[w] = self.get(w, 0) + 1

    def most_common(self):
        return sorted(self.items(), key=lambda kv: (-kv[1], kv[0]))


def quote(text, limit=140):
    """Yorum alıntısı: tek satır, iç satırları tetiklemeyen biçim (GEL-026-D3 CANARY)."""
    import canary
    return canary.neutralize(' '.join(str(text or '').split())[:limit])


def _pitch(db, cl, key):
    import source_research
    source_research.initialize(db)
    quotes = ['“' + quote(i['body']) + '”' for i in cl['items'][:4]]
    topic = ' '.join(cl['stems'][:3]) or 'aynı konu'
    title = f"Yorumlardan: {cl['people']} kişi aynı şeyi {KIND_LABEL[cl['kind']]} ({topic}…)"
    pid = studio.identifier()
    db.execute('INSERT INTO trend_project_pitches VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (pid, '', 'Tasarı', 'Proje Yürütücüsü', key, title[:140], 'yorum madenciliği', json.dumps([]),
                ' · '.join(quotes)[:2500],
                'Bu soruyu/itirazı/talebi karşılayan bir bölüm ya da ürün tasarla; yorumcuların sözünü dayanak al.',
                json.dumps([f"{cl['people']} farklı kişi dile getirdi: kitlenin kendi sesi."], ensure_ascii=False),
                json.dumps(['Yorum sayısı küçük; ilk deneme dar tutulmalı.'], ensure_ascii=False),
                0, 'Tasarı kısa bir bölüm/ürün tasarısı yazsın.', 'Şimdilik kayıtta kalsın.', 'A', 'pending', '', '',
                studio.stamp(), ''))
    return pid


_LAST = {'at': None}
EVERY_HOURS = 6


def cycle(database, now=None, force=False):
    """Kümeleri günceller (en sık 6 saatte bir); eşiği geçen yeni küme Bugün'e öneri olur. Döner: yeni öneri sayısı."""
    now = now or datetime.now(timezone.utc)
    if not force and _LAST['at'] and now - _LAST['at'] < timedelta(hours=EVERY_HOURS):
        return 0
    _LAST['at'] = now
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if not _has(db, 'live_comments'):
            return 0
        initialize(db)
        since = (now - timedelta(days=DAYS)).isoformat()
        rows = [dict(r) for r in db.execute('SELECT platform,author,body FROM live_comments WHERE created>=? '
                                            'ORDER BY created DESC LIMIT 1500', (since,))]
        new = 0
        for cl in clusters(rows):
            if cl['people'] < MIN_PEOPLE or len(cl['stems']) < 2:
                continue
            key = 'yorum:' + cl['kind'] + ':' + '-'.join(sorted(cl['stems'][:2]))
            sample = ' | '.join(quote(i['body'], 120) for i in cl['items'][:3])
            old = db.execute('SELECT pitch FROM yorum_kumeleri WHERE key=?', (key,)).fetchone()
            pitch = old['pitch'] if old else ''
            if not pitch and owner_waiting.oneri_dursun(db):  # B1: yarım iş birikmiş; masa boşalınca önerilir
                owner_waiting.bekleyeni_hatirlat(db)
            elif not pitch:
                pitch = _pitch(db, cl, key)
                new += 1
            db.execute('INSERT INTO yorum_kumeleri VALUES(?,?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET '
                       'people=excluded.people,sample=excluded.sample,updated=excluded.updated,pitch=excluded.pitch',
                       (key, cl['kind'], cl['people'], json.dumps(cl['stems'], ensure_ascii=False), sample, pitch,
                        now.isoformat()))
    return new
