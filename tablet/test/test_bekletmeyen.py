"""ADR-069: kota dolunca durum doğru söylenir ve kota açılınca iş hemen sürer; değişmeden dönen düzeltme yeni sonuç diye sunulmaz."""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import meczup_planner
import model_hali
import stopped_runs
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye

AYNI = 'Kıyıdaki fener her gece aynı saatte yanar ve kimse onu kimin yaktığını sormaz.'


class KotaTest(unittest.TestCase):
    def test_kota_doluyken_durum_dogru_acilinca_hemen_baslar(self):
        with Atolye() as a:
            a.gemini.tepki = lambda model: (0, 429)
            a.soyle('Kuş evleri hakkında ne düşünüyorsun?')  # kotanın dolduğu görülür
            cevap = a.soyle('Deniz fenerleri üzerine kısa bir yazı hazırla')
            self.assertIn('kota', cevap['reply'])
            self.assertNotIn('Tamam, başlıyorum', cevap['reply'])
            self.assertTrue(a.bekle(lambda: a.oku('SELECT 1 FROM meczup_plan_waits WHERE tries>0'), 30))
            self.assertNotIn('birazdan başlar', str(a.api('/api/meczup-sohbet')))
            a.gemini.tepki = None
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi(), 130), a.oku('SELECT state,note,next_try FROM meczup_plan_waits'))

    def test_deneme_araliklari(self):
        self.assertEqual([stopped_runs.delay(n, 'HTTP 429').total_seconds() / 60 for n in range(5)], [1, 3, 10, 10, 10])
        self.assertEqual([stopped_runs.delay(n, 'zaman aşımı').total_seconds() / 60 for n in range(5)], [10, 20, 40, 80, 160])
        self.assertGreaterEqual(stopped_runs.max_tries('HTTP 429') * 10, 25 * 60)  # günlük kota yenilenene dek vazgeçilmez


class UyanmaTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.addCleanup(model_hali.sifirla)
        model_hali.sifirla()

    def test_model_cevap_verince_bekleyen_plan_uyanir_planlanan_uyanmaz(self):
        now = datetime.now(timezone.utc)
        eski, ileri = (now - timedelta(minutes=5)).isoformat(), (now + timedelta(minutes=5)).isoformat()
        with atolye.database() as db:
            bekleyen = meczup_planner.hold(db, {'goal': 'x'}, 'kota')
            planlanan = meczup_planner.hold(db, {'goal': 'y'}, 'kota')
            db.execute('UPDATE meczup_plan_waits SET updated=?,next_try=? WHERE id=?', (eski, ileri, bekleyen))
            db.execute('UPDATE meczup_plan_waits SET updated=?,next_try=? WHERE id=?',
                       (eski, (now + timedelta(minutes=10)).isoformat(), planlanan))  # kira: 15 dakika
            model_hali.yaz('m', 'kota')
            self.assertEqual(meczup_planner.uyandir(db), 0)
            model_hali.yaz('m')
            self.assertEqual(meczup_planner.uyandir(db), 1)
            self.assertEqual([r['id'] for r in meczup_planner.due(db)], [bekleyen])


class AyniMetinTest(unittest.TestCase):
    def test_degismeyen_duzeltme_soylenir(self):
        with Atolye() as a:
            a.gemini.metin = lambda _: AYNI
            a.ver('Deniz fenerleri üzerine kısa bir yazı hazırla')
            a.soyle('göster')
            _, _, geldi = a.ver('daha kısa yap')
            self.assertTrue(geldi)
            son = lambda: [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created,rowid")]
            self.assertTrue(a.bekle(lambda: (a.api('/api/meczup-sohbet'), any('aynı kaldı' in t for t in son()))[1], 20), son())
            self.assertEqual(sum(AYNI in t for t in son()), 1)

    def test_degisen_duzeltme_gosterilir(self):
        with Atolye() as a:
            tur = []
            a.gemini.metin = lambda p: AYNI if not tur else 'Fener bu gece de yandı; yakanı yine kimse sormadı, sabah olunca unutuldu.'
            a.ver('Deniz fenerleri üzerine kısa bir yazı hazırla')
            a.soyle('göster')
            tur.append(1)
            a.ver('daha kısa yap')
            self.assertTrue(a.bekle(lambda: 'Fener bu gece de yandı; yakanı yine kimse sormadı, sabah olunca unutuldu.' in str(a.api('/api/meczup-sohbet')['turns']), 20))
            self.assertNotIn('aynı kaldı', str(a.api('/api/meczup-sohbet')['turns']))


if __name__ == '__main__':
    unittest.main()
