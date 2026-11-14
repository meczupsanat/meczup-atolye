"""Organize local files without changing their permanent asset IDs."""
import json
import re
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

import workspace_tools as studio


ROOM_NAMES = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri',
    'ledger': 'Muhasebe',
}
KINDS = ('Kaynaklar', 'Taslaklar', 'Teslimler', 'Yöntemler')


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS room_files (
            asset TEXT PRIMARY KEY, room TEXT NOT NULL, agent TEXT NOT NULL, kind TEXT NOT NULL
        )
    """)


def placement(db, data):
    _, room, agent = studio.scope(db, data)
    kind = studio.field(data, 'category', 24)
    if kind not in KINDS:
        raise ValueError('Dosya türünü seç.')
    return room, agent, kind


def folder(root, room, agent, kind):
    if (room not in ROOM_NAMES or agent and agent not in studio.ROOMS[room] or kind not in KINDS):
        raise ValueError('Oda, ajan veya dosya türü geçersiz.')
    return root.parent / 'Odalar' / ROOM_NAMES[room] / (agent or 'Oda ortak') / kind


def filename(root, identity, name, assigned):
    if not re.fullmatch(r'[0-9a-f]{32}', identity):
        raise ValueError('Geçersiz eser dosyası kimliği.')
    if not assigned:
        return root / identity
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(' .')[:110]
    if re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])', safe.split('.', 1)[0]):
        safe = '_' + safe
    return folder(root, *assigned) / identity / (safe or 'Dosya')


def materialize(root, identity, name, assigned):
    target = filename(root, identity, name, assigned)
    target.parent.mkdir(parents=True, exist_ok=True)
    # The original stays immutable at its asset ID for readers and ZIP snapshots.
    with (root / identity).open('rb') as original, NamedTemporaryFile(dir=target.parent, delete=False) as stage:
        temporary = Path(stage.name)
        try:
            shutil.copyfileobj(original, stage)
            stage.close()
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return target


def rebuild(db, root):
    for room, agents in studio.ROOMS.items():
        for agent in ('', *agents):
            for kind in KINDS:
                folder(root, room, agent, kind).mkdir(parents=True, exist_ok=True)
    for row in db.execute('SELECT a.id,a.name,f.room,f.agent,f.kind FROM room_files f JOIN assets a ON f.asset=a.id'):
        identity, name, *assigned = row
        target = filename(root, identity, name, assigned)
        if not target.is_file():
            materialize(root, identity, name, assigned)


def listing(db, work):
    return studio.rows(db.execute("""
        SELECT a.id,a.name,a.size,a.created,f.room,f.agent,f.kind
        FROM assets a LEFT JOIN room_files f ON a.id=f.asset
        WHERE a.work=? AND a.url IS NULL ORDER BY a.created DESC
    """, (work,)))


def organize(db, root, data):
    work = studio.field(data, 'work', 32)
    identity = studio.field(data, 'asset', 32)
    row = db.execute("""
        SELECT a.name,f.room,f.agent,f.kind FROM assets a LEFT JOIN room_files f ON f.asset=a.id
        WHERE a.work=? AND a.id=? AND a.url IS NULL
    """, (work, identity)).fetchone()
    if not row:
        raise ValueError('Bu esere ait yerel dosyayı seç.')
    assigned = placement(db, data)
    old = tuple(row)[1:]
    if old == assigned:
        return None, None
    target = materialize(root, identity, row['name'], assigned)
    try:
        db.execute('INSERT OR REPLACE INTO room_files VALUES (?,?,?,?)', (identity, *assigned))
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return filename(root, identity, row['name'], old) if old[0] else None, target


def save_reply(db, root, data):
    work, room, agent = studio.scope(db, data)
    turn = studio.field(data, 'turn', 32)
    kind = studio.field(data, 'category', 24)
    if kind not in ('Taslaklar', 'Yöntemler'):
        raise ValueError('Yanıtı taslak veya yöntem adayı olarak kaydet.')
    row = db.execute('SELECT replies FROM conversation WHERE id=? AND work=? AND room=? AND agent=?',
                     (turn, work, room, agent)).fetchone()
    if not row:
        raise ValueError('Bu sohbete ait yanıt bulunamadı.')
    replies = json.loads(row[0])
    content = ('\n\n'.join(reply['agent'] + '\n' + reply['text'] for reply in replies) + '\n').encode()
    identity = studio.identifier()
    name = studio.field(data, 'name', 100) + '.md'
    root.mkdir(exist_ok=True, mode=0o700)
    (root / identity).write_bytes(content)
    try:
        db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)', (identity, work, name, len(content), None, studio.stamp()))
        assigned = room, agent, kind
        db.execute('INSERT INTO room_files VALUES (?,?,?,?)', (identity, *assigned))
        materialize(root, identity, name, assigned)
    except Exception:
        (root / identity).unlink(missing_ok=True)
        raise
    return {'id': identity}
