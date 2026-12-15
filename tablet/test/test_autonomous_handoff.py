import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_worker as worker
import autonomous_drafts as drafts
import autonomous_draft_reviews as reviews
import autonomous_handoff as handoff


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
        drafts.initialize(self.db)
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER,note TEXT)")
        goals.create(self.db,request_id="g1",work="esik",goal="Storyboard",
                     acceptance=["Scene list"],duration_seconds=3600,
                     permissions=["local_draft"])
        steps.plan(self.db,"g1",[{"title":"Draft","room":"Metin","agent":"Yazar"}])
        goals.transition(self.db,"g1","start")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                        ("j1","esik","Metin","Yazar","Açık"))
        steps.link_job(self.db,"g1",0,"j1")

    def tearDown(self):
        self.db.close()

    def test_reviewed_draft_is_not_approved_delivery(self):
        first=handoff.packet(self.db,"g1",0)
        self.assertEqual(first["next_action"],"produce_draft")
        worker.run_draft_once(self.db,"worker",lambda _:"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],"review_draft")
        reviews.review(self.db,"g1",0,1,required_phrases=["Eşik"])
        packet=handoff.packet(self.db,"g1",0)
        self.assertEqual(packet["route"],["agent","room","Meczup","user"])
        self.assertEqual(packet["next_action"],"submit_draft_through_company_delivery")
        self.assertFalse(packet["company_approved"])
        self.assertNotIn("content",str(packet))

    def test_goal_report_exposes_meczup_handoff(self):
        report=steps.report(self.db,"g1")
        self.assertEqual(report["meczup_handoffs"][0]["next_action"],"produce_draft")
        worker.run_draft_once(self.db,"worker",lambda _:"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        reviews.review(self.db,"g1",0,1,required_phrases=["Eşik"])
        report=steps.report(self.db,"g1")
        self.assertEqual(report["meczup_handoffs"][0]["next_action"],
                         "submit_draft_through_company_delivery")

    def test_paused_goal_never_advises_production_or_delivery(self):
        worker.run_draft_once(self.db,"worker",lambda _:"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        reviews.review(self.db,"g1",0,1)
        goals.transition(self.db,"g1","pause")
        packet=handoff.packet(self.db,"g1",0)
        self.assertEqual(packet["next_action"],"goal_paused")
        self.assertFalse(packet["company_approved"])

    def test_expired_goal_never_advises_production(self):
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        ("2000-01-01T00:00:00+00:00",))
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],"goal_expired")

    def test_cancelled_goal_never_advises_production(self):
        goals.transition(self.db,"g1","cancel")
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],"goal_closed")

    def test_unassigned_step_never_advises_draft_production(self):
        self.db.execute("UPDATE autonomous_goal_steps SET status='pending',job=NULL WHERE goal='g1'")
        packet=handoff.packet(self.db,"g1",0)
        self.assertEqual(packet["next_action"],"assignment_required")

    def test_missing_company_job_never_advises_draft_production(self):
        self.db.execute("DELETE FROM company_jobs WHERE id='j1'")
        packet=handoff.packet(self.db,"g1",0)
        self.assertEqual(packet["next_action"],"assignment_required")

    def test_completed_step_reports_completion_not_new_delivery(self):
        worker.run_draft_once(self.db,"worker",lambda _:"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        reviews.review(self.db,"g1",0,1)
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?,?)",
                        ("j1",1,"Manual delivery"))
        self.db.execute("UPDATE company_jobs SET state='Onaylandı' WHERE id='j1'")
        steps.complete(self.db,"g1",0,["Owner approved delivery"])
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],
                         "report_completion")

    def test_review_failure_requests_revision(self):
        worker.run_draft_once(self.db,"worker",lambda _:"short")
        reviews.review(self.db,"g1",0,1,required_phrases=["Eşik"])
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],"revise_draft")

    def test_owner_approval_is_separate(self):
        worker.run_draft_once(self.db,"worker",lambda _:"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        reviews.review(self.db,"g1",0,1)
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?,?)",
                        ("j1",1,"Manual delivery"))
        self.db.execute("UPDATE company_jobs SET state='Onay bekliyor' WHERE id='j1'")
        self.assertEqual(handoff.packet(self.db,"g1",0)["next_action"],
                         "owner_review_company_delivery")
        self.db.execute("UPDATE company_jobs SET state='Onaylandı' WHERE id='j1'")
        packet=handoff.packet(self.db,"g1",0)
        self.assertTrue(packet["company_approved"])
        self.assertEqual(packet["next_action"],"verify_step_evidence")


if __name__=="__main__":
    unittest.main()
