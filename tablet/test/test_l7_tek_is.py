"""L7 (kurulum öncesi düzeltme listesi, 16 Aralık 2026): tek iş, tek kayıt, tek onay.

K11: sohbetten verilen iş arka plan planına bırakılır; ``plan_wait_cycle`` 3 yürütücüde koşar. Eskiden üçü de
aynı bekleyen planı sahiplenmeden okuyup aynı işi üç kez başlatıyordu (3 zincir, 3 ekip işi, 3 Suno işi).
"""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))

import atolye
import meczup_planner
import workspace_tools as studio


class PlanKilidiTests(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='', API_KEY_PAID=''))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Gece Şarkısı', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})
            self.wait = meczup_planner.defer(db, {'action': 'launch', 'route': 'meczup', 'goal': 'Suno’da üret'},
                                             work=self.work)
        self.calls = []
        lock = threading.Lock()

        def slow_launch(database, root, payload, **kw):
            with lock:
                self.calls.append(kw.get('wait_id'))
            time.sleep(0.3)  # plan modelden gelirken öteki yürütücüler de döngüde
            return {'run': studio.identifier(), 'work': self.work, 'room_plan': {}}

        self.enterContext(patch.object(atolye.atelier_hierarchy, 'launch_chain', slow_launch))

    def test_three_workers_start_a_waiting_plan_once(self):
        threads = [threading.Thread(target=atolye.plan_wait_cycle) for _ in range(3)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(10)
        self.assertEqual(self.calls, [self.wait])
        with atolye.database() as db:
            row = meczup_planner.get_wait(db, self.wait)
        self.assertEqual(row['state'], 'launched')

    def test_claim_is_a_lease_and_expires_if_the_worker_dies(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            first = meczup_planner.claim_due(db)
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            second = meczup_planner.claim_due(db)
        self.assertEqual(([r['id'] for r in first], second), ([self.wait], []))
        # Planlayan süreç düştü: kira süresi dolunca satır yeniden denenir (iş kaybolmaz).
        with atolye.database() as db:
            db.execute("UPDATE meczup_plan_waits SET next_try='2000-01-01T00:00:00+00:00'")
        atolye.plan_wait_cycle()
        self.assertEqual(self.calls, [self.wait])


if __name__ == '__main__':
    unittest.main()
