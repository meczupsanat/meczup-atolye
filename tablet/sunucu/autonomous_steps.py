"""Durable step planning and approved job linkage for bounded goals."""
import json
from datetime import datetime, timezone
import autonomous_goals
import autonomous_work_leases
import autonomous_drafts
import autonomous_draft_reviews
import autonomous_handoff


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_goal_steps (
        goal TEXT NOT NULL, position INTEGER NOT NULL,
        title TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending', job TEXT,
        evidence TEXT NOT NULL DEFAULT '[]',
        PRIMARY KEY(goal, position))""")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS autonomous_goal_step_job ON autonomous_goal_steps(job)")
    autonomous_work_leases.initialize(db)
    autonomous_drafts.initialize(db)
    autonomous_draft_reviews.initialize(db)


def list_steps(db, request_id):
    autonomous_goals.get(db, request_id)
    return [dict(position=row[0], title=row[1], room=row[2], agent=row[3],
                 status=row[4], job=row[5], evidence=json.loads(row[6]))
            for row in db.execute("""SELECT position,title,room,agent,status,job,evidence
                FROM autonomous_goal_steps WHERE goal=? ORDER BY position""", (request_id,))]


def plan(db, request_id, steps):
    goal = autonomous_goals.get(db, request_id)
    if goal["state"] != "planned" or datetime.now(timezone.utc) >= datetime.fromisoformat(goal["deadline"]):
        raise ValueError("Only active planned goals can receive a plan")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 20:
        raise ValueError("A plan requires 1..20 steps")
    normalized = []
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError("Invalid step")
        title, room, agent = (step.get(key) for key in ("title", "room", "agent"))
        if any(not isinstance(value, str) or not value.strip() or len(value) > limit
               for value, limit in ((title, 200), (room, 80), (agent, 100))):
            raise ValueError("Each step requires a title, room and agent")
        normalized.append((request_id, index, title.strip(), room.strip(), agent.strip()))
    if db.execute("SELECT 1 FROM autonomous_goal_steps WHERE goal=? LIMIT 1", (request_id,)).fetchone():
        raise ValueError("Goal plan already exists")
    # A savepoint keeps the entire plan atomic even for callers that catch
    # exceptions without rolling back their outer transaction.
    db.execute("SAVEPOINT autonomous_plan")
    try:
        for goal_id, position, title, room, agent in normalized:
            inserted = db.execute("""INSERT INTO autonomous_goal_steps
                (goal,position,title,room,agent)
                SELECT ?,?,?,?,? WHERE EXISTS (
                    SELECT 1 FROM autonomous_goals
                    WHERE id=? AND state='planned' AND deadline>?)""",
                (goal_id, position, title, room, agent, request_id,
                 datetime.now(timezone.utc).isoformat()))
            if inserted.rowcount != 1:
                raise ValueError("Goal changed or expired during planning")
        result = list_steps(db, request_id)
    except Exception:
        db.execute("ROLLBACK TO SAVEPOINT autonomous_plan")
        db.execute("RELEASE SAVEPOINT autonomous_plan")
        raise
    db.execute("RELEASE SAVEPOINT autonomous_plan")
    return result


def link_job(db, request_id, position, job, require_previous=True):
    """``require_previous=False``: S25-b eş zamanlı zincir; bekleme kuralını çağıran denetler."""
    goal = autonomous_goals.get(db, request_id)
    if goal["state"] != "running" or datetime.now(timezone.utc) >= datetime.fromisoformat(goal["deadline"]):
        raise ValueError("Goal must be running within its deadline")
    if type(position) is not int or position < 0 or not isinstance(job, str) or not job:
        raise ValueError("Invalid step assignment")
    step = db.execute("""SELECT room,agent,status FROM autonomous_goal_steps
        WHERE goal=? AND position=?""", (request_id, position)).fetchone()
    if not step or step[2] != "pending":
        raise ValueError("Step is not pending")
    if require_previous and db.execute("""SELECT 1 FROM autonomous_goal_steps
        WHERE goal=? AND position<? AND status!='completed' LIMIT 1""",
                  (request_id, position)).fetchone():
        raise ValueError("Previous steps must be completed")
    assignment = db.execute("SELECT work,room,agent,state FROM company_jobs WHERE id=?", (job,)).fetchone()
    if not assignment or tuple(assignment[:3]) != (goal["work"], step[0], step[1]):
        raise ValueError("Job assignment does not match goal step")
    if assignment[3] in ("İptal", "İptal edildi", "Düzeltme istendi"):
        raise ValueError("Cancelled or rejected jobs cannot be linked to goal steps")
    if assignment[3] in ("Onaylandı", "Devredildi") and not db.execute(
            "SELECT 1 FROM company_deliveries WHERE job=? LIMIT 1", (job,)).fetchone():
        raise ValueError("Approved job requires a recorded delivery")
    # A single company job must never satisfy two autonomous goal steps.
    if db.execute("SELECT 1 FROM autonomous_goal_steps WHERE job=? LIMIT 1",
                  (job,)).fetchone():
        raise ValueError("Company job is already linked to an autonomous goal step")
    updated = db.execute("""UPDATE autonomous_goal_steps SET status='assigned',job=?
        WHERE goal=? AND position=? AND status='pending'
          AND EXISTS (SELECT 1 FROM autonomous_goals
                      WHERE id=? AND state='running' AND deadline>?)
          AND EXISTS (SELECT 1 FROM company_jobs
                      WHERE id=? AND work=? AND room=? AND agent=?
                        AND state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
                        AND (state NOT IN ('Onaylandı','Devredildi')
                             OR EXISTS (SELECT 1 FROM company_deliveries WHERE job=?)))""",
        (job, request_id, position, request_id, datetime.now(timezone.utc).isoformat(),
         job, goal["work"], step[0], step[1], job))
    if updated.rowcount != 1:
        raise ValueError("Step was changed before assignment")
    return list_steps(db, request_id)


def complete(db, request_id, position, evidence):
    goal = autonomous_goals.get(db, request_id)
    if goal["state"] != "running" or datetime.now(timezone.utc) >= datetime.fromisoformat(goal["deadline"]):
        raise ValueError("Goal must be running within its deadline")
    if type(position) is not int or position < 0:
        raise ValueError("Invalid step")
    if not isinstance(evidence, list) or not evidence or len(evidence) > 20 or any(
            not isinstance(item, str) or not item.strip() or len(item) > 1000 for item in evidence):
        raise ValueError("Step completion requires evidence")
    normalized_evidence = [item.strip() for item in evidence]
    if len(set(normalized_evidence)) != len(normalized_evidence):
        raise ValueError("Step evidence entries must be distinct")
    if any(item.startswith("approved_delivery:") for item in normalized_evidence):
        raise ValueError("Approved delivery markers are generated by the server")
    row = db.execute("""SELECT status,job,room,agent FROM autonomous_goal_steps
        WHERE goal=? AND position=?""", (request_id, position)).fetchone()
    if not row or row[0] != "assigned":
        raise ValueError("Step is not assigned")
    approved = db.execute("SELECT state,work,room,agent FROM company_jobs WHERE id=?", (row[1],)).fetchone()
    delivery = db.execute("SELECT version FROM company_deliveries WHERE job=? ORDER BY version DESC LIMIT 1",
                          (row[1],)).fetchone()
    if not approved or tuple(approved[1:]) != (goal["work"], row[2], row[3]) or approved[0] not in ("Onaylandı", "Devredildi") or not delivery:
        raise ValueError("Linked job must have an approved delivery")
    evidence = normalized_evidence + ["approved_delivery:%s:v%s" % (row[1], delivery[0])]
    updated = db.execute("""UPDATE autonomous_goal_steps SET status='completed',evidence=?
        WHERE goal=? AND position=? AND status='assigned' AND job=?
          AND EXISTS (SELECT 1 FROM autonomous_goals
                      WHERE id=? AND state='running' AND deadline>?)
          AND EXISTS (SELECT 1 FROM company_jobs
                      WHERE id=? AND state IN ('Onaylandı','Devredildi')
                        AND work=? AND room=? AND agent=?)
          AND EXISTS (SELECT 1 FROM company_deliveries
                      WHERE job=? AND version=? AND version=(
                        SELECT MAX(version) FROM company_deliveries WHERE job=?))""",
        (json.dumps(evidence, ensure_ascii=False), request_id, position, row[1],
         request_id, datetime.now(timezone.utc).isoformat(),
         row[1], goal["work"], row[2], row[3], row[1], delivery[0], row[1]))
    if updated.rowcount != 1:
        raise ValueError("Step was changed before completion")
    return list_steps(db, request_id)


def next_action(db, request_id):
    """Describe the next safe manual action; never dispatch work implicitly."""
    goal = autonomous_goals.get(db, request_id)
    steps = list_steps(db, request_id)
    if goal["state"] in ("completed", "cancelled", "expired"):
        return {"kind": "closed", "reason": goal["state"]}
    if datetime.now(timezone.utc) >= datetime.fromisoformat(goal["deadline"]):
        return {"kind": "expired", "reason": "deadline"}
    if goal["state"] == "awaiting_approval":
        return {"kind": "approval_required", "reason": "separate approval workflow"}
    if goal["state"] == "paused":
        return {"kind": "paused", "reason": "user paused goal"}
    if not steps:
        return {"kind": "plan_required", "reason": "no steps"}
    if goal["state"] == "planned":
        return {"kind": "ready_to_start", "steps": len(steps)}
    if goal["state"] != "running":
        return {"kind": "closed", "reason": "unsupported goal state"}
    for step in steps:
        if step["status"] == "completed":
            continue
        if step["status"] == "assigned":
            job = db.execute("SELECT state,work,room,agent FROM company_jobs WHERE id=?",
                             (step["job"],)).fetchone()
            if not job or tuple(job[1:]) != (goal["work"], step["room"], step["agent"]):
                return {"kind": "assignment_invalid", "position": step["position"],
                        "job": step["job"]}
            delivery = db.execute("""SELECT version FROM company_deliveries WHERE job=?
                                     ORDER BY version DESC LIMIT 1""",
                                  (step["job"],)).fetchone()
            if job[0] in ("Onaylandı", "Devredildi"):
                if not delivery:
                    return {"kind": "assignment_invalid", "position": step["position"],
                            "job": step["job"], "reason": "missing_delivery"}
                return {"kind": "verify_approved_delivery", "position": step["position"],
                        "job": step["job"], "version": delivery[0]}
            if job[0] == "Düzeltme istendi":
                return {"kind": "revision_requested", "position": step["position"],
                        "job": step["job"]}
            if job[0] in ("İptal", "İptal edildi"):
                return {"kind": "assignment_invalid", "position": step["position"],
                        "job": step["job"], "reason": "cancelled"}
            return {"kind": "await_delivery_approval", "position": step["position"],
                    "job": step["job"], "room": step["room"], "agent": step["agent"]}
        return {"kind": "assign_existing_job", "position": step["position"],
                "room": step["room"], "agent": step["agent"], "title": step["title"]}
    return {"kind": "ready_to_complete", "steps": len(steps)}


def report(db, request_id):
    """Build an evidence-based status report; no fabricated work or model claims."""
    goal = autonomous_goals.get(db, request_id)
    steps = list_steps(db, request_id)
    completed = sum(step["status"] == "completed" for step in steps)
    return {"id": request_id, "work": goal["work"], "goal": goal["goal"],
            "state": goal["state"], "deadline": goal["deadline"],
            "completed_steps": completed, "total_steps": len(steps),
            "next_action": next_action(db, request_id), "steps": steps,
            "checkpoints": goal["report"],
            "task_ownership": autonomous_work_leases.status(db, request_id),
            "meczup_handoffs": [autonomous_handoff.packet(db, request_id, step["position"])
                                for step in steps],
            "spent_cents": goal["spent_cents"],
            "budget_cents": goal["budget_cents"]}
