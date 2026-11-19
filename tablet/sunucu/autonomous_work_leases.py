"""Durable, bounded work leases. A lease is not proof that an agent ran."""
from datetime import datetime, timedelta, timezone


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_work_leases (
        goal TEXT NOT NULL, position INTEGER NOT NULL,
        holder TEXT NOT NULL, token INTEGER NOT NULL,
        expires_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        PRIMARY KEY(goal, position))""")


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
    now = _now()
    expires = (now + timedelta(seconds=seconds)).isoformat()
    db.execute("SAVEPOINT claim_goal_lease")
    try:
        db.execute("""INSERT INTO autonomous_work_leases
            (goal,position,holder,token,expires_at,updated_at)
            SELECT ?,?,?,1,?,? WHERE EXISTS (
                SELECT 1 FROM autonomous_goals g
                JOIN autonomous_goal_steps s ON s.goal=g.id
                WHERE g.id=? AND g.state='running' AND g.deadline>?
                  AND s.position=? AND s.status='assigned'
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
                  AND NOT EXISTS (
                    SELECT 1 FROM autonomous_goal_steps earlier
                    WHERE earlier.goal=g.id AND earlier.position<s.position
                      AND earlier.status!='completed'))""",
            (goal_id,position,holder.strip(),expires,now.isoformat(),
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
    updated = db.execute("""UPDATE autonomous_work_leases
        SET expires_at=?,updated_at=?
        WHERE goal=? AND position=? AND holder=? AND token=?
          AND expires_at>?
          AND EXISTS (
            SELECT 1 FROM autonomous_goals g
            JOIN autonomous_goal_steps s ON s.goal=g.id
            WHERE g.id=? AND g.state='running' AND g.deadline>?
              AND s.position=? AND s.status='assigned')""",
        ((now+timedelta(seconds=seconds)).isoformat(),now.isoformat(),
         goal_id,position,holder,token,now.isoformat(),
         goal_id,now.isoformat(),position))
    if updated.rowcount != 1:
        raise ValueError("Lease lost, expired or goal stopped")
    return {"goal":goal_id,"position":position,"token":token,
            "expires_at":(now+timedelta(seconds=seconds)).isoformat()}


def release(db, goal_id, position, holder, token):
    if type(token) is not int or token < 1:
        raise ValueError("Invalid token")
    # Retain the fencing counter. Deleting the row would let the next
    # claimant restart at token 1, making stale worker tokens valid again.
    updated = db.execute("""UPDATE autonomous_work_leases
        SET expires_at=?,updated_at=?
        WHERE goal=? AND position=? AND holder=? AND token=? AND expires_at>?""",
        ((_now()-timedelta(microseconds=1)).isoformat(),_now().isoformat(),
         goal_id,position,holder,token,_now().isoformat()))
    if updated.rowcount != 1:
        raise ValueError("Lease not owned, expired or already replaced")
    return True
