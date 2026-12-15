"""GEL-008: durable, bounded room handoff receipts for every completed agent step.

A room receipt is an automated evidence pre-check, never an independent AI
review or certification of a real artistic asset. Owner approval remains separate.
"""
import hashlib
import json

import workspace_tools as studio


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS task_room_receipts (
        task TEXT NOT NULL,
        position INTEGER NOT NULL,
        room TEXT NOT NULL,
        agent TEXT NOT NULL,
        route TEXT NOT NULL,
        source_digest TEXT NOT NULL,
        state TEXT NOT NULL,
        checks TEXT NOT NULL,
        created TEXT NOT NULL,
        inherited_from TEXT,
        PRIMARY KEY(task, position)
      );
      CREATE TABLE IF NOT EXISTS task_room_ai_reviews (
        task TEXT NOT NULL, position INTEGER NOT NULL,
        room TEXT NOT NULL, agent TEXT NOT NULL, model TEXT NOT NULL,
        source_digest TEXT NOT NULL, review TEXT NOT NULL,
        created TEXT NOT NULL, inherited_from TEXT,
        PRIMARY KEY(task,position)
      );
    """)


def evaluate(task, room, agent, route, note):
    if not isinstance(note, str) or not note.strip():
        raise ValueError('Boş ajan sonucu oda raporu olarak kaydedilemez.')
    if route not in ('meczup', 'room', 'agent') or room not in studio.ROOMS:
        raise ValueError('Oda tesliminin görev yolu geçersiz.')
    if agent not in studio.ROOMS[room]:
        raise ValueError('Oda teslimindeki ajan, o odanın üyesi değil.')
    checks = [
        {'key': 'content', 'label': 'Ajan sonucu mevcut', 'ok': True},
        {'key': 'scope', 'label': 'Oda ve ajan üyeliği eşleşiyor', 'ok': True},
        {'key': 'real_asset', 'label': 'Gerçek eser/dosya doğrulaması yapılmadı', 'ok': False},
        {'key': 'owner', 'label': 'Kullanıcı kabulü bekleniyor', 'ok': False},
    ]
    if task['mode'] == 'demo':
        checks.append({'key':'demo','label':'Örnek yanıt, gerçek uzman üretimi değil', 'ok':False})
    return checks


def save(db, task, position, room, agent, route, note):
    checks = evaluate(task,room,agent,route,note)
    digest = hashlib.sha256(note.encode('utf-8')).hexdigest()
    existing = db.execute(
      'SELECT source_digest FROM task_room_receipts WHERE task=? AND position=?',
      (task['id'],position)).fetchone()
    if existing:
        if existing['source_digest'] != digest:
            raise ValueError('Kaydedilmiş oda teslimi sessizce değiştirilemez.')
        return False
    db.execute('INSERT INTO task_room_receipts VALUES(?,?,?,?,?,?,?,?,?,?)',
        (task['id'],position,room,agent,route,digest,'owner_review_required',
         json.dumps(checks,ensure_ascii=False),studio.stamp(),None))
    return True


def inherit(db, new_task, old_task):
    """Copy already completed steps without claiming they were independently rerun."""
    rows = db.execute(
      'SELECT * FROM task_room_receipts WHERE task=? ORDER BY position',(old_task,)).fetchall()
    for r in rows:
        db.execute('INSERT OR IGNORE INTO task_room_receipts VALUES(?,?,?,?,?,?,?,?,?,?)',
          (new_task,r['position'],r['room'],r['agent'],r['route'],r['source_digest'],
           'owner_review_required',r['checks'],studio.stamp(),old_task))


def listing(db, task_id):
    results = studio.rows(db.execute(
        'SELECT * FROM task_room_receipts WHERE task=? ORDER BY position',(task_id,)))
    for entry in results:
        entry['checks'] = json.loads(entry['checks'])
    return results


def summary(receipts):
    return ('\\nOda ön kontrol kayıtları (otomatik, bağımsız eser denetimi DEĞİL):\\n'
       + '\\n'.join(item['room']+' / '+item['agent']
          +' · kullanıcı kabulü bekliyor; gerçek dosya incelenmedi.'
          for item in receipts)
       + '\\nBu kayıtlar sonuçların gerçekten üretilmiş veya sanatsal açıdan onaylanmış'
         ' olduğunu kanıtlamaz. Kullanıcı kararı zorunludur.')


def ai_review(db, task_id, position):
    row = db.execute('SELECT * FROM task_room_ai_reviews WHERE task=? AND position=?',
                     (task_id,position)).fetchone()
    return dict(row) if row else None


def save_ai_review(db, task, position, room, agent, model, note, review):
    if task['mode'] != 'gemini' or not isinstance(review,str) or not review.strip():
        raise ValueError('Gerçek oda modeli denetim sonucu boş veya görev modeli uygun değil.')
    digest = hashlib.sha256(note.encode('utf-8')).hexdigest()
    receipt = db.execute('SELECT source_digest FROM task_room_receipts WHERE task=? AND position=?',
                        (task['id'],position)).fetchone()
    if not receipt or receipt['source_digest'] != digest:
        raise ValueError('Oda denetimi ile ajan tesliminin kaynak özeti uyuşmuyor.')
    old = ai_review(db,task['id'],position)
    if old:
        if old['source_digest'] != digest or old['model'] != model:
            raise ValueError('Oda yapay zekâ denetimi farklı modele/kaynağa bağlanamaz.')
        return False
    db.execute('INSERT INTO task_room_ai_reviews VALUES(?,?,?,?,?,?,?,?,?)',
      (task['id'],position,room,agent,model,digest,review[:12000],studio.stamp(),None))
    return True


def ai_listing(db,task_id):
    return studio.rows(db.execute('SELECT * FROM task_room_ai_reviews WHERE task=? ORDER BY position',
                                  (task_id,)))


def inherit_ai(db, new_task, old_task):
    for row in db.execute('SELECT * FROM task_room_ai_reviews WHERE task=?',(old_task,)).fetchall():
        db.execute('INSERT OR IGNORE INTO task_room_ai_reviews VALUES(?,?,?,?,?,?,?,?,?)',
          (new_task,row['position'],row['room'],row['agent'],row['model'],row['source_digest'],
           row['review'],studio.stamp(),old_task))
