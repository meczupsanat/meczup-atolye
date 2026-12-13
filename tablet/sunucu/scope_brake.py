"""S21 — Kapsam freni: "Sonraki tur" kutusu (0 token, otomatik, geri alınabilir).

Kullanıcı kararı (3 Aralık 2026): Meczup ve odaların Atölye'nin kendisine dair yeni
özellik önerileri doğrudan "Sonraki tur" kutusuna düşer; son hal listesi (S1–S24)
yalnız kullanıcı kararıyla değişir.

* Yakalama yereldir: Meczup sohbet yanıtları, oda sohbetleri ve oda teslim notları
  cümle cümle taranır. Bir cümle hem Atölye'nin kendisini (uygulama, panel, otomasyon,
  özellik…) hem bir öneri kipini (eklensin, eklenebilir, olmalı…) taşıyorsa ya da
  modelin "Sonraki tur önerisi:" işaretiyle başlıyorsa kutuya düşer. Eserle ilgili
  yaratıcı öneriler ("bu şarkıya piyano eklenebilir") yakalanmaz.
* Aynı öneri tekrar gelirse yeni satır açılmaz; sayaç artar.
* Hiçbir öneri iş, görev ya da kod değişikliği başlatmaz. Sahip bir öneriyi
  "Son hal için önerildi" diye işaretleyebilir; bu yalnız karar kaydıdır, belge ve
  son hal listesi GitHub'da sahibin onayıyla güncellenir. Her karar tek dokunuşla
  geri alınır.
"""
import hashlib
import re

import work_context
import workspace_tools as studio

MARKER = 'Sonraki tur önerisi:'
STATES = ('new', 'kept', 'promoted', 'dismissed')
STATE_LABELS = {'new': 'Yeni', 'kept': 'Sonraki turda', 'promoted': 'Son hal için önerildi',
                'dismissed': 'Kapatıldı'}
# Katlanmış (aksansız, küçük harf) metinde aranır.
APP_WORDS = re.compile(
    r'\b(atolye\w*|uygulama\w*|arayuz\w*|panel\w*|dugme\w*|buton\w*|modul\w*|otomasyon\w*|'
    r'entegrasyon\w*|ozellik\w*|sekme\w*|kisayol\w*)')
SUGGEST_WORDS = re.compile(
    r'(eklen(ebilir|sin|meli|ecek)|ekleyebilir|eklemek|ekleyelim|olsa (iyi|guzel|faydali)|'
    r'gelistiril(ebilir|meli|sin)|kurulabilir|baglanabilir|entegre edil|'
    r'yeni (bir )?ozellik|ozellik (onerisi|eklen)|onerim\b|oneriyorum|tavsiye ederim)')
