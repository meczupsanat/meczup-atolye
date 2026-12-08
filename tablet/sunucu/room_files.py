"""Organize local files without changing their permanent asset IDs.

Implements the 3-tier physical workshop hierarchy:
1. Meczup Ortak Havuzu: `Meczup Havuzu/<Eser>/<id8>-<ad>`
2. Oda Klasörü:         `Odalar/<Oda Adı>/Oda ortak/Kaynaklar/...`
3. Ajan Klasörü:        `Odalar/<Oda Adı>/<Ajan Adı>/{Kaynaklar,Taslaklar,Teslimler,Yöntemler}/...`
"""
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


def _safe_name(name, fallback='Dosya', limit=110):
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(name or '')).strip(' .')[:limit]
    if re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])', safe.split('.', 1)[0]):
        safe = '_' + safe
    return safe or fallback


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


def pool_folder(root, work_title=''):
    base = root.parent / 'Meczup Havuzu'
    return base / _safe_name(work_title, 'Genel Havuz', 80) if work_title else base


def filename(root, identity, name, assigned):
    if not re.fullmatch(r'[0-9a-f]{32}', identity):
        raise ValueError('Geçersiz eser dosyası kimliği.')
    if not assigned:
        return root / identity
    safe = _safe_name(name, 'Dosya', 110)
    return folder(root, *assigned) / identity / safe


def _atomic_copy(src_path, target):
    if not src_path.is_file():
        return None
    target.parent.mkdir(parents=True, exist_ok=True)
    with src_path.open('rb') as original, NamedTemporaryFile(dir=target.parent, delete=False) as stage:
        temporary = Path(stage.name)
        try:
            shutil.copyfileobj(original, stage)
            stage.close()
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return target


def materialize(root, identity, name, assigned):
    target = filename(root, identity, name, assigned)
    # The original stays immutable at its asset ID for readers and ZIP snapshots.
    _atomic_copy(root / identity, target)
    return target


def stage_pool_asset(db, root, work, identity, name):
    """Mirror every local asset into Meczup's shared pool (`Meczup Havuzu/<Eser>/`)."""
    if not work or not re.fullmatch(r'[0-9a-f]{32}', str(identity or '')):
        return None
    row = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()
    if not row:
        return None
    target = pool_folder(root, row['title']) / f"{identity[:8]}-{_safe_name(name, 'Dosya', 96)}"
    return _atomic_copy(root / identity, target)


# M17-c5: yüklenen dosyanın türüne göre aday odalar (sırayla; eserde açık olan ilk oda seçilir).
AUTO_ROOMS = (
    (('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.flac'), ('Müzisyen', 'Kurgu')),
    (('.mp4', '.webm', '.mov', '.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg', '.srt', '.vtt'), ('Kurgu',)),
    (('.txt', '.md', '.docx', '.doc', '.odt', '.rtf', '.pdf'), ('Redaktör', 'Tasarı')),
    (('.csv', '.xlsx', '.xls', '.json'), ('analysis', 'finance')),
)


def auto_room(name, rooms):
    lowered = str(name or '').lower()
    for suffixes, candidates in AUTO_ROOMS:
        if lowered.endswith(suffixes):
            return next((room for room in candidates if room in rooms), '')
    return ''


def auto_place(db, root, work, identity, name):
    """M17-c5 (sahip, 8 Aralık: "Klasöre yerleştir" kendiliğinden): yüklenen dosya türüne ve eserin açık
    odalarına göre o odanın ortak `Kaynaklar` klasörüne kendisi yerleşir (0 token, model yok). Daha önce
    yerleşmiş dosyaya dokunmaz; uygun oda yoksa havuzda kalır. Başka klasöre almak sahibin seçimidir."""
    if not re.fullmatch(r'[0-9a-f]{32}', str(identity or '')):
        return None
    if db.execute('SELECT 1 FROM room_files WHERE asset=?', (identity,)).fetchone():
        return None
    row = db.execute('SELECT rooms FROM works WHERE id=?', (work,)).fetchone()
    if not row:
        return None
    room = auto_room(name, json.loads(row['rooms']))
    if not room:
        return None
    assigned = (room, '', 'Kaynaklar')
    target = materialize(root, identity, name, assigned)
    db.execute('INSERT INTO room_files VALUES (?,?,?,?)', (identity, *assigned))
    return target


