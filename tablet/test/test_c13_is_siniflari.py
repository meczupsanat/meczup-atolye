"""C13: iş sınıfı kelimenin ilk harflerine değil kendisine bakar. İşler sohbetten verilir ve onaylanır; sınıfı Atölye kendisi kurar."""
import unittest

import is_siniflari
from deneme_duzeni import Atolye


def es(a, b):
    """İki talimatın ortak sınıf sözü var mı?"""
    return any(is_siniflari._es(x, y) for x in is_siniflari.kelimeler(a) for y in is_siniflari.kelimeler(b))


class Siniflar(unittest.TestCase):
    def is_ver(self, a, said):
        if not a.ver(said, 20)[2]:  # konusu öncekiyle örtüşünce Meczup "yeni bir iş mi?" diye sorar
            self.assertTrue(a.ver('yeni bir iş')[2], said)
        a.soyle('teşekkürler')

    def test_ilk_harfleri_tutan_isler_ayni_sinif_sayilmaz(self):
        with Atolye() as a:
            for said in ('Gelen postaları özetle', 'Kandil geleneği üzerine kısa bir yazı yaz', 'Gelenbevi semti üzerine kısa bir yazı yaz',
                         'Zeytinyağı fiyatlarını araştır', 'Zeytinyağı markası için slogan yaz', 'Zeytinyağının faydaları üzerine yazı yaz'):
                self.is_ver(a, said)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM is_siniflari"), 90))
            rows = a.oku('SELECT s.ad,w.title FROM is_siniflari s JOIN is_sinifi_uyeleri u ON u.sinif=s.id JOIN works w ON w.id=u.work')
            print('---', *rows, sep='\n    ')
            self.assertEqual({r[0] for r in rows}, {'Zeytinyağı işleri'})
            self.assertEqual(len(rows), 3)
            self.is_ver(a, 'Kooperatif için zeytinyağından yapılan sabun listesi hazırla')  # sıradaki iş kendiliğinden katılır
            self.assertEqual(a.oku('SELECT COUNT(*) FROM is_sinifi_uyeleri'), [(4,)])

    def test_zor_sozler(self):
        for one, two in (('gelen postaları özetle', 'kandil geleneği üzerine yazı yaz'), ('karanfil bakımı için yazı yaz', 'karantina kuralları için yazı yaz'),
                         ('pazar esnafı için liste yaz', 'pazarlama eğitimi için liste yaz'), ('zeytin hasadı üzerine yazı yaz', 'zeytinyağı üretimi üzerine yazı yaz'),
                         ('kitap fuarı için davetiye yaz', 'kitabe okuma üzerine yazı yaz'), ('balık pazarı üzerine yazı yaz', 'balıkçı kahvesi üzerine yazı yaz'),
                         ('altı kişilik yemek için liste yaz', 'altın fiyatlarını araştır'), ('kaldırım taşları üzerine yazı yaz', 'kaldıraç oranını araştır'), ('gelen faturaları özetle', 'gelen mesajları özetle')):
            self.assertFalse(es(one, two), (one, two))
        for one, two in (('kitap fuarı için davetiye yaz', 'kitabın fuar takvimini çıkar'), ('zeytinyağı fiyatını araştır', 'zeytinyağına etiket yaz'),
                         ('geleneklerimiz üzerine yazı yaz', 'kandil geleneği üzerine yazı yaz'), ('aylık rapor hazırla', 'satış raporunu yaz'),
                         ('zeytinyagi markasini arastir', 'zeytinyağının faydalarını araştır'), ('fuar bülteni yaz', 'haftalık bültenleri hazırla'),
                         ('köpek maması siparişi için mesaj yaz', 'köpeğin aşı takvimini hazırla')):
            self.assertTrue(es(one, two), (one, two, is_siniflari.kelimeler(one), is_siniflari.kelimeler(two)))


if __name__ == '__main__':
    unittest.main()
