"""Bounded draft -> review -> revision cycle, never company approval.

Only trusted local callbacks may be supplied. No model or network is invoked.
"""
import autonomous_draft_reviews
import autonomous_drafts
import autonomous_worker


def revise(db, holder, draft_fn, *, min_chars=1, required_phrases=(),
           max_attempts=3, seconds=60):
    """Attempt up to max_attempts local drafts with transparent review feedback.

    The callback gets (job_metadata, feedback), where feedback is None for the
    first attempt and otherwise the prior review findings. It must be trusted
    local-only code; this function does not sandbox it.
    """
    if not callable(draft_fn):
        raise ValueError("A trusted local draft function is required")
    if type(max_attempts) is not int or not 1 <= max_attempts <= 5:
        raise ValueError("Attempt limit must be 1..5")
    # Validate rules before invoking any callback or claiming ownership.
    if type(min_chars) is not int or not 1 <= min_chars <= 65536:
        raise ValueError("Invalid minimum length")
    if not isinstance(required_phrases,(tuple,list)) or len(required_phrases)>20 or any(
        not isinstance(p,str) or not p.strip() or len(p)>200 for p in required_phrases
    ):
        raise ValueError("Invalid required phrases")
    phrases=[p.strip() for p in required_phrases]
    if len(set(phrases))!=len(phrases):
        raise ValueError("Duplicate required phrase")
    if type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Lease must last 5..300 seconds")

    attempts=[]
    feedback=None
    selected=None
    for _ in range(max_attempts):
        def produce(job):
            nonlocal selected
            if selected is not None and (
                job["goal"]!=selected["goal"] or
                job["position"]!=selected["position"]
            ):
                raise ValueError("Revision target changed")
            selected=job
            return draft_fn(dict(job), None if feedback is None else list(feedback))
        result=autonomous_worker.run_draft_once(db,holder,produce,seconds=seconds)
        if result["kind"]=="idle":
            return {"kind":"idle" if not attempts else "interrupted",
                    "attempts":attempts}
        artifact=result["artifact"]
        review=autonomous_draft_reviews.review(
            db,result["goal"],result["position"],artifact["version"],
            min_chars=min_chars,required_phrases=phrases)
        attempts.append({"version":artifact["version"],"sha256":artifact["sha256"],
                         "passed":review["passed"],"findings":review["findings"]})
        if review["passed"]:
            return {"kind":"passed","goal":result["goal"],"position":result["position"],
                    "attempts":attempts}
        feedback=review["findings"]
    return {"kind":"needs_review","goal":selected["goal"],
            "position":selected["position"],"attempts":attempts}
