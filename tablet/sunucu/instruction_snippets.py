"""Server-owned draft snippets; never creates tasks automatically."""
import workspace_tools as studio


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS instruction_snippets (
        work TEXT NOT NULL, conversation TEXT NOT NULL, position INTEGER NOT NULL,
        source_id TEXT NOT NULL, speaker TEXT NOT NULL, excerpt TEXT NOT NULL,
        PRIMARY KEY (work, conversation, position))""")
    db.execute("""CREATE TABLE IF NOT EXISTS instruction_snippet_versions (
        work TEXT NOT NULL, conversation TEXT NOT NULL, version INTEGER NOT NULL,
        PRIMARY KEY(work, conversation))""")


def read(db, work, conversation):
    return [dict(id=r[0], speaker=r[1], text=r[2]) for r in db.execute(
        """SELECT source_id,speaker,excerpt FROM instruction_snippets
           WHERE work=? AND conversation=? ORDER BY position""", (work, conversation))]


def version(db, work, conversation):
    row = db.execute("SELECT version FROM instruction_snippet_versions WHERE work=? AND conversation=?",
                     (work, conversation)).fetchone()
    return row[0] if row else 0


def snapshot(db, work, conversation):
    return {"parts": read(db, work, conversation), "version": version(db, work, conversation)}


def compile_meczup(db, work, data):
    """Resolve excerpts against recorded turns before saving the selection."""
    studio.work_row(db, work)
    parts = data.get('parts')
    if not isinstance(parts, list) or not 1 <= len(parts) <= 16:
        raise ValueError('Sohbetten 1–16 parça seç.')
    selected = []
    for part in parts:
        turn = studio.field(part, 'turn', 32) if isinstance(part, dict) else ''
        side = part.get('side') if turn else None
        if side not in ('message', 'answer'):
            raise ValueError('Sohbet parçasının kaynağı geçersiz.')
        excerpt = studio.field(part, 'text', 4000)
        row = db.execute('SELECT message,answer FROM meczup_conversation WHERE id=?', (turn,)).fetchone()
        if not row or excerpt not in row[0 if side == 'message' else 1]:
            raise ValueError('Seçilen metin kayıtlı sohbet mesajında bulunamadı.')
        item = {'id': turn + ':' + side, 'speaker': 'Sen' if side == 'message' else 'Meczup', 'text': excerpt}
        if item in selected:
            raise ValueError('Aynı sohbet parçasını bir kez seç.')
        selected.append(item)
    brief = '\n\n'.join(part['speaker'] + ': ' + part['text'] for part in selected)
    if len(brief) > 2000:
        raise ValueError('Birleşik talimat 2000 karakteri geçiyor. Daha kısa kesitler seç.')
    revision = data.get('expected_version')
    if type(revision) is not int:
        raise ValueError('Talimat sürümünü yeniden aç.')
    current = snapshot(db, work, 'meczup')
    saved = current if current['parts'] == selected else save(db, work, 'meczup', selected, revision)
    return {**saved, 'brief': brief}


def save(db, work, conversation, parts, expected_version=None):
    if not isinstance(conversation, str) or not 1 <= len(conversation) <= 128:
        raise ValueError("Invalid conversation")
    if not isinstance(work, str) or not 1 <= len(work) <= 64:
        raise ValueError("Invalid work")
    if not isinstance(parts, list) or len(parts) > 100:
        raise ValueError("At most 100 snippets")
    normalized = []
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("Invalid snippet")
        identity, speaker, excerpt = (part.get("id"), part.get("speaker"), part.get("text"))
        if not all(isinstance(x, str) and x.strip() for x in (identity, speaker, excerpt)):
            raise ValueError("Empty snippet")
        if len(identity) > 128 or len(speaker) > 100 or len(excerpt) > 4000:
            raise ValueError("Snippet too long")
        normalized.append((work, conversation, len(normalized), identity, speaker, excerpt))
    if expected_version is not None and (type(expected_version) is not int or expected_version < 0):
        raise ValueError("Invalid expected version")
    current = version(db, work, conversation)
    if expected_version is not None and expected_version != current:
        raise ValueError("Snippet selection changed; reload before saving")
    # The request transaction owns commit/rollback; avoid committing unrelated writes.
    if expected_version is not None:
        updated = db.execute("""UPDATE instruction_snippet_versions SET version=version+1
            WHERE work=? AND conversation=? AND version=?""",
            (work, conversation, expected_version))
        if updated.rowcount != 1:
            if expected_version != 0:
                raise ValueError("Snippet selection changed; reload before saving")
            inserted = db.execute("""INSERT INTO instruction_snippet_versions(work,conversation,version)
                VALUES (?,?,1) ON CONFLICT(work,conversation) DO NOTHING""", (work, conversation))
            if inserted.rowcount != 1:
                raise ValueError("Snippet selection changed; reload before saving")
    else:
        db.execute("""INSERT INTO instruction_snippet_versions(work,conversation,version)
            VALUES (?,?,1) ON CONFLICT(work,conversation) DO UPDATE SET version=version+1""",
            (work, conversation))
    db.execute("DELETE FROM instruction_snippets WHERE work=? AND conversation=?", (work, conversation))
    db.executemany("""INSERT INTO instruction_snippets
        (work,conversation,position,source_id,speaker,excerpt) VALUES (?,?,?,?,?,?)""", normalized)
    return snapshot(db, work, conversation)
