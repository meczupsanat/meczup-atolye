import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_dispatch_queue as queue
import autonomous_work_leases as leases


class DispatchQueueTests(unittest.TestCase):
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

    def test_claim_excludes_other_workers_until_release(self):
        self.assertEqual(queue.candidates(self.db)[0]["job"],"j1")
        first=queue.claim_next(self.db,"worker-a")
        self.assertEqual(first["ownership"]["token"],1)
        self.assertEqual(queue.candidates(self.db),[])
        self.assertIsNone(queue.claim_next(self.db,"worker-b"))
        leases.release(self.db,"g1",0,"worker-a",1)
        second=queue.claim_next(self.db,"worker-b")
        self.assertEqual(second["ownership"]["token"],2)

    def test_pause_and_deadline_hide_candidates(self):
        goals.transition(self.db,"g1","pause")
        self.assertEqual(queue.candidates(self.db),[])
        goals.transition(self.db,"g1","resume")
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        ("2000-01-01T00:00:00+00:00",))
        self.assertEqual(queue.candidates(self.db),[])

    def test_cancelled_or_mismatched_jobs_are_not_dispatched(self):
        self.db.execute("UPDATE company_jobs SET state='İptal' WHERE id='j1'")
        self.assertEqual(queue.candidates(self.db),[])
        self.db.execute("UPDATE company_jobs SET state='Açık',agent='Other' WHERE id='j1'")
        self.assertEqual(queue.candidates(self.db),[])

    def test_invalid_limits_and_worker_rejected(self):
        for limit in (0,101,True):
            with self.assertRaises(ValueError):
                queue.candidates(self.db,limit=limit)
        with self.assertRaises(ValueError):
            queue.claim_next(self.db," ")

    def test_no_side_effects_from_candidate_listing(self):
        self.assertEqual(len(queue.candidates(self.db)),1)
        self.assertEqual(self.db.execute(
            "SELECT COUNT(*) FROM autonomous_work_leases").fetchone()[0],0)


if __name__=="__main__":
    unittest.main()
