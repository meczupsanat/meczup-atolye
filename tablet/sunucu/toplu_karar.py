"""GEL-026-C1 · Taslağa kadar sorma + Toplu Karar Paketi + Bölüm Reçetesi (0 token, arayüz yok).

Ana ilke (sahip, 8–9 Aralık 2026): iş verilince ara soru yok, sonuç işin verildiği sohbete gelir. "Taslağa kadar
sorma" artık varsayılan: zincir ara duraklarda sahibe soru açmaz (M26 sonuç, M27 ajan sormaz, M18 yalnız malzeme ya
da para/geri alınamaz onay). C1'den kodda eksik kalan üç halka burada:

* **★ ara kararlar.** Tercih bekleyen seçimi (ton, uzunluk, ses, palet, yapı…) ajan kendisi yapar ve teslimin
  sonunda ``★ <karar>`` satırıyla işaretler (aşama başına en çok 3). Eskiden "varsayımını sonda tek satırla belirt"
  serbest metindi, sonuca karışıyordu, kimse toplamıyordu.
* **Toplu Karar Paketi.** Son oda teslim edince ★ satırları gövdeden ayrılır, sonucun altında tek numaralı liste olur
  ("Yolda kendim seçtiklerim"). Sahip hiçbir kalıp bilmeden doğal dille cevap verir: "2'yi değiştir, erkek vokal
  olsun" düzeltmesi andığı kararın metnini ve odasını alır (düzeltme o odadan başlar). Sonucu kabul edince
  ("teşekkürler", "paylaş") listedeki seçimler topluca eserin kararları olur (eser kapsamı; aynısı varsa eklenmez).
* **Bölüm Reçetesi.** Seriye bağlı bir eserin zinciri onaylanınca akışı dondurulur: odalar, ajanlar, sıra, oda
  notları, kabul edilen ara kararlar ve o işte sahibin verdiği düzeltmeler (``bolum_receteleri``, seri başına son
  onaylı bölüm). Aynı serinin sonraki bölümünde Meczup'un planına ("bölüm_reçetesi") ve her odanın ajan istemine
  (yalnız o odanın payı) girer. §6.2 soğuk başlangıç: reçete bağlayıcı şablon değil, onaylı örnektir; süreci yine
  Meczup kurar (sahip, 5 Aralık: "sabit şablon kodlanmasın").
"""
from __future__ import annotations

import json
import re

import workspace_tools as studio

MAX_PER_STAGE = 3
MAX_TOTAL = 8
MAX_NOTES = 4
STAR_RULE = ("Tercih bekleyen bir seçimi (ton, uzunluk, ses, palet, yapı, açılış…) sahibe sormadan kendin yap; "
             "teslimin EN SONUNA kendi seçtiğin ara kararları en çok 3 satır, her biri '★ <tek cümle karar>' "
             "biçiminde yaz. Seçim yapmadıysan ★ satırı yazma.")
RECIPE_RULE = ("'bolum_recetesi' serinin sahibin onayladığı son bölümünde bu odanın akışıdır: aynı yapıyı ve sesi "
               "koru, sahibin orada verdiği düzeltmeleri baştan uygula, onaylanan ara kararları yeniden sorma; bu "
               "bölümün farkını kendi içeriğinden kur, önceki bölümün metnini tekrar etme.")
PLANNER_RULE = ("'bölüm_reçetesi' bu serinin sahibin onayladığı son bölüm akışıdır: iş aynı türdense aynı odaları aynı "
                "sırayla ve aynı ajanlarla kur; farklı kurarsan nedenini 'özet'te tek cümleyle söyle.")

_STAR = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*[★☆]\s*(?:\*\*)?\s*(.+?)\s*$')
_ORDINALS = ('birinci', 'ikinci', 'üçüncü', 'dördüncü', 'beşinci', 'altıncı', 'yedinci', 'sekizinci')
_ORD_FOLD = ('birinci', 'ikinci', 'ucuncu', 'dorduncu', 'besinci', 'altinci', 'yedinci', 'sekizinci')
_WORDS = r'(?:karar|seçim|secim|madde|tercih)'


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşü', 'cgiosu')).split())


def initialize(db):
    if _has(db, 'chain_results'):
        cols = {r[1] for r in db.execute('PRAGMA table_info(chain_results)')}
        if 'choices' not in cols:
            db.execute("ALTER TABLE chain_results ADD COLUMN choices TEXT NOT NULL DEFAULT '[]'")
    db.execute("""CREATE TABLE IF NOT EXISTS bolum_receteleri(
        series TEXT PRIMARY KEY, work TEXT NOT NULL, run TEXT NOT NULL, stages TEXT NOT NULL,
        choices TEXT NOT NULL, notes TEXT NOT NULL, created TEXT NOT NULL)""")


