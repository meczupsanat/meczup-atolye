"""Explicit reviewed-draft submission through the existing company delivery gate.

Only short text drafts fit company delivery notes. Larger artifacts require a
separate approved local asset workflow; they are never silently truncated.
"""
import hashlib
from datetime import datetime, timezone

import autonomous_drafts
import autonomous_draft_reviews
import company_ops


def prepare(db, goal, position, version):
    """Validate an exact reviewed draft version and return a submission preview."""
    if type(position) is not int or position < 0 or type(version) is not int or version < 1:
        raise ValueError("Invalid draft reference")
    row=db.execute("""SELECT g.work,g.state,g.deadline,s.job,s.status,
        s.room,s.agent,j.state
        FROM autonomous_goals g JOIN autonomous_goal_steps s ON s.goal=g.id
        LEFT JOIN company_jobs j ON j.id=s.job AND j.work=g.work
          AND j.room=s.room AND j.agent=s.agent
        WHERE g.id=? AND s.position=?""",(goal,position)).fetchone()
    if not row:
        raise ValueError("Goal step not found")
    work,state,deadline,job,step_state,room,agent,job_state=row
    if state!="running" or datetime.now(timezone.utc)>=datetime.fromisoformat(deadline):
        raise ValueError("Goal is not running")
    if step_state!="assigned" or not job or job_state not in ("Açık","Düzeltme istendi"):
        raise ValueError("Company job is not accepting a delivery")
    review=autonomous_draft_reviews.latest(db,goal,position)
    if review["kind"]!="reviewed" or not review["passed"] or review["version"]!=version:
        raise ValueError("Latest draft needs a passing review")
    artifact=autonomous_drafts.read(db,goal,position,version)
    digest=hashlib.sha256(artifact["content"].encode("utf-8")).hexdigest()
    if digest!=artifact["sha256"] or digest!=review["sha256"]:
        raise ValueError("Draft integrity mismatch")
    if len(artifact["content"])>3000:
        raise ValueError("Draft exceeds company note limit; use a reviewed local asset")
    current=db.execute("""SELECT MAX(version) FROM company_deliveries
        WHERE job=?""",(job,)).fetchone()[0]
    return {"goal":goal,"position":position,"draft_version":version,
            "sha256":digest,"job":job,"work":work,"room":room,"agent":agent,
            "company_version":current or 0,"content":artifact["content"],
            "next_action":"explicit_company_delivery"}


def submit(db, goal, position, version, root, *, authorized=False):
    """Submit a short reviewed draft as a normal pending company delivery.

    Must be called only after an explicit user delivery action. This invokes
    all existing company validation, review and workflow gates; never approves.
    """
    if authorized is not True:
        raise ValueError("Explicit company delivery authorization required")
    preview=prepare(db,goal,position,version)
    result=company_ops.delivery_action(db,{
        "job":preview["job"],"version":preview["company_version"],
        "action":"deliver","note":preview["content"]},root)
    return {"kind":"company_delivery_pending_review",
            "goal":goal,"position":position,"draft_version":version,
            "sha256":preview["sha256"],"job":preview["job"],
            "company_delivery":result}
