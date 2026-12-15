"""Evidence-only room -> Meczup handoff packet for an autonomous step.

No company approval is granted by this module. A reviewed draft is advisory
until the ordinary company delivery/review/owner approval path succeeds.
"""
import hashlib
from datetime import datetime, timezone
import autonomous_drafts
import autonomous_draft_reviews


def packet(db,goal,position):
    """Return a bounded factual status for Meczup, without exposing draft text."""
    row=db.execute("""SELECT g.work,g.goal,g.state,g.deadline,s.title,s.room,s.agent,
        s.job,s.status,j.state
        FROM autonomous_goals g
        JOIN autonomous_goal_steps s ON s.goal=g.id
        LEFT JOIN company_jobs j ON j.id=s.job AND j.work=g.work
          AND j.room=s.room AND j.agent=s.agent
        WHERE g.id=? AND s.position=?""",(goal,position)).fetchone()
    if row is None:
        raise ValueError("Goal step not found")
    work,objective,state,deadline,title,room,agent,job,step_state,job_state=row
    review=autonomous_draft_reviews.latest(db,goal,position)
    result={"goal":goal,"work":work,"objective":objective,"goal_state":state,
            "position":position,"title":title,"room":room,"agent":agent,
            "job":job,"step_state":step_state,"job_state":job_state,
            "draft_review":review,"route":["agent","room","Meczup","user"]}
    if review["kind"]=="reviewed":
        artifact=autonomous_drafts.read(db,goal,position,review["version"])
        if hashlib.sha256(artifact["content"].encode("utf-8")).hexdigest()!=review["sha256"]:
            raise ValueError("Draft integrity mismatch")
    delivery=(db.execute("""SELECT version FROM company_deliveries
        WHERE job=? ORDER BY version DESC LIMIT 1""",(job,)).fetchone()
        if job is not None else None)
    result["company_delivery"]=(
        {"version":delivery[0]} if delivery else None)
    approved=job_state in ("Onaylandı","Devredildi") and delivery is not None
    result["company_approved"]=approved
    if state in ("completed","cancelled","expired"):
        result["next_action"]="goal_closed"
    elif datetime.now(timezone.utc)>=datetime.fromisoformat(deadline):
        result["next_action"]="goal_expired"
    elif state=="paused":
        result["next_action"]="goal_paused"
    elif state=="awaiting_approval":
        result["next_action"]="goal_approval_required"
    elif state=="planned":
        result["next_action"]="goal_not_started"
    elif step_state=="completed":
        result["next_action"]="report_completion"
    elif step_state!="assigned" or not job or job_state is None:
        result["next_action"]="assignment_required"
    elif approved:
        result["next_action"]="verify_step_evidence" if step_state=="assigned" else "report_completion"
    elif job_state=="Onay bekliyor":
        result["next_action"]="owner_review_company_delivery"
    elif job_state in ("İptal","İptal edildi"):
        result["next_action"]="company_job_cancelled"
    elif job_state=="Düzeltme istendi":
        result["next_action"]="company_revision_blocked"
    elif review["kind"]=="reviewed" and review["passed"]:
        result["next_action"]="submit_draft_through_company_delivery"
    elif review["kind"]=="reviewed":
        result["next_action"]="revise_draft"
    elif review["kind"]=="unreviewed":
        result["next_action"]="review_draft"
    else:
        result["next_action"]="produce_draft"
    return result
