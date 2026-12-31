"""Atölye fırsat arşivi."""
import re
import sqlite3
from datetime import date, datetime, timezone

import vade
import workspace_tools as studio


PRIORITIES = ('', 'acil', 'incelemeye_deger', 'bekle')
ALERT_DAYS = (7, 3, 1, 0)
OTOMATIK = 'Otomatik'  # taramanın yakaladığı kaydın ``signal_scope`` başı


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS opportunities (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL, due TEXT NOT NULL,
            note TEXT NOT NULL, checked TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
            UNIQUE(title, url)
        )
    """)
    columns = {row[1] for row in db.execute('PRAGMA table_info(opportunities)')}
    for name in (
        'source_date', 'work', 'room', 'reason', 'proposed', 'signal_scope',
        'priority', 'ai_policy', 'fee', 'publication_requirement',
        'rights_review_status', 'eligibility_unknowns',
    ):
        if name not in columns:
            db.execute(f"ALTER TABLE opportunities ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")
    db.execute('CREATE TABLE IF NOT EXISTS firsat_haberi(firsat TEXT NOT NULL, due TEXT NOT NULL, esik INTEGER NOT NULL, created TEXT NOT NULL, '
               'PRIMARY KEY(firsat,due,esik))')
    for row in db.execute("SELECT id,title,note FROM opportunities WHERE due='' AND archived=0 AND signal_scope LIKE ?", (OTOMATIK + '%',)).fetchall():
        due = son_gun(f"{row['title']}. {row['note']}")  # önceden yakalanmış çağrılar
        if due:
            db.execute('UPDATE opportunities SET due=? WHERE id=?', (due, row['id']))


def list_items(db):
    items = studio.rows(db.execute("""
        SELECT * FROM opportunities ORDER BY archived, (due!='' AND due<?),
          CASE priority WHEN 'acil' THEN 0 WHEN 'incelemeye_deger' THEN 1 WHEN 'bekle' THEN 2 ELSE 3 END,
          due='', due, checked DESC LIMIT 100
    """, (vade.today().isoformat(),)))
    for item in items:
        item['tasks'] = studio.rows(db.execute(
            'SELECT work,job,campaign FROM opportunity_campaigns WHERE opportunity=?', (item['id'],)))
    return items


_SON = r'son\s+(?:başvuru|katılım|teslim|tarih|gün)\w*'
_TARIH = re.compile(r'\b(?:20\d\d-\d\d-\d\d|\d{1,2}[./]\d{1,2}[./]20\d\d|\d{1,2}\s+(?:' + '|'.join(vade.MONTHS) + r')(?:\s+20\d\d)?)', re.I)


def son_gun(text, now=None):
    """Haberde açıkça yazan son başvuru günü ("son başvuru 5 Ocak", "15 Ocak'a kadar") → 'YYYY-AA-GG' ya da ''. Geçmişse ya da iki ayrı tarih
    varsa tahmin edilmez."""
    low, found = vade._lower(text), set()
    for m in _TARIH.finditer(low):
        before, after = low[max(0, m.start() - 45):m.start()], low[m.end():m.end() + 30]
        if re.search(_SON + r'[^.;!?\n]*$', before) or re.match(r"['’]?\w{0,3}(?:\s+\w+(?:ne|na))?\s+(?:kadar|dek|değin)\b", after):
            when = vade._date(m.group(0), now)
            if when:
                found.add(when)
    one = found.pop() if len(found) == 1 else None
    return one.isoformat() if one and one >= vade.today(now) else ''


def _acik(db, now):
    today, out = vade.today(now), []
    for row in db.execute("SELECT * FROM opportunities WHERE archived=0 AND due!='' ORDER BY due").fetchall():
        try:
            left = (date.fromisoformat(row['due']) - today).days
        except ValueError:
            continue
        if 0 <= left <= max(ALERT_DAYS):
            out.append((row, left))
    return out


def yaklasan(db, now=None):
    """Meczup isteminin ``yaklaşan_fırsatlar`` bölümü: hatırlattığının ne olduğunu bilsin."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='opportunities'").fetchone():
        return []
    return [{'ne': r['title'], 'son_başvuru': r['due'], 'neden': studio.clip(r['reason'], 160), 'koşullar': studio.clip(
        ' · '.join(p for p in (r['note'], r['fee'] and 'Ücret: ' + r['fee'], r['ai_policy'] and 'AI: ' + r['ai_policy']) if p), 260), 'adres': r['url']}
        for r, _ in _acik(db, now)[:5]]


