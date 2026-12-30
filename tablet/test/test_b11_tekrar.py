"""B11: aynı bilgi için ikinci kez model harcanmaz. Aynı iş yeniden istenince eldeki gelir, "yenisini hazırlayayım mı?"
diye sorulur; aynı soruya aynı cevap modelsiz gelir; işlerin durumu kayıttan söylenir. Hepsi sohbetten."""
import unittest

import atolye
import meczup_intent
import tekrar
import test_workflow_operations as fixtures
from deneme_duzeni import Atolye

IS = 'Kuş evleri üzerine kısa bir yazı yaz'


class Tekrar(unittest.TestCase):
    def soyle(self, a, message):
        n = len(a.istemler('"yeni_mesaj"'))
        reply = a.soyle(message).get('reply', '')
        calls = len(a.istemler('"yeni_mesaj"')) - n
        print(f'> {message}\n  < {reply[:260]!r} · model çağrısı {calls}')
        return reply, calls

    def zincir(self, a):
        return a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0]

    def test_ayni_is_ikinci_kez_istenince_eldeki_gelir(self):
        with Atolye() as a:
            self.assertTrue(a.ver(IS)[2])
            a.soyle('teşekkürler')
            a.gun_gecsin(3)
            reply, calls = self.soyle(a, 'kuş evleri üzerine kısa bir yazı yaz lütfen')
            self.assertEqual((calls, self.zincir(a)), (0, 1), 'iş baştan yapıldı')
            self.assertIn('yapmıştım', reply)
            self.assertIn('İnsan bir konuyu ele alırken', reply)
            self.assertTrue(reply.endswith('Yenisini hazırlayayım mı?'), reply)
            # Gösterilen yazıya söylenen söz ona gider.
            self.assertIn('Kuş evleri', self.soyle(a, 'düzelt, daha sade olsun')[0])
            self.assertTrue(a.bekle(lambda: a.oku('SELECT revision_round,state FROM hierarchy_chains') == [(2, 'awaiting_owner_approval')]))
            self.assertEqual(self.soyle(a, IS)[1], 0)
            self.assertEqual(self.soyle(a, 'yenisini istemiyorum')[0], 'Tamam, eldeki kalsın.')
            self.assertEqual(self.soyle(a, IS)[1], 0)
            n = a.sonuc_sayisi()
            self.assertIn('başl', self.soyle(a, 'yenisini hazırla')[0])
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() > n, 60), 'yenisi yapılmadı')
            self.assertEqual(self.zincir(a), 2)
            # Benzer ama aynı olmayan iş yeni iştir.
            self.assertTrue(a.ver('Leylek göçü üzerine kısa bir yazı yaz')[2])
            self.assertEqual(self.zincir(a), 3)

    def test_acik_soru_yeni_is_emrini_yutmaz(self):
        """Uzun sohbette çıktı: "gönderinin bağlantısını yazar mısın?" sorusu beklerken verilen iş cevap sanılıyordu."""
        with Atolye() as a:
            self.assertTrue(a.ver(IS)[2])
            a.soyle('paylaş')
            a.soyle('evet')  # B7: X'in metni önce gösterilir
            # Soru, açık ekranın yoklamasıyla düşer; ekransız denemede yoklamayı deneme yapar (yoksa finans saatine kalıyordu).
            self.assertTrue(a.bekle(lambda: a.api('/api/bugun') and a.oku("SELECT 1 FROM meczup_conversation WHERE answer LIKE '%bağlantısını yazarsan%'"), 60))
            self.assertTrue(a.ver('Taş ocakları üzerine kısa bir yazı yaz')[2])

    def test_suren_is_ikinci_kez_acilmaz(self):
        with Atolye() as a:
            a.gemini.delay = lambda p: 4 if 'ajanısın' in p[:200] else 0
            self.soyle(a, IS)
            reply = self.soyle(a, IS)[0]
            self.assertIn('zaten aldım', reply)
            a.gemini.delay = None
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() >= 1, 60))
            self.assertEqual(self.zincir(a), 1)

    def test_ayni_soru_modele_bir_kez_gider(self):
        with Atolye() as a:
            a.gemini.sohbet = lambda said: 'Karanlığı gösterip yolu saklamayan ışıktır; bana göre asıl işi beklemektir.' if 'fener' in said else ''
            first, calls = self.soyle(a, 'Deniz feneri ne işe yarar?')
            self.assertEqual(calls, 1)
            for said in ('deniz feneri ne işe yarar', 'Peki deniz feneri ne işe yarar?'):
                again, calls = self.soyle(a, said)
                self.assertEqual(calls, 0, said)
                self.assertIn(first, again)
            self.assertEqual(self.soyle(a, 'yeniden düşün, deniz feneri ne işe yarar?')[1], 1)
            for said in ('bugün nasılsın?', 'bugün nasılsın?'):
                self.assertEqual(self.soyle(a, said)[1], 1, said)  # zamana bağlı: her seferinde yeniden
            for _ in range(2):  # kayda bağlı: her seferinde kayıttan, modele gitmeden (ADR-047)
                reply, calls = self.soyle(a, 'bu ay ne kadar harcadık?')
                self.assertEqual((calls, 'Muhasebe kaydı' in reply), (0, True), reply)

    def test_islerin_durumu_kayittan_soylenir(self):
        with Atolye() as a:
            self.assertEqual(self.soyle(a, 'bekleyen işim var mı?'), ('Bekleyen ya da süren iş yok.', 0))
            self.assertTrue(a.ver(IS)[2])
            a.gemini.delay = lambda p: 5 if 'ajanısın' in p[:200] else 0
            a.soyle('Taş ocakları üzerine kısa bir yazı yaz')
            a.bekle(lambda: self.zincir(a) == 2, 20)
            reply, calls = self.soyle(a, 'Bekleyen işlerim neler?')
            self.assertEqual(calls, 0)
            self.assertIn('Kuş evleri', reply.split('Süren')[0])
            self.assertIn('Taş ocakları', reply.split('Süren')[1])


class Sozler(unittest.TestCase):
    """Zor sözler: hangisi durum sorusudur, hangisi değildir."""

    def test_durum_sorusu(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        with atolye.database() as db:
            for said in ('bekleyen işim var mı?', 'Bekleyen işlerim neler', 'hangi işler sürüyor, süren işleri göster', 'işler ne durumda?',
                         'benden ne bekliyorsun', 'neler üzerinde çalışıyorsun', 'açık iş var mı', 'yarım kalan işler neler'):
                self.assertIsNotNone(tekrar.durum(db, said), said)
            for said in ('iş hayatı nasıl gidiyor sence', 'bekleyen misafirler var mı', 'yarın işe gidiyorum', 'bekleyen işler üzerine bir yazı yaz',
                         'işim çok, yoruldum', 'açık renk olsun', 'kardeşimin işi ne oldu', 'ne iş yapar bu adam?'):
                self.assertIsNone(tekrar.durum(db, said), said)


if __name__ == '__main__':
    unittest.main()
