"""Atölye fırsat arşivi."""
import sqlite3
from datetime import date

import workspace_tools as studio


PRIORITIES = ('', 'acil', 'incelemeye_deger', 'bekle')
ALERT_DAYS = (7, 3, 1, 0)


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


def list_items(db):
    items = studio.rows(db.execute("""
        SELECT * FROM opportunities ORDER BY archived,
          CASE priority WHEN 'acil' THEN 0 WHEN 'incelemeye_deger' THEN 1 WHEN 'bekle' THEN 2 ELSE 3 END,
          due='', due, checked DESC LIMIT 100
    """))
    for item in items:
        item['tasks'] = studio.rows(db.execute(
            'SELECT work,job,campaign FROM opportunity_campaigns WHERE opportunity=?', (item['id'],)))
    return items


def upcoming_alerts(db, today_iso):
    """Return active opportunities whose deadline is exactly 7, 3, 1, or 0 days away."""
    today = date.fromisoformat(str(today_iso)[:10])
    alerts = []
    for row in db.execute("SELECT * FROM opportunities WHERE archived=0 AND due!=''"):
        try:
            days_left = (date.fromisoformat(row['due']) - today).days
        except ValueError:
            continue
        if days_left in ALERT_DAYS:
            alerts.append({**dict(row), 'days_left': days_left})
    return alerts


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
