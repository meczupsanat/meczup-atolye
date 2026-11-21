"""Deterministic draft checks; review is evidence, never company approval."""
import hashlib
import json
from datetime import datetime, timezone
import autonomous_drafts


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS autonomous_draft_reviews (
        goal TEXT NOT NULL, position INTEGER NOT NULL, version INTEGER NOT NULL,
        sha256 TEXT NOT NULL, rules TEXT NOT NULL, passed INTEGER NOT NULL,
        findings TEXT NOT NULL, reviewed_at TEXT NOT NULL,
        PRIMARY KEY(goal,position,version),
        FOREIGN KEY(goal,position,version) REFERENCES
            autonomous_draft_artifacts(goal,position,version))""")


def review(db, goal, position, version, *, min_chars=40, required_phrases=()):
    """Assess a saved version using explicit, bounded, transparent text rules."""
    if type(position) is not int or position < 0 or type(version) is not int or version < 1:
        raise ValueError("Invalid draft version")
    if type(min_chars) is not int or not 1 <= min_chars <= 65536:
        raise ValueError("Invalid minimum length")
    if not isinstance(required_phrases,(list,tuple)) or len(required_phrases)>20 or any(
        not isinstance(p,str) or not p.strip() or len(p)>200 for p in required_phrases
    ):
        raise ValueError("Invalid required phrases")
    phrases=[p.strip() for p in required_phrases]
    if len(set(phrases))!=len(phrases):
        raise ValueError("Duplicate required phrase")
    artifact=autonomous_drafts.read(db,goal,position,version)
    content=artifact["content"]
    digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
    if digest!=artifact["sha256"]:
        raise ValueError("Draft integrity mismatch")
    findings=[]
    if len(content.strip())<min_chars:
        findings.append({"check":"min_chars","expected":min_chars,"actual":len(content.strip())})
    for phrase in phrases:
        if phrase not in content:
            findings.append({"check":"required_phrase","phrase":phrase})
    rules={"min_chars":min_chars,"required_phrases":phrases}
    passed=not findings
    now=datetime.now(timezone.utc).isoformat()
    initialize(db)
    db.execute("""INSERT INTO autonomous_draft_reviews
        (goal,position,version,sha256,rules,passed,findings,reviewed_at)
        VALUES (?,?,?,?,?,?,?,?)
        ON CONFLICT(goal,position,version) DO UPDATE SET
        sha256=excluded.sha256,rules=excluded.rules,passed=excluded.passed,
        findings=excluded.findings,reviewed_at=excluded.reviewed_at""",
        (goal,position,version,digest,json.dumps(rules,ensure_ascii=False),
         int(passed),json.dumps(findings,ensure_ascii=False),now))
    return {"goal":goal,"position":position,"version":version,
            "sha256":digest,"passed":passed,"findings":findings,
            "rules":rules,"reviewed_at":now,"artistic_acceptance":"pending"}


def latest(db,goal,position):
    """Show the review only for the latest artifact, never a stale passed version."""
    initialize(db)
    row=db.execute("""SELECT a.version,a.sha256,r.sha256,r.rules,r.passed,r.findings,r.reviewed_at
        FROM autonomous_draft_artifacts a
        LEFT JOIN autonomous_draft_reviews r ON r.goal=a.goal
          AND r.position=a.position AND r.version=a.version
        WHERE a.goal=? AND a.position=? ORDER BY a.version DESC LIMIT 1""",
        (goal,position)).fetchone()
    if row is None:
        return {"kind":"no_draft"}
    version,digest,review_digest,rules,passed,findings,at=row
    if review_digest!=digest:
        return {"kind":"unreviewed","version":version,"sha256":digest}
    return {"kind":"reviewed","version":version,"sha256":digest,
            "passed":bool(passed),"rules":json.loads(rules),
            "findings":json.loads(findings),"reviewed_at":at}
