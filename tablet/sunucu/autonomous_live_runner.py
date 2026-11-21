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


def run_once(database, holder, model_call, *, authorized=False, seconds=300,
             model=None, target_goal=None, min_chars=1, required_phrases=(), approved_context=None):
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
    # Claim ownership in its own committed transaction. All later preparation
    # and provider errors must release the lease.
    with database() as db:
        if target_goal is None:
            item=autonomous_dispatch_queue.claim_next(db,holder,seconds=seconds)
        else:
            item=None
            for candidate in autonomous_dispatch_queue.candidates(db,limit=100,goal=target_goal):
                if candidate["goal"]!=target_goal:
                    continue
                if approved_context and (candidate['job'], candidate['position']) != (
                        approved_context['job'], approved_context['position']):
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
    try:
        with database() as db:
            row=db.execute("""SELECT g.permissions,g.work,j.state
                FROM autonomous_goals g
                JOIN autonomous_goal_steps s ON s.goal=g.id AND s.position=?
                JOIN company_jobs j ON j.id=s.job AND j.work=g.work
                WHERE g.id=? AND j.id=?""",(position,goal,item["job"])).fetchone()
            if not row or "local_draft" not in json.loads(row[0]):
                raise ValueError("Goal does not permit local drafts")
            if row[2] != "Açık":
                return {"kind":"not_draftable","goal":goal,"position":position}
            previous=autonomous_draft_reviews.latest(db,goal,position)
            if approved_context and previous != approved_context['previous']:
                raise ValueError('Taslak sürümü değişti. Yeniden önizle.')
            rules={"min_chars":min_chars,"required_phrases":phrases}
            if previous["kind"]=="reviewed" and previous["rules"]==rules:
                if previous["passed"]:
                    return {"kind":"already_reviewed","goal":goal,"position":position,
                            "version":previous["version"]}
            elif previous["kind"] in ("reviewed","unreviewed"):
                # Never pay for a new draft before evaluating the existing
                # version against the requested rules, including relaxed rules.
                updated=autonomous_draft_reviews.review(
                    db,goal,position,previous["version"],min_chars=min_chars,
                    required_phrases=phrases)
                return {"kind":"existing_draft_rechecked","goal":goal,
                        "position":position,"version":previous["version"],
                        "review":updated}
            if len(autonomous_drafts.list_versions(db,goal,position))>=20:
                raise ValueError("Draft version limit reached")
            job={key:item[key] for key in ("goal","position","job","room","agent")}
            feedback=(previous["findings"] if previous["kind"]=="reviewed"
                      and not previous["passed"] else None)
            prompt=autonomous_model_bridge.prompt(db,job,feedback=feedback)
            work=row[1]
            if approved_context:
                import model_usage
                import workspace_tools as studio
                studio.scope(db, {**job, 'work':work})
                if prompt != approved_context['prompt'] or model_usage.budget(db, work) != approved_context['budget_micros']:
                    raise ValueError('Model bağlamı veya bütçe değişti. Yeniden önizle.')
        # No SQLite transaction is held during this metered network call.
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
