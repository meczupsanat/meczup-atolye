"""Tur 1, madde 5 (devir notu 98): elle eklenen Threads belirteci de kendini yeniler.

Elle formda süre yazılmaz; süresi bilinmeyen belirteç "dolmamış" sayıldığı için altmış gün sonra sessizce ölüyordu."""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu')]
import atolye
import social_accounts


class ThreadsBelirteci(unittest.TestCase):
    def setUp(self):
        data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        data.mkdir()
        self.enterContext(patch.multiple(atolye, DB=data / 'atolye.sqlite3', API_KEY=''))
        atolye.initialize()
        self.calls, self.cevap = [], {'access_token': 'yeni', 'expires_in': 60 * 86400}
        # Ekrandaki elle bağlama da aynı kaydı yazar: süre yok.
        with atolye.database() as db:
            social_accounts.save_account(db, data, provider='threads', account_id='42', label='@meczupsanat',
                                         access_token='elle', expires_in=0, remember=True)

    def _iste(self, url, form, headers):
        self.calls.append(form['access_token'])
        if isinstance(self.cevap, Exception):
            raise self.cevap
        return self.cevap

    def tur(self):
        return social_accounts.refresh_due_accounts(atolye.database, atolye.DB.parent, requester=self._iste)

    def gecsin(self, **ago):
        back = (datetime.now(timezone.utc) - timedelta(**ago)).isoformat()
        with atolye.database() as db:
            db.execute('UPDATE social_accounts SET last_refreshed=?,updated=?', (back, back))

    def belirtec(self):
        with atolye.database() as db:
            return social_accounts.get_valid_token(db, atolye.DB.parent, 'threads', requester=self._iste)[0]

    def test_bir_gun_sonra_yenilenir_ve_suresi_bilinir(self):
        self.tur()
        self.assertEqual(self.calls, [])  # Meta yirmi dört saatten genç belirteci yenilemez
        self.gecsin(hours=25)
        self.tur()
        self.assertEqual(self.calls, ['elle'])
        with atolye.database() as db:
            left = datetime.fromisoformat(db.execute('SELECT token_expires_at FROM social_accounts').fetchone()[0]) - datetime.now(timezone.utc)
        self.assertGreater(left.days, 58)
        self.assertEqual(self.belirtec(), 'yeni')
        self.tur()
        self.assertEqual(self.calls, ['elle'])  # süresi artık belli: gereksiz istek yok

    def test_yenileme_basarisizsa_eskisi_kullanilir_ve_art_arda_denenmez(self):
        self.gecsin(hours=25)
        self.cevap = OSError('ağ yok')
        for _ in range(4):
            self.assertEqual(self.belirtec(), 'elle')
        self.assertEqual(len(self.calls), 1)
        self.gecsin(hours=30)
        self.cevap = {'access_token': 'yeni', 'expires_in': 60 * 86400}
        self.assertEqual(self.belirtec(), 'yeni')


if __name__ == '__main__':
    unittest.main()