# ------------------------------------------------------------------ ★ ara kararlar

def split(text):
    """Teslim → (★ satırları çıkmış gövde, seçimler ≤ MAX_PER_STAGE)."""
    body, found = [], []
    for line in str(text or '').split('\n'):
        hit = _STAR.match(line)
        if hit and len(hit.group(1)) >= 3:
            choice = ' '.join(hit.group(1).replace('**', '').split())[:240]
            if choice and choice not in found:
                found.append(choice)
            continue
        body.append(line)
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(body)).strip(), found[:MAX_PER_STAGE]


def block(choices):
    """Sonucun altındaki numaralı liste (kalıp ya da yönerge yok; yalnız seçimler)."""
    if not choices:
        return ''
    many_rooms = len({c.get('room') for c in choices}) > 1
    lines = [f"{i}. {c['text']}" + (f" ({c['room_label']})" if many_rooms and c.get('room_label') else '')
             for i, c in enumerate(choices, 1)]
    return 'Yolda kendim seçtiklerim:\n' + '\n'.join(lines)


def choices_of(db, run, round_no):
    if not _has(db, 'chain_results'):
        return []
    initialize(db)
    row = db.execute('SELECT choices FROM chain_results WHERE run=? AND round=?', (run, int(round_no or 1))).fetchone()
    try:
        return json.loads(row['choices'] or '[]') if row else []
    except ValueError:
        return []


def referenced(note, count):
    """Sahibin cevabında andığı ara kararların numaraları (1 tabanlı). "3 dakika olsun" gibi sayılar sayılmaz:
    yalnız "2'yi", "2. karar", "2 numara", "ikinci karar", "ikincisi" biçimleri."""
    if count <= 0:
        return []
    text = str(note or '').casefold()
    folded = _fold(note)
    nums = []
    for m in re.finditer(r"(?<![\d.,])((?:\d\s*(?:,|ve|ile|-)\s*)*\d)(?![\d.,]\d)\s*"
                         r"(?:['’`]\w*|\.?\s*" + _WORDS + r"|\s+(?:numara\w*|nolu|no\b))", text):
        nums.extend(int(d) for d in re.findall(r'\d', m.group(1)))
    for i, word in enumerate(_ORD_FOLD, 1):
        if re.search(r'\b' + word + r'(?:si|\s+' + _fold(_WORDS) + r')', folded):
            nums.append(i)
    if re.search(r'\bsonuncu(?:su)?\b|\bson\s+' + _fold(_WORDS), folded):
        nums.append(count)
    if re.search(r'\bilki\b|\bilk\s+' + _fold(_WORDS), folded):
        nums.append(1)
    return [n for n in dict.fromkeys(nums) if 1 <= n <= count]


def expand(db, run, round_no, note):
    """Düzeltme notu andığı ara kararların metniyle genişler; hepsi tek odadansa o oda döner (yoksa '')."""
    choices = choices_of(db, run, round_no)
    picked = referenced(note, len(choices))
    if not picked:
        return note, ''
    lines = [f"#{n} “{choices[n - 1]['text']}” ({choices[n - 1].get('room_label') or choices[n - 1].get('room')})"
             for n in picked]
    rooms = {choices[n - 1].get('room') for n in picked}
    return (str(note).rstrip() + '\n(Sahibin andığı ara kararlar: ' + '; '.join(lines) + ')',
            next(iter(rooms)) if len(rooms) == 1 else '')


def accept(db, run, round_no, work):
    """Sonuç kabul edildi: ara kararlar eserin kararları olur (aynısı varsa eklenmez). Döner: eklenen sayı."""
    import memory_layers
    import memory_unify
    choices = choices_of(db, run, round_no)
    if not choices or not work or not memory_layers._ready(db):
        return 0
    have = {_fold(r['title']) for r in db.execute(
        "SELECT title FROM memory_decisions WHERE state='active' AND scope_kind='work' AND scope_key=?", (work,))}
    have |= {_fold(r['note']) for r in db.execute(
        "SELECT note FROM memory_decisions WHERE state='active' AND scope_kind='work' AND scope_key=?", (work,))}
    saved = 0
    for c in choices:
        note = c['text']
        title = memory_unify.auto_title(note)
        if _fold(title) in have or _fold(note) in have:
            continue
        identity = memory_layers._insert_decision(
            db, {'scope_kind': 'work', 'scope_key': work, 'title': title, 'note': note,
                 'forbids': memory_unify.auto_forbids(note)},
            state='active', origin='toplu_karar', proposer='Meczup')
        memory_layers._event(db, identity, 'approved',
                             'Sahip sonucu kabul etti; yolda seçilen ara karar toplu olarak eserin kararı oldu.')
        have.add(_fold(title))
        saved += 1
    return saved


