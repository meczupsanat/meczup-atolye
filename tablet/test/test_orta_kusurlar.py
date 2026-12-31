"""31 Aralık 2026 incelemesinin orta bulgularından yalın olanlar (2, 8, 11): nedeni söylenen ret karta gider ve öğrenilir; Bugün'deki yayın saati ve
özel gün sayacı Türkiye saatine göredir."""
import unittest
from datetime import datetime, timezone

import atolye
import character_engine
import deneme_duzeni
import desk_overview
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye
from test_yer_secimi import SOZLER, TEK, acik, bagla, tara


class Ret(unittest.TestCase):
    def test_nedeniyle_reddedilen_kart(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True, sosyal=True) as a:
            bagla(a, SOZLER)
            tara(a, TEK)
            self.assertTrue(acik(a, TEK))
            reply = a.soyle('kuantum kartını reddet, bu konu ilgimi çekmiyor')['reply']
            self.assertIn('reddettim', reply)
            self.assertIsNone(acik(a, TEK))
            self.assertIn('ilgimi çekmiyor', a.oku("SELECT revision_note FROM character_posts WHERE state='rejected'")[0][0])


class TurkiyeSaati(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_ozel_gun_sayaci(self):
        with atolye.database() as db:
            db.execute('UPDATE character_special_days SET enabled=0')
            character_engine.add_special_day(db, {'month_day': '2027-01-01', 'title': 'Yeni Yıl'})
            gece = datetime(2026, 12, 30, 22, 27, tzinfo=timezone.utc)  # Türkiye'de 31 Aralık 01:27
            self.assertEqual([d['days_left'] for d in character_engine.upcoming_special_days(db, now=gece)], [1])

    def test_siradaki_yayin_saati(self):
        with atolye.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,due,status,created,mode) VALUES('p','X','h','Yağmur','b','2030-01-01T17:00:00.000000+00:00','Planlandı',?,'live')",
                       (atolye.studio.stamp(),))
            text = str(desk_overview.daily_brief(db))
        self.assertIn('20:00', text)
        self.assertNotIn('17:00', text)


if __name__ == '__main__':
    unittest.main()
