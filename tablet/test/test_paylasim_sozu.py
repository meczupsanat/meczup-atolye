"""31 Aralık 2026 incelemesi, K1–K3: çizim işinin notu paylaşım metni olmaz; söylenen yayın saati duyulur; "tamam böyle paylaş" Meczup'un
kendi sorusunun cevabıdır. Sahibin yaptığı gibi: gerçek sunucu, taklit model, taklit X ve Threads."""
import json
import unittest
from datetime import datetime, timedelta

import yayin_vakti
from deneme_duzeni import PLATFORM_METNI, Atolye, Ekran

UZUN = ('Kuş evleri eski ustaların şehre bıraktığı en ince sözdür. Taş duvarın yüzüne iki karış boyunda bir köşk oyulur, içine kimse '
        'kira ödemez. Yağmurda serçe girer, karda güvercin. Bugün o duvarların çoğu sıvalı; ama başını kaldıran biri hâlâ küçük bir '
        'kapı görebilir. Bir şehrin inceliği, konuğundan ne istediğine değil, ona ne bıraktığına bakılarak anlaşılır belki de.')


class Paylasim(unittest.TestCase):
    def ac(self, **kw):
        a = Atolye(sosyal=True, **kw)
        a.__enter__()
        self.addCleanup(a.__exit__)
        a.hesap('x', 'threads')
        a.gemini.metin = lambda _: UZUN
        return a

    def soyle(self, a, said):
        reply = a.soyle(said).get('reply', '')
        print(f'> {said}\n  < {reply}\n')
        return reply

    def yayin(self, a):
        return a.oku('SELECT platform,body,status,due FROM publication ORDER BY platform')

    # K1 -----------------------------------------------------------------
    def test_kapagin_is_notu_hicbir_yere_gitmez(self):
        a = self.ac()
        with Ekran(a):
            self.assertTrue(a.ver('Zeytin hasadı için afiş tasarla')[2])
            shown = self.soyle(a, 'X’te paylaş')
            self.assertNotIn('çizdim', shown)
            self.assertNotIn('JPEG', shown)
            self.assertIn(PLATFORM_METNI['X'], shown)
            self.assertIn('Böyle paylaşayım mı?', shown)  # sahibin görmediği metin çıkmaz
            self.assertEqual(self.yayin(a), [])
            yazdiran = a.istemler('PLATFORM METİNLERİ')[-1]
            self.assertNotIn('çizdim', yazdiran)  # notu metni yazan model de görmez
            self.soyle(a, 'evet')
        [(platform, body, _, _)] = self.yayin(a)
        self.assertEqual((platform, body), ('X', PLATFORM_METNI['X']))

    def test_model_yokken_de_is_notu_gitmez(self):
        a = self.ac()
        with Ekran(a):
            self.assertTrue(a.ver('Zeytin hasadı için afiş tasarla')[2])
            a.gemini.status = lambda _: 503
            self.soyle(a, 'X’te paylaş')
        self.assertFalse([b for _, b, _, _ in self.yayin(a) if 'çizdim' in b])

    # K2 -----------------------------------------------------------------
    def test_soylenen_saate_konur(self):
        a = self.ac()
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        yarin = datetime.now(yayin_vakti.TR) + timedelta(days=1)
        shown = self.soyle(a, 'kuş evleri yazısını yarın akşam 8’de paylaş')
        self.assertIn(f'{yarin.day} ', shown)
        self.assertIn('20:00', shown)
        self.assertEqual(self.yayin(a), [])
        said = self.soyle(a, 'evet')
        self.assertIn('20:00', said)
        self.assertNotIn('paylaşıma verdim', said)
        a.bekle(lambda: a.gemini.yayinlar, 6)
        self.assertEqual(a.gemini.yayinlar, [])  # o an çıkmadı
        for _, _, status, due in self.yayin(a):
            when = datetime.fromisoformat(due).astimezone(yayin_vakti.TR)
            self.assertEqual((status, when.day, when.hour, when.minute), ('Planlandı', yarin.day, 20, 0))
        self.assertEqual(len(self.yayin(a)), 2)

    def test_saati_belli_degilse_sorar_sonradan_da_soylenir(self):
        a = self.ac()
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        self.assertIn('Kaçta', self.soyle(a, 'kuş evleri yazısını yarın paylaş'))
        self.assertEqual(self.yayin(a), [])
        self.soyle(a, 'paylaş')
        self.assertIn('21:30', self.soyle(a, 'evet ama yarın akşam 9 buçukta'))
        self.assertEqual(self.yayin(a), [])  # saatiyle bir kez daha gösterildi
        self.assertIn('21:30', self.soyle(a, 'evet'))
        self.assertEqual({r[2] for r in self.yayin(a)}, {'Planlandı'})
        self.assertEqual(a.gemini.yayinlar, [])

    # K3 -----------------------------------------------------------------
    def test_boyle_paylas_kendi_sorusunun_cevabidir(self):
        a = self.ac()
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        a.ver('Balık pazarı üzerine kısa bir yazı yaz')  # başka iş de bekliyor
        self.soyle(a, 'kuş evleri yazısını paylaş')
        self.assertIn('paylaşıma verdim', self.soyle(a, 'tamam böyle paylaş'))
        self.assertEqual({t for t, in a.oku('SELECT title FROM publication')}, {a.oku('SELECT title FROM works ORDER BY created LIMIT 1')[0][0]})
        self.soyle(a, 'balık pazarı yazısını paylaş')
        self.assertIn('paylaşıma verdim', self.soyle(a, 'böyle paylaş'))

    def test_boyle_paylasma_evet_degildir(self):
        a = self.ac()
        a.ver('Kuş evleri üzerine kısa bir yazı yaz')
        for soz in ('böyle paylaşma', 'böyle paylaşılmaz', 'bu böyle paylaşılır mı?', 'böyle mi paylaşayım'):
            self.soyle(a, 'paylaş')
            self.soyle(a, soz)
            self.assertEqual(self.yayin(a), [], soz)


