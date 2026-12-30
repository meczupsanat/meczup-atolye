"""C7: düzeltmede ajana önceki teslim bir kez gider; Atölye'nin iç kayıtları (oda denetimi, ara taslak, eski tur) malzeme sayılmaz.
Sahibin yüklediği dosya ve eserin geçerli teslimi malzemede kalır. İşler ve düzeltmeler sohbetten."""
import re
import unittest

from deneme_duzeni import Atolye

TESLIM = ('Birinci paragraf mavi kapılı evi anlatır, kedi eşikte uyur ve kimse onu uyandırmaz.\n\nİkinci paragraf kırmızı bisikletin zilini '
          'anlatır; zil her akşam aynı saatte çalar.\n\nÜçüncü paragraf eski iskelenin tahtalarını anlatır.')
IZ = 'mavi kapılı evi'


def kaynaklar(prompt):
    return re.findall(r'"kaynak": "(.*?)"', prompt)


class DuzeltmeIstemi(unittest.TestCase):
    def test_onceki_teslim_bir_kez_gider(self):
        with Atolye() as a:
            tur = [0]
            a.gemini.metin = lambda p: TESLIM.replace('Birinci', f'{tur[0]}. turun birinci')
            sizes = []
            for n, said in enumerate(('Mahalle üzerine kısa bir yazı yaz', 'düzelt, ikinci paragraf daha kısa olsun', 'düzelt, son paragraf daha sıcak olsun',
                                      'düzelt, başlık ekle')):
                tur[0], start = n, len(a.gemini.calls)
                self.assertTrue(a.ver(said)[2], said)
                a.bekle(lambda: not a.oku("SELECT 1 FROM personal_runs WHERE state='running'"), 20)
                for p in [c['prompt'] for c in a.gemini.calls[start:] if 'ajanısın' in c['prompt'][:200]]:
                    who = re.search(r'odasındaki (.+?) ajanısın', p[:200]).group(1)
                    print(f'  tur {n} · {who}: {len(p)} harf, teslim {p.count(IZ)} kez, malzeme {kaynaklar(p)}')
                    self.assertLessEqual(p.count(IZ), 1, (n, who))
                    self.assertNotIn('KARAR: GEÇTİ', p)
                    if n and who == 'Yazar':
                        sizes.append(len(p))
                        self.assertIn(f'{n - 1}. turun birinci paragraf', p)  # en son teslim, eskisi değil
                        self.assertIn('onceki_teslimin_salt_veri', p)
            self.assertLess(max(sizes) - min(sizes), 600)  # tur arttıkça istem şişmez

    def test_malzeme_kaybolmaz(self):
        with Atolye() as a:
            a.gemini.metin = lambda p: TESLIM
            work = a.eser('Mahalle yazıları')
            a.yukle(work, 'sahibin-notlari.txt', 'Bakkalın adı Hasan, köşede ıhlamur var.')
            for said in ('Mahalle yazıları için giriş yaz', 'düzelt, daha kısa olsun', 'düzelt, daha sıcak olsun'):
                self.assertTrue(a.ver(said)[2], said)
            last = [p for p in a.istemler('daha sıcak') if 'Yazar ajanısın' in p[:200]][-1]
            self.assertIn('ıhlamur', last)  # düzeltmede de sahibin dosyası durur
            a.soyle('teşekkürler')
            for n in range(3):  # iç kayıtlar çoğaldıkça sahibin dosyası listeden düşmez
                self.assertTrue(a.ver(f'Mahalle yazıları için {n + 2}. bölümü yaz')[2])
                a.soyle('teşekkürler')
            before = len(a.gemini.calls)
            self.assertTrue(a.ver('Mahalle yazılarını İngilizceye çevir')[2])
            asked = [c['prompt'] for c in a.gemini.calls[before:] if 'ajanısın' in c['prompt'][:200]][0]
            print('  yeni işin malzemesi:', kaynaklar(asked))
            self.assertIn('ıhlamur', asked)
            self.assertIn(IZ, asked)  # çevrilecek yazı
            self.assertNotIn('KARAR: GEÇTİ', asked)


if __name__ == '__main__':
    unittest.main()
