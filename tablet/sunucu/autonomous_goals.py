"""Bounded autonomous goal contracts. No model calls, publication or spending here."""
import json
import sqlite3
from datetime import datetime, timedelta, timezone

STATES = ("planned", "running", "paused", "awaiting_approval", "completed", "cancelled", "expired")
BLOCKED_ACTIONS = frozenset(("publish", "spend", "external_message", "external_transfer",
                             "account_change", "irreversible"))
# Only implemented, locally scoped operations may enter a goal contract.
# New capabilities require an explicit server-side review before being added.
ALLOWED_OPERATIONS = frozenset(("local_draft",))


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_goals (
        id TEXT PRIMARY KEY, work TEXT NOT NULL, goal TEXT NOT NULL,
        acceptance TEXT NOT NULL, permissions TEXT NOT NULL,
        duration_seconds INTEGER NOT NULL, budget_cents INTEGER NOT NULL,
        spent_cents INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL,
        created_at TEXT NOT NULL, deadline TEXT NOT NULL,
        report TEXT NOT NULL DEFAULT '[]')""")
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_goal_decisions (
        request_id TEXT PRIMARY KEY,goal TEXT NOT NULL,decision TEXT NOT NULL,
        note TEXT NOT NULL,created TEXT NOT NULL)""")


def resolve_approval(db, request_id, *, decision_id, decision, note, confirmed=False):
    """Resolve only the local wait. This never grants spending or external rights."""
    if confirmed is not True or decision not in ('continue_local','cancel'):
        raise ValueError('Hedef kararı açıkça onaylanmalı.')
    if not isinstance(decision_id,str) or not 1<=len(decision_id)<=128:
        raise ValueError('Tekil karar kimliği gerekli.')
    if not isinstance(note,str) or not note.strip() or len(note)>1000:
        raise ValueError('Kararın gerekçesini yaz.')
    old=db.execute('SELECT goal,decision,note FROM autonomous_goal_decisions WHERE request_id=?',
                   (decision_id,)).fetchone()
    if old:
        if tuple(old)!=(request_id,decision,note.strip()):raise ValueError('Karar kimliği farklı içerikle kullanıldı.')
        return get(db,request_id)
    goal=get(db,request_id)
    if goal['state']!='awaiting_approval':raise ValueError('Hedef bu kararı beklemiyor.')
    if _now()>=datetime.fromisoformat(goal['deadline']):
        raise ValueError('Hedefin süresi doldu. Yeni süreli hedef oluştur.')
    state='running' if decision=='continue_local' else 'cancelled'
    changed=db.execute("UPDATE autonomous_goals SET state=? WHERE id=? AND state='awaiting_approval' AND deadline>?",
                        (state,request_id,_now().isoformat()))
    if changed.rowcount!=1:raise ValueError('Hedef değişti, kararı yeniden aç.')
    db.execute('INSERT INTO autonomous_goal_decisions VALUES(?,?,?,?,?)',
                (decision_id,request_id,decision,note.strip(),_now().isoformat()))
    return get(db,request_id)


def _now():
    return datetime.now(timezone.utc)


def create(db, *, request_id, work, goal, acceptance, duration_seconds,
           budget_cents=0, permissions=()):
    if not isinstance(request_id, str) or not request_id.strip() or not 1 <= len(request_id) <= 128:
        raise ValueError("Invalid request id")
    if not isinstance(work, str) or not work or len(work) > 64:
        raise ValueError("Invalid work")
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 4000:
        raise ValueError("Invalid goal")
    if not isinstance(acceptance, list) or not 1 <= len(acceptance) <= 20 or any(
            not isinstance(x, str) or not x.strip() or len(x) > 500 for x in acceptance):
        raise ValueError("Acceptance checks required")
    if type(duration_seconds) is not int or not 60 <= duration_seconds <= 86400:
        raise ValueError("Duration must be 60..86400 seconds")
    if type(budget_cents) is not int or not 0 <= budget_cents <= 100_000_000:
        raise ValueError("Invalid budget")
    if not isinstance(permissions, (list, tuple)) or len(permissions) > 50 or any(
            not isinstance(x, str) or x not in ALLOWED_OPERATIONS for x in permissions):
        raise ValueError("Sensitive actions require separate approval")
    if len(set(permissions)) != len(permissions):
        raise ValueError("Duplicate permissions")
    now = _now()
    payload = (request_id, work, goal.strip(), json.dumps(acceptance, ensure_ascii=False),
               json.dumps(sorted(set(permissions))), duration_seconds, budget_cents,
               "planned", now.isoformat(), (now + timedelta(seconds=duration_seconds)).isoformat())
    db.execute("""INSERT OR IGNORE INTO autonomous_goals
        (id,work,goal,acceptance,permissions,duration_seconds,budget_cents,state,created_at,deadline)
        VALUES (?,?,?,?,?,?,?,?,?,?)""", payload)
    row = get(db, request_id)
    if row["work"] != work or row["goal"] != goal.strip() or row["acceptance"] != acceptance or (
            row["duration_seconds"] != duration_seconds or row["budget_cents"] != budget_cents or
            row["permissions"] != sorted(set(permissions))):
        raise ValueError("Request id already used with a different contract")
    return row


