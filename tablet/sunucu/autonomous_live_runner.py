"""Run one explicitly authorized metered model draft without holding SQLite locks.

The database factory must yield a transactional connection and commit on exit.
The provider call happens after the claim transaction has been committed.
"""
import json

import autonomous_dispatch_queue
import autonomous_drafts
import autonomous_draft_reviews
import autonomous_model_bridge
import autonomous_work_leases


def run_once(database, holder, model_call, *, authorized=False, seconds=60,
             model=None, target_goal=None, min_chars=1, required_phrases=()):
    if authorized is not True:
        raise ValueError("Explicit authorization required for each paid model call")
    if not callable(model_call) or not callable(database):
        raise ValueError("Budgeted model callback and database factory required")
    if not isinstance(model,str) or not model.strip():
        raise ValueError("A registered model is required")
    if type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Lease must last 5..300 seconds")
    if type(min_chars) is not int or not 1 <= min_chars <= 65536:
        raise ValueError("Invalid minimum length")
    if not isinstance(required_phrases,(tuple,list)) or len(required_phrases)>20 or any(
        not isinstance(p,str) or not p.strip() or len(p)>200 for p in required_phrases):
        raise ValueError("Invalid required phrases")
    phrases=[p.strip() for p in required_phrases]
    if len(set(phrases))!=len(phrases):
        raise ValueError("Duplicate required phrase")
    if target_goal is not None and (not isinstance(target_goal,str) or not target_goal.strip()):
        raise ValueError("Invalid target goal")
    with database() as db:
        if target_goal is None:
            item=autonomous_dispatch_queue.claim_next(db,holder,seconds=seconds)
        else:
            item=None
            for candidate in autonomous_dispatch_queue.candidates(db,limit=100):
                if candidate["goal"]!=target_goal:
                    continue
                try:
                    lease=autonomous_work_leases.claim(
                        db,candidate["goal"],candidate["position"],holder,seconds=seconds)
                except ValueError:
                    continue
                item=dict(candidate,ownership=lease)
                break
        if item is None:
            return {"kind":"idle"}
        goal,position=item["goal"],item["position"]
        token=item["ownership"]["token"]
        permissions=db.execute("SELECT permissions FROM autonomous_goals WHERE id=?",
                               (goal,)).fetchone()
        allowed=permissions and "local_draft" in json.loads(permissions[0])
        if allowed:
            job={key:item[key] for key in ("goal","position","job","room","agent")}
            previous=autonomous_draft_reviews.latest(db,goal,position)
            feedback=(previous["findings"] if previous["kind"]=="reviewed"
                      and not previous["passed"] else None)
            prompt=autonomous_model_bridge.prompt(db,job,feedback=feedback)
            work=db.execute("SELECT work FROM autonomous_goals WHERE id=?",
                            (goal,)).fetchone()[0]
    try:
        if not allowed:
            raise ValueError("Goal does not permit local drafts")
        # No open database transaction while the metered network request runs.
        content=model_call(model,prompt,work,item["job"])
        with database() as db:
            artifact=autonomous_drafts.save(db,goal,position,holder,token,content)
            review=autonomous_draft_reviews.review(
                db,goal,position,artifact["version"],min_chars=min_chars,
                required_phrases=phrases)
        return {"kind":"draft_reviewed","goal":goal,"position":position,
                "job":item["job"],"artifact":artifact,"review":review,"model":model}
    finally:
        with database() as db:
            try:
                autonomous_work_leases.release(db,goal,position,holder,token)
            except ValueError:
                pass
