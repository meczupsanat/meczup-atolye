"""A10: karar ve kayıt, sahibin adını söylediği esere yazılır; adı az çok söylense de bulunur, emin değilse sorulur.
Hepsi sohbetten. Gizli kayıt satırını taklit model koyar (gerçekte Gemini koyar)."""
import sys
import unittest
from unittest.mock import patch

from deneme_duzeni import SERVER, Atolye

sys.path.insert(0, str(SERVER))
import paylasim


class DogruEser(unittest.TestCase):
    def is_ver(self, a, *sozler):
        for soz in sozler:
            reply, _, geldi = a.ver(soz, 8)
            if not geldi and reply['reply'].rstrip().endswith('?'):  # "bu iş için mi, yeni bir iş mi?"
                geldi = a.ver('yeni bir iş')[2]
            self.assertTrue(geldi or a.bekle(lambda: a.sonuc_sayisi() > 0, 60), soz)
            a.soyle('teşekkürler')

    def soyle(self, a, message, cevap=None):
        a.gemini.sohbet = (lambda _: cevap) if cevap else None
        reply = a.soyle(message)
        self.assertNotIn('hata', reply, message)
        print(f'> {message}\n  < {reply["reply"][:230]!r}')
        return reply['reply']

    def kararlar(self, a):
        """{karar metninin başı: eserin adı}"""
        return {t: w for t, w in a.oku("SELECT d.note,w.title FROM memory_decisions d JOIN works w ON w.id=d.scope_key "
                                       "WHERE d.scope_kind='work' AND d.state='active'")}

    def nerede(self, a, parca):
        return next((w for t, w in self.kararlar(a).items() if parca in t), None)

    def test_adi_soylenen_esere_yazilir(self):
        with Atolye() as a:
            self.is_ver(a, 'sokak kedileri üzerine kısa bir yazı yaz', 'haftalık bülten için giriş metni yaz')
            self.soyle(a, 'Karar: Sokak kedileri eserinde yazılar en çok iki paragraf olsun')
            self.assertIn('Sokak kedileri', self.nerede(a, 'iki paragraf') or 'yok')
            self.soyle(a, 'Karar: “Sokak kedileri üzerine kısa bir yazı” eserinde başlık kısa olsun')
            self.assertIn('Sokak kedileri', self.nerede(a, 'başlık kısa') or 'yok')
            self.soyle(a, 'Karar: kedi yazısında argo olmasın')
            self.assertIn('Sokak kedileri', self.nerede(a, 'argo') or 'yok')
            # Meczup'un anladığı yol: model adı nasıl yazarsa yazsın, sahibin söylediği eser geçerli.
            self.soyle(a, 'Kedi yazısında hep geniş zaman kullanılsın',
                       'Olur. ⟦kaydet|karar|kedi yazısı|hep geniş zaman kullanılsın⟧')
            self.assertIn('Sokak kedileri', self.nerede(a, 'geniş zaman') or 'yok')
            self.soyle(a, 'Kedi yazısında tarih verilmesin', 'Olur. ⟦kaydet|karar|Haftalık bülten için giriş metni|tarih verilmesin⟧')
            self.assertIn('Sokak kedileri', self.nerede(a, 'tarih verilmesin') or 'yok')
            # Ad söylenmezse konuşulan eser.
            self.soyle(a, 'Karar: cümleler kısa olsun')
            self.assertTrue(self.nerede(a, 'cümleler kısa'))

    def test_ilgisiz_kayit_eldeki_esere_yapismaz(self):
        with Atolye() as a:
            self.is_ver(a, 'sokak kedileri üzerine kısa bir yazı yaz', 'haftalık bülten için giriş metni yaz')
            tag = 'Not ettim. ⟦kaydet|ödeme||Tahsilat; Deniz Otel; 5000 TL; 2027-02-01⟧'
            reply = self.soyle(a, 'Deniz Otel bize 5.000 TL ödeyecek, 1 Şubat’ta', tag)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM work_payments')[0][0], 0, 'ilgisiz esere yazıldı')
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.soyle(a, 'kedi yazısına')
            self.assertEqual(a.oku('SELECT w.title FROM work_payments p JOIN works w ON w.id=p.work'),
                             [('Sokak kedileri üzerine kısa bir yazı',)])
            # Adının bir sözcüğü karşı tarafın adında geçen eser de ilgili sayılmaz; "bu iş için" denirse sayılır.
            self.is_ver(a, 'deniz feneri üzerine kısa bir yazı yaz')
            self.soyle(a, 'Deniz Otel bize 5.000 TL ödeyecek, 1 Şubat’ta', tag)
            self.assertEqual(a.oku('SELECT COUNT(*) FROM work_payments')[0][0], 1)
            self.soyle(a, 'hayır')
            self.soyle(a, 'Bu iş için Deniz Otel bize 7.000 TL ödeyecek', tag.replace('5000', '7000'))
            self.assertEqual(a.oku('SELECT COUNT(*) FROM work_payments')[0][0], 2)

    def test_iki_esere_uyan_ad_sorulur(self):
        with Atolye() as a:
            self.is_ver(a, 'sokak kedileri üzerine kısa bir yazı yaz', 'kedi maması üzerine kısa bir yazı yaz',
                        'taş ocakları üzerine kısa bir yazı yaz')
            reply = self.soyle(a, 'Karar: kedi yazısında argo olmasın')
            self.assertIsNone(self.nerede(a, 'argo'))
            self.assertIn('Sokak kedileri', reply)
            self.assertIn('Kedi maması', reply)
            self.soyle(a, 'mama olan')
            self.assertIn('maması', self.nerede(a, 'argo') or 'yok')
            reply = self.soyle(a, 'Karar: balina yazısında rakam olmasın')  # öyle bir eser yok
            self.assertIsNone(self.nerede(a, 'rakam'))
            self.assertTrue(reply.rstrip().endswith('?'), reply)
            self.soyle(a, 'taş ocakları yazısını İngilizceye çevir')  # soruya cevap değil, yeni emir
            self.assertIsNone(self.nerede(a, 'rakam'))

    def test_paylasilan_dosya_adi_baska_eseri_soyluyorsa_sorulur(self):
        works = [{'id': 'k', 'title': 'Sokak kedileri üzerine kısa bir yazı'}, {'id': 'b', 'title': 'Haftalık bülten'}]
        with patch.object(paylasim.meczup_routing, 'works_for', return_value=works), \
                patch.object(paylasim.meczup_ihtiyac, 'waiting', return_value=[]):
            for son, ad, beklenen in (('b', 'IMG_2041.jpg', 'b'), ('b', 'sokak-kedileri-kapak.jpg', ''), ('', 'kedi_foto.png', 'k'),
                                      ('k', 'kedi_foto.png', 'k'), ('', 'IMG_2041.jpg', ''), ('', 'bulten 12.pdf', 'b')):
                with patch.object(paylasim.meczup_routing, 'conversation_work', return_value={'work': son} if son else None):
                    self.assertEqual(paylasim.choose_work(None, ad), beklenen, (son, ad))


if __name__ == '__main__':
    unittest.main()
