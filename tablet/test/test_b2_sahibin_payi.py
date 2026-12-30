"""B2 (ADR-030, Asr; 4b Kota): ücretsiz kotadan sahibin payı ayrılır, arka plan onu yemez. Pay sahibin kullanımını ölçerek
ayarlanır; günden artan araştırmaya kalır. "Bakıp döneceğim" dönüşü sahibin payından sayılır."""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import deneme_duzeni
import kota_saati
import model_usage
import modelsiz
import orchestra_ops
import test_workflow_operations as fixtures
from deneme_duzeni import FREE_KEY, Atolye

RESET = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)  # Pasifik gece yarısı
LITE, SOHBET = 'gemini-3.5-flash-lite', 'gemini-4-hydrogen'


class Sohbetten(unittest.TestCase):
    def test_arka_plan_taramasi_son_cagriyi_yemez(self):
        """Kotada tek çağrı kalmış, haber yağıyor: tarama bekler, sahip cevabını modelden alır."""
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        deneme_duzeni.HABERLER[:] = ['Kütüphaneler gece de açık kalsın tartışması büyüyor', 'Yeni bir ses aracı çıktı']
        with Atolye(key=False, ag=True) as a:
            a.gemini.haber = lambda title: ['paylasim']
            limit = a.api('/api/orkestra-islem', {'action': 'free_limit', 'resource': 'gemini_free', 'label': 'Gemini ücretsiz kota',
                                            'limit_units': 20, 'used_units': 18})
            self.assertEqual(limit.get('remaining'), 1, limit)
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: a.oku("SELECT last_scanned FROM tasari_radar_state WHERE last_scanned!=''"), 60), 'tarama başlamadı')
            a.bekle(lambda: a.istemler('Bulgular:'), 6)
            reply = str(a.soyle('bugün biraz yorgunum, konuşalım mı?'))
            print('arka planın harcadığı çağrı:', len(a.istemler('Bulgular:')), '| sahibe cevap:', reply[:120])
            self.assertEqual(a.istemler('Bulgular:'), [])
            self.assertIn('birlikte düşünelim', reply)
            # Sahibin kendi payı da bitti: hata değil, Meczup'un kendi bildiğiyle cevabı.
            reply = a.soyle('sence ben bu akşam ne yapsam?')
            print('pay da bitince:', str(reply)[:200])
            self.assertIn('kota', reply.get('reply', '').lower())


