"""GEL-026-C4 (b): Kapak son seçimi (0 token).

Sahip kararı (GEL-026 §4 C4): kapak (YouTube küçük resmi) için 2–3 aday hazırlanır, son seçim insan gözünündür.
İlke (8 Aralık): sahip form/komut bilmez; bir ihtiyaç varsa Meczup sorar, sahip doğal dille cevap verir.

* **Aday** — yayın paketini hazırlayan Sosyal Medya odası teslimine en çok 3 satır ``KAPAK: <dosya adı> — <neden>``
  yazar; aday eserdeki JPEG/PNG görsellerden seçilir (istemde liste). Uygun görsel yoksa ``KAPAK: üretilecek →
  <tek kare tarifi>``. Satırlar sahibe giden sonuçtan ayrılır (``split``), adaylar kaydedilir (``save``).
* **Soru** — sonuç sohbete geldikten sonra Meczup aynı sohbete tek mesaj: "Kapak için 3 aday hazırladım; son seçim
  senin: 1) … 2) … 3) … Hangisi olsun?" (``offer``; tur başına bir kez).
* **Cevap** — "2", "ikincisi", "kapak ilk olsun", dosya adı … (``reply``). Kısa cevap yalnız soru sohbetin son sözüyse;
  "kapak" sözü ya da dosya adı her zaman. Seçim eserin kapağı olur (``kapak_secimi``).
* **Uygulama** — seçilen kapak, eserin YouTube'a yüklenmiş videosuna kendiliğinden takılır (``apply``: yüklemeden
  hemen sonra ya da seçim yüklemeden sonra gelirse seçimde). "Üretilecek" aday seçildiyse esere gelen ilk uygun
  görsel kapak olur (``on_image``)."""
import re

import workspace_tools as studio

MAX = 3
LIMIT = 2 * 1024 * 1024  # YouTube küçük resim sınırı
IMAGES = ('.jpg', '.jpeg', '.png')
ROOMS = ('social',)
RULE = ("Yayın paketinde kapak (YouTube küçük resmi) için 2–3 aday seç; son seçim sahibin. Teslimine her aday için "
        "ayrı satır yaz: 'KAPAK: <dosya adı> — <tek cümle: neden bu kare>'. Adaylar yalnız 'gorseller' listesinden "
        "(adı birebir); birbirinden farklı olsunlar (yakın plan / nesne / tipografi gibi). Listede uygun görsel yoksa "
        "'KAPAK: üretilecek → <Flow'da üretilecek tek kare tarifi, yatay 16:9>' yaz. Sahibe ayrıca kapak sorusu "
        "yazma; Meczup sorar.")

_LINE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*KAPAK(?:\s*(?:ADAYI)?\s*\d)?\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*'
                   r'(?:\*\*)?\s*$', re.IGNORECASE)
_SEP = re.compile(r'\s+(?:—|–|-{1,2}|:)\s+')
_MAKE = re.compile(r'^\s*(?:uretilecek|üretilecek|yeni kare|flow)\s*(?:→|->|=>|:|—|-)?\s*', re.IGNORECASE)
_ORD = (('1', ('1', 'bir', 'birinci', 'birincisi', 'ilk', 'ilki', 'ilkini', 'birinciyi', 'birincisini')),
        ('2', ('2', 'iki', 'ikinci', 'ikincisi', 'ikinciyi', 'ikincisini')),
        ('3', ('3', 'uc', 'ucuncu', 'ucuncusu', 'ucuncuyu', 'ucuncusunu')))
