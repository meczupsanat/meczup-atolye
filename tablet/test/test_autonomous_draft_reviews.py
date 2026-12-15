import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_worker as worker
import autonomous_draft_reviews as reviews
import autonomous_drafts as drafts


class DraftReviewTests(unittest.TestCase):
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

    def save(self,content):
        return worker.run_draft_once(self.db,"worker",lambda _:content)["artifact"]

    def test_pass_and_fail_with_explainable_findings(self):
        self.save("Eşik sahne taslağı")
        self.assertEqual(reviews.latest(self.db,"g1",0)["kind"],"unreviewed")
        result=reviews.review(self.db,"g1",0,1,min_chars=10,
                              required_phrases=["Eşik","ses"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["phrase"],"ses")
        passed=reviews.review(self.db,"g1",0,1,min_chars=10,
                              required_phrases=["Eşik"])
        self.assertTrue(passed["passed"])
        self.assertTrue(reviews.latest(self.db,"g1",0)["passed"])
        self.assertEqual(steps.list_steps(self.db,"g1")[0]["status"],"assigned")

    def test_new_version_invalidates_latest_pass(self):
        self.save("Eşik sahne")
        reviews.review(self.db,"g1",0,1,required_phrases=["Eşik"])
        self.save("Yeni sürüm")
        self.assertEqual(reviews.latest(self.db,"g1",0)["kind"],"unreviewed")
        self.assertEqual(reviews.latest(self.db,"g1",0)["version"],2)

    def test_tampered_content_rejected(self):
        self.save("Eşik")
        self.db.execute("""UPDATE autonomous_draft_artifacts SET content='değişti'
            WHERE goal='g1' AND position=0 AND version=1""")
        with self.assertRaises(ValueError):
            reviews.review(self.db,"g1",0,1)

    def test_bad_rules_rejected(self):
        self.save("Eşik")
        for rules in ({"min_chars":0},{"min_chars":True},
                      {"required_phrases":["x","x"]},
                      {"required_phrases":[""]}):
            with self.assertRaises(ValueError):
                reviews.review(self.db,"g1",0,1,**rules)


if __name__=="__main__":
    unittest.main()