def hatirlat(db, now=None):
    """ADR-065: son günü yaklaşanı Meczup sohbette söyler (0 token). Her eşikte bir kez; o gün kapalıysa açılınca. Gece söylenmez."""
    import chain_voice
    from oda_verisi import AYLAR
    if not 8 <= (now or datetime.now(timezone.utc)).astimezone(vade._istanbul()).hour < 22:
        return 0
    lines, marks = [], []
    for row, left in _acik(db, now):
        esik = min(d for d in ALERT_DAYS if d >= left)
        if db.execute('SELECT 1 FROM firsat_haberi WHERE firsat=? AND due=? AND esik<=?', (row['id'], row['due'], esik)).fetchone():
            continue
        due = date.fromisoformat(row['due'])
        when = 'bugün son gün' if not left else 'yarın son gün' if left == 1 else f'{left} gün kaldı'
        line = f"“{studio.clip(row['title'], 90)}” için son başvuru {due.day} {AYLAR[due.month - 1]}; {when}."
        lines.append(line + (' Başvurmadan önce tarihi kaynağından doğrula.' if row['signal_scope'].startswith(OTOMATIK) else ''))
        marks.append((row['id'], row['due'], esik, studio.stamp()))
    if lines:
        db.executemany('INSERT OR IGNORE INTO firsat_haberi VALUES(?,?,?,?)', marks)
        chain_voice.post(db, 'firsat:' + ','.join(f'{m[0]}:{m[1]}:{m[2]}' for m in marks), '\n'.join(lines) + '\nAyrıntısı Çalışma araçları → Fırsatlar’da.')
    return len(lines)


def change(db, data):
    action = data.get('action')
    if action == 'save':
        url = studio.https_link(data)
        if not url:
            raise ValueError('Fırsatın kaynak adresini gir.')
        due = studio.field(data, 'due', 10, False)
        checked = date.fromisoformat(studio.field(data, 'checked', 10)).isoformat()
        priority = studio.field(data, 'priority', 24, False)
        if priority not in PRIORITIES:
            raise ValueError('Fırsat önceliği acil, incelemeye_deger veya bekle olmalı.')
        try:
            db.execute('''
                INSERT INTO opportunities(id,title,url,due,note,checked) VALUES(?,?,?,?,?,?)
                ON CONFLICT(title,url) DO UPDATE SET due=excluded.due,note=excluded.note,
                  checked=excluded.checked,archived=0
            ''', (studio.identifier(), studio.field(data, 'title', 160), url,
                  date.fromisoformat(due).isoformat() if due else '', studio.field(data, 'note', 1600, False), checked))
        except sqlite3.IntegrityError:
            raise ValueError('Fırsat kaydı güncellenemedi.') from None
        work = studio.field(data, 'work', 32, False)
        room = studio.field(data, 'room', 40, False)
        if work:
            studio.work_row(db, work)
        if room and room not in studio.ROOMS:
            raise ValueError('Sorumlu odayı seç.')
        source_date = studio.field(data, 'source_date', 10, False)
        if source_date:
            source_date = date.fromisoformat(source_date).isoformat()
        db.execute(
            'UPDATE opportunities SET source_date=?,work=?,room=?,reason=?,proposed=?,signal_scope=?,'
            'priority=?,ai_policy=?,fee=?,publication_requirement=?,rights_review_status=?,eligibility_unknowns=? '
            'WHERE title=? AND url=?',
            (
                source_date, work, room, studio.field(data, 'reason', 700, False),
                studio.field(data, 'proposed', 700, False), studio.field(data, 'signal_scope', 500, False),
                priority, studio.field(data, 'ai_policy', 300, False),
                studio.field(data, 'fee', 120, False), studio.field(data, 'publication_requirement', 240, False),
                studio.field(data, 'rights_review_status', 240, False),
                studio.field(data, 'eligibility_unknowns', 400, False),
                studio.field(data, 'title', 160), url,
            ),
        )
    elif action in ('archive', 'restore'):
        if not db.execute('UPDATE opportunities SET archived=? WHERE id=?',
                          (int(action == 'archive'), studio.field(data, 'id', 32))).rowcount:
            raise ValueError('Fırsat kaydı bulunamadı.')
    else:
        raise ValueError('Fırsat işlemini seç.')
    return {'ok':True}
