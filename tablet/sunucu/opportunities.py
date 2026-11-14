"""Atölye fırsat arşivi."""
import sqlite3
from datetime import date

import workspace_tools as studio


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS opportunities (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL, due TEXT NOT NULL,
            note TEXT NOT NULL, checked TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
            UNIQUE(title, url)
        )
    """)


def list_items(db):
    return studio.rows(db.execute("""
        SELECT * FROM opportunities ORDER BY archived, due='', due, checked DESC LIMIT 100
    """))


def change(db, data):
    action = data.get('action')
    if action == 'save':
        url = studio.https_link(data)
        if not url:
            raise ValueError('Fırsatın kaynak adresini gir.')
        due = studio.field(data, 'due', 10, False)
        checked = date.fromisoformat(studio.field(data, 'checked', 10)).isoformat()
        try:
            db.execute('''
                INSERT INTO opportunities(id,title,url,due,note,checked) VALUES(?,?,?,?,?,?)
                ON CONFLICT(title,url) DO UPDATE SET due=excluded.due,note=excluded.note,
                  checked=excluded.checked,archived=0
            ''', (studio.identifier(), studio.field(data, 'title', 160), url,
                  date.fromisoformat(due).isoformat() if due else '', studio.field(data, 'note', 1600, False), checked))
        except sqlite3.IntegrityError:
            raise ValueError('Fırsat kaydı güncellenemedi.') from None
    elif action in ('archive', 'restore'):
        if not db.execute('UPDATE opportunities SET archived=? WHERE id=?',
                          (int(action == 'archive'), studio.field(data, 'id', 32))).rowcount:
            raise ValueError('Fırsat kaydı bulunamadı.')
    else:
        raise ValueError('Fırsat işlemini seç.')
    return {'ok':True}