def get(db, request_id):
    cursor = db.execute("SELECT * FROM autonomous_goals WHERE id=?", (request_id,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError("Goal not found")
    result = dict(zip((column[0] for column in cursor.description), row))
    for key in ("acceptance", "permissions", "report"):
        result[key] = json.loads(result[key])
    return result


def transition(db, request_id, action, *, cost_cents=0, evidence=None):
    goal = get(db, request_id)
    if goal["state"] in ("completed", "cancelled", "expired"):
        raise ValueError("Goal is closed")
    if _now() >= datetime.fromisoformat(goal["deadline"]):
        updated = db.execute("""UPDATE autonomous_goals SET state='expired'
            WHERE id=? AND state=? AND deadline<=?""",
            (request_id, goal["state"], _now().isoformat()))
        if updated.rowcount != 1:
            raise ValueError("Goal changed while expiring; refresh and retry")
        return get(db, request_id)
    allowed = {
        "start": (("planned",), "running"),
        "pause": (("running",), "paused"),
        "request_approval": (("running",), "awaiting_approval"),
        "resume": (("paused",), "running"),
        # Approval-waiting goals must use a separate action-scoped approval workflow.
        "cancel": (("planned", "running", "paused", "awaiting_approval"), "cancelled"),
        "complete": (("running",), "completed"),
    }
    if action not in allowed or goal["state"] not in allowed[action][0]:
        raise ValueError("Invalid state transition")
    if type(cost_cents) is not int or cost_cents < 0 or goal["spent_cents"] + cost_cents > goal["budget_cents"]:
        raise ValueError("Budget exceeded")
    if cost_cents:
        raise ValueError("Costs require a separately verified accounting record")
    if action == "start" and goal["state"] == "planned":
        if not db.execute("SELECT 1 FROM autonomous_goal_steps WHERE goal=? LIMIT 1",
                          (request_id,)).fetchone():
            raise ValueError("A goal needs a work plan before starting")
    if action == "complete":
        steps = db.execute("""SELECT status,job,evidence,room,agent FROM autonomous_goal_steps
                              WHERE goal=? ORDER BY position""", (request_id,)).fetchall()
        if not steps:
            raise ValueError("A goal must have a verified work plan before completion")
        if any(row[0] != "completed" for row in steps):
            raise ValueError("All planned steps must be approved before goal completion")
        for status, job, stored, room, agent in steps:
            proof = json.loads(stored)
            approved = db.execute("""SELECT state,work,room,agent FROM company_jobs WHERE id=?""",
                                  (job,)).fetchone()
            delivery = db.execute("""SELECT version FROM company_deliveries WHERE job=?
                                     ORDER BY version DESC LIMIT 1""", (job,)).fetchone()
            if not approved or tuple(approved[1:]) != (goal["work"], room, agent) or approved[0] not in ("Onaylandı", "Devredildi") or not delivery or (
                    "approved_delivery:%s:v%s" % (job, delivery[0])) not in proof:
                raise ValueError("Each completed step needs a matching approved delivery")
    if action == "complete":
        # The goal's acceptance contract is independent of step delivery evidence.
        # Require explicit evidence for each user-defined acceptance check.
        if not isinstance(evidence, list) or len(evidence) != len(goal["acceptance"]):
            raise ValueError("Each acceptance check needs exactly one completion evidence item")
    if action == "complete" and (not isinstance(evidence, list) or not evidence):
        raise ValueError("Evidence required for completion")
    if action == "complete" and len(evidence) > 100:
        raise ValueError("Too many completion evidence items")
    if action == "complete":
        for item in evidence:
            if not isinstance(item, str) or not item.strip() or len(item) > 1000:
                raise ValueError("Invalid completion evidence")
        if len(set(item.strip() for item in evidence)) != len(evidence):
            raise ValueError("Each acceptance check requires distinct evidence")
    report = goal["report"]
    previous_report = json.dumps(report, ensure_ascii=False)
    if len(report) >= 500 or (isinstance(evidence, list) and len(report) + len(evidence) > 500):
        raise ValueError("Report limit reached")
    if evidence is not None:
        if action != "complete":
            raise ValueError("Only goal completion may submit acceptance evidence")
        if not isinstance(evidence, list) or any(not isinstance(item, str) or not item or len(item) > 1000 for item in evidence):
            raise ValueError("Invalid evidence")
        report.extend(evidence)
    completion_guard = """
          AND EXISTS (SELECT 1 FROM autonomous_goal_steps WHERE goal=?)
          AND NOT EXISTS (
              SELECT 1 FROM autonomous_goal_steps AS step
              LEFT JOIN company_jobs AS job ON job.id=step.job
              WHERE step.goal=? AND (
                  step.status!='completed' OR job.id IS NULL
                  OR job.work!=autonomous_goals.work
                  OR job.room!=step.room OR job.agent!=step.agent
                  OR job.state NOT IN ('Onaylandı','Devredildi')
                  OR NOT EXISTS (
                      SELECT 1 FROM company_deliveries AS delivery
                      WHERE delivery.job=step.job
                        AND delivery.version=(
                            SELECT MAX(version) FROM company_deliveries
                            WHERE job=step.job)
                        AND instr(step.evidence,
                            'approved_delivery:' || step.job || ':v' ||
                            delivery.version || '"')>0
                  )
              )
          )""" if action == "complete" else ""
    updated = db.execute("""UPDATE autonomous_goals
        SET state=?,spent_cents=?,report=?
        WHERE id=? AND state=? AND report=? AND deadline>?""" + completion_guard,
        (allowed[action][1], goal["spent_cents"] + cost_cents,
         json.dumps(report, ensure_ascii=False), request_id, goal["state"],
         previous_report, _now().isoformat()) +
        ((request_id, request_id) if action == "complete" else ()))
    if updated.rowcount != 1:
        raise ValueError("Goal changed during transition; refresh and retry")
    return get(db, request_id)


def checkpoint(db, request_id, *, note, evidence=None):
    """Append a durable progress observation without claiming completion."""
    goal = get(db, request_id)
    if goal["state"] != "running" or _now() >= datetime.fromisoformat(goal["deadline"]):
        raise ValueError("Goal is not running")
    if not isinstance(note, str) or not note.strip() or len(note) > 1000:
        raise ValueError("Invalid checkpoint")
    if evidence is not None and (not isinstance(evidence, str) or len(evidence) > 1000):
        raise ValueError("Invalid checkpoint evidence")
    entry = {"kind": "checkpoint", "note": note.strip(), "evidence": evidence,
             "at": _now().isoformat()}
    report = goal["report"]
    if len(report) >= 500:
        raise ValueError("Checkpoint limit reached")
    previous_report = json.dumps(report, ensure_ascii=False)
    report.append(entry)
    updated = db.execute("""UPDATE autonomous_goals SET report=?
        WHERE id=? AND state='running' AND report=? AND deadline>?""",
        (json.dumps(report, ensure_ascii=False), request_id, previous_report,
         _now().isoformat()))
    if updated.rowcount != 1:
        raise ValueError("Goal changed or expired during checkpoint; refresh and retry")
    return get(db, request_id)


def list_goals(db, work, limit=50):
    """List the latest goal contracts within one validated work scope."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid limit")
    ids = [row[0] for row in db.execute(
        "SELECT id FROM autonomous_goals WHERE work=? ORDER BY created_at DESC LIMIT ?",
        (work, limit))]
    return [get(db, identity) for identity in ids]


def may_execute(db, request_id, operation, *, approved=False):
    goal = get(db, request_id)
    if goal["state"] != "running" or _now() >= datetime.fromisoformat(goal["deadline"]):
        return False
    if operation in BLOCKED_ACTIONS:
        return False  # A separate server-side, action-scoped approval gate is required.
    return operation in ALLOWED_OPERATIONS and operation in goal["permissions"]