class Vakit(unittest.TestCase):
    NOW = datetime(2026, 12, 31, 14, 0, tzinfo=yayin_vakti.TR)  # Perşembe

    def test_soz(self):
        for said, want in (("yarın akşam 8'de paylaş", '01.01 20:00'), ('yarın sekiz buçukta paylaş', '01.01 08:30'), ("saat 20:30'da X'te paylaş", '31.12 20:30'),
                           ("9'da paylaş", '31.12 21:00'), ('5 Ocak’ta 12.30’da paylaş', '05.01 12:30'), ('2 saat sonra paylaş', '31.12 16:00'),
                           ("bu gece 12'de paylaş", '01.01 00:00'), ("haftaya cuma 18:00'de paylaş", '08.01 18:00'), ('yarin aksam 8 de paylas', '01.01 20:00')):
            when, ask, _ = yayin_vakti.oku(said, now=self.NOW)
            self.assertEqual((when and when.strftime('%d.%m %H:%M'), ask), (want, ''), said)
        for said in ('yarın paylaş', 'akşam X’te paylaş', "5 Ocak'ta paylaş", 'hafta sonu paylaş', "saat 25'te paylaş", "bugün sabah 9'da paylaş"):
            when, ask, _ = yayin_vakti.oku(said, now=self.NOW)
            self.assertTrue(when is None and ask, said)
        for said, ad in (('paylaş', ''), ("X'te paylaş", ''), ('gece bekçisi yazısını paylaş', ''), ('Yarın yazısını paylaş', ''), ('ikisini de paylaş', ''),
                         ("saat 8'de uyanmak yazısını paylaş", "Saat 8'de uyanmak"), ("3'te 1 yazısını paylaş", '')):
            self.assertEqual(yayin_vakti.oku(said, ad, self.NOW)[:2], (None, ''), said)


if __name__ == '__main__':
    unittest.main()
