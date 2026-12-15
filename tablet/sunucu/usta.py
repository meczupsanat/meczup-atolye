"""GEL-026-C3 · Önce klişeyi yaz sonra yık + usta inisiyatifi + seri defteri (0 token, arayüz yok).

Kodda doğrulanan durum (9 Aralık 2026): yaratıcı ajan istemlerinde ortalama çözümü bilerek yıkan bir adım yoktu;
Meczup'un son okuması (S25-a, B8) yalnız doğruluyordu (hedef, tutarlılık, anayasa), sahibin görmediği eksiği ya da
daha cesur bir yolu söylemiyordu; ``growth_studio.series_context_for_work`` yalnız ölçüm taşıyordu, bölümlerin sahne
dili (açılış, kamera, geçiş) hiçbir yerde tutulmuyordu, aynı serinin bölümleri birbirini tekrar edebiliyordu.

* **Önce klişeyi yaz sonra yık.** Yaratıcı odalarda (Görsel ve Kurgu, Müzik, Yazı) ilk yazan ajan teslimin başına
  ``KLİŞE: <ortalama çözüm>`` ve en az üç ``YIKIM: <eksen> → <seçim> (<dayanak>)`` satırı yazar; dayanak konunun
  gerçek dünyasıdır. Eleştiren ajan yıkımın uygulandığını denetler, satırları düzeltilmiş teslime taşır. Satırlar
  sonraki odaya ve Meczup'un okumasına gider, sahibe giden sonuçtan ayrılır (kalıp gösterilmez).
* **Usta inisiyatifi.** Meczup'un zaten yapılan son okumasında (ek çağrı yok) gerekirse tek satır ``GÖZDEN KAÇAN`` ve
  yeni üretim yapmadan tek satır ``CESUR YOL`` önerir. Sonuç sohbete geldikten sonra Meczup bunu kendi ağzından tek
  mesajla söyler ve sorar ("Deneyeyim mi?"); sahip "evet / dene / cesur olanı yap" derse iş bu yolla düzeltmeye
  döner, "teşekkürler" derse her zamanki gibi kapanır. Sahip hiçbir kalıp bilmez.
* **Seri defteri.** Seriye bağlı eser kabul edilince yaratıcı aşamaların YIKIM satırlarından açılış, kamera, geçiş ve
  kapanış seçimleri bölümün defterine yazılır (seri başına bölüm başına bir satır). Aynı serinin başka bölümünde
  yaratıcı oda istemine ``seri_defteri`` olarak girer (bu seçimler de klişe sayılır, tekrar edilmez) ve
  ``growth_studio.series_context_for_work`` ile Performans Analisti'ne ölçümün yanında gider. C1 Bölüm Reçetesi
  süreci ve sesi korur; defter yalnız sahne dilinin tekrarını önler (çakışmaz). §6.2 soğuk başlangıç: defter ve
  klişe sayımı önce kayıttır; eksik yıkım işi durdurmaz, yeniden üretim (kredi) açmaz, zincir kaydına düşer.
"""
from __future__ import annotations

import json
import re

import workspace_tools as studio

CREATIVE_ROOMS = ('Kurgu', 'Müzisyen', 'Redaktör')
MIN_BREAKS = 3
LEDGER_EPISODES = 6
LEDGER_AXES = (
    ('açılış', ('acilis', 'giris', 'ilk kare', 'ilk an', 'intro', 'ilk dize', 'ilk cumle')),
    ('kamera', ('kamera', 'cekim', 'kadraj', 'objektif', 'plan')),
    ('geçiş', ('gecis', 'kesme', 'transition')),
    ('kapanış', ('kapanis', 'final', 'son kare', 'outro', 'bitis', 'son dize', 'son cumle')),
)
CLICHE_RULE = ("Üretime geçmeden önce teslimin EN BAŞINA (varsa SORU/İHTİYAÇ satırından sonra) tek satır "
               "'KLİŞE: <bu iş için ortalama bir yapay zekânın yapacağı çözüm>' yaz; ardından en az 3 satır "
               "'YIKIM: <eksen> → <bu işteki seçimin> (<dayanak>)' yaz. Eksenler: açılış, kamera, geçiş, kapanış, "
               "palet, tipografi, ses, ritim, imge, yapı. Dayanak konunun gerçek dünyasıdır (gerçek nesne, yer, "
               "dönem, kişi ya da eserin kendi metni); teslimin bu seçimleri gerçekten uygulasın. Seride 'seri_defteri' "
               "varsa oradaki seçimler de klişe sayılır.")
