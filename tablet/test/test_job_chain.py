import sqlite3
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunucu"))
import job_chain


class ChainTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        job_chain.initialize(self.db)
        self.db.execute("CREATE TABLE company_jobs (id TEXT,room TEXT,agent TEXT,state TEXT)")
        self.db.execute("CREATE TABLE company_deliveries (job TEXT,version INTEGER)")

    def test_meczup_routing(self):
        job_chain.dispatch(self.db, "j1", route="meczup", room="Kurgu", agent="Video Kurgucusu")
        self.assertEqual([(x["sender"], x["recipient"]) for x in job_chain.history(self.db, "j1")],
                         [("Kullanıcı", "Meczup"), ("Meczup", "Kurgu"), ("Kurgu", "Video Kurgucusu")])
        with self.assertRaises(ValueError):
            job_chain.dispatch(self.db, "j1", route="meczup", room="Kurgu", agent="Video Kurgucusu")

    def test_approval_and_return(self):
        job_chain.dispatch(self.db, "j2", route="room", room="Kurgu", agent="Video Kurgucusu")
        with self.assertRaises(ValueError):
            job_chain.report(self.db, "j2", room="Kurgu", agent="Video Kurgucusu", note="done")
        self.db.execute("INSERT INTO company_jobs VALUES (?,?,?,?)",
                        ("j2", "Kurgu", "Video Kurgucusu", "Onaylandı"))
        with self.assertRaises(ValueError):
            job_chain.report(self.db, "j2", room="Kurgu", agent="Video Kurgucusu", note="done", approved=True)
        self.db.execute("INSERT INTO company_deliveries VALUES (?,?)", ("j2",1))
        job_chain.report(self.db, "j2", room="Kurgu", agent="Video Kurgucusu", note="done", approved=True)
        self.assertEqual(job_chain.history(self.db, "j2")[-1]["recipient"], "Kullanıcı")
        with self.assertRaises(ValueError):
            job_chain.report(self.db, "j2", room="Kurgu", agent="Video Kurgucusu", note="duplicate", approved=True)


if __name__ == "__main__":
    unittest.main()
