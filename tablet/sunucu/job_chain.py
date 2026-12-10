"""Auditable routing chain for explicit user-approved jobs."""


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS job_chain_events (
        job TEXT NOT NULL, sequence INTEGER NOT NULL, sender TEXT NOT NULL,
        recipient TEXT NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL,
        PRIMARY KEY(job, sequence))""")
    if 'version' not in {row[1] for row in db.execute('PRAGMA table_info(job_chain_events)')}:
        db.execute('ALTER TABLE job_chain_events ADD COLUMN version INTEGER')


def _record(db, job, sender, recipient, kind, note, version=None):
    if not isinstance(note, str) or len(note) > 3000:
        raise ValueError("Invalid chain note")
    sequence = db.execute("SELECT COALESCE(MAX(sequence),0)+1 FROM job_chain_events WHERE job=?",
                          (job,)).fetchone()[0]
    db.execute("""INSERT INTO job_chain_events
        (job,sequence,sender,recipient,kind,note,version) VALUES (?,?,?,?,?,?,?)""",
               (job, sequence, sender, recipient, kind, note, version))
    return sequence


def dispatch(db, job, *, route, room, agent):
    if route not in ("meczup", "room", "agent"):
        raise ValueError("Invalid route")
    if not room or not agent:
        raise ValueError("Room and agent required")
    if route == "meczup" and room == "Meczup":
        raise ValueError("A room must be distinct from Meczup")
    if db.execute("SELECT 1 FROM job_chain_events WHERE job=?", (job,)).fetchone():
        raise ValueError("Job already dispatched")
    if route == "meczup":
        _record(db, job, "Kullanıcı", "Meczup", "dispatch", "")
        _record(db, job, "Meczup", room, "dispatch", "")
        _record(db, job, room, agent, "dispatch", "")
    elif route == "room":
        _record(db, job, "Kullanıcı", room, "dispatch", "")
        _record(db, job, room, agent, "dispatch", "")
    else:
        _record(db, job, "Kullanıcı", agent, "dispatch", "")


def recover_assignment(db, job):
    _record(db, job['id'], job['room'], job['agent'], 'legacy_assignment',
            'Önceki sürümün görev kaydından alınan atama.')


def revise_dispatch(db, job, *, room, agent, note=""):
    _record(db, job, "Kullanıcı", "Meczup", "revision", note[:2000])
    _record(db, job, "Meczup", room, "revision", note[:2000])
    _record(db, job, room, agent, "revision", note[:2000])


def report(db, job, *, room, agent, note, approved=False, version=None):
    if not approved:
        raise ValueError("Explicit approval required before final user report")
    job_row = db.execute("SELECT room,agent,state FROM company_jobs WHERE id=?", (job,)).fetchone()
    if not job_row or job_row[0] != room or job_row[1] != agent or job_row[2] not in ("Onaylandı", "Devredildi"):
        raise ValueError("Approved delivery and matching assignment required")
    delivery = db.execute("SELECT MAX(version) FROM company_deliveries WHERE job=?", (job,)).fetchone()
    if not delivery or delivery[0] is None:
        raise ValueError("No approved delivery record exists")
    if version is not None and version != delivery[0]:
        raise ValueError('Teslim sürümü değişti.')
    last = db.execute("""SELECT recipient FROM job_chain_events WHERE job=?
                         ORDER BY sequence DESC LIMIT 1""", (job,)).fetchone()
    if not last:
        raise ValueError("Job has no dispatch")
    # Agent -> room -> Meczup -> user, even for direct assignments.
    if last[0] == "Kullanıcı":
        raise ValueError("Job already reported")
    if not db.execute("SELECT 1 FROM job_chain_events WHERE job=? AND recipient=?",
                      (job, agent)).fetchone():
        raise ValueError("Agent never received this job")
    _record(db, job, agent, room, "result", note, delivery[0])
    _record(db, job, room, "Meczup", "result", note, delivery[0])
    _record(db, job, "Meczup", "Kullanıcı", "result", note, delivery[0])


def history(db, job):
    return [dict(sequence=r[0], sender=r[1], recipient=r[2], kind=r[3], note=r[4], version=r[5])
            for r in db.execute("""SELECT sequence,sender,recipient,kind,note,version FROM job_chain_events
                                   WHERE job=? ORDER BY sequence""", (job,))]