def take_over(db, root, identity, assigned):
    """M17-c5: kendiliğinden yerleşmiş (oda ortak `Kaynaklar`) ya da yerleşmemiş dosyayı ajanın kendi klasörüne alır;
    sahibin ya da ajanın seçtiği yere dokunmaz."""
    row = db.execute('SELECT a.name,f.room,f.agent,f.kind FROM assets a LEFT JOIN room_files f ON f.asset=a.id '
                     'WHERE a.id=? AND a.url IS NULL', (identity,)).fetchone()
    if not row or (row['room'] and (row['agent'] or row['kind'] != 'Kaynaklar')):
        return None
    old = filename(root, identity, row['name'], (row['room'], row['agent'], row['kind'])) if row['room'] else None
    db.execute('INSERT OR REPLACE INTO room_files VALUES (?,?,?,?)', (identity, *assigned))
    try:
        target = materialize(root, identity, row['name'], assigned)
        if old and old != target:
            old.unlink(missing_ok=True)
    except OSError:
        target = None  # rebuild() açılışta kopyayı yeniden kurar
    return target


def stage_for_room(db, root, work, room, asset_ids=None):
    """Pull shared pool files into `Odalar/<Oda>/Oda ortak/Kaynaklar` when Meczup dispatches to a room."""
    if room not in ROOM_NAMES or not work:
        return []
    if asset_ids:
        placeholders = ','.join('?' for _ in asset_ids)
        rows = db.execute(
            f'SELECT id,name FROM assets WHERE work=? AND url IS NULL AND id IN ({placeholders})',
            (work, *asset_ids)
        ).fetchall()
    else:
        rows = db.execute(
            'SELECT id,name FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 24',
            (work,)
        ).fetchall()
    staged = []
    for r in rows:
        stage_pool_asset(db, root, work, r['id'], r['name'])
        dst = folder(root, room, '', 'Kaynaklar') / r['id'] / _safe_name(r['name'])
        if _atomic_copy(root / r['id'], dst):
            staged.append(str(dst))
    return staged


def sync_agent_methods(db, root, work, room, agent):
    """Allow the agent to maintain its own active method & learned rules in `Yöntemler/YONTEM.md`."""
    if room not in ROOM_NAMES or not agent or agent not in studio.ROOMS[room]:
        return None
    method_dir = folder(root, room, agent, 'Yöntemler')
    method_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {agent} · Uzmanlık ve Çalışma Yöntemi",
        f"Bağlı Oda: {ROOM_NAMES[room]}",
        "",
        "## Temel Uzmanlık İlkesi",
        studio.METHODS.get(agent, 'Kanıta ve eserin yaratıcı kurallarına bağlı uzman üretimi yürüt.'),
    ]
    if work:
        try:
            import agent_skills
            skills = [s for s in agent_skills.eligible(db, work, room, agent)]
            if skills:
                lines.append("\n## Tanımlı Uzman Becerileri")
                for sk in skills:
                    lines.append(f"- **{sk['name']}** (`v{sk['version']}`): {sk['description']}")
        except Exception:
            pass
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='work_lessons'").fetchone():
            lessons = db.execute(
                'SELECT kind,note FROM work_lessons WHERE work=? AND room=? AND agent=? ORDER BY created DESC LIMIT 8',
                (work, room, agent)
            ).fetchall()
            if lessons:
                lines.append("\n## Önceki İşlerden Öğrenilen Dersler")
                for ls in lessons:
                    lines.append(f"- [{ls['kind']}] {ls['note']}")
    target = method_dir / 'YONTEM.md'
    payload = ('\n'.join(lines) + '\n').encode('utf-8')
    if target.is_file() and target.read_bytes() == payload:
        return target
    with NamedTemporaryFile(dir=method_dir, delete=False, mode='wb') as stage:
        tmp = Path(stage.name)
        try:
            stage.write(payload)
            stage.close()
            tmp.replace(target)
        finally:
            tmp.unlink(missing_ok=True)
    return target


def stage_for_agent(db, root, work, room, agent, asset_ids=None):
    """Agent pulls inputs from its Room into its own `Kaynaklar` and refreshes `Yöntemler`."""
    if room not in ROOM_NAMES or not agent or agent not in studio.ROOMS[room]:
        return []
    stage_for_room(db, root, work, room, asset_ids=asset_ids)
    sync_agent_methods(db, root, work, room, agent)
    room_src_dir = folder(root, room, '', 'Kaynaklar')
    copied = []
    if room_src_dir.is_dir():
        for sub in sorted(room_src_dir.iterdir()):
            if not sub.is_dir() or (asset_ids and sub.name not in set(asset_ids)):
                continue
            for item in sub.iterdir():
                if item.is_file():
                    dst = folder(root, room, agent, 'Kaynaklar') / sub.name / item.name
                    if _atomic_copy(item, dst):
                        copied.append(str(dst))
    return copied