CRITIQUE_RULE = ("Taslağın KLİŞE/YIKIM satırları varsa eleştiride bak: yıkım teslimde gerçekten uygulanmış mı, dayanak "
                 "gerçek mi, 'seri_defteri'ni tekrar ediyor mu. '## Düzeltilmiş teslim'in başına KLİŞE ve YIKIM "
                 "satırlarını (değiştirdiysen yenisini) taşı.")
LEDGER_RULE = ("Serinin önceki bölümlerinde kullanılan açılış, kamera, geçiş ve kapanış seçimleri: bu bölümde tekrar "
               "etme, klişe say. 'bolum_recetesi' varsa oradaki akış, yapı ve ses korunur; defter yalnız sahne dilinin "
               "tekrarını önler.")
INITIATIVE_RULE = ("(7) Usta gözü: yalnız doğrulama yapma. Sahibin istemediği ama gözünden kaçabilecek önemli tek bir "
                   "eksik görürsen maddelere ve kelime sınırına sayılmayan tek satır 'GÖZDEN KAÇAN: <tek cümle>' yaz. "
                   "Teslim güvenli ve ortalama kalmışsa (odaların KLİŞE/YIKIM satırlarına da bak) yeni üretim yapmadan "
                   "aynı işin daha cesur ikinci yorumunu tek satır 'CESUR YOL: <tek cümle, ne değişir>' diye öner. "
                   "Gerek yoksa bu satırları yazma; onaylı kararlara ve anayasaya aykırı yol önerme. ")

