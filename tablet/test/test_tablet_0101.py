"""1 Ocak 2027, 15:16–15:18 tablet görüntüleri (ADR-077): iş yanlış esere bağlandı, kota haberine ilgisiz kayıt doldu, soru ders sayıldı."""
import sqlite3
import unittest

import bilgi_kasasi
import defterler
import meczup_routing
import oda_verisi
from deneme_duzeni import Atolye

IS = 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını Yazı Atölyesi ve Sosyal Medya odalarına ver'
ISLER = 'SELECT w.title FROM hierarchy_chains c JOIN works w ON w.id=c.work ORDER BY c.created'


class Eser(unittest.TestCase):
    def test_soylenen_ad_eserin_adidir(self):
        for soz, ad in ((IS, 'Merhaba'), ('“Kuzey Işığı” eseri için afiş çiz', 'Kuzey Işığı'), ('Sanat eseri için bir rehber yaz', ''),
                        ('Mimar Sinan’ın eseri için yazı yaz', ''), ('bu eseri için bir şey yaz', ''), ('Kuş evleri üzerine yaz', '')):
            self.assertEqual(meczup_routing.soylenen_ad(soz), ad, soz)

    def test_uzun_ad_kelimenin_ortasindan_kesilmez(self):
        uzun = 'Sonbaharda göçmen kuşların konakladığı sulak alanlardaki gözlemcilerin anlattıkları üzerine yazı hazırla'
        self.assertIn(meczup_routing.new_work_title(uzun).split()[-1], uzun.split())

    def dene(self, kapali, hedef='Merhaba'):
        with Atolye() as a:
            a.eser('TMO Önü Eylem Analizi')
            a.soyle('TMO Önü Eylem Analizi için ne düşünüyorsun?')
            if kapali:
                a.gemini.status = lambda p: 429
            else:
                a.gemini.anlar = False
                a.gemini.sohbet = lambda p: f'Başlattım.\\n⟦yap|iş|{hedef}|Yeni yıl için iki kısa paylaşım metni yaz⟧'
            a.soyle(IS)
            return [r[0] for r in a.bekle(lambda: a.oku(ISLER), 40)], a.oku('SELECT contract FROM personal_runs')

    def test_model_bagliyken_konusulan_baska_esere_baglanmaz(self):
        self.assertEqual(self.dene(False)[0], ['Merhaba'])
        self.assertNotIn('TMO', self.dene(False, 'yeni')[0][0])

    def test_kota_doluyken_de_soylenen_adla_acilir(self):
        isler, satir = self.dene(True)
        self.assertEqual(isler, ['Merhaba'])
        self.assertIn('Ücretsiz kota doluydu · senin yolunla başlattım', str(satir))


class AraHaber(unittest.TestCase):
    def test_eser_ve_oda_adi_konu_degildir(self):
        self.assertEqual(bilgi_kasasi.konu_kelimeleri(IS, 'Merhaba'), [])  # "Merhaba" filmi, "Sosyal Medya" maddesi aranmaz
        self.assertEqual(bilgi_kasasi.konu_kelimeleri('Antropoloji üzerine kısa bir yazı yaz'), ['Antropoloji'])

    def test_isle_ilgisiz_liste_gelmez(self):
        with Atolye(sosyal=True) as a:
            a.hesap('x')
            a.gemini.status = lambda p: 429
            a.soyle(IS)
            work = a.bekle(lambda: a.oku('SELECT work FROM hierarchy_chains'), 40)[0][0]
            db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
            db.row_factory = sqlite3.Row
            self.addCleanup(db.close)
            self.assertTrue(oda_verisi.bolumler(db, 'social', work).get('Bağlı hesaplar'))
            self.assertNotIn('Bağlı hesaplar', oda_verisi.elindeki(db, 'social', 'Sosyal Medya Koordinatörü', work, IS))


class Ders(unittest.TestCase):
    def test_soru_ders_degildir(self):
        self.assertEqual(defterler.dersler('Konunun deprem olduğuna emin misin ?'), [])
        self.assertEqual(defterler.dersler('Emoji kullanma. Neden böyle yazdın? Sade yaz'), ['Emoji kullanma', 'Sade yaz'])
        self.assertEqual(len(defterler.dersler('daha kısa yazar mısın?')), 1)
        self.assertEqual(len(defterler.dersler('biraz daha kısa olabilir mi?')), 1)


if __name__ == '__main__':
    unittest.main()
