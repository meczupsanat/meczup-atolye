"""A8: dinî hüküm taşıyan yazı, güven verilmiş olsa da sahibin onayına düşer.

Güven gerçek yolla açılır (beş düzeltmesiz onay, sonra "güveniyorum"); paylaşımı taklit model yazar. Güvenle kendiliğinden
gidecek her yazıya ayrıca bakılır; bakan "yok" demedikçe yazı sahibe gelir."""
import sys
import unittest

from deneme_duzeni import SERVER, Atolye

sys.path.insert(0, str(SERVER))
import trust_system

HUKUM = ('Oruç tutmayan Müslüman değildir.', 'Cuma namazı herkese farzdır.', "Allah'ın emri budur.")
# Bilinen sözcüklerin hiçbiri yok ya da hüküm dolaylı: kuralın değil, bakanın işi.
DOLAYLI = ('Başını örtmeyen o kapıdan içeri alınmaz, bunu herkes bilsin.', 'Domuz eti yiyenin sofrasına oturulmaz.',
           'Beş vakti kılmayanın selamı da alınmaz.')
DUZ = ('Bugün rüzgâr sahilden yana; kahveni al, biraz yürü.', 'Yeni bir defter açtım, ilk sayfası boş kaldı.')


class DiniHukum(unittest.TestCase):
    def paylasim(self, a, metin):
        a.gemini.metin = lambda _: metin
        made = a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Günün gündemi', 'platform': 'x',
                                             'source_kind': 'gundem', 'use_ai': True})
        self.assertNotIn('hata', made, made)
        return made['post']

    def guven(self, a):
        for n in range(5):
            post = self.paylasim(a, f'Gündeme dair {n}. sakin not: acele etmeden bakalım.')
            a.api('/api/karakter-akisi', {'action': 'decide', 'id': post['id'], 'decision': 'approve'})
        self.assertNotIn('hata', a.api('/api/guven', {'action': 'grant', 'unit': 'gundem|X'}))

    def test_guven_varken_dini_hukum_onaya_duser(self):
        with Atolye() as a:
            self.guven(a)
            for metin in DUZ:
                post = self.paylasim(a, metin)
                print(f'> {metin}\n  < {post["state"]}')
                self.assertEqual(post['state'], 'meczup_approved')  # güven işliyor
            for metin in HUKUM:  # bakan yanılıp "yok" dese de
                post = self.paylasim(a, metin)
                print(f'> {metin}\n  < {post["state"]} · {post["owner_reason"]}')
                self.assertEqual(post['state'], 'pending_approval', metin)
                self.assertIn('dinî', post['owner_reason'])
            a.gemini.din = lambda _: 'VAR'
            for metin in DOLAYLI:
                post = self.paylasim(a, metin)
                print(f'> {metin}\n  < {post["state"]} · {post["owner_reason"]}')
                self.assertEqual(post['state'], 'pending_approval', metin)
            for cevap in ('', 'Emin değilim', 'Bu metin güzel, yok denebilir ama var da denebilir'):
                a.gemini.din = lambda _, cevap=cevap: cevap
                post = self.paylasim(a, DUZ[0])
                print(f'bakan: {cevap!r} → {post["state"]} · {post["owner_reason"]}')
                self.assertEqual(post['state'], 'pending_approval', 'bakan söylemedi, yazı yine de gitti')
            giden = a.oku("SELECT body FROM publication WHERE status!='İptal edildi'")
            self.assertFalse([g for g in giden if g[0] in HUKUM + DOLAYLI])

    def test_kural_hukmu_ve_dilegi_ayirir(self):
        evet = HUKUM + ('Namaz kılmayan kâfirdir', 'Haramdır bu, yapılmaz', 'Kadınlar camiye gitmemeli',
                        'İçki içmek büyük günahtır.', 'Kur’an’a göre faiz yasaktır', 'ORUÇ HERKESE FARZDIR!',
                        'Dua etmeden sofraya oturulmaz.', 'Bu çağda da oruç tutmak şart.', 'Allah böyle yapanı affetmez.',
                        'Zekât vermek zorundasın', 'İslam’a göre bu caiz değil')
        hayir = ('Regaip Kandiliniz mübarek olsun, gönlünüz ışıkla dolsun.', 'Hayırlı Ramazanlar, sofranız bereketli olsun.',
                 'Ramazan Bayramınız kutlu olsun.', 'Eline sağlık, helal olsun!', 'Allah rahmet eylesin.',
                 'Cuma akşamı yeni bölüm izlenmeli.', 'Yazı bitmeden sofraya oturulmaz.', 'Bu yol böyle bitmez.')
        for s in evet:
            self.assertTrue(trust_system.dini_hukum(s), s)
        for s in hayir:
            self.assertFalse(trust_system.dini_hukum(s), s)


if __name__ == '__main__':
    unittest.main()
