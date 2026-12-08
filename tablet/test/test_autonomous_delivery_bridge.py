import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_worker as worker
import autonomous_draft_reviews as reviews
import autonomous_delivery_bridge as bridge


class DeliveryBridgeTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
        self.db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER,note TEXT)")
        self.db.execute("CREATE TABLE assets (id TEXT,work TEXT,name TEXT,size INTEGER,url TEXT,created TEXT)")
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

    def draft(self,text="Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.",pass_review=True):
        artifact=worker.run_draft_once(self.db,"worker",lambda _:text)["artifact"]
        reviews.review(self.db,"g1",0,artifact["version"],
                       required_phrases=["Eşik"] if pass_review else ["missing"])
        return artifact["version"]

    def test_explicit_submission_uses_normal_company_gate(self):
        v=self.draft()
        preview=bridge.prepare(self.db,"g1",0,v)
        self.assertEqual(preview["content"],"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.")
        with patch.object(bridge.company_ops,"delivery_action") as deliver:
            with self.assertRaises(ValueError):
                bridge.submit(self.db,"g1",0,v,Path("."),authorized=False)
            deliver.assert_not_called()
            deliver.return_value={"id":"j1","version":1}
            result=bridge.submit(self.db,"g1",0,v,Path("."),authorized=True)
            deliver.assert_called_once_with(self.db,{
                "job":"j1","version":0,"action":"deliver",
                "note":"Eşik için kaynak ve zaman bilgileri bulunan storyboard taslağı.","asset":""},Path("."),auto=True)
            self.assertEqual(result["kind"],"company_delivery_pending_review")
            self.assertEqual(result["sha256"],preview["sha256"])

    def test_failing_review_and_stale_version_blocked(self):
        v=self.draft(pass_review=False)
        with self.assertRaises(ValueError):
            bridge.prepare(self.db,"g1",0,v)
        reviews.review(self.db,"g1",0,v,required_phrases=["Eşik"])
        self.draft("Eşik updated")
        with self.assertRaises(ValueError):
            bridge.prepare(self.db,"g1",0,v)

    def test_paused_and_unmatched_job_blocked(self):
        v=self.draft()
        goals.transition(self.db,"g1","pause")
        with self.assertRaises(ValueError):
            bridge.prepare(self.db,"g1",0,v)
        goals.transition(self.db,"g1","resume")
        self.db.execute("UPDATE company_jobs SET room='Other' WHERE id='j1'")
        with self.assertRaises(ValueError):
            bridge.prepare(self.db,"g1",0,v)

    def test_large_draft_saved_as_exact_asset_and_submitted_for_review(self):
        content="Eşik"+"a"*3000
        v=self.draft(content)
        self.assertTrue(bridge.prepare(self.db,"g1",0,v)["requires_asset"])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch.object(bridge.company_ops,"delivery_action") as deliver:
                deliver.return_value={"id":"j1","version":1}
                result=bridge.submit(self.db,"g1",0,v,root,authorized=True)
                payload=deliver.call_args.args[1]
                self.assertTrue(payload["asset"])
                self.assertEqual((root/payload["asset"]).read_text(),content)
                self.assertIn("SHA-256",payload["note"])
                self.assertEqual(self.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0],1)
                self.assertEqual(result["kind"],"company_delivery_pending_review")

    def test_changed_company_version_creates_no_long_draft_asset(self):
        v=self.draft("Eşik"+"z"*3000)
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(bridge.company_ops,"latest_delivery",
                              return_value={"version":1}):
                with self.assertRaisesRegex(ValueError,"changed"):
                    bridge.submit(self.db,"g1",0,v,Path(folder),authorized=True)
            self.assertEqual(list(Path(folder).iterdir()),[])
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0],0)

    def test_failed_long_draft_delivery_removes_asset_and_row(self):
        v=self.draft("Eşik"+"b"*3000)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch.object(bridge.company_ops,"delivery_action",side_effect=ValueError("blocked")):
                with self.assertRaisesRegex(ValueError,"blocked"):
                    bridge.submit(self.db,"g1",0,v,root,authorized=True)
            self.assertEqual(list(root.iterdir()),[])
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM assets").fetchone()[0],0)

    def test_failed_company_gate_rolls_back_partial_database_writes(self):
        v=self.draft("Eşik"+"c"*3000)
        def partial_write(db,data,root,**_):
            db.execute("INSERT INTO company_deliveries VALUES (?,?,?)",
                       ("j1",1,"partial"))
            raise ValueError("gate failed after write")
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(bridge.company_ops,"delivery_action",side_effect=partial_write):
                with self.assertRaisesRegex(ValueError,"gate failed"):
                    bridge.submit(self.db,"g1",0,v,Path(folder),authorized=True)
            self.assertEqual(self.db.execute(
                "SELECT COUNT(*) FROM company_deliveries").fetchone()[0],0)
            self.assertEqual(self.db.execute(
                "SELECT COUNT(*) FROM assets").fetchone()[0],0)
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_revoked_goal_permission_blocks_existing_reviewed_draft_delivery(self):
        v=self.draft()
        self.db.execute("UPDATE autonomous_goals SET permissions='[]' WHERE id='g1'")
        with self.assertRaisesRegex(ValueError,"no longer permits"):
            bridge.prepare(self.db,"g1",0,v)
        with patch.object(bridge.company_ops,"delivery_action") as deliver:
            with self.assertRaisesRegex(ValueError,"no longer permits"):
                bridge.submit(self.db,"g1",0,v,Path("."),authorized=True)
            deliver.assert_not_called()

    def test_awaiting_review_cannot_submit_again(self):
        v=self.draft()
        self.db.execute("UPDATE company_jobs SET state='Onay bekliyor' WHERE id='j1'")
        with self.assertRaises(ValueError):
            bridge.prepare(self.db,"g1",0,v)


if __name__=="__main__":
    unittest.main()
