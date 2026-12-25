"""L2: yedek ve geri yükleme — yeni cihazda aynı parola eski takımı bulur (K17), Drive klasörü aranır,
Google yokken tablet içine geçici yedek, sürüm işareti ve dönüş notu (Ö50), yerinde geri yükleme, şifreli
dışa aktarım (Ö52), iki kez parola (Ö53), hata kaydı."""
import json
import sqlite3
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import atolye
import backup_archive
import build_info
import error_log
import nightly_backup as nb
import project_center
import secret_store
import upgrade_guard
import workspace_tools as studio
from test_s7_gece_yedegi import PASSWORD, T0, FakeDrive

OK = {'wifi': True, 'charging': True}


class L2YedekTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.old = self.base / 'eski' / 'Meczup'
        self.old.mkdir(parents=True)
        self.enterContext(patch.object(atolye, 'API_KEY', ''))
        self.store_dir = self.base / 'Meczup-Yedek'
        self.enterContext(patch.object(nb, 'tablet_folder', return_value=self.store_dir))
        with patch.object(atolye, 'DB', self.old / 'atolye.sqlite3'):
            atolye.initialize()
            with atolye.database() as db:
                work = studio.project(db, {'title': 'Eşik', 'kind': 'Şarkı', 'rooms': ['Kurgu']})
                self.asset = project_center.save_file(db, atolye.asset_root(), work, 'not.txt',
                                                      'eski veri'.encode())['asset']
            nb.set_target(atolye.database, 'tablet')
            nb.set_password(atolye.database, self.old, PASSWORD)
            done = nb.cycle(atolye.database, self.old, conditions=OK, now=T0, local_hour=2, version=build_info.VERSION)
            self.assertEqual(done['kind'], 'done')
            with atolye.database() as db:
                self.old_set = nb.settings(db)['set_id']

    def fresh(self, name='yeni'):
        """Temiz kurulum: ilk açılış, aynı hedef klasörü görür, parola kasada yok."""
        data = self.base / name / 'Meczup'
        data.parent.mkdir()
        db_patch = patch.object(atolye, 'DB', data / 'atolye.sqlite3')
        db_patch.start(); self.addCleanup(db_patch.stop)
        atolye.initialize(); atolye.on_launch()
        nb.set_target(atolye.database, 'tablet')
        return data

    def test_new_device_same_password_finds_old_set(self):
        data = self.fresh()
        result = nb.set_password(atolye.database, data, PASSWORD)
        self.assertFalse(result['new_set'])
        store, set_id, names = nb.available(atolye.database, data)
        self.assertEqual(set_id, self.old_set)
        self.assertEqual(len(names), 1)
        # Yanlış parola eski takımı açmaz, yenisini başlatır.
        other = self.fresh('baska')
        nb.set_password(atolye.database, other, 'baska-bir-parola-123')
        _, other_set, other_names = nb.available(atolye.database, other)
        self.assertNotEqual(other_set, self.old_set)
        self.assertEqual(other_names, [])

    def test_empty_install_does_not_back_up_over_found_backup(self):
        data = self.fresh()
        nb.set_password(atolye.database, data, PASSWORD)
        res = nb.cycle(atolye.database, data, conditions=OK, now=T0 + timedelta(days=1), local_hour=2,
                       untouched=lambda: backup_archive.untouched_install(data))
        self.assertEqual(res['kind'], 'restore_waiting')
        self.assertEqual(len(nb.snapshots(nb.LocalStore(self.store_dir), self.old_set)), 1)

    def test_restore_here_into_running_fresh_install(self):
        data = self.fresh()
        secret_store.put_secret(data, 'gemini', 'AIza-yeni-anahtar')
        atolye.gece_yedegi_islem({'action': 'password', 'password': PASSWORD, 'confirm': PASSWORD})
        found = atolye.gece_yedegi_islem({'action': 'snapshots'})
        self.assertTrue(found['restore_here'])
        atolye.gece_yedegi_islem({'action': 'restore_here', 'snapshot': found['snapshots'][0]['id']})
        self.assertEqual((data / 'eser-dosyalari' / self.asset).read_bytes(), 'eski veri'.encode())
        # Kasa taşındı: temiz kurulumda girilen anahtar ve yedek parolası kaybolmadı.
        self.assertEqual(secret_store.get_secret(data, 'gemini'), 'AIza-yeni-anahtar')
        self.assertEqual(nb.password(data), PASSWORD)
        # Sürüm işareti yedekten geldi: deneme sayılmadı, yükseltme kopyası alınmadı, dönüş notu tek satır.
        self.assertEqual(upgrade_guard.read_marker(data)['version'], build_info.VERSION)
        self.assertFalse((data / backup_archive.RESTORE_NOTICE).exists())
        self.assertFalse([p for p in data.parent.iterdir() if '.ilk-kurulum-' in p.name])
        with atolye.database() as db:
            texts = [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim'")]
            self.assertFalse(db.execute('SELECT 1 FROM upgrade_history').fetchone())
        joined = ' '.join(texts)
        self.assertIn('Yedekten döndüm', joined)
        self.assertNotIn('deneme saydım', joined)
        self.assertNotIn('yedek parolası', joined.split('Yedeğe girmeyenler:')[-1].split(';')[0])
        # Artık boş değil: ikinci geri yükleme reddedilir.
        with self.assertRaisesRegex(ValueError, 'kayıt var'):
            atolye.restore_here(found['snapshots'][0]['id'])

    def test_password_must_be_typed_twice_the_same(self):
        self.fresh()
        with self.assertRaisesRegex(ValueError, 'aynı değil'):
            atolye.gece_yedegi_islem({'action': 'password', 'password': PASSWORD, 'confirm': PASSWORD + 'x'})

    def test_restore_test_finds_set_from_password_only(self):
        with patch.object(atolye, 'DB', self.old / 'atolye.sqlite3'):
            with atolye.database() as db:
                db.execute("UPDATE nightly_backup SET set_id='00000000'")  # kayıttaki kimliğe güvenilmez
            result = nb.restore_test(atolye.database, self.old, conditions=lambda: OK)
        self.assertTrue(result['ok'], result)
        self.assertIn('yalnız parola ve hedefle bulundu', result['line'])

    def test_drive_finds_existing_folder_on_new_install(self):
        drive = FakeDrive()
        first = nb.DriveStore(lambda: 'drv-token', '', http=drive)
        first.prepare()
        again = nb.DriveStore(lambda: 'drv-token', '', http=drive)
        again.prepare()
        self.assertEqual(again.folder_id, first.folder_id)
        self.assertEqual(sum(1 for f in drive.files.values() if f.get('folder')), 1)

    def test_encrypted_export_and_backup_errors_logged(self):
        out = self.base / 'disari.meczup'
        out.touch()
        backup_archive.stage_encrypted_archive(self.old, out)
        self.assertFalse(out.read_bytes().startswith(b'PK'))
        target = self.base / 'acilan' / 'Meczup'
        backup_archive.import_private_archive(out, target, PASSWORD)
        self.assertTrue((target / 'eser-dosyalari' / self.asset).is_file())
        empty = self.fresh('parolasiz')
        out2 = self.base / 'b.meczup'; out2.touch()
        with self.assertRaisesRegex(ValueError, 'parolasını belirle'):
            backup_archive.stage_encrypted_archive(empty, out2)
        # Gece yedeği hatası hata kaydına düşer.
        nb.set_password(atolye.database, empty, PASSWORD)
        with patch.object(nb, 'run_backup', side_effect=OSError('disk okunamadı')):
            res = nb.cycle(atolye.database, empty, conditions=OK, now=T0, local_hour=2, on_error=atolye.backup_error)
        self.assertEqual(res['kind'], 'error')
        with atolye.database() as db:
            self.assertIn('Gece yedeği: disk okunamadı', json.dumps(error_log.listing(db, True), ensure_ascii=False))


if __name__ == '__main__':
    unittest.main()


class L3GoogleBaglaTest(unittest.TestCase):
    """L3 (Ö40): Google tek "Bağla"; istemci kimliği bir kez sorulur, sonra hatırlanır."""
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()

    def test_connect_asks_client_once_then_one_tap(self):
        import dis_servisler
        with atolye.database() as db:
            self.assertTrue(dis_servisler.status(db, self.data)['google_connect'])
            first = dis_servisler.google_connect(db, self.data)
            self.assertTrue(first['need_client'])
            started = dis_servisler.google_connect(db, self.data, 'istemci-123.apps.googleusercontent.com', 'sir',
                                                   'http://127.0.0.1:8765/oauth/callback')
            self.assertIn('accounts.google.com', started['authorize_url'])
            self.assertIn('drive.file', started['authorize_url'])
            again = dis_servisler.google_connect(db, self.data)  # kimlik hatırlandı: tek dokunuş
            self.assertIn('istemci-123', again['authorize_url'])
            with self.assertRaises(ValueError):
                dis_servisler.google_connect(db, self.data, 'kötü kimlik!')
