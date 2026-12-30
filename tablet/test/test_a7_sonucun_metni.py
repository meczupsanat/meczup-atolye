"""A7: Meczup getirdiği sonucun metnini bilir; "göster" deyince metni kayıttan, modelsiz getirir. Kitap koruması olan
eserin metni ücretsiz modele gitmez. Hepsi sohbetten."""
import unittest

from deneme_duzeni import Atolye

FIRST = 'İnsan bir konuyu ele alırken'  # taklit modelin yazdığı teslimin cümlesi


class SonucunMetni(unittest.TestCase):
    def soyle(self, a, message):
        """(cevap, bu sözle modele giden sohbet istemleri)"""
        before = len(a.istemler('"yeni_mesaj"'))  # son okuma da "Sen Meczup'sun" diye başlar; o sohbet değildir
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, message)
        prompts = a.istemler('"yeni_mesaj"')[before:]
        print(f'> {message}\n  < {reply["reply"][:160]!r} | sohbet çağrısı {len(prompts)}')
        return reply['reply'], prompts

    def test_bilir_ve_modelsiz_gosterir(self):
        with Atolye() as a:
            self.assertTrue(a.ver('Sokak kedileri üzerine kısa bir yazı yaz')[2])
            _, prompts = self.soyle(a, 'ikinci paragraf ne demek?')
            self.assertTrue(prompts and FIRST in prompts[0], 'metin istemde yok')
            reply, prompts = self.soyle(a, 'yazıyı buraya getir bakalım')
            self.assertIn(FIRST, reply)
            self.assertIn('Sokak kedileri', reply)
            self.assertEqual(prompts, [])
            self.soyle(a, 'teşekkürler')
            self.assertTrue(a.ver('taş ocakları üzerine kısa bir yazı yaz')[2])
            self.soyle(a, 'teşekkürler')
            a.gun_gecsin(2)
            reply, prompts = self.soyle(a, 'geçen günkü sokak kedileri yazısının son hâlini göster')
            self.assertIn("'Sokak kedileri üzerine kısa bir yazı yaz' talimatı", reply)
            self.assertEqual(prompts, [])
            # Gösterilen iş sohbetin konusudur: "bunu" o eserdir.
            self.assertIn('Sokak kedileri', a.ver('bunu İngilizceye çevir')[0]['reply'])
            self.soyle(a, 'teşekkürler')
            _, prompts = self.soyle(a, 'kedi yazısında ne anlatmıştın?')
            self.assertTrue(prompts and "'Sokak kedileri üzerine kısa bir yazı yaz' talimatı" in prompts[0])
            _, prompts = self.soyle(a, 'merhaba')
            self.assertNotIn(FIRST, prompts[0])
            # İlgisiz sohbette metin gitmez: kota boşa yanmaz.
            a.gun_gecsin(2)
            _, prompts = self.soyle(a, 'bugün kendimi yorgun hissediyorum, biraz konuşalım')
            self.assertNotIn(FIRST, prompts[0])

    def test_korunan_eserin_metni_ucretsiz_modele_gitmez(self):
        with Atolye() as a:
            self.assertTrue(a.ver('taş ocakları üzerine kısa bir yazı yaz')[2])
            # Sahip esere korumayı kendisi koyar (Ayarlar'daki aynı işlem).
            run_work = a.oku("SELECT id FROM works WHERE title LIKE 'Taş%'")[0][0]
            saved = a.api('/api/otonomi-kurallari', {'action': 'work_permission', 'work': run_work,
                                                 'sealed_book_shield': True, 'allow_full_text_ai': False})
            self.assertNotIn('hata', saved, saved)
            _, prompts = self.soyle(a, 'taş ocakları yazısında ne anlatmıştın?')
            self.assertNotIn(FIRST, prompts[0])
            self.assertIn('Bu eserin metni korunuyor', prompts[0])  # Meczup uydurmasın, nedenini bilsin
            reply, prompts = self.soyle(a, 'taş ocakları yazısını göster')
            self.assertIn(FIRST, reply)  # sahibe gösterilir, modele gitmez
            self.assertEqual(prompts, [])
            _, prompts = self.soyle(a, 'peki sence nasıl olmuş?')
            self.assertNotIn(FIRST, prompts[0], 'gösterilen metin sohbet geçmişiyle modele gitti')


if __name__ == '__main__':
    unittest.main()