# ------------------------------------------------------------------ Bölüm Reçetesi

def freeze(db, run, work, contract, round_no):
    """Seriye bağlı eserin onaylı zinciri → serinin reçetesi (son onaylı bölüm yerini alır). Seri yoksa None."""
    import agent_skills
    initialize(db)
    series = agent_skills.series_of(db, work)
    if not series:
        return None
    stages = [{'room': s.get('room'), 'agent': s.get('agent', ''),
               'agents': list(s.get('agents') or s.get('intra_agents') or [])[:4],
               'waits_for': list(s.get('waits_for') or []), 'model_tier': s.get('model_tier', ''),
               'why': str(s.get('why') or '')[:160], 'focus': ' '.join(str(s.get('focus') or '').split())[:400]}
              for s in contract.get('stages') or [] if s.get('room') in studio.ROOMS]
    if not stages:
        return None
    notes = []
    if _has(db, 'hierarchy_events'):
        notes = [' '.join(str(r['note']).split())[:300] for r in db.execute(
            "SELECT note FROM hierarchy_events WHERE run=? AND kind='revision_request' ORDER BY sequence", (run,))
            if str(r['note'] or '').strip()][-MAX_NOTES:]
    db.execute("""INSERT INTO bolum_receteleri VALUES(?,?,?,?,?,?,?) ON CONFLICT(series) DO UPDATE SET
        work=excluded.work, run=excluded.run, stages=excluded.stages, choices=excluded.choices,
        notes=excluded.notes, created=excluded.created""",
               (_fold(series), work, run, json.dumps(stages, ensure_ascii=False),
                json.dumps(choices_of(db, run, round_no), ensure_ascii=False),
                json.dumps(notes, ensure_ascii=False), studio.stamp()))
    return {'series': series, 'stages': len(stages)}


def recipe(db, work):
    """Eserin serisinin reçetesi; reçete bu eserin kendisinden geliyorsa None (kararları zaten eserde)."""
    import agent_skills
    if not work or not _has(db, 'bolum_receteleri'):
        return None
    series = agent_skills.series_of(db, work)
    if not series:
        return None
    row = db.execute('SELECT * FROM bolum_receteleri WHERE series=?', (_fold(series),)).fetchone()
    if not row or row['work'] == work:
        return None
    title = db.execute('SELECT title FROM works WHERE id=?', (row['work'],)).fetchone()
    return {'series': series, 'source': title[0] if title else '', 'stages': json.loads(row['stages']),
            'choices': json.loads(row['choices']), 'notes': json.loads(row['notes'])}


def planner_material(db, work):
    """Meczup'un planına giden reçete özeti (odalar, sıra, ajanlar; içerik yok)."""
    import meczup_planner
    found = recipe(db, work)
    if not found:
        return None
    return {'kaynak_bölüm': found['source'], 'seri': found['series'],
            'odalar': [{'oda': s['room'], 'ad': meczup_planner.ROOM_NAMES.get(s['room'], s['room']),
                        'ajan': s['agent'], 'bekler': s['waits_for'], 'kademe': s['model_tier'],
                        'neden': s['why']} for s in found['stages']]}


def room_card(db, work, room):
    """Ajan istemine yalnız bu odanın payı: onaylı akış notu, bu odanın ara kararları, sahibin düzeltmeleri."""
    found = recipe(db, work)
    if not found:
        return None
    stage = next((s for s in found['stages'] if s['room'] == room), None)
    mine = [c['text'] for c in found['choices'] if c.get('room') == room]
    if not stage and not mine:
        return None
    card = {'kaynak_bolum': found['source'], 'seri': found['series'], 'kural': RECIPE_RULE}
    if stage and stage.get('focus'):
        card['onayli_akis'] = stage['focus']
    if mine:
        card['onaylanan_ara_kararlar'] = mine
    if found['notes']:
        card['sahibin_duzeltmeleri'] = found['notes']
    return card
