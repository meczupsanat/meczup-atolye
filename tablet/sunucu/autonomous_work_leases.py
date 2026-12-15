"""Durable, bounded work leases. A lease is not proof that an agent ran."""
from datetime import datetime, timedelta, timezone


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_work_leases (
        goal TEXT NOT NULL, position INTEGER NOT NULL,
        holder TEXT NOT NULL, token INTEGER NOT NULL,
        expires_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        PRIMARY KEY(goal, position))""")
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_lease_checkpoints (
        goal TEXT NOT NULL, position INTEGER NOT NULL, token INTEGER NOT NULL,
        note TEXT NOT NULL, created_at TEXT NOT NULL)""")


def _now():
    return datetime.now(timezone.utc)


def claim(db, goal_id, position, holder, *, seconds=60):
    """Atomically claim the next already-assigned step; never run external tools."""
    if type(position) is not int or position < 0:
        raise ValueError("Invalid position")
    if not isinstance(holder, str) or not holder.strip() or len(holder) > 128:
        raise ValueError("Invalid holder")
    if type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Lease must last 5..300 seconds")
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='personal_runs'").fetchone():
        active=db.execute("SELECT 1 FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal WHERE r.goal=? AND g.state='running' AND r.state IN ('running','remote_waiting','awaiting_review','awaiting_revision')",(goal_id,)).fetchone()
        if active:raise ValueError('Bu hedefin süreli yürütücüsü etkin; aynı iş için ikinci yürütücü açılamaz.')
    now = _now()
    expires = (now + timedelta(seconds=seconds)).isoformat()
    db.execute("SAVEPOINT claim_goal_lease")
    try:
        db.execute("""INSERT INTO autonomous_work_leases
            (goal,position,holder,token,expires_at,updated_at)
            SELECT ?,?,?,1,MIN(?,(SELECT deadline FROM autonomous_goals WHERE id=?)),?
            WHERE EXISTS (
                SELECT 1 FROM autonomous_goals g
                JOIN autonomous_goal_steps s ON s.goal=g.id
                WHERE g.id=? AND g.state='running' AND g.deadline>?
                  AND s.position=? AND s.status='assigned'
                  AND EXISTS (
                    SELECT 1 FROM company_jobs job
                    WHERE job.id=s.job AND job.work=g.work
                      AND job.room=s.room AND job.agent=s.agent
                      AND job.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                      AND (job.state NOT IN ('Onaylandı','Devredildi')
                           OR EXISTS (SELECT 1 FROM company_deliveries delivery
                                      WHERE delivery.job=job.id)))
                  AND NOT EXISTS (
                    SELECT 1 FROM autonomous_goal_steps earlier
                    WHERE earlier.goal=g.id AND earlier.position<s.position
                      AND earlier.status!='completed'))
            ON CONFLICT(goal,position) DO UPDATE SET
                holder=excluded.holder,token=autonomous_work_leases.token+1,
                expires_at=excluded.expires_at,updated_at=excluded.updated_at
            WHERE autonomous_work_leases.expires_at<=excluded.updated_at
              AND EXISTS (
                SELECT 1 FROM autonomous_goals g
                JOIN autonomous_goal_steps s ON s.goal=g.id
                WHERE g.id=excluded.goal AND g.state='running'
                  AND g.deadline>excluded.updated_at
                  AND s.position=excluded.position AND s.status='assigned'
                  AND EXISTS (
                    SELECT 1 FROM company_jobs job
                    WHERE job.id=s.job AND job.work=g.work
                      AND job.room=s.room AND job.agent=s.agent
                      AND job.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                      AND (job.state NOT IN ('Onaylandı','Devredildi')
                           OR EXISTS (SELECT 1 FROM company_deliveries delivery
                                      WHERE delivery.job=job.id)))
                  AND NOT EXISTS (
                    SELECT 1 FROM autonomous_goal_steps earlier
                    WHERE earlier.goal=g.id AND earlier.position<s.position
                      AND earlier.status!='completed'))""",
            (goal_id,position,holder.strip(),expires,goal_id,now.isoformat(),
             goal_id,now.isoformat(),position))
        changed = db.execute("SELECT changes()").fetchone()[0]
        if changed != 1:
            raise ValueError("Step unavailable or lease already held")
        row = db.execute("""SELECT token,expires_at FROM autonomous_work_leases
            WHERE goal=? AND position=?""", (goal_id,position)).fetchone()
    except Exception:
        db.execute("ROLLBACK TO SAVEPOINT claim_goal_lease")
        db.execute("RELEASE SAVEPOINT claim_goal_lease")
        raise
    db.execute("RELEASE SAVEPOINT claim_goal_lease")
    return {"goal":goal_id,"position":position,"holder":holder.strip(),
            "token":row[0],"expires_at":row[1]}


