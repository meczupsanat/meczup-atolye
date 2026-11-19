import sqlite3
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunucu"))
import autonomous_goals as goals


class AutonomousGoalTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        goals.initialize(self.db)
        import autonomous_steps
        autonomous_steps.initialize(self.db)
        self.kw = dict(request_id="r1", work="esik", goal="Prepare Eşik storyboard",
                       acceptance=["Scene list", "Source trace"], duration_seconds=3600,
                       budget_cents=100, permissions=["local_draft"])

    def prepare_plan(self):
        import autonomous_steps
        autonomous_steps.plan(self.db, "r1",
                              [{"title":"Draft","room":"Metin","agent":"Yazar"}])

    def test_start_requires_plan(self):
        goals.create(self.db, **self.kw)
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "start")

    def test_idempotent_contract(self):
        self.assertEqual(goals.create(self.db, **self.kw), goals.create(self.db, **self.kw))
        with self.assertRaises(ValueError):
            goals.create(self.db, **{**self.kw, "goal": "Other"})

    def test_unknown_or_sensitive_permissions_are_rejected(self):
        for operation in ("run_shell", "read_private_files", "network_upload",
                          "publish", "spend", "external_transfer"):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    goals.create(self.db, **{**self.kw, "permissions": [operation]})
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        self.assertFalse(goals.may_execute(self.db, "r1", "run_shell"))
        self.assertFalse(goals.may_execute(self.db, "r1", "publish", approved=True))

    def test_approval_gate_and_state(self):
        goals.create(self.db, **self.kw)
        self.assertFalse(goals.may_execute(self.db, "r1", "local_draft"))
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        self.assertTrue(goals.may_execute(self.db, "r1", "local_draft"))
        self.assertFalse(goals.may_execute(self.db, "r1", "publish", approved=True))
        goals.transition(self.db, "r1", "pause")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "start")
        self.assertFalse(goals.may_execute(self.db, "r1", "local_draft"))

    def test_noncompletion_transition_cannot_inject_acceptance_evidence(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "start", evidence=["pretend:done"])
        self.assertEqual(goals.get(self.db, "r1")["state"], "planned")
        self.assertEqual(goals.get(self.db, "r1")["report"], [])

    def test_budget_and_evidence(self):
        goals.create(self.db, **self.kw)
        import autonomous_steps
        autonomous_steps.plan(self.db, "r1", [{"title":"Scene list", "room":"Kurgu", "agent":"Kurgucu"}])
        goals.transition(self.db, "r1", "start")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete", cost_cents=101, evidence=["file"])
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","esik","Kurgu","Kurgucu","Onaylandı"))
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1",1))
        autonomous_steps.link_job(self.db, "r1", 0, "j1")
        autonomous_steps.complete(self.db, "r1", 0, ["file:scene-list"])
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete", evidence=["file:scene-list"])
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete", cost_cents=10, evidence=["file:scene-list", "file:source-trace"])
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete",
                             evidence=["file:scene-list", " file:scene-list "])
        self.assertEqual(goals.transition(self.db, "r1", "complete",
                                         evidence=["file:scene-list", "file:source-trace"])["state"], "completed")

    def test_completion_revalidates_delivery_at_sql_write(self):
        import autonomous_steps
        goals.create(self.db, **self.kw)
        autonomous_steps.plan(self.db, "r1", [
            {"title":"Scene list", "room":"Kurgu", "agent":"Kurgucu"}])
        goals.transition(self.db, "r1", "start")
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","esik","Kurgu","Kurgucu","Onaylandı"))
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1",1))
        autonomous_steps.link_job(self.db, "r1", 0, "j1")
        autonomous_steps.complete(self.db, "r1", 0, ["file:scene-list"])
        self.db.execute("""CREATE TRIGGER revoke_delivery_before_goal_completion
            BEFORE UPDATE OF state ON autonomous_goals
            WHEN NEW.state='completed'
            BEGIN
                UPDATE company_jobs SET state='Düzeltme istendi' WHERE id='j1';
            END""")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete",
                             evidence=["file:scene-list", "file:source-trace"])
        self.assertEqual(goals.get(self.db, "r1")["state"], "running")

    def test_completion_rejects_forged_step_evidence(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        self.db.execute("CREATE TABLE company_jobs (id TEXT,state TEXT,work TEXT,room TEXT,agent TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
        self.db.execute("""UPDATE autonomous_goal_steps SET status='completed',
            job='j-fake',evidence='["file:unverified"]' WHERE goal='r1'""")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete", evidence=["file:unverified"])

    def test_completion_evidence_size_is_bounded(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "complete", evidence=["x"] * 101)

    def test_transition_expired_goal_cannot_resume(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        goals.transition(self.db, "r1", "pause")
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='r1'",
                        ("2000-01-01T00:00:00+00:00",))
        self.assertEqual(goals.transition(self.db, "r1", "resume")["state"], "expired")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "resume")

    def test_checkpoint_rejects_expired_deadline(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='r1'",
                        ("2000-01-01T00:00:00+00:00",))
        with self.assertRaises(ValueError):
            goals.checkpoint(self.db, "r1", note="Late")
        self.assertEqual(goals.get(self.db, "r1")["report"], [])

    def test_checkpoint_preserves_existing_report(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        goals.checkpoint(self.db, "r1", note="First")
        goals.checkpoint(self.db, "r1", note="Second")
        self.assertEqual([entry["note"] for entry in goals.get(self.db, "r1")["report"]],
                         ["First", "Second"])

    def test_cancel_and_no_resume(self):
        goals.create(self.db, **self.kw)
        goals.transition(self.db, "r1", "cancel")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "start")

    def test_budget_limit_and_scope(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        self.assertFalse(goals.may_execute(self.db, "r1", "unlisted_tool"))
        self.assertFalse(goals.may_execute(self.db, "r1", "external_transfer", approved=True))

    def test_durable_checkpoint(self):
        goals.create(self.db, **self.kw)
        with self.assertRaises(ValueError):
            goals.checkpoint(self.db, "r1", note="not started")
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        saved = goals.checkpoint(self.db, "r1", note="Storyboard drafted", evidence="asset:local")
        self.assertEqual(saved["report"][0]["kind"], "checkpoint")
        self.assertEqual(saved["report"][0]["evidence"], "asset:local")

    def test_scoped_listing(self):
        goals.create(self.db, **self.kw)
        goals.create(self.db, **{**self.kw, "request_id": "r2", "work": "other"})
        self.assertEqual(len(goals.list_goals(self.db, "esik")), 1)
        self.assertEqual(goals.list_goals(self.db, "esik")[0]["id"], "r1")

    def test_awaiting_approval_cannot_resume_without_decision(self):
        goals.create(self.db, **self.kw)
        self.prepare_plan()
        goals.transition(self.db, "r1", "start")
        goals.transition(self.db, "r1", "request_approval")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "r1", "resume")
        self.assertFalse(goals.may_execute(self.db, "r1", "local_draft"))

    def test_reject_sensitive_permission(self):
        with self.assertRaises(ValueError):
            goals.create(self.db, **{**self.kw, "permissions": ["publish"]})


if __name__ == "__main__":
    unittest.main()
