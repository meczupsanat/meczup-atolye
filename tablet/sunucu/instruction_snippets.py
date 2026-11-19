"""Server-owned draft snippets; never creates tasks automatically."""


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS instruction_snippets (
        work TEXT NOT NULL, conversation TEXT NOT NULL, position INTEGER NOT NULL,
        source_id TEXT NOT NULL, speaker TEXT NOT NULL, excerpt TEXT NOT NULL,
        PRIMARY KEY (work, conversation, position))""")


def read(db, work, conversation):
    return [dict(id=r[0], speaker=r[1], text=r[2]) for r in db.execute(
        """SELECT source_id,speaker,excerpt FROM instruction_snippets
           WHERE work=? AND conversation=? ORDER BY position""", (work, conversation))]


def save(db, work, conversation, parts):
    if not isinstance(conversation, str) or not 1 <= len(conversation) <= 128:
        raise ValueError("Invalid conversation")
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
    # The request transaction owns commit/rollback; avoid committing unrelated writes.
    db.execute("DELETE FROM instruction_snippets WHERE work=? AND conversation=?", (work, conversation))
    db.executemany("""INSERT INTO instruction_snippets
        (work,conversation,position,source_id,speaker,excerpt) VALUES (?,?,?,?,?,?)""", normalized)
    return {"parts": read(db, work, conversation)}
