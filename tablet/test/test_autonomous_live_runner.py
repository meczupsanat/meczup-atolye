import sqlite3
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sunucu"))
import autonomous_goals as goals
import autonomous_steps as steps
import autonomous_drafts as drafts
import autonomous_live_runner as live


class LiveRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/"atolye.sqlite3"
        with self.database() as db:
            goals.initialize(db)
            steps.initialize(db)
            db.execute("CREATE TABLE company_jobs (id TEXT,work TEXT,room TEXT,agent TEXT,state TEXT)")
            db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")
            goals.create(db,request_id="g1",work="esik",goal="Storyboard",
                         acceptance=["Scene list"],duration_seconds=3600,
                         permissions=["local_draft"])
            steps.plan(db,"g1",[{"title":"Draft","room":"Metin","agent":"Yazar"}])
            goals.transition(db,"g1","start")
            db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                       ("j1","esik","Metin","Yazar","Açık"))
            steps.link_job(db,"g1",0,"j1")

    @contextmanager
    def database(self):
        db=sqlite3.connect(self.path,timeout=2)
        try:
            with db:
                yield db
        finally:
            db.close()

    def tearDown(self):
        self.temp.cleanup()

    def test_model_call_sees_committed_lease_without_write_lock(self):
        calls=[]
        def model(name,prompt,work,job):
            with self.database() as db:
                row=db.execute("SELECT token FROM autonomous_work_leases WHERE goal='g1'").fetchone()
                self.assertEqual(row[0],1)
                db.execute("CREATE TABLE IF NOT EXISTS model_cost (cost INTEGER)")
                db.execute("INSERT INTO model_cost VALUES (1)")
            calls.append((name,work,job,prompt))
            return "Eşik storyboard"
        result=live.run_once(self.database,"worker",model,authorized=True,model="gemini-test")
        self.assertEqual(result["kind"],"draft_reviewed")
        self.assertTrue(result["review"]["passed"])
        self.assertEqual(calls[0][:3],("gemini-test","esik","j1"))
        with self.database() as db:
            self.assertEqual(drafts.read(db,"g1",0,1)["content"],"Eşik storyboard")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM model_cost").fetchone()[0],1)

    def test_failing_review_feedback_on_next_explicit_call(self):
        prompts=[]
        def model(name,prompt,work,job):
            prompts.append(prompt)
            return "First draft" if len(prompts)==1 else "Eşik final draft"
        first=live.run_once(self.database,"worker",model,authorized=True,
                            model="gemini-test",target_goal="g1",
                            required_phrases=["Eşik"])
        self.assertFalse(first["review"]["passed"])
        second=live.run_once(self.database,"worker",model,authorized=True,
                             model="gemini-test",target_goal="g1",
                             required_phrases=["Eşik"])
        self.assertTrue(second["review"]["passed"])
        self.assertEqual(len(prompts),2)
        self.assertIn("required_phrase",prompts[1])

    def test_passed_draft_does_not_charge_twice(self):
        calls=[]
        def model(*args):
            calls.append(args)
            return "Eşik final"
        first=live.run_once(self.database,"worker",model,authorized=True,
                            model="gemini-test",target_goal="g1")
        self.assertTrue(first["review"]["passed"])
        second=live.run_once(self.database,"worker",model,authorized=True,
                             model="gemini-test",target_goal="g1")
        self.assertEqual(second["kind"],"already_reviewed")
        self.assertEqual(len(calls),1)

    def test_changed_review_rules_recheck_without_paid_model_call(self):
        calls=[]
        def model(*args):
            calls.append(args)
            return "Eşik storyboard"
        first=live.run_once(self.database,"worker",model,authorized=True,
                            model="gemini-test",target_goal="g1")
        self.assertTrue(first["review"]["passed"])
        changed=live.run_once(self.database,"worker",model,authorized=True,
                              model="gemini-test",target_goal="g1",
                              required_phrases=["unwritten phrase"])
        self.assertEqual(changed["kind"],"existing_draft_rechecked")
        self.assertFalse(changed["review"]["passed"])
        self.assertEqual(len(calls),1)
        again=live.run_once(self.database,"worker",model,authorized=True,
                            model="gemini-test",target_goal="g1",
                            required_phrases=["unwritten phrase"])
        self.assertEqual(again["kind"],"draft_reviewed")
        self.assertEqual(len(calls),2)

    def test_relaxed_rules_recheck_failed_draft_without_paid_call(self):
        calls=[]
        def model(*args):
            calls.append(args)
            return "Eşik storyboard"
        first=live.run_once(self.database,"worker",model,authorized=True,
                            model="gemini-test",target_goal="g1",
                            required_phrases=["missing"])
        self.assertFalse(first["review"]["passed"])
        second=live.run_once(self.database,"worker",model,authorized=True,
                             model="gemini-test",target_goal="g1")
        self.assertEqual(second["kind"],"existing_draft_rechecked")
        self.assertTrue(second["review"]["passed"])
        self.assertEqual(len(calls),1)

    def test_unreviewed_draft_is_checked_before_paid_generation(self):
        import autonomous_worker as worker
        with self.database() as db:
            worker.run_draft_once(db,"local-worker",lambda _:"Eşik storyboard")
        calls=[]
        result=live.run_once(self.database,"worker",
                             lambda *args:calls.append(args),
                             authorized=True,model="gemini-test",target_goal="g1")
        self.assertEqual(result["kind"],"existing_draft_rechecked")
        self.assertTrue(result["review"]["passed"])
        self.assertFalse(calls)

    def test_preparation_error_releases_lease(self):
        with self.database() as db:
            db.execute("UPDATE autonomous_goals SET permissions='[]' WHERE id='g1'")
        called=[]
        with self.assertRaises(ValueError):
            live.run_once(self.database,"worker",lambda *args:called.append(args),
                          authorized=True,model="gemini-test",target_goal="g1")
        self.assertFalse(called)
        with self.database() as db:
            lease=db.execute("SELECT expires_at,updated_at FROM autonomous_work_leases").fetchone()
            self.assertLess(lease[0],lease[1])

    def test_target_goal_is_not_hidden_by_100_earlier_candidates(self):
        with self.database() as db:
            for i in range(110):
                name="old-%03d" % i
                goals.create(db,request_id=name,work="esik",goal="Older",
                             acceptance=["Text"],duration_seconds=3600,
                             permissions=["local_draft"])
                steps.plan(db,name,[{"title":"Draft","room":"Metin","agent":"Yazar"}])
                goals.transition(db,name,"start")
                db.execute("INSERT INTO company_jobs VALUES (?,?,?,?,?)",
                           ("j-"+name,"esik","Metin","Yazar","Açık"))
                steps.link_job(db,name,0,"j-"+name)
                db.execute("UPDATE autonomous_goals SET created_at='2000-01-01T00:00:00+00:00', deadline='2099-01-01T00:00:00+00:00' WHERE id=?",(name,))
            db.execute("UPDATE autonomous_goals SET deadline='2099-12-31T00:00:00+00:00' WHERE id='g1'")
        calls=[]
        result=live.run_once(self.database,"worker",
                             lambda *args:(calls.append(args) or "Eşik final"),
                             authorized=True,model="gemini-test",target_goal="g1")
        self.assertEqual(result["goal"],"g1")
        self.assertEqual(len(calls),1)

    def test_other_goal_is_never_charged(self):
        called=[]
        result=live.run_once(self.database,"worker",
                             lambda *args:called.append(args),
                             authorized=True,model="gemini-test",
                             target_goal="not-this-goal")
        self.assertEqual(result["kind"],"idle")
        self.assertFalse(called)

    def test_invalid_rules_never_charge(self):
        called=[]
        with self.assertRaises(ValueError):
            live.run_once(self.database,"worker",
                          lambda *args:called.append(args),
                          authorized=True,model="gemini-test",
                          required_phrases=[""] )
        self.assertFalse(called)

    def test_no_authorization_no_provider_call(self):
        calls=[]
        with self.assertRaises(ValueError):
            live.run_once(self.database,"worker",lambda *a:calls.append(a),model="gemini-test")
        self.assertFalse(calls)

    def test_stale_lease_rejects_returned_model_text(self):
        def model(*_):
            with self.database() as db:
                goals.transition(db,"g1","pause")
            return "Eşik"
        with self.assertRaises(ValueError):
            live.run_once(self.database,"worker",model,authorized=True,model="gemini-test")
        with self.database() as db:
            self.assertEqual(drafts.list_versions(db,"g1",0),[])

    def test_provider_error_releases_lease(self):
        def fail(*_):
            raise RuntimeError("provider unavailable")
        with self.assertRaises(RuntimeError):
            live.run_once(self.database,"worker",fail,authorized=True,model="gemini-test")
        with self.database() as db:
            lease=db.execute("SELECT expires_at,updated_at FROM autonomous_work_leases").fetchone()
            self.assertLess(lease[0],lease[1])


if __name__=="__main__":
    unittest.main()
