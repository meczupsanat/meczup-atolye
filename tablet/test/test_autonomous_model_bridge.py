import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_model_bridge as bridge
import autonomous_drafts as drafts


class ModelBridgeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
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

    def test_no_model_call_without_explicit_authorization(self):
        called=[]
        with self.assertRaises(ValueError):
            bridge.run_model_draft(self.db,"worker",
                                   lambda *args:called.append(args))
        self.assertEqual(called,[])
        self.assertEqual(drafts.list_versions(self.db,"g1",0),[])

    def test_authorized_budgeted_callback_produces_versioned_draft(self):
        called=[]
        def model(prompt,work,job):
            called.append((prompt,work,job))
            return "Eşik için storyboard taslağı"
        result=bridge.run_model_draft(self.db,"worker",model,authorized=True)
        self.assertEqual(result["kind"],"draft_saved")
        self.assertEqual(called[0][1:],"esik j1".split())
        self.assertIn("Oda: Metin",called[0][0])
        self.assertIn("Ajan: Yazar",called[0][0])
        self.assertEqual(drafts.read(self.db,"g1",0,1)["content"],
                         "Eşik için storyboard taslağı")
        self.assertEqual(steps.list_steps(self.db,"g1")[0]["status"],"assigned")

    def test_paused_goal_never_calls_model(self):
        goals.transition(self.db,"g1","pause")
        called=[]
        result=bridge.run_model_draft(self.db,"worker",
                    lambda *args:called.append(args),authorized=True)
        self.assertEqual(result["kind"],"idle")
        self.assertEqual(called,[])


if __name__=="__main__":
    unittest.main()
