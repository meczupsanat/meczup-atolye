"""Durable step planning and approved job linkage for bounded goals."""
import json
from datetime import datetime, timezone
import autonomous_goals


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_goal_steps (
        goal TEXT NOT NULL, position INTEGER NOT NULL,
        title TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending', job TEXT,
        evidence TEXT NOT NULL DEFAULT '[]',
        PRIMARY KEY(goal, position))""")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS autonomous_goal_step_job ON autonomous_goal_steps(job)")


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
    db.executemany("""INSERT INTO autonomous_goal_steps
        (goal,position,title,room,agent) VALUES (?,?,?,?,?)""", normalized)
    return list_steps(db, request_id)


def link_job(db, request_id, position, job):
    goal = autonomous_goals.get(db, request_id)
    if goal["state"] != "running" or datetime.now(timezone.utc) >= datetime.fromisoformat(goal["deadline"]):
        raise ValueError("Goal must be running within its deadline")
    if type(position) is not int or position < 0 or not isinstance(job, str) or not job:
        raise ValueError("Invalid step assignment")
    step = db.execute("""SELECT room,agent,status FROM autonomous_goal_steps
        WHERE goal=? AND position=?""", (request_id, position)).fetchone()
    if not step or step[2] != "pending":
        raise ValueError("Step is not pending")
    if db.execute("""SELECT 1 FROM autonomous_goal_steps
        WHERE goal=? AND position<? AND status!='completed' LIMIT 1""",
                  (request_id, position)).fetchone():
        raise ValueError("Previous steps must be completed")
    assignment = db.execute("SELECT work,room,agent FROM company_jobs WHERE id=?", (job,)).fetchone()
    if not assignment or tuple(assignment) != (goal["work"], step[0], step[1]):
        raise ValueError("Job assignment does not match goal step")
    db.execute("""UPDATE autonomous_goal_steps SET status='assigned',job=?
        WHERE goal=? AND position=?""", (job, request_id, position))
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
    row = db.execute("""SELECT status,job FROM autonomous_goal_steps
        WHERE goal=? AND position=?""", (request_id, position)).fetchone()
    if not row or row[0] != "assigned":
        raise ValueError("Step is not assigned")
    approved = db.execute("SELECT state FROM company_jobs WHERE id=?", (row[1],)).fetchone()
    delivery = db.execute("SELECT version FROM company_deliveries WHERE job=? ORDER BY version DESC LIMIT 1",
                          (row[1],)).fetchone()
    if not approved or approved[0] not in ("Onaylandı", "Devredildi") or not delivery:
        raise ValueError("Linked job must have an approved delivery")
    evidence = evidence + ["approved_delivery:%s:v%s" % (row[1], delivery[0])]
    db.execute("""UPDATE autonomous_goal_steps SET status='completed',evidence=?
        WHERE goal=? AND position=?""",
        (json.dumps(evidence, ensure_ascii=False), request_id, position))
    return list_steps(db, request_id)
