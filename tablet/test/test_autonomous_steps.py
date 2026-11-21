import sqlite3
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps


class StepTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
        goals.create(self.db, request_id="g1", work="esik", goal="Storyboard",
                     acceptance=["Scene list"], duration_seconds=3600,
                     permissions=["local_draft"])

    def test_plan_rolls_back_all_steps_on_midway_insert_failure(self):
        self.db.execute("""CREATE TRIGGER reject_second_goal_step
            BEFORE INSERT ON autonomous_goal_steps WHEN NEW.position=1
            BEGIN SELECT RAISE(ABORT, 'second step rejected'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            steps.plan(self.db, "g1", [
                {"title":"First","room":"Metin","agent":"Yazar"},
                {"title":"Second","room":"Metin","agent":"Yazar"}])
        self.assertEqual(steps.list_steps(self.db, "g1"), [])
        self.db.execute("DROP TRIGGER reject_second_goal_step")
        self.assertEqual(len(steps.plan(self.db, "g1", [
            {"title":"First","room":"Metin","agent":"Yazar"}])), 1)

    def test_expired_goal_cannot_accept_plan(self):
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        ("2000-01-01T00:00:00+00:00",))
        with self.assertRaises(ValueError):
            steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        self.assertEqual(steps.list_steps(self.db, "g1"), [])

    def test_started_goal_cannot_be_replanned(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        with self.assertRaises(ValueError):
            steps.plan(self.db, "g1", [{"title":"Other","room":"Metin","agent":"Yazar"}])
        self.assertEqual(len(steps.list_steps(self.db, "g1")), 1)

    def test_user_cannot_forge_delivery_marker_or_repeat_step_evidence(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Onaylandı"))
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1", 2))
        steps.link_job(self.db, "g1", 0, "j1")
        for evidence in (["approved_delivery:j1:v2"],
                         ["file:one", " file:one "],
                         ["file:one", "approved_delivery:j1:v999"]):
            with self.subTest(evidence=evidence):
                with self.assertRaises(ValueError):
                    steps.complete(self.db, "g1", 0, evidence)
        self.assertEqual(steps.list_steps(self.db, "g1")[0]["status"], "assigned")
        result = steps.complete(self.db, "g1", 0, [" file:one "])
        self.assertEqual(result[0]["evidence"],
                         ["file:one", "approved_delivery:j1:v2"])

    def test_approved_job_without_delivery_cannot_be_linked(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Onaylandı"))
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g1", 0, "j1")
        self.assertEqual(steps.list_steps(self.db, "g1")[0]["status"], "pending")
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1", 1))
        self.assertEqual(steps.link_job(self.db, "g1", 0, "j1")[0]["status"], "assigned")

    def test_link_job_rejects_reassigned_job(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        self.db.execute("UPDATE company_jobs SET agent='Wrong' WHERE id='j1'")
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g1", 0, "j1")
        self.assertEqual(steps.list_steps(self.db, "g1")[0]["status"], "pending")

    def test_rejected_job_cannot_be_linked(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j-rejected", "esik", "Metin", "Yazar", "Düzeltme istendi"))
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g1", 0, "j-rejected")

    def test_one_job_cannot_be_reused_across_goals(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        goals.create(self.db, request_id="g2", work="esik", goal="Other goal",
                     acceptance=["Draft"], duration_seconds=3600,
                     permissions=["local_draft"])
        steps.plan(self.db, "g2", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g2", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g2", 0, "j1")

    def test_advisor_reports_invalid_assignment(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE company_jobs SET room='Other' WHERE id='j1'")
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "assignment_invalid")

    def test_advisor_rejects_approved_job_without_delivery(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE company_jobs SET state='Onaylandı' WHERE id='j1'")
        action = steps.next_action(self.db, "g1")
        self.assertEqual(action["kind"], "assignment_invalid")
        self.assertEqual(action["reason"], "missing_delivery")

    def test_advisor_reports_cancelled_assignment(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE company_jobs SET state='İptal' WHERE id='j1'")
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "assignment_invalid")

    def test_advisor_reports_requested_revision(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE company_jobs SET state='Düzeltme istendi' WHERE id='j1'")
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "revision_requested")

    def test_reassigned_job_cannot_complete_step(self):
        plan = [{"title": "Draft", "room": "Metin", "agent": "Yazar"}]
        steps.plan(self.db, "g1", plan)
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1", "esik", "Metin", "Yazar", "Açık"))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE company_jobs SET agent='Baska',state='Onaylandı' WHERE id='j1'")
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1", 1))
        with self.assertRaises(ValueError):
            steps.complete(self.db, "g1", 0, ["file:draft"])

    def test_order_and_approved_delivery(self):
        plan = [{"title":"Research", "room":"Metin", "agent":"Yazar"},
                {"title":"Storyboard", "room":"Kurgu", "agent":"Kurgucu"}]
        self.assertEqual(len(steps.plan(self.db, "g1", plan)), 2)
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "ready_to_start")
        with self.assertRaises(ValueError):
            steps.plan(self.db, "g1", plan)
        goals.transition(self.db, "g1", "start")
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "assign_existing_job")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","esik","Metin","Yazar","Açık"))
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j2","esik","Kurgu","Kurgucu","Onaylandı"))
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g1", 1, "j2")
        steps.link_job(self.db, "g1", 0, "j1")
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "await_delivery_approval")
        with self.assertRaises(ValueError):
            goals.transition(self.db, "g1", "complete", evidence=["premature"])
        with self.assertRaises(ValueError):
            steps.complete(self.db, "g1", 0, ["file"])
        self.db.execute("UPDATE company_jobs SET state='Onaylandı' WHERE id='j1'")
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1",1))
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "verify_approved_delivery")
        steps.complete(self.db, "g1", 0, ["file:research"])
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j2",1))
        steps.link_job(self.db, "g1", 1, "j2")
        self.assertEqual(steps.complete(self.db, "g1", 1, ["file:scenes"])[1]["status"], "completed")
        self.assertEqual(steps.report(self.db, "g1")["completed_steps"], 2)
        self.assertEqual(steps.next_action(self.db, "g1")["kind"], "ready_to_complete")
        self.assertEqual(goals.transition(self.db, "g1", "complete", evidence=["file:scenes"])["state"], "completed")

    def test_expired_goal_rejects_step_completion(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","esik","Metin","Yazar","Onaylandı"))
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j1",1))
        steps.link_job(self.db, "g1", 0, "j1")
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        ("2000-01-01T00:00:00+00:00",))
        with self.assertRaises(ValueError):
            steps.complete(self.db, "g1", 0, ["file:approved"])

    def test_wrong_assignment_rejected(self):
        steps.plan(self.db, "g1", [{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db, "g1", "start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","other","Metin","Yazar","Onaylandı"))
        with self.assertRaises(ValueError):
            steps.link_job(self.db, "g1", 0, "j1")


if __name__ == "__main__":
    unittest.main()
