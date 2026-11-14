"""Persist one user-approved model action across transport retries and restarts."""
import hashlib
import json
import re

import workspace_tools as studio


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS paid_requests (
        id TEXT PRIMARY KEY, purpose TEXT NOT NULL, fingerprint TEXT NOT NULL,
        state TEXT NOT NULL, result TEXT, error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL
    )""")
    db.execute("""UPDATE paid_requests SET state='Belirsiz',
        error='Sunucu istek sırasında kapandı. Sonucu kontrol et; istek otomatik tekrarlanmadı.'
        WHERE state='Çalışıyor'""")


def begin(db, data, purpose):
    identity = studio.field(data, 'request_id', 32)
    if not re.fullmatch(r'[0-9a-f]{32}', identity):
        raise ValueError('Yeni bir istek önizlemesi aç.')
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    row = db.execute('SELECT * FROM paid_requests WHERE id=?', (identity,)).fetchone()
    if row:
        if (row['purpose'], row['fingerprint']) != (purpose, fingerprint):
            raise ValueError('İstek kimliği farklı içerikle kullanılamaz. Yeniden önizle.')
        if row['state'] == 'Tamamlandı':
            return json.loads(row['result'])
        raise RuntimeError('Bu istek ' + row['state'].lower() + '. Yeni ücretli işlem başlatılmadı. ' + row['error'])
    db.execute("INSERT INTO paid_requests VALUES (?,?,?,'Çalışıyor',NULL,'',?)",
               (identity, purpose, fingerprint, studio.stamp()))
    return None


def finish(db, identity, result):
    db.execute("UPDATE paid_requests SET state='Tamamlandı',result=?,error='' WHERE id=?",
               (json.dumps(result, ensure_ascii=False), identity))


def run(database, data, purpose, action):
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        saved = begin(db, data, purpose)
    if saved is not None:
        return saved
    try:
        result = action()
        with database() as db:
            finish(db, data['request_id'], result)
        return result
    except Exception as exc:
        with database() as db:
            db.execute("UPDATE paid_requests SET state='Belirsiz',error=? WHERE id=?",
                       (str(exc)[:500], data['request_id']))
        raise
