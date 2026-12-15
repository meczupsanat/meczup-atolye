"""D4: yükseltme öncesi otomatik kopya ve önceki sürüm kaydı. S31: 0.83 verisi deneme sayılır."""
import json
import shutil
import sqlite3
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path
from unittest import mock

import atolye
import build_info
import upgrade_guard
import workspace_tools as studio
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class UpgradeGuardTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.addCleanup(_reset_atolye_globals)
        self.tmp = Path(tempfile.mkdtemp(prefix='meczup-d4-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.old_db = atolye.DB
        atolye.DB = self.tmp / 'atolye.sqlite3'
        self.addCleanup(setattr, atolye, 'DB', self.old_db)

    def _legacy_install(self, marker=None):
        """Bugünkü kodla kurulur, sonra sürüm işareti 0.83 gibi kaldırılır (ya da eski sürüme çekilir)."""
        atolye.initialize()
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Eşik deneme', 'kind': 'Video', 'rooms': ['Kurgu']})
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
                       ('note-1', work, 'Kurgu', 'Video Kurgucusu', 'Karar', 'Eşik’te fısıltı yok.',
                        None, '', '', studio.stamp()))
            db.execute("DELETE FROM trust_meta WHERE key='backfill'")
            db.execute('DELETE FROM upgrade_history')
            db.execute('DELETE FROM memory_legacy_reviews')
        marker_path = self.tmp / upgrade_guard.MARKER
        if marker is None:
            marker_path.unlink()
        else:
            marker_path.write_text(json.dumps({'version': marker, 'version_code': 1}), encoding='utf-8')
        return work

    def _notices(self, db):
        return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE request_id LIKE 'bildirim:%'")]

    def test_fresh_install_writes_marker_without_copy(self):
        atolye.initialize()
        self.assertEqual(upgrade_guard.read_marker(self.tmp)['version'], build_info.VERSION)
        self.assertFalse((self.tmp / upgrade_guard.COPY_DIR).exists())
        with atolye.database() as db:
            self.assertEqual(upgrade_guard.history(db), [])

    def test_unmarked_old_data_is_copied_before_schema_and_treated_as_trial(self):
        self._legacy_install()
        atolye.initialize()
        copies = list((self.tmp / upgrade_guard.COPY_DIR).glob('atolye-*.sqlite3'))
        self.assertEqual(len(copies), 1)
        with sqlite3.connect(copies[0]) as old:  # kopya tutarlı ve eski notu taşıyor
            self.assertEqual(old.execute("SELECT note FROM memory WHERE id='note-1'").fetchone()[0], 'Eşik’te fısıltı yok.')
        with atolye.database() as db:
            hist = upgrade_guard.history(db)
            self.assertEqual(len(hist), 1)
            self.assertEqual((hist[0]['from_version'], hist[0]['to_version'], hist[0]['ok'], hist[0]['legacy_trial']),
                             ('işaretsiz eski sürüm', build_info.VERSION, 1, 1))
            # S31: eski "Karar" notu karara taşınmadı, karne geçmişi yazılmadı
            state = db.execute("SELECT state FROM memory_legacy_reviews WHERE memory='note-1'").fetchone()[0]
            self.assertEqual(state, 'trial')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM memory_decisions WHERE origin='legacy'").fetchone()[0], 0)
            self.assertIn('S31', db.execute("SELECT value FROM trust_meta WHERE key='backfill'").fetchone()[0])
            notices = self._notices(db)
            self.assertEqual(len(notices), 1)
            self.assertIn('kopyaladım', notices[0])
            self.assertIn('deneme', notices[0])
        self.assertEqual(upgrade_guard.read_marker(self.tmp)['version'], build_info.VERSION)
        # Aynı sürümle yeniden açılış: yeni kopya ve haber yok
        atolye.initialize()
        self.assertEqual(len(list((self.tmp / upgrade_guard.COPY_DIR).glob('atolye-*.sqlite3'))), 1)
        with atolye.database() as db:
            self.assertEqual(len(upgrade_guard.history(db)), 1)
            self.assertEqual(len(self._notices(db)), 1)

    def test_new_karar_notes_after_upgrade_still_become_decisions(self):
        work = self._legacy_install()
        atolye.initialize()
        with atolye.database() as db:
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',
                       ('note-2', work, 'Kurgu', 'Video Kurgucusu', 'Karar', 'Eşik’te amber ışık kalsın.',
                        None, '', '', studio.stamp()))
            import memory_unify
            self.assertEqual(memory_unify.auto_run(db)['moved'], 1)  # S23'ün ileriye dönük kısmı sürer

    def test_marked_086_upgrade_copies_but_is_not_trial(self):
        self._legacy_install(marker='0.86-test.0')
        atolye.initialize()
        with atolye.database() as db:
            hist = upgrade_guard.history(db)[0]
            self.assertEqual((hist['from_version'], hist['legacy_trial'], hist['ok']), ('0.86-test.0', 0, 1))
            self.assertEqual(db.execute("SELECT state FROM memory_legacy_reviews WHERE memory='note-1'").fetchone()[0],
                             'moved')
            self.assertNotIn('deneme', self._notices(db)[0])

    def test_copy_failure_does_not_stop_opening(self):
        self._legacy_install()
        usage = namedtuple('usage', 'total used free')(10, 10, 0)
        with mock.patch.object(upgrade_guard.shutil, 'disk_usage', return_value=usage):
            atolye.initialize()
        with atolye.database() as db:
            hist = upgrade_guard.history(db)[0]
            self.assertEqual(hist['ok'], 0)
            self.assertIn('yer yetmiyor', hist['note'])
            self.assertIn('alamadım', self._notices(db)[0])
        self.assertEqual(upgrade_guard.read_marker(self.tmp)['version'], build_info.VERSION)

    def test_only_last_three_copies_are_kept(self):
        folder = self.tmp / upgrade_guard.COPY_DIR
        folder.mkdir()
        for i in range(5):
            (folder / f'atolye-x-{i}.sqlite3').write_bytes(b'x')
        upgrade_guard._prune(folder)
        self.assertEqual(len(list(folder.glob('atolye-*.sqlite3'))), 3)


if __name__ == '__main__':
    unittest.main()
