"""A4: araştırma isteği iştir, on odayı taramaya çıkarmaz; "tarafından" tarama sayılmaz. Hepsi sohbetten."""
import unittest

from deneme_duzeni import Atolye


class Arastirma(unittest.TestCase):
    def tarama(self, a):
        return a.oku("SELECT COUNT(*) FROM character_radar_log WHERE source_kind='chat_command'")[0][0]

    def test_sohbet_ve_is_taramaya_cikmaz(self):
        with Atolye() as a:
            for message in ('babam tarafından anlatılan bir hikâye var', 'saçımı taradım, çıkıyorum',
                            'dün radarda ceza yedim, hemen ödedim'):
                with self.subTest(message):
                    reply = a.soyle(message)['reply']
                    print(f'> {message}\n  < {reply[:160]}')
                    self.assertNotIn('Tamam (Meczup)', reply)
                    self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 0)
            for number, message in enumerate((
                    'matematik öğretmenliği hakkında araştırma yap', 'müzik tarihi hakkında hemen araştırma yap',
                    'Kitapçıların şikâyetlerini tara, bir yayınevine teklif mektubu yaz'), 1):
                with self.subTest(message):
                    reply = a.soyle(message)
                    print(f'> {message}\n  < {reply["reply"][:160]}')
                    self.assertTrue(a.bekle(lambda n=number: a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0] == n),
                                    reply)
            # Araştırmanın sonucu sohbete gelir. (Üçüncüsü ücretsiz anahtarla durur: A9, adında "kitap" geçiyor.)
            self.assertTrue(a.bekle(lambda: a.oku('SELECT COUNT(*) FROM chain_results')[0][0] >= 2, 90))
            self.assertEqual(self.tarama(a), 0)

    def test_oda_taramasi_yalniz_acik_istekle_ve_o_oda(self):
        with Atolye() as a:
            reply = a.soyle('Finans odası şimdi tarasın')['reply']
            print(f'> Finans odası şimdi tarasın\n  < {reply[:160]}')
            self.assertIn('Tamam (Meczup)', reply)
            self.assertIn('Finans', reply)
            self.assertNotIn('Yazı Atölyesi', reply)
            reply = a.soyle('bütün odalar şimdi tarasın')['reply']  # 16 Aralık: taramayı tek oda yapar
            print(f'> bütün odalar şimdi tarasın\n  < {reply[:160]}')
            self.assertIn('Araştırmacı', reply)
            self.assertNotIn('Yazı Atölyesi', reply)


if __name__ == '__main__':
    unittest.main()