_LAST = ('sonuncu', 'sonuncusu', 'sonuncuyu', 'sonuncusunu')
_NEG = re.compile(r'\b(?:hicbiri|hicbirini|begenmedim|olmamis|degistir\w*|duzelt\w*|baska|yeni aday|istemiyorum|olmasin|olmaz|olmadi|hayir)\b')
_YES = re.compile(r'^(?:evet|olur|bu olsun|o olsun|evet bu olsun|olsun)$')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def _one(text, limit=160):
    return ' '.join(str(text or '').split()).strip(' *')[:limit]


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS kapak_adaylari(
        run TEXT NOT NULL, round INTEGER NOT NULL, work TEXT NOT NULL, no INTEGER NOT NULL, label TEXT NOT NULL,
        asset TEXT NOT NULL, reason TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(run, round, no));
      CREATE TABLE IF NOT EXISTS kapak_secimi(
        work TEXT PRIMARY KEY, run TEXT NOT NULL, round INTEGER NOT NULL, no INTEGER NOT NULL, label TEXT NOT NULL,
        asset TEXT NOT NULL, state TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS kapak_uygulama(
        publication TEXT PRIMARY KEY, work TEXT NOT NULL, asset TEXT NOT NULL, state TEXT NOT NULL,
        note TEXT NOT NULL, updated TEXT NOT NULL);
    """)


# ------------------------------------------------------------------ istem ve teslim

def images(db, work, limit=12):
    """Kapak olabilecek görseller: eserin JPEG/PNG dosyaları (≤ 2 MB), yeni → eski."""
    if not work:
        return []
    rows = db.execute('SELECT id,name,size FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 60',
                      (work,)).fetchall()
    return [{'id': r['id'], 'name': r['name']} for r in rows
            if str(r['name']).lower().endswith(IMAGES) and 0 < int(r['size'] or 0) <= LIMIT][:limit]


def prompt_part(db, work, room):
    if room not in ROOMS:
        return {}
    return {'kapak_adaylari': {'kural': RULE, 'gorseller': [i['name'] for i in images(db, work)]}}


def split(text):
    """Teslimden KAPAK satırları → (satırsız metin, [ham satır])."""
    found, keep = [], []
    for line in str(text or '').split('\n'):
        hit = _LINE.match(line)
        if hit:
            if len(found) < MAX * 2:
                found.append(hit.group(1).strip())
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def _resolve(raw, pool):
    """Ham aday → (etiket, varlık kimliği|'', neden)."""
    parts = _SEP.split(raw, maxsplit=1)
    head, reason = parts[0].strip(' "“”\'`*'), (parts[1] if len(parts) > 1 else '')
    made = _MAKE.match(raw)
    if made:
        return 'Üretilecek kare: ' + _one(raw[made.end():], 140), '', ''
    low = _fold(head)
    for item in pool:
        if _fold(item['name']) == low:
            return item['name'], item['id'], _one(reason)
    for item in pool:
        stem = _fold(item['name']).rsplit('.', 1)[0]
        if len(stem) >= 3 and stem in low:
            return item['name'], item['id'], _one(reason)
    return '', '', ''


def save(db, run, round_no, work, raws):
    """Adayları kaydeder (aynı tur yeniden yazılır). Listede olmayan dosya adı aday sayılmaz. Döner: aday sayısı."""
    initialize(db)
    pool = images(db, work, 60)
    out, seen = [], set()
    for raw in raws:
        label, asset, reason = _resolve(raw, pool)
        if not label or label in seen:
            continue
        seen.add(label)
        out.append((label, asset, reason))
        if len(out) >= MAX:
            break
    db.execute('DELETE FROM kapak_adaylari WHERE run=? AND round=?', (run, int(round_no or 1)))
    now = studio.stamp()
    for no, (label, asset, reason) in enumerate(out, 1):
        db.execute('INSERT INTO kapak_adaylari VALUES(?,?,?,?,?,?,?,?)',
                   (run, int(round_no or 1), work, no, label, asset, reason, now))
    return len(out)


def candidates(db, run, round_no):
    if not _has(db, 'kapak_adaylari'):
        return []
    return [dict(r) for r in db.execute('SELECT * FROM kapak_adaylari WHERE run=? AND round=? ORDER BY no',
                                        (run, int(round_no or 1)))]


# ------------------------------------------------------------------ soru ve cevap

def offer_text(cands):
    if not cands:
        return ''
    items = '; '.join(f"{c['no']}) {c['label']}" + (f" — {c['reason'].rstrip('.')}" if c['reason'] else '')
                      for c in cands)
    if len(cands) == 1:
        return f'Kapak için tek aday çıktı: {items}. Bu olsun mu?'
    return f'Kapak için {len(cands)} aday hazırladım; son seçim senin: {items}. Hangisi olsun?'


def _key(run, round_no):
    return f'kapak:{run}:{int(round_no or 1)}'


KIND = 'cover_choice'  # meczup_ihtiyac kaydı: soru sohbete, Bugün'e ve telefon Onay'a düşer (M18 / M21-b gibi)


def ask(db, run, round_no):
    """Sonuçtan sonra Meczup'un kapak sorusu (tur başına bir kez, 0 token). Döner: soruldu mu."""
    import chain_keeper
    import chain_voice
    import meczup_ihtiyac
    cands = candidates(db, run, round_no)
    if not cands or chosen_for_run(db, run):
        return False
    meczup_ihtiyac.initialize(db)
    round_no = int(round_no or 1)
    if db.execute('SELECT 1 FROM run_needs WHERE kind=? AND run=? AND position=?', (KIND, run, round_no)).fetchone():
        return False
    db.execute("UPDATE run_needs SET state='replaced',updated=? WHERE kind=? AND run=? AND state='waiting'",
               (studio.stamp(), KIND, run))
    conversation = chain_keeper.conversation_of(db, run) or 'meczup'
    need, now = studio.identifier(), studio.stamp()
    text = offer_text(cands)
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,room,agent,text,conversation,state,created,updated) "
               "VALUES(?,?,?,?,?,'social','',?,?,'waiting',?,?)",
               (need, KIND, run, cands[0]['work'], round_no, text, conversation, now, now))
    notice = chain_voice.say(db, conversation, _key(run, round_no), text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return bool(notice)


def chosen(db, work):
    if not _has(db, 'kapak_secimi'):
        return None
    row = db.execute('SELECT * FROM kapak_secimi WHERE work=?', (work,)).fetchone()
    return dict(row) if row else None


def chosen_for_run(db, run):
    return bool(_has(db, 'kapak_secimi') and db.execute('SELECT 1 FROM kapak_secimi WHERE run=?', (run,)).fetchone())


def live(db, need):
    if need['state'] != 'waiting' or chosen_for_run(db, need['run']):
        return False
    return bool(candidates(db, need['run'], need['position']))


def explicit(text):
    """Soru sohbetin son sözü değilken de bu kayda cevap mı (meczup_ihtiyac.reply): "kapak" sözü geçiyor ya da
    mesaj yalnız bir sıra ("2", "ikincisi", "sonuncusu")."""
    plain = ' '.join(re.sub(r'[^\w\s]', ' ', _fold(text)).split())
    if 'kapak' in plain:
        return True
    words = plain.split()
    forms = {f for _, group in _ORD for f in group} | set(_LAST)
    return 0 < len(words) <= 2 and all(w in forms or w in ('olsun', 'bu') for w in words) and any(
        w in forms for w in words)


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, KIND)).fetchone()
    if not need or not live(db, dict(need)):
        raise ValueError('Bu kapak sorusu artık cevap beklemiyor.')
    return dict(need)