def renew(db, goal_id, position, holder, token, *, seconds=60):
    if type(token) is not int or token < 1 or type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Invalid lease renewal")
    now = _now()
    now_iso = now.isoformat()
    expires = (now+timedelta(seconds=seconds)).isoformat()
    updated = db.execute("""UPDATE autonomous_work_leases
        SET expires_at=MIN(?,(SELECT deadline FROM autonomous_goals WHERE id=?)),
            updated_at=?
        WHERE goal=? AND position=? AND holder=? AND token=?
          AND expires_at>?
          AND EXISTS (
            SELECT 1 FROM autonomous_goals g
            JOIN autonomous_goal_steps s ON s.goal=g.id
            WHERE g.id=? AND g.state='running' AND g.deadline>?
              AND s.position=? AND s.status='assigned'
              AND EXISTS (
                    SELECT 1 FROM company_jobs job
                    WHERE job.id=s.job AND job.work=g.work
                      AND job.room=s.room AND job.agent=s.agent
                      AND job.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                      AND (job.state NOT IN ('Onaylandı','Devredildi')
                           OR EXISTS (SELECT 1 FROM company_deliveries delivery
                                      WHERE delivery.job=job.id)))
              AND NOT EXISTS (
                SELECT 1 FROM autonomous_goal_steps earlier
                WHERE earlier.goal=g.id AND earlier.position<s.position
                  AND earlier.status!='completed'))""",
        (expires,goal_id,now_iso,
         goal_id,position,holder,token,now_iso,
         goal_id,now_iso,position))
    if updated.rowcount != 1:
        raise ValueError("Lease lost, expired or goal stopped")
    actual = db.execute("""SELECT expires_at FROM autonomous_work_leases
        WHERE goal=? AND position=?""", (goal_id,position)).fetchone()[0]
    return {"goal":goal_id,"position":position,"token":token,
            "expires_at":actual}


def release(db, goal_id, position, holder, token):
    if type(token) is not int or token < 1:
        raise ValueError("Invalid token")
    # Retain the fencing counter. Deleting the row would let the next
    # claimant restart at token 1, making stale worker tokens valid again.
    now = _now()
    now_iso = now.isoformat(timespec='microseconds')
    updated = db.execute("""UPDATE autonomous_work_leases
        SET expires_at=?,updated_at=?
        WHERE goal=? AND position=? AND holder=? AND token=? AND expires_at>?""",
        ((now-timedelta(seconds=1)).isoformat(timespec='microseconds'),now_iso,
         goal_id,position,holder,token,now_iso))
    if updated.rowcount != 1:
        raise ValueError("Lease not owned, expired or already replaced")
    return True


def checkpoint(db, goal_id, position, holder, token, note):
    """Persist a fenced observation, not a claim of completed work."""
    if type(position) is not int or position < 0 or type(token) is not int or token < 1:
        raise ValueError("Invalid checkpoint lease")
    if not isinstance(note, str) or not note.strip() or len(note) > 1000:
        raise ValueError("Invalid checkpoint note")
    now = _now().isoformat()
    inserted = db.execute("""INSERT INTO autonomous_lease_checkpoints
        (goal,position,token,note,created_at)
        SELECT ?,?,?,?,? WHERE EXISTS (
            SELECT 1 FROM autonomous_work_leases lease
            JOIN autonomous_goals goal ON goal.id=lease.goal
            JOIN autonomous_goal_steps step ON step.goal=lease.goal
                AND step.position=lease.position
            WHERE lease.goal=? AND lease.position=? AND lease.holder=?
              AND lease.token=? AND lease.expires_at>?
              AND goal.state='running' AND goal.deadline>?
              AND step.status='assigned'
              AND EXISTS (
                  SELECT 1 FROM company_jobs job
                  WHERE job.id=step.job AND job.work=goal.work
                    AND job.room=step.room AND job.agent=step.agent
                    AND job.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                    AND (job.state NOT IN ('Onaylandı','Devredildi')
                         OR EXISTS (SELECT 1 FROM company_deliveries delivery
                                    WHERE delivery.job=job.id)))
              AND NOT EXISTS (
                SELECT 1 FROM autonomous_goal_steps earlier
                WHERE earlier.goal=goal.id AND earlier.position<step.position
                  AND earlier.status!='completed')
              AND (SELECT COUNT(*) FROM autonomous_lease_checkpoints
                   WHERE goal=? AND position=?)<500)""",
        (goal_id,position,token,note.strip(),now,
         goal_id,position,holder,token,now,now,goal_id,position))
    if inserted.rowcount != 1:
        raise ValueError("Stale lease or stopped goal")
    return {"goal":goal_id,"position":position,"token":token,"note":note.strip(),"at":now}


def history(db, goal_id, position, limit=100):
    if type(position) is not int or position < 0 or type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid checkpoint query")
    return [dict(token=row[0],note=row[1],at=row[2]) for row in db.execute(
        """SELECT token,note,created_at FROM autonomous_lease_checkpoints
           WHERE goal=? AND position=? ORDER BY rowid DESC LIMIT ?""",
        (goal_id,position,limit))]


def status(db, goal_id):
    """Read-only ownership summary; an expired lease is never shown as active."""
    now = _now().isoformat()
    rows = db.execute("""SELECT lease.position,lease.holder,lease.token,
            lease.expires_at,lease.updated_at,step.status,goal.state,goal.deadline,
            (SELECT COUNT(*) FROM autonomous_lease_checkpoints cp
             WHERE cp.goal=lease.goal AND cp.position=lease.position),
            (SELECT cp.created_at FROM autonomous_lease_checkpoints cp
             WHERE cp.goal=lease.goal AND cp.position=lease.position
             ORDER BY cp.rowid DESC LIMIT 1)
        FROM autonomous_work_leases lease
        JOIN autonomous_goal_steps step
          ON step.goal=lease.goal AND step.position=lease.position
        JOIN autonomous_goals goal ON goal.id=lease.goal
        WHERE lease.goal=? ORDER BY lease.position""", (goal_id,))
    return [dict(position=position,holder=holder,token=token,
                 expires_at=expires_at,updated_at=updated_at,
                 active=(expires_at>now and deadline>now
                         and step_state=="assigned" and goal_state=="running"),
                 step_state=step_state,checkpoint_count=count,
                 last_checkpoint_at=last_checkpoint)
            for position,holder,token,expires_at,updated_at,
                step_state,goal_state,deadline,count,last_checkpoint in rows]
