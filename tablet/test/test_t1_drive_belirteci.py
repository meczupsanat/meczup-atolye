"""Tur 1, madde 1 (G1): gece yedeği ve Drive'dan geri yükleme, belirteci **gerçek** ``atolye.drive_token_fn``'den alır.

Eski denemeler Drive hedefine hazır bir sahte belirteç veriyordu; belirteç yolunun kendisi hiç koşmadığı için kusur
görünmüyordu. Burada Google hesabı ``save_account`` ile bağlanır, yalnız Drive'ın HTTP'si taklittir."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu'), str(Path(__file__).resolve().parent)]
import atolye
import nightly_backup as nb
import project_center
import social_accounts
import workspace_tools as studio
from test_s7_gece_yedegi import FakeDrive, PASSWORD

IYI = {'wifi': True, 'charging': True}


class DriveBelirteci(unittest.TestCase):
    def kur(self, name):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())) / name
        base.mkdir()
        return base / 'atolye.sqlite3'

    def bagla(self, **extra):
        with atolye.database() as db:
            social_accounts.save_account(db, atolye.DB.parent, provider='youtube', account_id='UC1', label='Kanal',
                                         access_token='drv-token', refresh_token='yenileme', client_id='istemci',
                                         client_secret='sir', expires_in=3600, remember=True, **extra)

    def test_yedek_alinir_ve_baska_kurulumda_geri_acilir(self):
        drive = FakeDrive()
        self.enterContext(patch.object(nb, '_urllib_http', drive))
        self.enterContext(patch.object(nb, 'android_conditions', lambda: IYI))
        with patch.multiple(atolye, DB=self.kur('Meczup'), API_KEY=''):
            atolye.initialize()
            with atolye.database() as db:
                work = studio.project(db, {'title': 'Deniz feneri', 'kind': 'Diğer', 'rooms': ['Redaktör']})
                project_center.save_file(db, atolye.asset_root(), work, 'notlar.txt', 'Söz ve ses'.encode())
            self.bagla()
            nb.set_password(atolye.database, atolye.DB.parent, PASSWORD)
            done = atolye.backup_cycle(force=True)
            self.assertEqual(done['kind'], 'done', done)
            self.assertNotIn('fallback', done)  # tablet içine değil, Drive'a gitti
            self.assertTrue([n for n in drive.names() if nb.SNAP_RE.fullmatch(n)])
            checked = nb.restore_test(atolye.database, atolye.DB.parent, drive_token=atolye.drive_token_fn(), conditions=IYI)
            self.assertTrue(checked['ok'], checked)
        with patch.multiple(atolye, DB=self.kur('Yeni'), API_KEY=''):  # yeni tablet: aynı hesap, aynı parola
            atolye.initialize()
            self.bagla()
            nb.set_password(atolye.database, atolye.DB.parent, PASSWORD)
            listed = atolye.gece_yedegi_islem({'action': 'snapshots'})
            self.assertEqual(len(listed['snapshots']), 1, listed)
            self.assertTrue(atolye.restore_here(listed['snapshots'][0]['id'])['restored'])
            with atolye.database() as db:
                self.assertEqual([r[0] for r in db.execute("SELECT title FROM works WHERE title='Deniz feneri'")], ['Deniz feneri'])

    def test_google_oturumu_olunce_yedeksiz_kalinmaz_ve_sorulur(self):
        from urllib.error import HTTPError, URLError
        self.enterContext(patch.object(nb, 'android_conditions', lambda: IYI))
        with patch.multiple(atolye, DB=self.kur('Meczup'), API_KEY=''):
            atolye.initialize()
            with atolye.database() as db:
                studio.project(db, {'title': 'Deniz feneri', 'kind': 'Diğer', 'rooms': ['Redaktör']})
                social_accounts.save_account(db, atolye.DB.parent, provider='youtube', account_id='UC1', label='Kanal',
                                             access_token='eski', refresh_token='yenileme', client_id='istemci', client_secret='sir',
                                             expires_in=1, remember=True)
            nb.set_password(atolye.database, atolye.DB.parent, PASSWORD)
            with patch.object(social_accounts, '_http_post_form', side_effect=URLError('ağ yok')):  # geçici: yeniden denenir
                out = atolye.backup_cycle(force=True)
            self.assertEqual(out['kind'], 'error', out)
            self.assertFalse(nb.needs_owner(out['error']), out)
            dead = HTTPError('https://oauth2.googleapis.com/token', 400, 'Bad Request', {}, None)
            with patch.object(social_accounts, '_http_post_form', side_effect=dead):
                out = atolye.backup_cycle(force=True)
            self.assertEqual((out['kind'], out.get('fallback')), ('done', True), out)  # tablet içine alındı
            atolye.backup_questions()
            with atolye.database() as db:
                self.assertEqual([r[0] for r in db.execute("SELECT kind FROM run_needs WHERE state='waiting'")], ['backup_google'])

    def test_yazilim_hatasi_sahibe_ingilizce_gosterilmez(self):
        with patch.multiple(atolye, DB=self.kur('Meczup'), API_KEY=''):
            atolye.initialize()
            nb.set_password(atolye.database, atolye.DB.parent, PASSWORD)
            seen = []

            def bozuk():
                raise TypeError('can only concatenate str (not "tuple") to str')
            out = nb.cycle(atolye.database, atolye.DB.parent, drive_token=bozuk, conditions=IYI, force=True, on_error=seen.append)
            self.assertEqual(out['kind'], 'error')
            with atolye.database() as db:
                line = nb.status(db, atolye.DB.parent)['line']
            for text in (out['error'], line):
                self.assertNotIn('concatenate', text)
                self.assertNotIn('tuple', text)
            self.assertIn('concatenate', seen[0])  # asıl metin hata kaydında kalır


if __name__ == '__main__':
    unittest.main()
