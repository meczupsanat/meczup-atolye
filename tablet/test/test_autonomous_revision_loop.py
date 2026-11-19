import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_revision_loop as loop
import autonomous_drafts as drafts
import autonomous_draft_reviews as reviews
import autonomous_work_leases as leases


class RevisionLoopTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
        drafts.initialize(self.db)
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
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

    def test_feedback_drives_second_draft_and_stops_on_pass(self):
        seen=[]
        def draft(job,feedback):
            seen.append(feedback)
            return "Eşik taslağı" if feedback is None else "Eşik taslağı, ses"
        result=loop.revise(self.db,"worker",draft,required_phrases=["Eşik","ses"])
        self.assertEqual(result["kind"],"passed")
        self.assertEqual(len(result["attempts"]),2)
        self.assertEqual(seen[1],[{"check":"required_phrase","phrase":"ses"}])
        self.assertEqual(drafts.read(self.db,"g1",0,2)["content"],"Eşik taslağı, ses")
        self.assertTrue(reviews.latest(self.db,"g1",0)["passed"])
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM company_deliveries").fetchone()[0],0)

    def test_exhaustion_does_not_approve(self):
        result=loop.revise(self.db,"worker",lambda job,feedback:"short",
                           required_phrases=["missing"],max_attempts=2)
        self.assertEqual(result["kind"],"needs_review")
        self.assertEqual(len(result["attempts"]),2)
        self.assertFalse(reviews.latest(self.db,"g1",0)["passed"])

    def test_pause_after_first_draft_interrupts(self):
        def draft(job,feedback):
            if feedback is not None:
                self.fail("Second callback must not execute")
            return "first"
        # A review failure is recorded, but a paused goal is never dispatched.
        result=loop.revise(self.db,"worker",draft,required_phrases=["missing"],
                           max_attempts=1)
        self.assertEqual(result["kind"],"needs_review")
        goals.transition(self.db,"g1","pause")
        self.assertEqual(loop.revise(self.db,"worker",draft)["kind"],"idle")

    def test_invalid_rules_do_not_claim(self):
        with self.assertRaises(ValueError):
            loop.revise(self.db,"worker",lambda *_:"draft",max_attempts=6)
        with self.assertRaises(ValueError):
            loop.revise(self.db,"worker",lambda *_:"draft",
                        required_phrases=["same","same"])
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM autonomous_work_leases").fetchone()[0],0)


if __name__=="__main__":
    unittest.main()
