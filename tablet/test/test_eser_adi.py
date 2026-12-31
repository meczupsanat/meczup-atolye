"""ADR-067: eserin adı sohbette sözle değişir ve geri alınır; yeni iş açılmaz, yazı düzeltilmeye kalkılmaz."""
import unittest

import atolye
import eser_adi
import meczup_routing
import sohbet_eylem
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye


class SozTest(unittest.TestCase):
    def test_ad_degistiren_sozler(self):
        for soz, eser, ad in (
                ('Bu eserin adını “Fener bekçileri” yap', 'Bu eserin', 'Fener bekçileri'),
                ('adını Fener bekçileri yap', '', 'Fener bekçileri'),
                ('Deniz fenerleri eserinin adı Fener bekçileri olsun', 'Deniz fenerleri eserinin', 'Fener bekçileri'),
                ("Kuş evleri'nin adını Yuva olarak değiştir.", "Kuş evleri'nin", 'Yuva'),
                ('Meczup, bunun ismini Suç ve Ceza koy lütfen', 'bunun', 'Suç ve Ceza'),
                ('Eserin adını değiştir: İğne deliği', 'Eserin', 'İğne deliği'),
                ('adını "Daha Dün" yapalım', '', 'Daha Dün')):
            self.assertEqual(eser_adi.oku(soz), {'soz': eser, 'ad': ad}, soz)

    def test_ad_degistirmeyen_sozler(self):
        for soz in ('adını daha kısa yap', 'eserin adı ne olsun?', 'Eserin adını değiştir', 'adını Yuva yap, sonra X’te paylaş',
                    'Eserin adını Yuva yap ve kapağını da yap', 'Kuş evleri yazısını kısalt', 'adını sen koy', 'adım Ali olsun', 'kapak yap'):
            self.assertIsNone(eser_adi.oku(soz), soz)


class KayitTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.kus = self.fx.api('/api/eser', {'title': 'Kuş evleri', 'kind': 'Video', 'rooms': ['Tasarı']})['id']

    def soyle(self, message, work=''):
        kayit = []
        with atolye.database() as db:
            return sohbet_eylem.handle(db, message, work=work, kayit=kayit), kayit

    def ad(self):
        with atolye.database() as db:
            return db.execute('SELECT title FROM works WHERE id=?', (self.kus,)).fetchone()[0]

    def test_adiyla_konusulan_ve_bilinmeyen_eser(self):
        self.assertIn('artık “Yuva”', self.soyle('Kuş evleri eserinin adını Yuva yap')[0])
        self.assertIn('artık “Kafes”', self.soyle('bunun adı Kafes olsun', self.kus)[0])
        self.assertEqual(self.ad(), 'Kafes')
        cevap, kayit = self.soyle('eserin adını Yuva yap')
        self.assertEqual((cevap, kayit[0]['state']), (eser_adi.HANGI, 'needs_work'))
        self.assertIn('“Martılar” diye bir eser bulamadım', self.soyle('Martılar eserinin adını Yuva yap', self.kus)[0])
        self.assertEqual(self.ad(), 'Kafes')

    def test_modelin_anladigi_soz(self):
        metin, kayit = sohbet_eylem.from_reply(atolye.database, 'Olur.\n⟦kaydet|eser adı|Kuş evleri|Yuva⟧', conversation='meczup',
                                               message='Kuş evleri eserine artık Yuva diyelim')
        self.assertIn('artık “Yuva”', metin)
        self.assertEqual((self.ad(), kayit[0]['undo']['eski']), ('Yuva', 'Kuş evleri'))

    def test_metnin_icindeki_ad_esere_yazilmaz(self):
        for soz in ('kahramanın adı Ali olsun', 'Şarkının adını Yuva yap', 'kedinin adını Pamuk yap'):
            self.assertFalse(self.soyle(soz, self.kus)[0], soz)
        self.assertEqual(self.ad(), 'Kuş evleri')

    def test_geri_alma_atolyenin_verdigi_adi_da_geri_getirir(self):
        with atolye.database() as db:
            meczup_routing.initialize(db)
            meczup_routing.mark_auto_named(db, self.kus)
        undo = self.soyle('Kuş evleri eserinin adını Yuva yap')[1][0]['undo']
        with atolye.database() as db:
            self.assertFalse(meczup_routing.auto_named(db, [self.kus]))
            self.assertIs(sohbet_eylem._undo(db, undo), True)
            self.assertTrue(meczup_routing.auto_named(db, [self.kus]))
        self.assertEqual(self.ad(), 'Kuş evleri')


class SohbetTest(unittest.TestCase):
    def test_is_acilmaz_ad_degisir_geri_alinir(self):
        with Atolye() as a:
            first = a.soyle('Deniz fenerleri üzerine kısa bir yazı hazırla')
            self.assertIn('adını verdim', first['reply'])
            a.bekle(lambda: a.oku('SELECT 1 FROM works'))
            old = a.oku('SELECT title FROM works')[0][0]
            runs = lambda: a.oku('SELECT COUNT(*) FROM meczup_chat_launches')[0][0]
            before = runs()
            self.assertIn('artık “Fener bekçileri”', a.soyle('Bu eserin adını “Fener bekçileri” yap')['reply'])
            self.assertEqual((a.oku('SELECT title FROM works'), runs()), ([('Fener bekçileri',)], before))
            self.assertIn('geri aldım', a.soyle('geri al')['reply'])
            self.assertEqual((a.oku('SELECT title FROM works'), runs()), ([(old,)], before))
            a.eser('Kuş evleri')
            a.soyle('Kuş evleri eserinin adını Yuva yap')
            self.assertIn(('Yuva',), a.oku('SELECT title FROM works'))


    def test_plan_kurulurken_soylenen_ad(self):
        # Eser planla birlikte açılır; "adını … verdim" dendikten hemen sonra söylenen ad boşa gitmez.
        with Atolye() as a:
            a.gemini.delay = lambda p: 8  # plan modelde sürüyor
            first = a.soyle('Deniz fenerleri üzerine kısa bir yazı hazırla')
            self.assertIn('adını verdim', first['reply'])
            self.assertEqual(a.oku('SELECT title FROM works'), [])
            self.assertIn('artık “Fener bekçileri”', a.soyle('adını Fener bekçileri yap')['reply'])
            self.assertIn('geri aldım', a.soyle('geri al')['reply'])
            a.soyle('bu eserin adı Fener bekçileri olsun')
            self.assertEqual(a.oku('SELECT title FROM works'), [])
            a.gemini.delay = None
            a.bekle(lambda: a.oku('SELECT 1 FROM works'))
            self.assertEqual(a.oku('SELECT title FROM works'), [('Fener bekçileri',)])
            self.assertEqual(a.oku('SELECT COUNT(*) FROM meczup_plan_waits'), [(1,)])


if __name__ == '__main__':
    unittest.main()
