"""ADR-072: sahibin sohbette bildirdiği hata GitHub'a kendiliğinden gider; Meczup gidip gitmediğini söyler."""
import sqlite3
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import error_log
import github_issues
import sohbet_eylem

URL = 'https://github.com/meczupsanat/meczup-atolye/issues/67'
SOZ = '“#Susuzyaz” dizinin etiketi, Meczup kuraklık sanmış; anahtar AIzaSyA1234567890abcdef, yaz@ornek.com'


class Bildirim(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(atolye, 'DB', Path(folder) / 'atolye.sqlite3'))
        atolye.initialize()
        self.posts, self.now = [], datetime.now(timezone.utc) + timedelta(seconds=90)

    def bagla(self):
        atolye.github_send({'action': 'connect', 'repo': 'meczupsanat/meczup-atolye', 'token': 'github_pat_' + 'A1' * 20})

    def bildir(self, soz=SOZ):
        with atolye.database() as db:
            return error_log.bildir(db, soz)

    def gonder(self, cevap=None, now=None):
        def requester(url, token, payload):
            self.posts.append(payload)
            if isinstance(cevap, Exception):
                raise cevap
            return {'html_url': URL, 'number': 67} if cevap is None else cevap
        return atolye.bildirimleri_gonder(requester, now or self.now)

    def sozler(self):
        with atolye.database() as db:
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%Bildirdiğin hata%'")]

    def test_gider_ve_sonucu_soylenir(self):
        self.bagla()
        _, said = self.bildir()
        self.assertIn('Birazdan GitHub’a', said)
        self.gonder(now=datetime.now(timezone.utc))
        self.assertEqual(self.posts, [])  # geri alma payı
        self.gonder()
        self.gonder(now=self.now + timedelta(hours=1))
        self.assertEqual(len(self.posts), 1)
        text = self.posts[0]['title'] + self.posts[0]['body']
        self.assertIn('#Susuzyaz', text)
        for gizli in ('AIza', 'ornek.com'):
            self.assertNotIn(gizli, text)
        self.assertEqual(len(self.sozler()), 1)
        self.assertIn('#67', self.sozler()[0])
        self.assertIn(URL, self.sozler()[0])
        self.assertIn('zaten GitHub’da', self.bildir()[1])

    def test_bagli_degilse_bir_kez_soyler_baglaninca_gider(self):
        self.bildir()
        for n in range(3):
            self.gonder(now=self.now + timedelta(minutes=11 * n))
        self.assertEqual((len(self.sozler()), self.posts), (1, []))
        self.assertIn('GitHub bağlı değil', self.sozler()[0])
        self.bagla()
        self.gonder()
        self.assertEqual(len(self.posts), 1)

    def test_ag_yoksa_arayla_dener(self):
        self.bagla()
        self.bildir()
        self.gonder(urllib.error.URLError('yok'))
        self.gonder(urllib.error.URLError('yok'), self.now + timedelta(minutes=1))
        self.assertEqual(len(self.posts), 1)
        self.gonder(now=self.now + timedelta(minutes=11))
        self.assertEqual(['gitmedi' in s for s in self.sozler()], [True, False])

    def test_belirsiz_cevap_ikinci_is_acmaz(self):
        self.bagla()
        self.bildir()
        self.gonder({})
        self.gonder(now=self.now + timedelta(days=1))
        self.assertEqual(len(self.posts), 1)
        self.assertIn('depoda kontrol et', self.sozler()[0])

    def test_geri_alinan_gitmez_giden_silinmez(self):
        self.bagla()
        identity, _ = self.bildir()
        with atolye.database() as db:
            self.assertIs(sohbet_eylem._undo(db, {'kind': 'error', 'id': identity}), True)
        self.gonder()
        self.assertEqual(self.posts, [])
        identity, _ = self.bildir()
        self.gonder()
        with atolye.database() as db:
            self.assertIn('silmedim', sohbet_eylem._undo(db, {'kind': 'error', 'id': identity}))

    def test_atolyenin_kendi_hatasi_kendiliginden_gitmez(self):
        self.bagla()
        with atolye.database() as db:
            error_log.record(db, origin='server', message='Gece yedeği: olmadı')
        self.assertEqual(self.gonder(), 0)

    def test_onceden_bildirilip_kalan_da_siraya_girer(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        error_log.initialize(db)
        for column in ('gonder', 'sira'):
            db.execute(f'ALTER TABLE app_errors DROP COLUMN {column}')
        error_log.record(db, origin='web', message='eski bildirim', screen=error_log.SAHIP)
        error_log.record(db, origin='server', message='başka')
        error_log.initialize(db)
        self.assertEqual([r['message'] for r in error_log.gidecekler(db, self.now)], ['eski bildirim'])

    def test_isci_calisir_ve_model_turu_bilir(self):
        self.assertIn(atolye.bildirim_worker, atolye.background_workers())
        self.assertIn('GitHub’a bildirilmesini istiyorsa tür hatadır', sohbet_eylem.PROMPT_RULE)


if __name__ == '__main__':
    unittest.main()
