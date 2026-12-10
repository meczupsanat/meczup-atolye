"""Explicit reviewed-draft submission through the existing company delivery gate.

Only short text drafts fit company delivery notes. Larger artifacts require a
separate approved local asset workflow; they are never silently truncated.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

import autonomous_drafts
import autonomous_draft_reviews
import company_ops
import durable_files
import workspace_tools as studio


def prepare(db, goal, position, version):
    """Validate an exact reviewed draft version and return a submission preview."""
    if type(position) is not int or position < 0 or type(version) is not int or version < 1:
        raise ValueError("Invalid draft reference")
    row=db.execute("""SELECT g.work,g.state,g.deadline,g.permissions,s.job,s.status,
        s.room,s.agent,j.state
        FROM autonomous_goals g JOIN autonomous_goal_steps s ON s.goal=g.id
        LEFT JOIN company_jobs j ON j.id=s.job AND j.work=g.work
          AND j.room=s.room AND j.agent=s.agent
        WHERE g.id=? AND s.position=?""",(goal,position)).fetchone()
    if not row:
        raise ValueError("Goal step not found")
    work,state,deadline,permissions,job,step_state,room,agent,job_state=row
    if state!="running" or datetime.now(timezone.utc)>=datetime.fromisoformat(deadline):
        raise ValueError("Goal is not running")
    if "local_draft" not in json.loads(permissions):
        raise ValueError("Goal no longer permits local draft delivery")
    if step_state!="assigned" or not job or job_state not in ("Açık","Düzeltme istendi"):
        raise ValueError("Company job is not accepting a delivery")
    review=autonomous_draft_reviews.latest(db,goal,position)
    if review["kind"]!="reviewed" or not review["passed"] or review["version"]!=version:
        raise ValueError("Latest draft needs a passing review")
    artifact=autonomous_drafts.read(db,goal,position,version)
    digest=hashlib.sha256(artifact["content"].encode("utf-8")).hexdigest()
    if digest!=artifact["sha256"] or digest!=review["sha256"]:
        raise ValueError("Draft integrity mismatch")
    long_draft=len(artifact["content"])>3000
    current=db.execute("""SELECT MAX(version) FROM company_deliveries
        WHERE job=?""",(job,)).fetchone()[0]
    return {"goal":goal,"position":position,"draft_version":version,
            "sha256":digest,"job":job,"work":work,"room":room,"agent":agent,
            "company_version":current or 0,"content":artifact["content"],
            "requires_asset":long_draft,
            "next_action":"explicit_company_delivery"}


def submit(db, goal, position, version, root, *, authorized=False, expected=None):
    """Submit a short reviewed draft as a normal pending company delivery.

    Must be called only after an explicit user delivery action. This invokes
    all existing company validation, review and workflow gates; never approves.
    """
    if authorized is not True:
        raise ValueError("Explicit company delivery authorization required")
    preview=prepare(db,goal,position,version)
    if expected is not None:
        if (expected.get('sha256'), expected.get('company_version')) != (preview['sha256'], preview['company_version']):
            raise ValueError('Taslak veya teslim sürümü değişti. Önizlemeyi yeniden aç.')
        preview['requires_asset'] = True
    db.execute("SAVEPOINT autonomous_delivery_submit")
    try:
        return _submit_prepared(db,preview,version,root)
    except Exception:
        db.execute("ROLLBACK TO SAVEPOINT autonomous_delivery_submit")
        db.execute("RELEASE SAVEPOINT autonomous_delivery_submit")
        raise


def _submit_prepared(db,preview,version,root):
    asset=None
    target=None
    if preview["requires_asset"]:
        # A reviewed long draft becomes a local .txt asset, never a truncated note.
        # Do not create files for a delivery that the normal company gate
        # cannot accept because its version has changed.
        current=company_ops.latest_delivery(db,preview["job"])
        if (current["version"] if current else 0)!=preview["company_version"]:
            raise ValueError("Company delivery changed before asset creation")
        root.mkdir(parents=True,exist_ok=True,mode=0o700)
        asset=studio.identifier()
        target=root / asset
        try:
            with target.open("xb") as handle:
                handle.write(preview["content"].encode("utf-8"))
                handle.flush()
                os.fsync(handle.fileno())
            durable_files.sync_parent(target)
            db.execute("""INSERT INTO assets (id,work,name,size,url,created)
                VALUES (?,?,?,?,NULL,?)""",(
                asset,preview["work"],
                "otonom-taslak-v"+str(version)+".txt",
                target.stat().st_size,studio.stamp()))
        except Exception:
            target.unlink(missing_ok=True)
            raise
    note=(preview["content"] if not asset else
          "İncelenmiş otonom taslak dosyası · SHA-256: "+preview["sha256"])
    try:
        result=company_ops.delivery_action(db,{
            "job":preview["job"],"version":preview["company_version"],
            "action":"deliver","note":note,"asset":asset or ""},root,auto=True)  # c5: ajan teslimi aralığı kendisi doğrular
    except Exception:
        if target is not None:
            target.unlink(missing_ok=True)
            db.execute("DELETE FROM assets WHERE id=?",(asset,))
        raise
    db.execute("RELEASE SAVEPOINT autonomous_delivery_submit")
    return {"kind":"company_delivery_pending_review",
            "goal":preview["goal"],"position":preview["position"],"draft_version":version,
            "sha256":preview["sha256"],"job":preview["job"],
            "company_delivery":result}
