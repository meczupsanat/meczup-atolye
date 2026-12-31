"""ADR-065: son günü yaklaşan fırsatı Meczup sohbette söyler; Rutinler kapalı olsa da. Her eşikte (7, 3, 1 gün kala, son gün) bir kez; Atölye o gün
kapalıysa açılınca söyler. Haberden yakalanan çağrının son günü, haberde açıkça yazıyorsa kayda geçer."""
import unittest
from datetime import datetime, timezone

import atolye
import opportunities
import test_workflow_operations as fixtures


def an(gun, saat=9):  # Türkiye saati
    return datetime(2027, 1, gun, saat - 3, tzinfo=timezone.utc)


class Hatirlatma(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def kaydet(self, title, due, **ek):
        with atolye.database() as db:
            opportunities.change(db, {'action': 'save', 'title': title, 'url': 'https://example.org/' + title.replace(' ', '-'), 'due': due, 'checked': '2026-12-31', **ek})

    def bak(self, now):
        with atolye.database() as db:
            opportunities.hatirlat(db, now)
            return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%son başvuru%' ORDER BY created,rowid")]

    def test_her_esikte_bir_kez_rutinler_kapaliyken(self):
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT enabled FROM studio_settings').fetchone()[0], 0)
        self.kaydet('Kısa Öykü Yarışması', '2027-01-12')
        self.assertEqual(self.bak(an(4)), [])                     # sekiz gün var
        [ilk] = self.bak(an(5))
        self.assertIn('“Kısa Öykü Yarışması” için son başvuru 12 Ocak; 7 gün kaldı', ilk)
        self.assertEqual(len(self.bak(an(6))), 1)                 # aynı eşik yeniden söylenmez
        self.assertIn('2 gün kaldı', self.bak(an(10))[-1])        # 3 gün kala Atölye kapalıydı
        self.assertIn('yarın', self.bak(an(11))[-1])
        self.assertIn('bugün son gün', self.bak(an(12))[-1])
        self.assertEqual(len(self.bak(an(13))), 4)                # geçince susar

    def test_gece_soylemez_arsivi_soylemez_birlikte_soyler(self):
        self.kaydet('Kısa Öykü Yarışması', '2027-01-12')
        self.kaydet('Müzik Fonu', '2027-01-08')
        self.kaydet('Eski Çağrı', '2027-01-08')
        with atolye.database() as db:
            db.execute("UPDATE opportunities SET archived=1 WHERE title='Eski Çağrı'")
        self.assertEqual(self.bak(an(5, 3)), [])
        [tek] = self.bak(an(5))
        self.assertTrue('Kısa Öykü Yarışması' in tek and 'Müzik Fonu' in tek and 'Eski Çağrı' not in tek, tek)

    def test_haberde_yazan_son_gun_okunur(self):
        bugun = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
        for text, want in (('Başvurular 15 Ocak 2027 tarihine kadar sürecek.', '2027-01-15'), ('Son başvuru tarihi: 20.01.2027', '2027-01-20'),
                           ('Yarışmaya son katılım 5 Şubat.', '2027-02-05'), ('Başvurular 2 Ocak’ta başlıyor, 1 Mart’a kadar sürüyor.', '2027-03-01'),
                           ('Ödül töreni 15 Ocak 2027’de yapılacak.', ''), ('Son başvuru 1 Aralık 2026 idi.', ''), ('Son başvuru tarihi yakında.', ''),
                           ('Son başvuru 10 Ocak, uzatılan son tarih 20 Ocak.', '')):  # iki ayrı tarih: tahmin edilmez
            self.assertEqual(opportunities.son_gun(text, bugun), want, text)

    def test_meczup_yaklasani_bilir(self):
        import atolye_bilgisi
        self.kaydet('Kısa Öykü Yarışması', '2027-01-12', reason='Kısa metinlerine uyuyor.')
        with atolye.database() as db:
            self.assertEqual(opportunities.yaklasan(db, an(4)), [])
            [one] = opportunities.yaklasan(db, an(6))
        self.assertEqual((one['ne'], one['son_başvuru'], one['neden']), ('Kısa Öykü Yarışması', '2027-01-12', 'Kısa metinlerine uyuyor.'))
        self.assertIn('yaklaşan_fırsatlar', atolye_bilgisi.KURAL)


if __name__ == '__main__':
    unittest.main()