def pick(cands, message, *, last=False):
    """Mesajdan seçilen aday (sözlük) ya da None. ``last``: kapak sorusu sohbetin son sözü."""
    text = _fold(message)
    if not text or text.endswith('?') or len(text) > 300 or _NEG.search(text):
        return None
    plain = ' '.join(re.sub(r'[^\w\s]', ' ', text).split())
    words = plain.split()
    named = 'kapak' in plain
    for c in cands:  # dosya adı her zaman
        stem = _fold(c['label']).rsplit('.', 1)[0]
        if c['asset'] and len(stem) >= 3 and stem in text:
            return c
    if not (named or last) or (len(words) > 6 and not named):
        return None
    by_no = {str(c['no']): c for c in cands}
    for no, forms in _ORD:
        if no in by_no and any(w in forms for w in words):
            return by_no[no]
    if any(w in _LAST for w in words):
        return cands[-1]
    if len(cands) == 1 and _YES.search(plain):
        return cands[0]
    return None


def choose(db, work, run, round_no, cand):
    initialize(db)
    state = 'secildi' if cand['asset'] else 'bekliyor'
    db.execute('INSERT INTO kapak_secimi VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(work) DO UPDATE SET run=excluded.run,'
               'round=excluded.round,no=excluded.no,label=excluded.label,asset=excluded.asset,state=excluded.state,'
               'updated=excluded.updated',
               (work, run, int(round_no or 1), int(cand['no']), cand['label'], cand['asset'], state, studio.stamp()))
    if _has(db, 'kapak_uygulama'):  # yeni seçim: bu eserin videolarına yeniden takılabilir
        db.execute("DELETE FROM kapak_uygulama WHERE work=? AND state!='tamam'", (work,))
    return state


def _choose_line(cand, state):
    if state == 'bekliyor':
        return (f"Kapak {cand['no']} olsun: {cand['label']}. Bu kare henüz yok; esere ilk gelen yatay görseli kapak "
                f"yaparım.")
    return f"Kapak {cand['no']} oldu: {cand['label']}."


def reply(database, need_id, text, *, via='sohbet', youtube=None, root=None):
    """Sahibin cevabı (sohbet, Bugün ya da telefon): aday seçilir; video yüklendiyse kapak hemen takılır."""
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        cands = candidates(db, need['run'], need['position'])
        cand = pick(cands, text, last=True)
        if not cand:
            if _NEG.search(_fold(text)) or not explicit(text):
                return None  # kapağa değil sonuca cevap ("teşekkürler", "paylaş", "beğenmedim, değiştir") → akar
            return ('Hangisi olsun: ' + ', '.join(str(c['no']) for c in cands[:-1]) + f" ya da {cands[-1]['no']}?"
                    if len(cands) > 1 else 'Bu kapak olsun mu?')
        state = choose(db, need['work'], need['run'], need['position'], cand)
        meczup_ihtiyac._finish(db, need, 'answered', f"{cand['no']}: {cand['label']} ({via})")
        line = _choose_line(cand, state)
    return line + _apply_now(database, need['work'], youtube, root)


