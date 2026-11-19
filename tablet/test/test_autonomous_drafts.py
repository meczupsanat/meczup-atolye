import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_worker as worker
import autonomous_drafts as drafts
import autonomous_work_leases as leases


class DraftTests(unittest.TestCase):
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

    def test_worker_persists_two_versions_without_approving(self):
        one=worker.run_draft_once(self.db,"worker-a",lambda _:"Eşik sahne taslağı")
        two=worker.run_draft_once(self.db,"worker-b",lambda _:"İkinci taslak")
        self.assertEqual(one["artifact"]["version"],1)
        self.assertEqual(two["artifact"]["version"],2)
        self.assertEqual(drafts.read(self.db,"g1",0,1)["content"],"Eşik sahne taslağı")
        self.assertEqual(steps.list_steps(self.db,"g1")[0]["status"],"assigned")
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])

    def test_stale_token_cannot_overwrite(self):
        lease=leases.claim(self.db,"g1",0,"worker-a")
        leases.release(self.db,"g1",0,"worker-a",lease["token"])
        with self.assertRaises(ValueError):
            drafts.save(self.db,"g1",0,"worker-a",lease["token"],"stale")
        self.assertEqual(drafts.list_versions(self.db,"g1",0),[])

    def test_cancelled_job_blocks_draft(self):
        lease=leases.claim(self.db,"g1",0,"worker-a")
        self.db.execute("UPDATE company_jobs SET state='İptal' WHERE id='j1'")
        with self.assertRaises(ValueError):
            drafts.save(self.db,"g1",0,"worker-a",lease["token"],"invalid")

    def test_pause_and_permission_changes_block_draft(self):
        lease=leases.claim(self.db,"g1",0,"worker-a")
        self.db.execute("UPDATE autonomous_goals SET permissions='[]' WHERE id='g1'")
        with self.assertRaises(ValueError):
            drafts.save(self.db,"g1",0,"worker-a",lease["token"],"invalid")
        self.db.execute("UPDATE autonomous_goals SET permissions=? WHERE id='g1'", ('["local_draft"]',))
        goals.transition(self.db,"g1","pause")
        with self.assertRaises(ValueError):
            drafts.save(self.db,"g1",0,"worker-a",lease["token"],"invalid")

    def test_invalid_size_and_missing_version(self):
        lease=leases.claim(self.db,"g1",0,"worker-a")
        with self.assertRaises(ValueError):
            drafts.save(self.db,"g1",0,"worker-a",lease["token"],"x"*65537)
        with self.assertRaises(ValueError):
            drafts.read(self.db,"g1",0,1)


if __name__=="__main__":
    unittest.main()
