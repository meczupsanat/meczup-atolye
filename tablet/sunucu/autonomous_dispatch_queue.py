"""Read-only, bounded dispatch candidate selection. Never invokes an agent."""
from datetime import datetime, timezone
import autonomous_work_leases


def candidates(db, *, limit=20, goal=None):
    """Return eligible assigned tasks, excluding active owners and stopped goals.

    This is an advisory queue. Claiming ownership remains a separate atomic step.
    """
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Candidate limit must be 1..100")
    if goal is not None and (not isinstance(goal,str) or not goal.strip() or len(goal)>128):
        raise ValueError("Invalid goal filter")
    now = datetime.now(timezone.utc).isoformat()
    rows = db.execute("""SELECT g.id,s.position,s.job,s.room,s.agent,g.deadline
        FROM autonomous_goals g JOIN autonomous_goal_steps s ON s.goal=g.id
        JOIN company_jobs j ON j.id=s.job AND j.work=g.work
          AND j.room=s.room AND j.agent=s.agent
        WHERE g.state='running' AND g.deadline>? AND (? IS NULL OR g.id=?)
          AND s.status='assigned' AND s.job IS NOT NULL
          AND j.state NOT IN ('İptal','İptal edildi','Düzeltme istendi')
          AND (j.state NOT IN ('Onaylandı','Devredildi') OR EXISTS (
              SELECT 1 FROM company_deliveries d WHERE d.job=j.id))
          AND NOT EXISTS (
              SELECT 1 FROM autonomous_goal_steps previous
              WHERE previous.goal=s.goal AND previous.position<s.position
                AND previous.status!='completed')
          AND NOT EXISTS (
              SELECT 1 FROM autonomous_work_leases lease
              WHERE lease.goal=s.goal AND lease.position=s.position
                AND lease.expires_at>?)
        ORDER BY g.deadline,g.created_at,s.position LIMIT ?""",
        (now,goal,goal,now,limit))
    return [dict(goal=goal,position=position,job=job,room=room,agent=agent,
                 deadline=deadline)
            for goal,position,job,room,agent,deadline in rows]


def claim_next(db, holder, *, seconds=60):
    """Atomically fence a single candidate; caller must separately run real work.

    A racing claimant can win between queue inspection and lease acquisition.
    Retry other candidates rather than bypassing lease protections.
    """
    if not isinstance(holder,str) or not holder.strip() or len(holder)>128:
        raise ValueError("Invalid worker identity")
    if type(seconds) is not int or not 5 <= seconds <= 300:
        raise ValueError("Lease must last 5..300 seconds")
    for candidate in candidates(db,limit=100):
        try:
            lease=autonomous_work_leases.claim(
                db,candidate["goal"],candidate["position"],holder,seconds=seconds)
        except ValueError:
            continue
        return dict(candidate,ownership=lease)
    return None