def promote_delivery(db, root, identity, room, agent):
    """Agent promotes its verified output from `Taslaklar` to `Teslimler` and cleans draft folder."""
    if room not in ROOM_NAMES or (agent and agent not in studio.ROOMS[room]):
        return None
    row = db.execute('SELECT work,name FROM assets WHERE id=? AND url IS NULL', (identity,)).fetchone()
    if not row:
        return None
    old_draft = filename(root, identity, row['name'], (room, agent, 'Taslaklar'))
    target = materialize(root, identity, row['name'], (room, agent, 'Teslimler'))
    db.execute('INSERT OR REPLACE INTO room_files VALUES (?,?,?,?)', (identity, room, agent, 'Teslimler'))
    if old_draft.is_file():
        old_draft.unlink(missing_ok=True)
        try:
            old_draft.parent.rmdir()
        except OSError:
            pass
    stage_pool_asset(db, root, row['work'], identity, row['name'])
    return target


def rebuild(db, root):
    pool_folder(root).mkdir(parents=True, exist_ok=True)
    for w in db.execute('SELECT id,title FROM works').fetchall():
        pool_folder(root, w['title']).mkdir(parents=True, exist_ok=True)
        for a in db.execute('SELECT id,name FROM assets WHERE work=? AND url IS NULL', (w['id'],)).fetchall():
            if (root / a['id']).is_file():
                stage_pool_asset(db, root, w['id'], a['id'], a['name'])
    for row in db.execute('SELECT a.id,a.name,f.room,f.agent,f.kind FROM room_files f JOIN assets a ON f.asset=a.id'):
        identity, name, *assigned = row
        target = filename(root, identity, name, assigned)
        if not target.is_file() and (root / identity).is_file():
            materialize(root, identity, name, assigned)


def ensure_full_tree(db, root, work=''):
    rebuild(db, root)
    for room, agents in studio.ROOMS.items():
        for agent in ('', *agents):
            for kind in KINDS:
                folder(root, room, agent, kind).mkdir(parents=True, exist_ok=True)
        for agent in agents:
            sync_agent_methods(db, root, work, room, agent)


def tree_summary(db, root, work=''):
    """Return structured 3-tier view: Meczup Ortak Havuzu -> Odalar -> Ajanlar."""
    ensure_full_tree(db, root, work)
    if work:
        pool_assets = studio.rows(db.execute(
            'SELECT id,work,name,size,created FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC',
            (work,)
        ))
        room_rows = studio.rows(db.execute("""
            SELECT a.id,a.work,a.name,a.size,a.created,f.room,f.agent,f.kind
            FROM room_files f JOIN assets a ON a.id=f.asset
            WHERE a.work=? AND a.url IS NULL ORDER BY a.created DESC
        """, (work,)))
    else:
        pool_assets = studio.rows(db.execute(
            'SELECT id,work,name,size,created FROM assets WHERE url IS NULL ORDER BY created DESC LIMIT 120'
        ))
        room_rows = studio.rows(db.execute("""
            SELECT a.id,a.work,a.name,a.size,a.created,f.room,f.agent,f.kind
            FROM room_files f JOIN assets a ON a.id=f.asset
            WHERE a.url IS NULL ORDER BY a.created DESC LIMIT 240
        """))
    rooms_out = []
    for room_key, agents in studio.ROOMS.items():
        r_label = ROOM_NAMES[room_key]
        shared_dir = folder(root, room_key, '', 'Kaynaklar')
        shared_count = sum(1 for p in shared_dir.rglob('*') if p.is_file()) if shared_dir.is_dir() else 0
        agents_out = []
        for ag in agents:
            ag_files = [r for r in room_rows if r['room'] == room_key and r['agent'] == ag]
            counts = {k: 0 for k in KINDS}
            for k in KINDS:
                d = folder(root, room_key, ag, k)
                if d.is_dir():
                    counts[k] = sum(1 for p in d.rglob('*') if p.is_file())
            agents_out.append({
                'agent': ag,
                'method': studio.METHODS.get(ag, ''),
                'counts': counts,
                'folders': {k: [f for f in ag_files if f['kind'] == k] for k in KINDS},
                'files': ag_files[:16],
            })
        rooms_out.append({
            'room': room_key,
            'label': r_label,
            'shared_source_files': shared_count,
            'agents': agents_out,
        })
    return {
        'pool': {'label': 'Meczup Ortak Havuzu', 'count': len(pool_assets), 'files': pool_assets[:40]},
        'meczup_pool': pool_assets[:40],
        'rooms': rooms_out,
    }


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
        stage_pool_asset(db, root, work, identity, name)
    except Exception:
        (root / identity).unlink(missing_ok=True)
        raise
    return {'id': identity}
