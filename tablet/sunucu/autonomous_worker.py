"""One-step local draft worker boundary. No model, network or publishing built in.

The caller supplies a trusted local-only draft function. Its result is recorded as
a checkpoint, not an approved company delivery or completed autonomous step.
"""
import autonomous_dispatch_queue
import autonomous_drafts
import autonomous_work_leases


def run_once(db, holder, draft_fn, *, seconds=60):
    """Run one explicitly supplied local draft callback with fenced ownership.

    The callback receives only the selected job metadata and must not write to
    the database, perform external actions or mutate the lease. The caller must
    enforce those constraints; this module does not sandbox arbitrary Python.
    """
    if not callable(draft_fn):
        raise ValueError("A trusted local draft function is required")
    item = autonomous_dispatch_queue.claim_next(db, holder, seconds=seconds)
    if item is None:
        return {"kind": "idle"}
    lease = item["ownership"]
    goal, position, token = item["goal"], item["position"], lease["token"]
    try:
        permissions = db.execute(
            "SELECT permissions FROM autonomous_goals WHERE id=?", (goal,)
        ).fetchone()
        # The goal contract is the authorization boundary, not the callback.
        import json
        if not permissions or "local_draft" not in json.loads(permissions[0]):
            raise ValueError("Goal does not permit local drafting")
        payload = {key: item[key] for key in ("goal", "position", "job", "room", "agent")}
        note = draft_fn(payload)
        if not isinstance(note, str) or not note.strip() or len(note) > 1000:
            raise ValueError("Local draft callback must return a short progress note")
        recorded = autonomous_work_leases.checkpoint(
            db, goal, position, holder, token, note)
        return {"kind": "checkpoint", "goal": goal, "position": position,
                "job": item["job"], "checkpoint": recorded}
    finally:
        try:
            autonomous_work_leases.release(db, goal, position, holder, token)
        except ValueError:
            # A paused/expired/reclaimed lease is already fenced.
            pass


def run_draft_once(db, holder, draft_fn, *, seconds=60):
    """Execute one trusted local draft callback and persist its versioned result.

    This is not a sandbox: the caller must supply only audited local-only code.
    It does not approve, publish, deliver or complete the company job.
    """
    if not callable(draft_fn):
        raise ValueError("A trusted local draft function is required")
    autonomous_drafts.initialize(db)
    item = autonomous_dispatch_queue.claim_next(db, holder, seconds=seconds)
    if item is None:
        return {"kind": "idle"}
    lease = item["ownership"]
    goal, position, token = item["goal"], item["position"], lease["token"]
    try:
        import json
        row = db.execute("SELECT permissions FROM autonomous_goals WHERE id=?",
                         (goal,)).fetchone()
        if not row or "local_draft" not in json.loads(row[0]):
            raise ValueError("Goal does not permit local drafting")
        payload = {key: item[key] for key in ("goal", "position", "job", "room", "agent")}
        content = draft_fn(payload)
        artifact = autonomous_drafts.save(db, goal, position, holder, token, content)
        return {"kind": "draft_saved", "goal": goal, "position": position,
                "job": item["job"], "artifact": artifact}
    finally:
        try:
            autonomous_work_leases.release(db, goal, position, holder, token)
        except ValueError:
            pass
