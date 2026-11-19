"""Versioned local draft artifacts, fenced by live task ownership.

Artifacts are not approved deliveries. No publication, network or model calls.
"""
from datetime import datetime, timezone
import hashlib


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_draft_artifacts (
        goal TEXT NOT NULL, position INTEGER NOT NULL, version INTEGER NOT NULL,
        token INTEGER NOT NULL, sha256 TEXT NOT NULL, content TEXT NOT NULL,
        created_at TEXT NOT NULL, PRIMARY KEY(goal,position,version))""")


def save(db, goal, position, holder, token, content):
    """Save a bounded draft only if its worker still owns an eligible task."""
    if type(position) is not int or position < 0 or type(token) is not int or token < 1:
        raise ValueError("Invalid draft ownership")
    if not isinstance(content,str) or not content.strip() or len(content.encode("utf-8"))>65536:
        raise ValueError("Draft must be nonempty and at most 64 KiB")
    now=datetime.now(timezone.utc).isoformat()
    digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
    db.execute("SAVEPOINT save_autonomous_draft")
    try:
        inserted=db.execute("""INSERT INTO autonomous_draft_artifacts
            (goal,position,version,token,sha256,content,created_at)
            SELECT ?,?,COALESCE((SELECT MAX(version)+1 FROM autonomous_draft_artifacts
                                  WHERE goal=? AND position=?),1),?,?,?,?
            WHERE EXISTS (
                SELECT 1 FROM autonomous_work_leases lease
                JOIN autonomous_goals g ON g.id=lease.goal
                JOIN autonomous_goal_steps s ON s.goal=lease.goal AND s.position=lease.position
                JOIN company_jobs j ON j.id=s.job AND j.work=g.work
                    AND j.room=s.room AND j.agent=s.agent
                WHERE lease.goal=? AND lease.position=? AND lease.holder=? AND lease.token=?
                  AND lease.expires_at>? AND g.state='running' AND g.deadline>?
                  AND s.status='assigned' AND EXISTS (
                      SELECT 1 FROM json_each(g.permissions) permission
                      WHERE permission.value='local_draft')
                  AND j.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                  AND (j.state NOT IN ('Onaylandı','Devredildi') OR EXISTS
                      (SELECT 1 FROM company_deliveries d WHERE d.job=j.id))
                  AND NOT EXISTS (
                      SELECT 1 FROM autonomous_goal_steps prior
                      WHERE prior.goal=g.id AND prior.position<s.position
                        AND prior.status!='completed'))
              AND (SELECT COUNT(*) FROM autonomous_draft_artifacts
                   WHERE goal=? AND position=?)<20""",
            (goal,position,goal,position,token,digest,content,now,
             goal,position,holder,token,now,now,goal,position))
        if inserted.rowcount!=1:
            raise ValueError("Draft rejected: stale owner, stopped task or version limit")
        version=db.execute("SELECT MAX(version) FROM autonomous_draft_artifacts WHERE goal=? AND position=?",
                           (goal,position)).fetchone()[0]
    except Exception:
        db.execute("ROLLBACK TO SAVEPOINT save_autonomous_draft")
        db.execute("RELEASE SAVEPOINT save_autonomous_draft")
        raise
    db.execute("RELEASE SAVEPOINT save_autonomous_draft")
    return {"goal":goal,"position":position,"version":version,"sha256":digest,"at":now}


def list_versions(db,goal,position):
    return [dict(version=v,token=t,sha256=h,at=at)
            for v,t,h,at in db.execute("""SELECT version,token,sha256,created_at
                FROM autonomous_draft_artifacts WHERE goal=? AND position=?
                ORDER BY version DESC""",(goal,position))]


def read(db,goal,position,version):
    row=db.execute("""SELECT content,sha256 FROM autonomous_draft_artifacts
        WHERE goal=? AND position=? AND version=?""",(goal,position,version)).fetchone()
    if not row:
        raise ValueError("Draft version not found")
    return {"content":row[0],"sha256":row[1]}
