"""L1 (K18): masaüstü ve Android başlatıcısı aynı arka plan iş listesini kullanır."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import atolye


SERVER = Path(__file__).resolve().parents[1] / 'sunucu'


class BaslaticiListesiTest(unittest.TestCase):
    def test_list_includes_finance_and_all_runners(self):
        targets = atolye.background_workers()
        self.assertIn(atolye.finance_worker, targets)
        self.assertIn(atolye.backup_worker, targets)
        self.assertEqual(targets.count(atolye.personal_worker), atolye.PERSONAL_WORKERS)
        self.assertGreaterEqual(atolye.PERSONAL_WORKERS, 1)

    def test_tablet_starts_the_same_workers(self):
        script = """
import sys
from unittest.mock import patch
import android_atolye
import atolye

with patch.object(atolye, 'finance_cycle', lambda: None):
    info = android_atolye.start_tablet(sys.argv[1], 0, 0)
    try:
        started = [thread._target for thread in android_atolye._runtime[4]]
        assert started == atolye.background_workers(), started
        assert started.count(atolye.personal_worker) == atolye.PERSONAL_WORKERS
        assert atolye.finance_worker in started
    finally:
        assert android_atolye.stop_tablet(8)
"""
        with tempfile.TemporaryDirectory() as data:
            subprocess.run([sys.executable, '-c', script, data], cwd=SERVER, check=True, timeout=20)

    def test_desktop_main_uses_the_shared_list(self):
        source = (SERVER / 'atolye.py').read_text(encoding='utf-8')
        main = source[source.index('def main():'):]
        self.assertIn('background_workers()', main)
        self.assertNotIn('target=finance_worker', main)


if __name__ == '__main__':
    unittest.main()
