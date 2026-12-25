"""B5 (ADR-030; GEL-027 4.4): hafıza sarayı Meczup sohbetinde de çalışır. Eskiden söylenen söz ve bilgi kasasındaki bilgi
sorulunca Meczup'un önüne gelir; korunan metin gelmez. Hepsi sohbetten."""
import json
import unittest

from deneme_duzeni import Atolye

GUNLUK = ('bugün hava çok güzel', 'sahilde biraz yürüdüm', 'akşama mercimek çorbası var', 'pencereyi açık unuttum',
          'martılar yine çok gürültücü', 'eski fotoğraflara baktım', 'komşu kapıyı çaldı', 'çayı demledim')
DIZELER = ('Kırık bir saatin içinde büyüdü akşam\nTaşlara yaslanıp sustu eski deniz\nBir avuç kül kaldı adımdan geriye\n'
           'Yürüdüm, gölgem benden önce vardı eve')


def onu(a, said):
    """Bu söz söylenince modele giden istemin verisi; Meczup modele gitmeden kendisi cevapladıysa (ADR-047) o cevap."""
    reply = a.soyle(said)['reply']
    found = a.istemler('"yeni_mesaj":' + json.dumps(said, ensure_ascii=False))
    return found[-1] if found else reply


class Konusma(unittest.TestCase):
    def test_sekiz_mesaj_once_soylenen_isim_unutulmaz(self):
        with Atolye() as a:
            a.soyle('Yeğenimin adı Deniz, İzmir’de oturuyor')
            for said in GUNLUK:
                a.soyle(said)
            for said in ('yeğenimin adı neydi?', 'ona doğum gününde ne alsam?'):
                self.assertIn('Yeğenimin adı Deniz', onu(a, said), said)

    def test_haftalar_once_soylenen_de_bulunur(self):
        with Atolye() as a:
            a.soyle('Yeğenimin adı Deniz, İzmir’de oturuyor')
            a.gemini.sohbet = lambda said: 'Teknenin adı ne olsun istersin?' if 'tekne' in said else ''
            a.soyle('dedemden kalma bir tekneyi onarıyorum')
            a.soyle('Poyraz')
            a.gemini.sohbet = None
            a.gun_gecsin(40)
            for n in range(5):
                for said in GUNLUK:
                    a.soyle(f'{said} {n}')
            prompt = onu(a, 'yeğenim nerede oturuyordu?')
            self.assertIn('Yeğenimin adı Deniz, İzmir', prompt)
            self.assertIn('Poyraz', onu(a, 'teknenin adını hatırlıyor musun?'))  # cevap, sorunun ardındaki tek kelimeydi
            self.assertNotIn('Yeğenimin adı', onu(a, 'günaydın'))  # selama eski konuşma taşınmaz
            self.assertLess(len(prompt.encode()), 60_000)


class Kasa(unittest.TestCase):
    def test_kasadaki_bilgi_sohbete_gelir_korunan_metin_gelmez(self):
        with Atolye() as a:
            work = a.eser('Kıyı Bülteni')
            a.yukle(work, 'notlar.txt', 'Kıyı kasabaları kışın boşalır; balıkçı kahveleri gece ikiye kadar açık kalır.')
            book = a.eser('Bir Asıldan Arta Kalan', 'Kitap')
            a.yukle(book, 'kitap.txt', DIZELER)
            self.assertTrue(a.bekle(lambda: len(a.oku("SELECT 1 FROM kasa_kaynak WHERE tur='belge'")) == 2, 90), 'dizine girmedi')
            self.assertIn('gece ikiye kadar', onu(a, 'balıkçı kahveleri kaça kadar açık?'))
            prompt = onu(a, 'kırık saatin içinde büyüyen akşam nasıl bir his?')
            self.assertTrue(prompt)
            self.assertNotIn('Taşlara yaslanıp', prompt)
            self.assertNotIn('Bir avuç kül', prompt)
            self.assertNotIn('gece ikiye kadar', onu(a, 'bugün çok yoruldum'))


if __name__ == '__main__':
    unittest.main()
