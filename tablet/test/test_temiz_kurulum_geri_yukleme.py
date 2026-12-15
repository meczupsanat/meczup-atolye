"""Yol haritası 34: temiz kurulumda yedekten geri yükleme ve gerçek hata nedeni."""
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import backup_archive as archives

TABLET = Path(__file__).resolve().parents[1]
JAVA = TABLET / 'app/src/main/java/sanat/meczup/tablet'


class TemizKurulumGeriYuklemeTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp(); self.addCleanup(self.fx.doCleanups)
        self.asset = self.fx.asset('yedek.txt', 'Yedekteki eser.'.encode())
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup); self.root = Path(temp.name)
        self.archive = self.root / 'yedek.zip'
        archives.export_archive(atolye.DB.parent, self.archive)

    def fresh_install(self):
        """Uygulamanın ilk açılışını taklit eder: boş veritabanı, kabul sihirbazı ve boş klasörler."""
        target = self.root / 'files' / 'Meczup'
        with patch.object(atolye, 'DB', target / 'atolye.sqlite3'):
            atolye.initialize(); atolye.on_launch()
        return target

    def test_fresh_install_is_untouched_and_restore_replaces_it(self):
        target = self.fresh_install()
        self.assertTrue(archives.untouched_install(target))
        archives.import_archive(self.archive, target)
        self.assertEqual((target / 'eser-dosyalari' / self.asset).read_bytes(), 'Yedekteki eser.'.encode())
        with sqlite3.connect(target / 'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM works').fetchone()[0], 1)
        aside = [p for p in target.parent.iterdir() if p.name.startswith('Meczup.ilk-kurulum-')]
        self.assertEqual(len(aside), 1, 'boş ilk kurulum silinmez, kenara alınır')
        self.assertTrue((aside[0] / 'atolye.sqlite3').is_file())

    def test_real_user_data_still_blocks_restore(self):
        target = self.fresh_install()
        with sqlite3.connect(target / 'atolye.sqlite3') as db:
            db.execute("INSERT INTO tasks(id,title) VALUES ('kendi-isim','Kendi işim')")
        before = (target / 'atolye.sqlite3').read_bytes()
        self.assertFalse(archives.untouched_install(target))
        with self.assertRaisesRegex(ValueError, 'Uygulamada kayıt var'):
            archives.import_archive(self.archive, target)
        self.assertEqual((target / 'atolye.sqlite3').read_bytes(), before)

    def test_files_in_pool_or_assets_block_restore(self):
        for folder in archives.USER_FOLDERS:
            with self.subTest(folder=folder):
                target = self.fresh_install()
                (target / folder).mkdir(exist_ok=True)
                (target / folder / 'not.txt').write_text('benim')
                self.assertFalse(archives.untouched_install(target))
                (target / folder / 'not.txt').unlink()

    def test_unreadable_database_is_not_treated_as_empty(self):
        target = self.root / 'bozuk'; target.mkdir()
        (target / 'atolye.sqlite3').write_bytes(b'bu bir veritabani degil' * 100)
        self.assertFalse(archives.untouched_install(target))

    def test_failed_copy_puts_fresh_install_back(self):
        target = self.fresh_install()
        with patch.object(archives, 'backup', side_effect=OSError('disk dolu')):
            with self.assertRaises(OSError):
                archives.import_archive(self.archive, target)
        self.assertTrue((target / 'atolye.sqlite3').is_file())
        self.assertFalse([p for p in target.parent.iterdir() if p.name.startswith('Meczup.ilk-kurulum-')])

    def test_service_passes_only_the_turkish_reason(self):
        service = (JAVA / 'WorkshopService.java').read_text(encoding='utf-8')
        self.assertIn('reason = importReason(failure);', service)
        self.assertIn('values.putString("importError", importError);', service)
        pattern = re.search(r'compile\("(.+?)"\)\.matcher\(detail\)', service[service.index('static String importReason'):]).group(1)
        regex = re.compile(pattern.encode().decode('unicode_escape'))
        message = 'ValueError: Uygulamada kayıt var. Yedek mevcut verilerin üzerine aktarılamaz.'
        self.assertEqual(regex.search(message).group(1), 'Uygulamada kayıt var. Yedek mevcut verilerin üzerine aktarılamaz.')
        self.assertIsNone(regex.search('FileNotFoundError: /data/user/0/gizli'))
        self.assertEqual(regex.search('ValueError: Yedek içerik özeti doğrulanamadı: eser-dosyalari/abc').group(1),
                         'Yedek içerik özeti doğrulanamadı: eser-dosyalari')
        activity = (JAVA / 'TabletActivity.java').read_text(encoding='utf-8')
        self.assertIn('"Yedek aktarılamadı: " + why', activity)

    def test_user_stop_is_remembered_so_restore_can_be_reached(self):
        activity = (JAVA / 'TabletActivity.java').read_text(encoding='utf-8')
        self.assertIn('!userStopped && !stoppedByUser()', activity)
        self.assertEqual(activity.count('rememberUserStop(true)'), 1)
        self.assertGreaterEqual(activity.count('rememberUserStop(false)'), 2)


if __name__ == '__main__':
    unittest.main()