SENTENCE = re.compile(r'(?<=[.!?…])\s+|\n+')


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS next_round_ideas(
        id TEXT PRIMARY KEY,
        fingerprint TEXT NOT NULL UNIQUE,
        text TEXT NOT NULL,
        source TEXT NOT NULL,
        work TEXT NOT NULL DEFAULT '',
        room TEXT NOT NULL DEFAULT '',
        agent TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL DEFAULT 'new',
        seen INTEGER NOT NULL DEFAULT 1,
        created TEXT NOT NULL,
        last_seen TEXT NOT NULL,
        decided TEXT NOT NULL DEFAULT '',
        previous_state TEXT NOT NULL DEFAULT ''
      );
      CREATE INDEX IF NOT EXISTS next_round_ideas_state ON next_round_ideas(state, last_seen);
    ''')


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='next_round_ideas'").fetchone())


def _fold(text):
    return work_context.folded(text or '')


def ideas_in(text):
    """Metinden Atölye'ye dair özellik önerisi cümlelerini çıkarır (0 token)."""
    found = []
    for raw in SENTENCE.split(str(text or '')):
        sentence = raw.strip(' -•*\t')
        if len(sentence) < 12:
            continue
        if sentence.casefold().startswith(MARKER.casefold()):
            idea = sentence[len(MARKER):].strip()
            if idea:
                found.append(idea)
            continue
        folded = _fold(sentence)
        if APP_WORDS.search(folded) and SUGGEST_WORDS.search(folded):
            found.append(sentence)
    return [s[:400] for s in dict.fromkeys(found)]


def _fingerprint(idea):
    words = re.findall(r'[a-z0-9]{3,}', _fold(idea))
    return hashlib.sha256(' '.join(words[:24]).encode()).hexdigest()[:32]


def capture(db, text, *, source, work='', room='', agent=''):
    """Yanıt/teslim kaydedildikten sonra çağrılır; hiçbir zaman işi durdurmaz."""
    if not _ready(db):
        return []
    added = []
    try:
        for idea in ideas_in(text):
            fp = _fingerprint(idea)
            now = studio.stamp()
            row = db.execute('SELECT id FROM next_round_ideas WHERE fingerprint=?', (fp,)).fetchone()
            if row:
                db.execute('UPDATE next_round_ideas SET seen=seen+1, last_seen=? WHERE id=?', (now, row['id']))
                continue
            identity = studio.identifier()
            db.execute('INSERT INTO next_round_ideas(id,fingerprint,text,source,work,room,agent,state,seen,created,last_seen) '
                       'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                       (identity, fp, idea, str(source)[:60], work or '', room or '', agent or '', 'new', 1, now, now))
            added.append(identity)
    except Exception:
        return added
    return added


def capture_answers(db, answers, *, source, work='', room=''):
    for item in answers or []:
        if isinstance(item, dict):
            capture(db, item.get('text', ''), source=source, work=work, room=room, agent=item.get('agent', ''))


def listing(db, state=''):
    if not _ready(db):
        return {'items': [], 'counts': {}, 'labels': STATE_LABELS}
    sql = ('SELECT i.*, COALESCE(w.title, "") AS work_title FROM next_round_ideas i '
           'LEFT JOIN works w ON w.id=i.work')
    args = ()
    if state in STATES:
        sql += ' WHERE i.state=?'
        args = (state,)
    sql += " ORDER BY CASE i.state WHEN 'new' THEN 0 WHEN 'promoted' THEN 1 WHEN 'kept' THEN 2 ELSE 3 END, i.last_seen DESC LIMIT 200"
    items = [dict(r) for r in db.execute(sql, args)]
    counts = {s: 0 for s in STATES}
    for r in db.execute('SELECT state, COUNT(*) FROM next_round_ideas GROUP BY state'):
        counts[r[0]] = r[1]
    for item in items:
        item['state_label'] = STATE_LABELS.get(item['state'], item['state'])
    return {'items': items, 'counts': counts, 'labels': STATE_LABELS,
            'note': 'Son hal listesi yalnız senin kararınla değişir; buradaki öneriler iş başlatmaz.'}


def decide(db, data):
    identity = studio.field(data, 'id', 32)
    action = studio.field(data, 'action', 16)
    row = db.execute('SELECT state, previous_state FROM next_round_ideas WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Öneri bulunamadı.')
    if action == 'undo':
        target = row['previous_state'] or 'new'
        db.execute("UPDATE next_round_ideas SET state=?, previous_state='', decided=? WHERE id=?",
                   (target, studio.stamp(), identity))
        return {'id': identity, 'state': target}
    target = {'keep': 'kept', 'promote': 'promoted', 'dismiss': 'dismissed'}.get(action)
    if not target:
        raise ValueError('Geçerli bir öneri kararı seç.')
    db.execute('UPDATE next_round_ideas SET state=?, previous_state=?, decided=? WHERE id=?',
               (target, row['state'], studio.stamp(), identity))
    return {'id': identity, 'state': target}


def add_manual(db, data):
    """Sahibin kendi notu da aynı kutuya düşer (kaynak: Sen)."""
    text = studio.field(data, 'text', 400)
    fp = _fingerprint(text)
    if db.execute('SELECT 1 FROM next_round_ideas WHERE fingerprint=?', (fp,)).fetchone():
        raise ValueError('Bu öneri kutuda zaten var.')
    now = studio.stamp()
    identity = studio.identifier()
    db.execute('INSERT INTO next_round_ideas(id,fingerprint,text,source,state,seen,created,last_seen) '
               'VALUES(?,?,?,?,?,?,?,?)', (identity, fp, text, 'Sen', 'kept', 1, now, now))
    return {'id': identity, 'state': 'kept'}


def markdown(db):
    """GitHub'daki SON_HAL.md "Sonraki tur" bölümüne yapıştırmak için (sahip onayıyla)."""
    data = listing(db)
    lines = ['## Sonraki tur — Atölye kutusu (' + studio.stamp()[:10] + ')', '']
    for state in ('promoted', 'kept', 'new'):
        rows = [i for i in data['items'] if i['state'] == state]
        if not rows:
            continue
        lines.append('### ' + STATE_LABELS[state])
        for i in rows:
            origin = ' · '.join(x for x in (i['source'], i['room'], i['agent'], i['work_title']) if x)
            lines.append(f"- {i['text']} _({origin}; {i['seen']} kez)_")
        lines.append('')
    return {'markdown': '\n'.join(lines).strip() + '\n'}


def plain(db):
    """Yol haritası 6: "Listeyi kopyala" için işaretlemesiz düz metin (GitHub'a yapıştırma için markdown() kalır)."""
    import room_files
    data = listing(db)
    lines = ['Sonraki tur · Atölye kutusu (' + studio.stamp()[:10] + ')', '']
    for state in ('promoted', 'kept', 'new'):
        rows = [i for i in data['items'] if i['state'] == state]
        if not rows:
            continue
        lines.append(STATE_LABELS[state])
        for i in rows:
            origin = ' · '.join(x for x in (i['source'], room_files.ROOM_NAMES.get(i['room'], i['room']), i['agent'], i['work_title']) if x)
            lines.append(f"• {i['text']} ({origin}; {i['seen']} kez)")
        lines.append('')
    return {'text': '\n'.join(lines).strip() + '\n'}
