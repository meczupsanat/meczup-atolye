"""Tur 2, 9. madde: selamdan eser adı çıkmaz; içi boş eser ve adı selam olan eser günlük nota konu olmaz; elle seçilen eser altı saat
konuşulmayınca düşer ve sonraki sözle kendiliğinden geri gelmez."""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import character_engine
import meczup_routing
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import Atolye

NOW = datetime(2026, 12, 29, 12, tzinfo=timezone.utc)


class Ad(unittest.TestCase):
    def test_selam_ad_olmaz(self):
        for goal, ad in (('Merhaba\nKuş evleri üzerine kısa bir yazı yaz', 'Kuş evleri üzerine kısa bir yazı'),
                         ('Merhaba, kuş evleri üzerine kısa bir yazı yaz', 'Kuş evleri üzerine kısa bir yazı'),
                         ('Selam Meczup! Fırın için afiş tasarla', 'Fırın için afiş'), ('günaydın, nasılsın?\n\nTaş ocaklarını araştır', 'Taş ocaklarını'),
                         ('İyi akşamlar meczup, kahve fuarı için davet yaz', 'Kahve fuarı için davet'), ('selamün aleyküm hocam, düğün konuşması yaz', 'Düğün konuşması'),
                         ('Merhaba', 'Yeni Çalışma'), ('selam meczup nasılsın?', 'Yeni Çalışma')):
            self.assertEqual(meczup_routing.new_work_title(goal), ad, goal)

    def test_adin_kendisi_selamsa_kalir(self):
        for goal, ad in (('Merhaba Anadolu belgeseli için tanıtım yazısı yaz', 'Merhaba Anadolu belgeseli için tanıtım yazısı'), ('Selamlaşma adabı üzerine yazı yaz', 'Selamlaşma adabı üzerine yazı'),
                         ('Günaydın mesajları hazırla', 'Günaydın mesajları'), ('“Merhaba” şiiri için kapak tasarla', '“Merhaba” şiiri için kapak'), ('Heykel sergisi için afiş yap', 'Heykel sergisi için afiş')):
            self.assertEqual(meczup_routing.new_work_title(goal), ad, goal)

    def test_sohbetten(self):
        with Atolye() as a:
            self.assertTrue(a.ver('Merhaba\nKuş evleri üzerine kısa bir yazı yaz')[2])
            self.assertEqual([r[0] for r in a.oku("SELECT title FROM works WHERE title LIKE '%erhaba%' OR title LIKE 'Kuş%'")], ['Kuş evleri üzerine kısa bir yazı'])


class GunlukNot(unittest.TestCase):
    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        with atolye.database() as db:
            db.execute('DELETE FROM works')

    def eser(self, db, title, dolu=False, saat=1):
        work = studio.project(db, {'title': title, 'kind': 'Diğer', 'rooms': ['Redaktör']})
        db.execute('UPDATE works SET created=? WHERE id=?', ((NOW - timedelta(hours=saat)).isoformat(), work))
        if dolu:
            db.execute('INSERT INTO assets VALUES(?,?,?,?,?,?)', (studio.identifier(), work, 'taslak.md', 10, None, NOW.isoformat()))
        return work

    def konu(self, db):
        return character_engine.daily_topic(db, NOW)['topic']

    def test_bos_eser_konu_olmaz(self):
        with atolye.database() as db:
            self.eser(db, 'Boş defter')
            self.assertNotIn('Boş defter', self.konu(db))
            self.eser(db, 'Zeytin hasadı', dolu=True, saat=5)
            self.assertIn('Zeytin hasadı', self.konu(db))  # yenisi boşsa dolu olan

    def test_adi_selam_olan_eser_konu_olmaz(self):
        """Tablette 0.87-test.2'nin açtığı "Merhaba" duruyor."""
        with atolye.database() as db:
            self.eser(db, 'Merhaba', dolu=True)
            self.assertNotIn('Merhaba', self.konu(db))

    def soz(self, db, saat):
        db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)', (studio.identifier(), studio.identifier(), 'bugün hava güzel', 'Öyle.', 'gemini', '', 0, '',
                                                                             (NOW - timedelta(hours=saat)).isoformat()))

    def test_elle_secilen_eser_dustukten_sonra_geri_gelmez(self):
        with atolye.database() as db:
            db.execute('DELETE FROM meczup_conversation')
            secilen = self.eser(db, 'Eski seçim', dolu=True, saat=40)
            self.eser(db, 'Bugünkü iş', dolu=True, saat=2)
            meczup_routing.set_context(db, 'work', secilen)
            db.execute('UPDATE meczup_chat_context SET set_at=?', ((NOW - timedelta(hours=30)).isoformat(),))
            for saat in (28, 24):  # altı saatten sık konuşuldu: sürer
                self.soz(db, saat)
            self.assertIsNotNone(meczup_routing.manual_context(db, NOW - timedelta(hours=20)))
            self.assertIsNone(meczup_routing.manual_context(db, NOW - timedelta(hours=10)))
            self.soz(db, 1)  # ertesi gün yeni bir söz
            self.assertIsNone(meczup_routing.manual_context(db, NOW))
            self.assertIn('Bugünkü iş', self.konu(db))


if __name__ == '__main__':
    unittest.main()
