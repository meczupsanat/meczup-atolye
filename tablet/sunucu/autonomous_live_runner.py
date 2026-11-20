"""Run one explicitly authorized metered model draft without holding SQLite locks.

The database factory must yield a transactional connection and commit on exit.
The provider call happens after the claim transaction has been committed.
"""
import json

import autonomous_dispatch_queue
import autonomous_drafts
import autonomous_model_bridge
import autonomous_work_leases


def run_once(database, holder, model_call, *, authorized=False, seconds=60,
             model=None):
    if authorized is not True:
        raise ValueError("Explicit authorization required for each paid model call")
    if not callable(model_call) or not callable(database):
        raise ValueError("Budgeted model callback and database factory required")
    if not isinstance(model,str) or not model.strip():
        raise ValueError("A registered model is required")
    if type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Lease must last 5..300 seconds")
    with database() as db:
        item=autonomous_dispatch_queue.claim_next(db,holder,seconds=seconds)
        if item is None:
            return {"kind":"idle"}
        goal,position=item["goal"],item["position"]
        token=item["ownership"]["token"]
        permissions=db.execute("SELECT permissions FROM autonomous_goals WHERE id=?",
                               (goal,)).fetchone()
        allowed=permissions and "local_draft" in json.loads(permissions[0])
        if allowed:
            job={key:item[key] for key in ("goal","position","job","room","agent")}
            prompt=autonomous_model_bridge.prompt(db,job)
            work=db.execute("SELECT work FROM autonomous_goals WHERE id=?",
                            (goal,)).fetchone()[0]
    try:
        if not allowed:
            raise ValueError("Goal does not permit local drafts")
        # No open database transaction while the metered network request runs.
        content=model_call(model,prompt,work,item["job"])
        with database() as db:
            artifact=autonomous_drafts.save(db,goal,position,holder,token,content)
        return {"kind":"draft_saved","goal":goal,"position":position,
                "job":item["job"],"artifact":artifact,"model":model}
    finally:
        with database() as db:
            try:
                autonomous_work_leases.release(db,goal,position,holder,token)
            except ValueError:
                pass