_HEAD = r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*'
_TAIL = r'\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*(?:\*\*)?\s*$'
_CLICHE = re.compile(_HEAD + r'KL[İIi]Ş[Ee]' + _TAIL, re.IGNORECASE)
_BREAK = re.compile(_HEAD + r'Y[IıİiI]K[IıİiI]M' + _TAIL, re.IGNORECASE)
_MISSED = re.compile(_HEAD + r'G[ÖO]ZDEN\s+KA[ÇC]AN' + _TAIL, re.IGNORECASE)
_BOLD = re.compile(_HEAD + r'CESUR\s+YOL' + _TAIL, re.IGNORECASE)
_ARROW = re.compile(r'\s*(?:→|->|=>|⇒)\s*')
_NEG = re.compile(r'\b(?:hayir|istemiyorum|istemem|gerek yok|olmasin|deneme|yapma|kalsin|vazgec\w*)\b')
_EXPLICIT_BOLD = re.compile(r'cesur|varyant|ikinci yol|ikinci yorum|obur yol|obur(?:u|unu)|diger yol|o yolu|o yol\b')
_EXPLICIT_MISSED = re.compile(r'gozden kacan|eksi(?:k|gi|ği)')
_SHORT_YES = re.compile(r'(?:evet|olur|tamam dene|dene|deneyelim|dene bakalim|deneyebilirsin|deneyin|olur dene|'
                        r'evet dene|hadi dene|yap|yapalim|evet yap|olur yap|ekle|ekleyelim|evet ekle|olur ekle)'
                        r'(?: lutfen)?[.! ]*')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def _one(text, limit=200):
    return ' '.join(str(text or '').split()).strip(' *')[:limit]


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS seri_defteri(
        series TEXT NOT NULL, work TEXT NOT NULL, run TEXT NOT NULL, title TEXT NOT NULL, entries TEXT NOT NULL,
        cliche TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(series, work))""")
    if _has(db, 'meczup_package_reads') and 'initiative' not in {
            r[1] for r in db.execute('PRAGMA table_info(meczup_package_reads)')}:
        db.execute("ALTER TABLE meczup_package_reads ADD COLUMN initiative TEXT NOT NULL DEFAULT ''")


# ------------------------------------------------------------------ önce klişeyi yaz sonra yık

def creative(room):
    return room in CREATIVE_ROOMS


def split(text):
    """→ (KLİŞE/YIKIM satırları çıkmış metin, {'cliche': str, 'breaks': [{'eksen','secim','dayanak'}]})."""
    found = {'cliche': '', 'breaks': []}
    keep, fence = [], False
    for line in str(text or '').split('\n'):
        if line.lstrip().startswith('```'):
            fence = not fence
        hit = None if fence else _CLICHE.match(line)
        if hit:
            found['cliche'] = found['cliche'] or _one(hit.group(1))
            continue
        hit = None if fence else _BREAK.match(line)
        if hit:
            body = hit.group(1)
            pieces = _ARROW.split(body, 1)
            axis, rest = (pieces[0], pieces[1]) if len(pieces) == 2 else ('', body)
            if not axis and ':' in body:
                axis, rest = body.split(':', 1)
            source = ''
            tail = re.search(r'\(([^()]{2,})\)\s*$', rest or '')
            if tail:
                source, rest = tail.group(1), rest[:tail.start()]
            if rest.strip():
                found['breaks'].append({'eksen': _one(axis, 40), 'secim': _one(rest, 160), 'dayanak': _one(source, 120)})
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def axis_of(name):
    folded = _fold(name)
    for canon, keys in LEDGER_AXES:
        if any(folded.startswith(k) or f' {k}' in f' {folded}' for k in keys):
            return canon
    return ''


def prompt_part(db, work, room, role):
    """Yaratıcı oda istemine giren kısım: ilk yazan ajana klişe kuralı, eleştirene denetim, hepsine seri defteri."""
    if not creative(room):
        return {}
    part = {}
    if role in ('solo', 'draft', ''):
        part['klise_yikimi'] = CLICHE_RULE
    elif role == 'critique':
        part['klise_denetimi'] = CRITIQUE_RULE
    found = ledger(db, work)
    if found:
        part['seri_defteri'] = {'kural': LEDGER_RULE, 'onceki_bolumler': found}
    return part


# ------------------------------------------------------------------ seri defteri

def _stage_marks(db, root, run, position):
    """Aşamanın en son ajan çıktısındaki KLİŞE/YIKIM (son ajan yazmadıysa öncekininki)."""
    import personal_runtime
    rows = db.execute("SELECT args,result FROM personal_tool_operations WHERE run=? AND position=? AND state='done' "
                      "AND result!='' ORDER BY ordinal DESC", (run, position)).fetchall()
    for row in rows:
        try:
            args = json.loads(row['args'])
            outs = json.loads(row['result']).get('outputs') or []
        except (ValueError, TypeError):
            continue
        if not args.get('_agent_step') and '_room_review' in row['args']:
            continue
        for out in outs:
            marks = split(personal_runtime.stage_text(root, [out]))[1]
            if marks['breaks'] or marks['cliche']:
                return marks
    return {'cliche': '', 'breaks': []}


def freeze(db, root, run, work, contract):
    """Seriye bağlı eser kabul edilince: yaratıcı aşamaların sahne dili bölümün defterine (0 token).
    Döner: {'series', 'entries', 'counts': {oda: yıkım sayısı}} ya da seri yoksa None."""
    import agent_skills
    import toplu_karar
    initialize(db)
    stages = contract.get('stages') or []
    counts, entries, cliche = {}, [], ''
    for position, stage in enumerate(stages):
        if not creative(stage.get('room')):
            continue
        marks = _stage_marks(db, root, run, position)
        counts[stage['room']] = len(marks['breaks'])
        cliche = cliche or marks['cliche']
        for item in marks['breaks']:
            canon = axis_of(item['eksen'])
            if canon and all(e['eksen'] != canon for e in entries):
                entries.append({'eksen': canon, 'secim': item['secim'], 'oda': stage['room']})
    series = agent_skills.series_of(db, work)
    if not series:
        return {'series': '', 'entries': 0, 'counts': counts} if counts else None
    if entries or cliche:
        title = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()
        db.execute("""INSERT INTO seri_defteri VALUES(?,?,?,?,?,?,?) ON CONFLICT(series, work) DO UPDATE SET
            run=excluded.run, title=excluded.title, entries=excluded.entries, cliche=excluded.cliche,
            created=excluded.created""",
                   (toplu_karar._fold(series), work, run, title[0] if title else '', json.dumps(entries, ensure_ascii=False),
                    cliche, studio.stamp()))
    return {'series': series, 'entries': len(entries), 'counts': counts}


def count_line(found):
    """Zincir kaydı için: "Klişe yıkımı: Yazı Atölyesi 3, Görsel ve Kurgu 1 (en az 3)"."""
    import room_files
    if not found or not found.get('counts'):
        return ''
    return ('Klişe yıkımı: ' + ', '.join(f"{room_files.ROOM_NAMES.get(r, r)} {n}" for r, n in found['counts'].items())
            + f' (en az {MIN_BREAKS})' + (f" · seri defterine {found['entries']} seçim" if found.get('entries') else ''))


def ledger(db, work, limit=LEDGER_EPISODES):
    """Aynı serinin diğer bölümlerinin sahne dili (en yeni önce): [{'bolum', 'secimler': {eksen: seçim}}]."""
    import agent_skills
    import toplu_karar
    if not work or not _has(db, 'seri_defteri'):
        return []
    series = agent_skills.series_of(db, work)
    if not series:
        return []
    out = []
    for row in db.execute('SELECT title,entries FROM seri_defteri WHERE series=? AND work!=? ORDER BY created DESC '
                          'LIMIT ?', (toplu_karar._fold(series), work, int(limit))):
        picks = {e['eksen']: e['secim'] for e in json.loads(row['entries'] or '[]') if e.get('eksen')}
        if picks:
            out.append({'bolum': row['title'], 'secimler': picks})
    return out


# ------------------------------------------------------------------ usta inisiyatifi

def split_initiative(answer):
    """Okumadan GÖZDEN KAÇAN / CESUR YOL satırları → (satırsız metin, {'eksik','cesur'})."""
    found, keep = {}, []
    for line in str(answer or '').split('\n'):
        hit = _MISSED.match(line)
        if hit:
            found.setdefault('eksik', _one(hit.group(1), 240))
            continue
        hit = _BOLD.match(line)
        if hit:
            found.setdefault('cesur', _one(hit.group(1), 240))
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def initiative(db, run, round_no):
    if not _has(db, 'meczup_package_reads'):
        return {}
    initialize(db)
    row = db.execute("SELECT initiative FROM meczup_package_reads WHERE run=? AND revision=? AND state='done'",
                     (run, int(round_no or 1))).fetchone()
    try:
        return json.loads(row[0]) if row and row[0] else {}
    except ValueError:
        return {}


def _sentence(text):
    text = _one(text, 240)
    return text if text.endswith(('.', '!', '…')) else text + '.'


def offer_text(found):
    if not found:
        return ''
    parts = []
    if found.get('eksik'):
        parts.append('Bir de şunu gördüm: ' + _sentence(found['eksik']))
    if found.get('cesur'):
        parts.append('Daha cesur bir yol da var: ' + _sentence(found['cesur']))
    if not parts:
        return ''
    return ' '.join(parts) + (' Deneyeyim mi?' if found.get('cesur') else ' Ekleyeyim mi?')


def _key(run, round_no):
    return f'usta:{run}:{int(round_no or 1)}'


def offer(db, run, round_no):
    """Sonuç sohbete geldikten sonra Meczup'un tek mesajı (bir kez, 0 token). Döner: yazıldı mı."""
    import chain_keeper
    import chain_voice
    text = offer_text(initiative(db, run, round_no))
    if not text:
        return False
    return bool(chain_voice.say(db, chain_keeper.conversation_of(db, run), _key(run, round_no), text))


