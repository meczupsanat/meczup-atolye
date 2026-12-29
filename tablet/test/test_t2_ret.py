"""Tur 2, 7. ve 8. maddeler (ADR-052): reddin notu öğrenilir; sebepsiz ret konuya yorulmaz, üst üste gelirse Meczup sohbette bir kez
"konu mu, söyleyiş mi?" diye sorar. Bekleyen kart birikince yenisi açılmaz."""
import sqlite3
import unittest

import deneme_duzeni
from deneme_duzeni import Atolye
from test_t2_ses import KENDI, kur, yazma_istemleri
from test_yer_secimi import acik, tara

HABER = ['Çukurlar yine kapatılamadı', 'Kuyruklar sabaha kadar uzadı', 'Parktaki banklar söküldü', 'Çeşmenin suyu kesildi', 'Köprü yolu kapandı', 'Pazar yeri taşınıyor']


def ertesi_gun(a):
    """Yalnız saat ilerler: günde en çok iki gündem sınırı ve kaynakların saatlik okuma arası."""
    a.gun_gecsin(1, ('character_posts',))
    db = sqlite3.connect(a.data / 'atolye.sqlite3', timeout=20)
    with db:
        db.execute("UPDATE character_agenda_feeds SET next_due=''")
    db.close()


class Ret(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)

    def ac(self, a, title):
        ertesi_gun(a)
        tara(a, title)
        card = acik(a, title)
        self.assertIsNotNone(card, title)
        return card

    def karar(self, a, card, decision='reject', **more):
        out = a.api('/api/karakter-akisi', {'action': 'decide', 'id': card['id'], 'decision': decision, **more})
        self.assertNotIn('hata', out)

    def sorular(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%söyleyiş%'")]

    def test_ret_notu_ogrenilir(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            self.karar(a, self.ac(a, HABER[0]), note='çok resmi duruyor, daha içten yaz')
            self.ac(a, HABER[1])
            asked = [p for p in yazma_istemleri(a) if HABER[1] in p.split('Son paylaşımların')[0]][-1]
            self.assertIn('daha içten yaz', asked)

    def test_konu_icin_soylenen_suzgece_gider(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            self.karar(a, self.ac(a, HABER[0]), note='bu konu beni ilgilendirmiyor')
            self.ac(a, HABER[1])
            suzgec = a.istemler('Bulgular:')[-1]
            self.assertIn(HABER[0], suzgec)
            self.assertIn('ilgilendirmiyor', suzgec)
            asked = [p for p in yazma_istemleri(a) if HABER[1] in p.split('Son paylaşımların')[0]][-1]
            self.assertNotIn('ilgilendirmiyor', asked)  # yazışın kuralı değil

    def test_sebepsiz_ret_konuya_yorulmaz_bir_kez_sorulur(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            for n, title in enumerate(HABER[:3]):
                self.assertEqual(self.sorular(a), [], n)
                self.karar(a, self.ac(a, title))
            asked = self.sorular(a)
            self.assertEqual(len(asked), 1)
            self.assertIn('konu mu', asked[0].lower())
            self.assertNotIn('defterime', a.soyle('gündemde ne var?')['reply'])  # araya giren soru cevap sayılmaz
            self.assertEqual(a.oku('SELECT state FROM ret_sorusu'), [('soruldu',)])
            before = len(a.gemini.calls)
            reply = a.soyle('konu değil, söyleyiş. haber sunucusu gibi konuşma')['reply']
            print('\n ', asked[0], '\n >', reply)
            self.assertIn('söyleyiş', reply)
            self.assertFalse([c for c in a.gemini.calls[before:] if '"yeni_mesaj"' in c['prompt']])  # 0 token
            for title in HABER[3:]:
                self.karar(a, self.ac(a, title))
            self.assertEqual(len(self.sorular(a)), 1)  # yeniden sormaz
            self.assertNotIn(HABER[0], a.istemler('Bulgular:')[-1])  # konu elenmedi
            asked = [p for p in yazma_istemleri(a) if HABER[5] in p.split('Son paylaşımların')[0]][-1]
            self.assertIn('haber sunucusu gibi konuşma', asked)

    def test_konuymus_derse_o_haberler_suzgece_gider(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            for title in HABER[:3]:
                self.karar(a, self.ac(a, title))
            self.assertIn('konu', a.soyle('konular ilgimi çekmedi')['reply'].lower())
            self.ac(a, HABER[3])
            suzgec = a.istemler('Bulgular:')[-1]
            for title in HABER[:3]:
                self.assertIn(title, suzgec)

    def test_sohbetten_ret_komutu_ders_sayilmaz(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            self.ac(a, HABER[0])
            self.assertIn('reddettim', a.soyle('çukurlar paylaşımını reddet')['reply'])
            self.ac(a, HABER[1])
            for prompt in (a.istemler('Bulgular:')[-1], yazma_istemleri(a)[-1]):
                self.assertNotIn('paylaşımını reddet', prompt)

    def test_kart_birikince_yenisi_acilmaz(self):
        with Atolye(ag=True, sosyal=True) as a:
            kur(a, KENDI)
            acilan = [t for t in HABER[:5] if (ertesi_gun(a), tara(a, t), acik(a, t))[2]]
            bekleyen = a.oku("SELECT COUNT(DISTINCT card) FROM character_posts WHERE state='pending_approval' AND source_kind!='ozel_gun'")[0][0]
            print('  açılan:', acilan, '· bekleyen kart (günlük not dahil):', bekleyen)
            self.assertEqual((bekleyen, acilan), (3, HABER[:len(acilan)]))
            self.karar(a, acik(a, HABER[0]))
            self.ac(a, HABER[5])  # biri sonuçlanınca yenisi gelir


if __name__ == '__main__':
    unittest.main()
