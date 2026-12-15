import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_worker as worker
import autonomous_work_leases as leases


class WorkerTests(unittest.TestCase):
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

    def test_draft_records_checkpoint_but_never_completes_job(self):
        seen=[]
        result=worker.run_once(self.db,"worker-a",
                               lambda job: (seen.append(job),"Drafted scene list")[1])
        self.assertEqual(result["kind"],"checkpoint")
        self.assertEqual(seen[0]["job"],"j1")
        self.assertEqual(leases.history(self.db,"g1",0)[0]["note"],"Drafted scene list")
        self.assertEqual(steps.list_steps(self.db,"g1")[0]["status"],"assigned")
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])

    def test_callback_error_releases_ownership(self):
        def fail(_):
            raise RuntimeError("draft failed")
        with self.assertRaises(RuntimeError):
            worker.run_once(self.db,"worker-a",fail)
        self.assertEqual(leases.history(self.db,"g1",0),[])
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])
        self.assertEqual(worker.run_once(self.db,"worker-b",lambda _:"Retry")["kind"],
                         "checkpoint")

    def test_no_permission_blocks_callback(self):
        self.db.execute("UPDATE autonomous_goals SET permissions='[]' WHERE id='g1'")
        called=[]
        with self.assertRaises(ValueError):
            worker.run_once(self.db,"worker-a",lambda _: called.append(1))
        self.assertEqual(called,[])
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])

    def test_idle_does_not_call_callback(self):
        goals.transition(self.db,"g1","pause")
        self.assertEqual(worker.run_once(self.db,"worker-a",lambda _: 1)["kind"],"idle")

    def test_invalid_callback_and_note(self):
        with self.assertRaises(ValueError):
            worker.run_once(self.db,"worker-a",None)
        with self.assertRaises(ValueError):
            worker.run_once(self.db,"worker-a",lambda _: "")
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])


if __name__=="__main__":
    unittest.main()
