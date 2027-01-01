"""A5: yeni konu yeni eser açar; süren işe söylenen söz o eserde kalır; şüphedeyse Meczup sorar. Hepsi sohbetten."""
import sqlite3
import sys
import unittest

from deneme_duzeni import SERVER, Atolye, Ekran

sys.path.insert(0, str(SERVER))
import meczup_routing

ILGISIZ = (
    'iklim değişikliği üzerine kısa bir yazı yaz', 'pencere önü çiçekleri hakkında yazı yaz', 'düğün konuşması yaz',
    'komşuma doğum günü mesajı yaz', 'kiracıya ihtarname taslağı yaz', 'lokum kutusu için etiket metni hazırla',
    'kahve dükkânı için afiş tasarla', 'annem için anma yazısı yaz', 'Büyükçekmece sahilini araştır',
    'elektrik faturası neden yüksek araştır', 'ay tutulması için gönderi hazırla', 'aşk üzerine şiir yaz',
    'göç üzerine deneme yaz', 'çay kültürü üzerine yazı yaz', 'bu hafta hava nasıl olacak araştır',
    'bu yılın en iyi kitaplarını listele', 'yeni başlayanlar için satranç rehberi yaz', 'ekmek tarifi hazırla',
    'yurt dışı kargo fiyatlarını karşılaştır', 'sonuç odaklı toplantı nasıl yapılır yaz',
    'Japonya’ya lokum ihracatı için e-posta yaz', 'spor salonu için tanıtım metni yaz', 'su tasarrufu üzerine yazı yaz',
    'kapı zili tamiri için adımları yaz', 'onun için bir veda mektubu yaz',
)
AYNI_ESER = (
    'bunu İngilizceye çevir', 'bu yazı için bir kapak tasarla', 'devam et', 'kapağını hazırla', 'kapak hazırla',
    'arı kovanı için afiş tasarla', 'kovanların kış bakımını da yaz', 'yazının başlığını değiştir',
    'Instagram için kısa bir özet hazırla', 'bunun için üç başlık yaz',
)

ORTUSEN = ('Zeytinyağından sabun yapımını anlatan bir yazı yaz', 'Zeytinyağının tarihini anlatan belgesel metni yaz', 'Zeytinyağı sabunu tarifi veren bir yazı yaz',
           'Zeytinyağı ihracatını inceleyen bir rapor hazırla', 'İtalya’da zeytinyağı müzelerini gezen bir ailenin öyküsünü yaz', 'cam şişe dönüşümünü anlatan bir yazı yaz')
ETIKETIN = ('Zeytinyağı etiketini mavi yap', 'şişenin arka etiketini de tasarla', 'etikete altın yaldız ekle', 'zeytinyağı şişesine kutu tasarla',
            'zeytinyağı etiketini anlatan bir tanıtım metni yaz', 'bu etiketi anlatan bir yazı yaz')


class YeniKonu(unittest.TestCase):
    def ver(self, a, message):
        self.assertTrue(a.ver(message)[2], message + ': sonuç gelmedi')

    def test_ari_kovanindan_sonra_yirmi_bes_emir(self):
        with Atolye() as a:
            self.ver(a, 'arı kovanı bakımı üzerine kısa bir yazı yaz')
            a.soyle('teşekkürler')
            db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            work = db.execute('SELECT id FROM works').fetchone()[0]
            glued, asked, lost = [], [], []
            for message in ILGISIZ:  # karar yalnız okunur: hepsi arı kovanından hemen sonra söylenmiş gibi
                bind = meczup_routing.chat_binding(db, message=message)
                (glued if bind['context_work'] else asked if bind.get('unclear') else []).append(message)
            for message in AYNI_ESER:
                bind = meczup_routing.chat_binding(db, message=message)
                if bind['context_work'] != work:
                    lost.append(message)
            print(f'yanlış esere giden {len(glued)}/25 {glued}\nsorulan {asked}\neserinden kopan {lost}')
            self.assertEqual(glued, [])
            self.assertLessEqual(len(asked), 2, asked)
            self.assertEqual(lost, [])

    def test_konusu_ortusen_yeni_yazi_sormadan_baglanmaz(self):
        """Eserle tek ortak sözü olan yeni yazı: Meczup "yeni bir iş mi?" diye sorar. İşin kendisine söylenen söz sorulmaz."""
        with Atolye(kural=True) as a:
            self.ver(a, 'Zeytinyağı şişesi için yağlı boya etiket kapağı tasarla')
            a.soyle('teşekkürler')
            db = sqlite3.connect((a.data / 'atolye.sqlite3').as_uri() + '?mode=ro', uri=True)
            self.addCleanup(db.close)
            db.row_factory = sqlite3.Row
            binds = {m: meczup_routing.chat_binding(db, message=m) for m in ORTUSEN + ETIKETIN}
            self.assertEqual([m for m in ORTUSEN if binds[m]['context_work']], [])
            self.assertEqual([m for m in ETIKETIN if not binds[m]['context_work']], [])
            reply = a.soyle(ORTUSEN[0])['reply']
            print(f'> {ORTUSEN[0]}\n  < {reply}')
            self.assertIn('yeni bir iş', reply)
            self.assertTrue(a.ver('yeni bir iş')[2])
            self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 2)

    def test_ard_arda_verilen_isler_kendi_eserinde(self):
        orders = ('göç üzerine deneme yaz', 'kahve dükkânı için afiş tasarla', 'su tasarrufu üzerine yazı yaz',
                  'düğün konuşması yaz', 'bu hafta hava nasıl olacak araştır', 'bu dönemin gelir gider özetini çıkar')
        with Atolye() as a, Ekran(a):  # afişi Ressam ekranda çizer
            self.ver(a, 'arı kovanı bakımı üzerine kısa bir yazı yaz')
            for message in orders:
                self.ver(a, message)
            titles = [t for t, in a.oku('SELECT title FROM works ORDER BY created')]
            print(titles)
            self.assertEqual(len(titles), 1 + len(orders))

    def test_emin_degilse_sorar_ve_ogrenir(self):
        with Atolye(kural=True) as a, Ekran(a):  # afişi Ressam ekranda çizer
            self.ver(a, 'arı kovanı bakımı üzerine kısa bir yazı yaz')
            reply = a.soyle('konser afişi hazırla')['reply']
            print('> konser afişi hazırla\n  <', reply)
            self.assertTrue('Arı kovanı' in reply and 'yeni bir iş' in reply, reply)
            self.assertTrue(a.ver('yeni')[2], 'iş başlamadı')
            self.assertEqual([t for t, in a.oku('SELECT title FROM works ORDER BY created')],
                             ['Arı kovanı bakımı üzerine kısa bir yazı', 'Konser afişi'])
            reply = a.soyle('lokum etiketi hazırla')['reply']
            self.assertIn('yeni bir iş', reply)
            self.assertTrue(a.ver('evet')[2], 'iş başlamadı')  # süren eserin işi
            self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 2)
            self.assertNotIn('yoksa', a.soyle('lokum etiketi hazırla')['reply'])  # öğrendi, bir daha sormaz


if __name__ == '__main__':
    unittest.main()
