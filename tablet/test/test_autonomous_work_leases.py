import sqlite3
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_work_leases as leases


class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        goals.initialize(self.db)
        steps.initialize(self.db)
        leases.initialize(self.db)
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

    def test_claim_is_exclusive_and_fenced(self):
        first=leases.claim(self.db,"g1",0,"worker-a")
        self.assertEqual(first["token"],1)
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-b")
        self.db.execute("UPDATE autonomous_work_leases SET expires_at=? WHERE goal='g1'",
                        ("2000-01-01T00:00:00+00:00",))
        second=leases.claim(self.db,"g1",0,"worker-b")
        self.assertEqual(second["token"],2)
        with self.assertRaises(ValueError):
            leases.renew(self.db,"g1",0,"worker-a",1)
        with self.assertRaises(ValueError):
            leases.release(self.db,"g1",0,"worker-a",1)
        self.assertTrue(leases.release(self.db,"g1",0,"worker-b",2))

    def test_release_never_reuses_old_fencing_token(self):
        first=leases.claim(self.db,"g1",0,"worker-a")
        self.assertTrue(leases.release(self.db,"g1",0,"worker-a",first["token"]))
        second=leases.claim(self.db,"g1",0,"worker-a")
        self.assertEqual(second["token"],first["token"]+1)
        with self.assertRaises(ValueError):
            leases.release(self.db,"g1",0,"worker-a",first["token"])
        with self.assertRaises(ValueError):
            leases.renew(self.db,"g1",0,"worker-a",first["token"])

    def test_paused_goal_cannot_claim_or_renew(self):
        held=leases.claim(self.db,"g1",0,"worker-a")
        goals.transition(self.db,"g1","pause")
        with self.assertRaises(ValueError):
            leases.renew(self.db,"g1",0,"worker-a",held["token"])
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-b")

    def test_completed_step_cannot_be_claimed(self):
        self.db.execute("UPDATE autonomous_goal_steps SET status='completed' WHERE goal='g1'")
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-a")

    def test_checkpoint_requires_current_lease_and_running_goal(self):
        first=leases.claim(self.db,"g1",0,"worker-a")
        saved=leases.checkpoint(self.db,"g1",0,"worker-a",first["token"],"Draft started")
        self.assertEqual(saved["note"],"Draft started")
        self.assertEqual(leases.history(self.db,"g1",0)[0]["note"],"Draft started")
        self.assertEqual(leases.status(self.db,"g1")[0]["checkpoint_count"],1)
        self.assertIsNotNone(leases.status(self.db,"g1")[0]["last_checkpoint_at"])
        leases.release(self.db,"g1",0,"worker-a",first["token"])
        second=leases.claim(self.db,"g1",0,"worker-b")
        with self.assertRaises(ValueError):
            leases.checkpoint(self.db,"g1",0,"worker-a",first["token"],"Forged progress")
        leases.checkpoint(self.db,"g1",0,"worker-b",second["token"],"New attempt")
        goals.transition(self.db,"g1","pause")
        with self.assertRaises(ValueError):
            leases.checkpoint(self.db,"g1",0,"worker-b",second["token"],"Paused progress")
        self.assertEqual(len(leases.history(self.db,"g1",0)),2)

    def test_ownership_report_reflects_release_and_pause(self):
        self.assertEqual(leases.status(self.db,"g1"),[])
        first=leases.claim(self.db,"g1",0,"worker-a")
        self.assertTrue(leases.status(self.db,"g1")[0]["active"])
        self.assertEqual(leases.status(self.db,"g1")[0]["holder"],"worker-a")
        leases.release(self.db,"g1",0,"worker-a",first["token"])
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])
        second=leases.claim(self.db,"g1",0,"worker-b")
        self.assertEqual(leases.status(self.db,"g1")[0]["token"],second["token"])
        goals.transition(self.db,"g1","pause")
        self.assertFalse(leases.status(self.db,"g1")[0]["active"])
        self.assertEqual(steps.report(self.db,"g1")["task_ownership"][0]["holder"],"worker-b")

    def test_dependency_regression_fences_renewal_and_checkpoint(self):
        held=leases.claim(self.db,"g1",0,"worker-a")
        self.db.execute("""INSERT INTO autonomous_goal_steps
            (goal,position,title,room,agent,status) VALUES (?,?,?,?,?,?)""",
            ("g1",-1,"New prerequisite","Metin","Yazar","planned"))
        with self.assertRaises(ValueError):
            leases.renew(self.db,"g1",0,"worker-a",held["token"])
        with self.assertRaises(ValueError):
            leases.checkpoint(self.db,"g1",0,"worker-a",held["token"],"blocked")

    def test_cancelled_company_job_fences_live_owner(self):
        held=leases.claim(self.db,"g1",0,"worker-a")
        self.db.execute("UPDATE company_jobs SET state='İptal' WHERE id='j1'")
        with self.assertRaises(ValueError):
            leases.renew(self.db,"g1",0,"worker-a",held["token"])
        with self.assertRaises(ValueError):
            leases.checkpoint(self.db,"g1",0,"worker-a",held["token"],"unsafe")
        leases.release(self.db,"g1",0,"worker-a",held["token"])
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-b")

    def test_mismatched_company_job_cannot_be_claimed(self):
        self.db.execute("UPDATE company_jobs SET agent='Other' WHERE id='j1'")
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-a")

    def test_initial_ownership_respects_goal_deadline(self):
        from datetime import datetime, timedelta, timezone
        deadline=(datetime.now(timezone.utc)+timedelta(seconds=15)).isoformat()
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        (deadline,))
        held=leases.claim(self.db,"g1",0,"worker-a",seconds=300)
        self.assertEqual(held["expires_at"],deadline)

    def test_renewal_never_extends_beyond_goal_deadline(self):
        held=leases.claim(self.db,"g1",0,"worker-a")
        from datetime import datetime, timedelta, timezone
        deadline=(datetime.now(timezone.utc)+timedelta(seconds=15)).isoformat()
        self.db.execute("UPDATE autonomous_goals SET deadline=? WHERE id='g1'",
                        (deadline,))
        renewed=leases.renew(self.db,"g1",0,"worker-a",held["token"],seconds=300)
        self.assertEqual(renewed["expires_at"],deadline)
        self.assertEqual(leases.status(self.db,"g1")[0]["expires_at"],deadline)

    def test_checkpoint_history_limit_is_enforced(self):
        held=leases.claim(self.db,"g1",0,"worker-a")
        self.db.executemany("""INSERT INTO autonomous_lease_checkpoints
            (goal,position,token,note,created_at) VALUES (?,?,?,?,?)""",
            [("g1",0,held["token"],"prior","2026-01-01T00:00:00+00:00")] * 500)
        with self.assertRaises(ValueError):
            leases.checkpoint(self.db,"g1",0,"worker-a",held["token"],"overflow")
        self.assertEqual(len(leases.history(self.db,"g1",0)),100)

    def test_invalid_lease_duration_and_holder(self):
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0," ",seconds=60)
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",0,"worker-a",seconds=999)
        with self.assertRaises(ValueError):
            leases.claim(self.db,"g1",True,"worker-a")


if __name__=="__main__":
    unittest.main()