class Olcum(unittest.TestCase):
    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def limit(self, units, used=0, when=None):
        with atolye.database() as db:
            orchestra_ops.save_free_limit(db, {'resource': 'gemini_free', 'label': 'Kota', 'limit_units': units, 'used_units': used})
            if when:
                db.execute('UPDATE orchestra_free_limits SET updated=?', (when.isoformat(),))

    def cagri(self, when, *, arka=False, model=LITE, red=False):
        """Bir ücretsiz çağrı; döner: yapılabildi mi."""
        def run():
            with model_usage.reserve(atolye.database, '', '', 'deneme', model, 0, now_iso=when.isoformat()) as identity:
                if red:
                    model_usage.not_processed(atolye.database, identity, 'Gemini kota/hız sınırı (HTTP 429): istek işlenmedi.')
                else:
                    model_usage.finish(atolye.database, identity, 0, 1, 1, note=model_usage.usage_note(True))
        try:
            if arka:
                with model_usage.arka_plan():
                    run()
            else:
                run()
            return True
        except RuntimeError:
            return False

    def arka_kac(self, when, model=LITE, tavan=400):
        n = 0
        while n < tavan and self.cagri(when, arka=True, model=model):
            n += 1
        return n

    def test_olcum_yokken_yarisi_sahibin(self):
        self.limit(100, when=RESET)
        first = self.arka_kac(RESET + timedelta(minutes=5))
        self.assertTrue(40 <= first <= 60, first)
        self.assertTrue(self.cagri(RESET + timedelta(minutes=6)))  # sahip her zaman geçer
        late = self.arka_kac(RESET + timedelta(hours=23))
        self.assertGreater(late, 20)  # günden artan araştırmaya kalır
        self.assertTrue(self.cagri(RESET + timedelta(hours=23, minutes=1)))

    def test_pay_olculen_kullanima_gore_ayarlanir(self):
        for day in range(1, 5):
            for n in range(30):  # sahip her gün yenilenmeden sonraki 10. saatte 30 çağrı harcıyor
                self.assertTrue(self.cagri(RESET - timedelta(days=day) + timedelta(hours=10, minutes=n)))
        self.limit(100, when=RESET)
        morning = self.arka_kac(RESET + timedelta(minutes=5))
        self.assertTrue(50 <= morning <= 70, morning)  # 30 çağrı ve biraz fazlası ayrılır
        self.limit(100, when=RESET)
        after = self.arka_kac(RESET + timedelta(hours=12))
        self.assertGreater(after, morning)  # sahibin saati geçti; dörtte biri beklenmedik gün için durur
        self.limit(100, when=RESET)
        self.assertGreater(self.arka_kac(RESET + timedelta(hours=22, minutes=30)), 85)  # günden artan araştırmaya

    def test_gece_konusan_sahip_cevapsiz_kalmaz(self):
        """Bir hafta: sahip her gece 144 çağrı harcıyor, arka plan sürekli istiyor, sınır 300. İlk günden sonra sahip hiç beklemez."""
        with atolye.database() as db:
            lost = []
            for day in range(7):
                used = refused = 0
                for minute in range(0, 1440, 5):
                    now = RESET + timedelta(days=day, minutes=minute)
                    if 720 <= minute < 1200 and minute % 10 == 0:
                        for _ in range(3):
                            used, refused = (used + 1, refused) if used < 297 else (used, refused + 1)
                            kota_saati.sahip_cagirdi(db, LITE, now)
                    for _ in range(4):
                        used += not kota_saati.arka_plan_beklesin(db, LITE, 297, used, now)
                lost.append(refused)
        self.assertEqual(lost[1:], [0] * 6, lost)
        self.assertLess(lost[0], 10)

    def test_429_gelince_arka_plan_geri_cekilir(self):
        self.limit(1500, when=RESET)
        t = RESET + timedelta(hours=2)
        self.assertTrue(self.cagri(t, arka=True, model=SOHBET))
        self.cagri(t + timedelta(minutes=1), model=SOHBET, red=True)
        self.assertFalse(self.cagri(t + timedelta(minutes=5), arka=True, model=SOHBET))
        self.assertTrue(self.cagri(t + timedelta(minutes=5), arka=True, model=LITE))  # öteki modelin kotası ayrı
        self.assertTrue(self.cagri(t + timedelta(hours=2), arka=True, model=SOHBET))

    def test_modelin_gercek_siniri_ogrenilir(self):
        """Yazılı sınır 1500, model 40'ta duruyor: ertesi gün arka plan 40'ı değil, ondan payı düşülmüşünü kullanır."""
        self.limit(1500, when=RESET - timedelta(days=1))
        t = RESET - timedelta(days=1) + timedelta(hours=3)
        for n in range(40):
            self.assertTrue(self.cagri(t + timedelta(minutes=n), arka=True, model=SOHBET))
        self.cagri(t + timedelta(hours=1), model=SOHBET, red=True)
        used = self.arka_kac(RESET + timedelta(minutes=5), model=SOHBET)
        self.assertTrue(10 <= used <= 25, used)

    def test_beklerken_kayit_ve_hata_birikmez(self):
        self.limit(20, 18, when=RESET + timedelta(minutes=1))
        with atolye.database() as db:
            before = db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0]
        with self.assertRaises(model_usage.KotaPayi) as held:
            with model_usage.arka_plan(), model_usage.reserve(atolye.database, '', '', 'x', LITE, 0, now_iso=(RESET + timedelta(hours=1)).isoformat()):
                pass
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], before)
        self.assertIsNone(atolye.background_failure('Deneme', held.exception))

    def test_ekrana_bakmak_sayaci_erken_sifirlamaz(self):
        """Günlük kota Pasifik gece yarısı yenilenir; UTC'de gün dönünce kullanılan silinmez."""
        self.limit(100, 60, when=datetime(2026, 12, 23, 20, tzinfo=timezone.utc))
        with atolye.database() as db:
            self.assertEqual(orchestra_ops.list_free_limits(db, now_iso='2026-12-24T02:00:00+00:00')[0]['used_units'], 60)
            self.assertEqual(orchestra_ops.list_free_limits(db, now_iso='2026-12-24T09:00:00+00:00')[0]['used_units'], 0)

    def test_hangi_isci_arka_plan(self):
        for worker, held in ((atolye.research_worker, True), (atolye.reporting_worker, True), (atolye.finance_worker, False),
                             (atolye.backup_worker, True), (atolye.personal_worker, False), (atolye.worker, False)):
            self.assertEqual(hasattr(worker, '__wrapped__'), held, worker.__name__)

    def test_kendi_freni_de_kota_demektir(self):
        self.assertEqual(modelsiz.kapali(RuntimeError('Kota ücretsiz sınırının %99 tavanına (19/20) ulaşıldı; ücretliye taşmadan durduruldu.')), 'kota')


if __name__ == '__main__':
    unittest.main()