def decline(database, need_id, *, via='sohbet'):
    """"Sen seç / gerek yok": Meczup'un ilk adayı kapak olur (seçim sahibin sözüyle Meczup'a bırakıldı)."""
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        cands = candidates(db, need['run'], need['position'])
        cand = next((c for c in cands if c['asset']), cands[0])
        state = choose(db, need['work'], need['run'], need['position'], cand)
        meczup_ihtiyac._finish(db, need, 'declined', f"Meczup seçti: {cand['no']} ({via})")
        line = _choose_line(cand, state)
    return 'Tamam, ben seçtim. ' + line


def _apply_now(database, work, youtube, root):
    if youtube is None or root is None:
        return ''
    try:
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            lines = apply(db, root, youtube, work)
    except Exception:
        return ''
    return (' ' + ' '.join(lines)) if lines else ''


def on_image(db, work, asset, name):
    """Seçilen kapak "üretilecek" kareyse esere gelen ilk uygun görsel kapak olur. Döner: kapak oldu mu."""
    sec = chosen(db, work)
    if not sec or sec['state'] != 'bekliyor' or not str(name).lower().endswith(IMAGES):
        return False
    row = db.execute('SELECT size FROM assets WHERE id=? AND work=? AND url IS NULL', (asset, work)).fetchone()
    if not row or not 0 < int(row['size'] or 0) <= LIMIT:
        return False
    db.execute("UPDATE kapak_secimi SET asset=?,label=?,state='secildi',updated=? WHERE work=?",
               (asset, str(name)[:160], studio.stamp(), work))
    return True


# ------------------------------------------------------------------ YouTube'a takma

def due(db, work=None):
    """Kapağı takılacak yüklenmiş YouTube videoları: [(seçim, yayın)]."""
    if not _has(db, 'kapak_secimi') or not _has(db, 'publication'):
        return []
    initialize(db)
    out = []
    rows = db.execute("SELECT * FROM kapak_secimi WHERE state IN ('secildi','uygulandi') AND asset!=''"
                      + (' AND work=?' if work else ''), (work,) if work else ()).fetchall()
    for sec in rows:
        for pub in db.execute("SELECT id,work,account,result FROM publication WHERE work=? AND mode='youtube_private' "
                              "AND status IN ('Özel video yüklendi','Yayımlandı') AND id NOT IN "
                              "(SELECT publication FROM kapak_uygulama)", (sec['work'],)).fetchall():
            out.append((dict(sec), dict(pub)))
    return out


def apply(db, root, youtube, work=None, only=None):
    """Seçilen kapağı yüklenmiş videolara takar (YouTube API birimi; para yok). Döner: [tek satır]."""
    import project_center
    import youtube_test
    lines = []
    for sec, pub in due(db, work):
        if only and pub['id'] != only:
            continue
        note, state = '', 'tamam'
        try:
            video = youtube_test.video_id(pub['result'] or '')
            rec = project_center.asset(db, root, sec['work'], sec['asset'], LIMIT)
            mime = 'image/png' if rec['name'].lower().endswith('.png') else 'image/jpeg'
            youtube.set_thumbnail(pub['account'], video, (root / rec['id']).read_bytes(), mime)
            note = f"Kapak takıldı: {sec['label']}"
        except Exception as exc:  # dış servis/dosya hatası yayını bozmaz; tek satır kalır
            state, note = 'hata', 'Kapak takılamadı: ' + _one(str(exc), 200)
        db.execute('INSERT OR REPLACE INTO kapak_uygulama VALUES(?,?,?,?,?,?)',
                   (pub['id'], sec['work'], sec['asset'], state, note, studio.stamp()))
        if state == 'tamam':
            db.execute("UPDATE kapak_secimi SET state='uygulandi',updated=? WHERE work=?", (studio.stamp(), sec['work']))
        try:
            import company_ops
            company_ops.event(db, sec['work'], pub['id'], 'YouTube kapak (seçilen aday)', note)
        except Exception:
            pass
        lines.append(note)
    return lines


def share_note(db, work, platforms):
    """"Paylaş" cevabına ek: kapak seçimi bekleniyorsa tek cümle."""
    if platforms and 'YouTube' not in platforms:
        return ''
    if chosen(db, work):
        return ''
    if not _has(db, 'kapak_adaylari') or not db.execute('SELECT 1 FROM kapak_adaylari WHERE work=?', (work,)).fetchone():
        return ''
    return ' Kapak için seçimini bekliyorum; seçince videoya ben takarım.'


def status(db, work):
    sec = chosen(db, work)
    rows = [dict(r) for r in db.execute('SELECT * FROM kapak_uygulama WHERE work=? ORDER BY updated DESC LIMIT 6',
                                        (work,))] if _has(db, 'kapak_uygulama') else []
    return {'secim': sec, 'uygulama': rows}