def _asked_last(db, conversation, key):
    import hashlib
    marker = 'bildirim:' + hashlib.sha256(key.encode()).hexdigest()[:40]
    if not conversation or conversation == 'meczup':
        if not _has(db, 'meczup_conversation'):
            return False
        last = db.execute('SELECT request_id FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()
        return bool(last and last[0] == marker)
    import meczup_intent
    try:
        scope = meczup_intent.parse_conversation(conversation)
    except ValueError:
        return False
    if not _has(db, 'conversation'):
        return False
    last = db.execute('SELECT id FROM conversation WHERE work=? AND room=? AND agent=? ORDER BY created DESC, rowid DESC '
                      'LIMIT 1', (scope['work'], scope['room'], scope['agent'])).fetchone()
    return bool(last and last[0] == marker[:64])


def _first_creative_room(db, run):
    row = db.execute('SELECT contract FROM personal_runs WHERE id=?', (run,)).fetchone()
    try:
        stages = json.loads(row[0]).get('stages') or [] if row else []
    except ValueError:
        stages = []
    return next((s['room'] for s in stages if creative(s.get('room'))), '')


def reply(db, found, message, conversation='meczup'):
    """Bekleyen sonuçta Meczup'un önerisine cevap mı? → {'kind': 'revise', 'extra': not, 'room': oda} ya da None.
    "cesur olanı dene" her zaman; kısa "evet / dene / olur" yalnız Meczup'un sorusu sohbetin son sözüyse."""
    if not found:
        return None
    offered = initiative(db, found['run'], found['round'])
    if not offered:
        return None
    text = _fold(message)
    if not text or text.endswith('?') or len(text) > 400 or _NEG.search(text):
        return None
    bold = bool(offered.get('cesur')) and bool(_EXPLICIT_BOLD.search(text))
    missed = bool(offered.get('eksik')) and bool(_EXPLICIT_MISSED.search(text))
    if not (bold or missed):
        plain = ' '.join(re.sub(r'[^\w\s]', ' ', text).split())
        if not (_SHORT_YES.fullmatch(plain) and _asked_last(db, conversation, _key(found['run'], found['round']))):
            return None
        bold, missed = bool(offered.get('cesur')), bool(offered.get('eksik'))
    parts = []
    if bold:
        parts.append('Meczup\'un önerdiği cesur yolu dene: ' + _sentence(offered['cesur']))
    if missed:
        parts.append('Gözden kaçan eksiği kapat: ' + _sentence(offered['eksik']))
    if len(text.split()) > 3:
        parts.append('Sahibin sözü: ' + _one(message, 400))
    return {'kind': 'revise', 'extra': ' '.join(parts), 'room': _first_creative_room(db, found['run']) if bold else ''}
