"""B9'un beş eksiği (sahip, 25 Aralık: "düzeltelim evet"): model yokken benzer adlı maddeyi cevap diye getirmez, gündemi
kasadaki haberden söyler, "ne yaptı?" sorusunu da haberden cevaplar, bitmiş yazımızı kendi yazımız diye getirir, bulduğu
makaleyi unutmaz. İlk iki deneme sohbetten."""
import unittest

import atolye
import bilgi_kasasi
import modelsiz
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import ANSIKLOPEDI, HABERLER, MAKALELER, Atolye
from test_b9_modelsiz_cevap import Deneme, kota_dolu

DUNYA_GUNU = 'Dünya Günü, her yıl 22 Nisan’da çevre için kutlanan gündür.'
KOVAN = ('Arı kovanı bakımı ilkbaharda başlar. Kovan kapağı güneşli ve rüzgârsız bir günde açılır. '
         'Çerçeveler tek tek kaldırılıp ana arı ve yavru gözleri aranır. Boş çerçeve kovanın kenarına alınır.')
FAIZ = 'Merkez Bankası politika faizini yüzde 35’e indirdi'


class Sohbetten(Deneme):
    def test_kota_doluyken_haber_yazimiz_ve_makale(self):
        HABERLER[:] = [(FAIZ, 'https://example.org/faiz'), ('Kapadokya’da balon uçuşları yeniden başladı', 'https://example.org/balon'),
                       ('Ünlü oyuncunun yeni saçı', 'https://example.org/magazin')]
        ANSIKLOPEDI['dünya günü'] = DUNYA_GUNU
        MAKALELER['uyku'] = [('Uyku eksikliği ve hafıza', 2021)]
        try:
            with Atolye(ag=True) as a:
                a.gemini.haber = lambda baslik: [] if 'saçı' in baslik else ['gelisim']
                a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
                a.gemini.metin = lambda istem: KOVAN if 'kovan' in istem.lower() else ''
                self.assertTrue(a.ver('Arı kovanı bakımı üzerine kısa bir yazı yaz')[2])
                a.soyle('teşekkürler')
                self.assertTrue(a.ver('Uyku ve hafıza ilişkisi üzerine makaleleri araştır')[2])
                a.soyle('teşekkürler')
                self.assertTrue(a.bekle(lambda: a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='sonuc'")[0][0] == 2, 90), 'iş kasaya girmedi')
                self.assertTrue(a.bekle(lambda: a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='haber'")[0][0] >= 2, 90), 'haber kasaya girmedi')
                self.assertEqual(a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='crossref'")[0][0], 1)
                a.gemini.status = kota_dolu
                self.assertIn('22 Nisan', self.soyle(a, 'Dünya günü nedir?'))
                yanlis = {}
                for soz, olan, olmayan in (
                        ('Dünya su günü nedir?', ('bilmiyorum',), ('22 Nisan',)),
                        ('Dünya su günü ne zaman?', ('bilmiyorum',), ('22 Nisan',)),
                        ('Gündemde ne var?', (FAIZ, 'https://example.org/faiz', 'Kapadokya'), ('bilmiyorum', 'saçı')),
                        ('Merkez Bankası faizi ne yaptı?', (FAIZ, 'https://example.org/faiz'), ('bilmiyorum',)),
                        ('Merkez Bankası faizi yüzde kaç?', (FAIZ,), ('bilmiyorum',)),
                        ('Arı kovanı bakımı nasıl yapılır?', ('Kendi yazımızda şöyle geçiyor', 'ilkbaharda başlar', 'doğrulanmış'), ('Kaynak:', 'bilmiyorum')),
                        ('uyku ve hafıza üzerine makale var mı?', ('Uyku eksikliği ve hafıza (2021)', 'https://doi.org/10.1234/'), ('bilmiyorum', 'döneceğim'))):
                    cevap = self.soyle(a, soz)
                    kusur = [f'yok: {x}' for x in olan if x not in cevap] + [f'olmamalı: {x}' for x in olmayan if x in cevap]
                    if kusur:
                        yanlis[soz] = kusur
                self.assertEqual(yanlis, {})
        finally:
            HABERLER.clear()
            ANSIKLOPEDI.pop('dünya günü', None)
            MAKALELER.clear()

    def test_sayilan_haber_yeni_is_ve_paylasim_olmaz(self):
        """Uzun sohbet: gündemin ardından söylenen söz bekleyen yazıya yapışmaz."""
        HABERLER[:] = [(FAIZ, 'https://example.org/faiz'), ('Kapadokya’da balon uçuşları yeniden başladı', 'https://example.org/balon')]
        try:
            with Atolye(ag=True) as a:
                a.gemini.haber = lambda baslik: ['gelisim']
                a.api('/api/karakter-akisi', {'action': 'radar_scan_now'})
                a.gemini.metin = lambda istem: KOVAN if 'kovan' in istem.lower() else ''
                self.assertTrue(a.ver('Arı kovanı bakımı üzerine kısa bir yazı yaz')[2])
                self.assertTrue(a.bekle(lambda: a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='haber'")[0][0] >= 2, 90))
                a.gemini.status = kota_dolu
                self.soyle(a, 'gündemde ne var?')
                self.assertIn('Kaynağın kısa özeti', self.soyle(a, 'ikincisini anlat'))
                self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 1)
                self.soyle(a, 'gündemde ne var?')
                self.assertTrue(self.soyle(a, 'bunu paylaş').rstrip().endswith('?'))
                self.soyle(a, 'hayır')
                self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
                self.assertEqual(a.oku('SELECT state FROM hierarchy_chains')[0][0], 'awaiting_owner_approval')
                self.assertIn('paylaş', self.soyle(a, 'arı kovanı yazısını paylaş'))  # adı söylenince sormaz
                self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 1)
        finally:
            HABERLER.clear()

    def test_haber_ve_yazi_yokken_uydurmaz(self):
        with Atolye(ag=True) as a:
            a.gemini.status = kota_dolu
            for soz in ('Gündemde ne var?', 'Merkez Bankası faizi ne yaptı?', 'Arı kovanı bakımı nasıl yapılır?', 'uyku ve hafıza üzerine makale var mı?'):
                self.assertRegex(self.soyle(a, soz), 'bilmiyorum|haber yok|yayın bulamadım', soz)


class Sozler(unittest.TestCase):
    """Zor sözler (sunucusuz): neye cevap verir, neye susar."""

    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        kartlar = [(ad, 'wikipedia', metin) for ad, metin in (
            ('Dünya Günü', DUNYA_GUNU), ('Dünya Kadınlar Günü', 'Dünya Kadınlar Günü, 8 Mart’ta kutlanan gündür.'), ('Kahverengi', 'Kahverengi bir ara renktir.'),
            ('Türk kahvesi', 'Türk kahvesi, cezvede pişirilen kahvedir.'), ('C vitamini', 'C vitamini, turunçgillerde bulunan bir vitamindir.'),
            ('I. Dünya Savaşı', 'I. Dünya Savaşı, 1914 yılında başlayan küresel savaştır.'), ('Yağmur (hava olayı)', 'Yağmur, su buharının yoğunlaşıp düşmesidir.'),
            ('Albert Einstein', 'Albert Einstein, görelilik kuramını geliştiren fizikçidir.'), ('Su', 'Su, iki hidrojen ve bir oksijenden oluşur. Su 100 derecede kaynar.'))]
        kartlar += [(ad, 'haber', ad) for ad in ('Merkez Bankası Politika Faizini Yüzde 35’e İndirdi', 'Merkez Bankası faizi yarın açıklayacak',
                                                 'Deniz seviyesi yükseldi', 'Kitap fuarı İstanbul’da açıldı')] + [('Sleep and memory', 'crossref', 'Sleep and memory (2020) · Journal')]
        with atolye.database() as db:
            for n, (ad, tur, metin) in enumerate(kartlar):
                bilgi_kasasi.yaz(db, f'deneme:{n}', tur, [('', metin)], ad=ad, url=f'https://example.org/{n}', imza='1',
                                 konu='uyku hafıza ilişkisi' if tur == 'crossref' else '')
            for ad, metin in (('Arı kovanı bakımı üzerine kısa bir yazı', '# Arı kovanı\n' + KOVAN + ' Kovan yılda 20 kilo bal verir.'),
                              ('Deniz feneri üzerine bir öykü', 'Deniz feneri gece çalışır. Fenerci merdiveni çıkar.')):
                eser = studio.project(db, {'title': ad, 'kind': 'Diğer', 'rooms': ['Redaktör']})
                bilgi_kasasi.yaz(db, 'sonuc:' + eser, 'sonuc', [('', metin)], work=eser, ad=ad, imza='1')

    def cevap(self, soz):
        return modelsiz.cevap(atolye.database, soz, 'kota')['metin']

    def test_yalniz_sorulan_adin_maddesi(self):
        for soz, var in (('Dünya günü nedir?', '22 Nisan'), ('türk kahvesi nedir?', 'cezvede'), ('C vitamini nedir?', 'turunçgil'), ('yağmur nedir?', 'yoğunlaşıp'),
                         ('Einstein kimdir?', 'görelilik'), ('1. dünya savaşı ne zaman başladı?', '1914'), ('su kaç derecede kaynar?', '100 derecede'),
                         ('Dünya günü ne zaman?', '22 Nisan')):
            self.assertIn(var, self.cevap(soz), soz)
        for soz in ('Dünya su günü nedir?', 'Dünya su günü ne zaman?', 'Dünya kahve günü nedir?', 'Kadınlar haftası nedir?', 'kahve nedir?', 'D vitamini nedir?', 'şu nedir?',
                    '2. Dünya Savaşı ne zaman başladı?', 'II. Dünya Savaşı ne zaman başladı?', 'dünya savaşı günü nedir?'):
            self.assertNotIn('Kaynak', self.cevap(soz), soz)
        self.assertNotEqual(bilgi_kasasi.anahtar(['Dünya', 'su', 'günü']), bilgi_kasasi.anahtar(['Dünya', 'günü']))  # biri aranmış diye öteki aranmamış kalmaz
        self.assertEqual(modelsiz._disari('Dünya su günü nedir?'), ['Dünya', 'su', 'günü'])
        with atolye.database() as db:
            self.assertTrue(modelsiz._genel(db, 'Dünya su günü nedir?'))
            self.assertFalse(modelsiz._genel(db, 'şu nedir?'))

    def test_gundem_ve_ne_yapti(self):
        for soz in ('gündem ne?', 'bugün gündemde ne var?', 'son haberler neler?', 'haberlerde ne var ne yok', 'gündemde faizle ilgili ne var?', 'Merkez Bankası faizi ne yaptı?'):
            self.assertIn('Yüzde 35', self.cevap(soz), soz)
        self.assertNotIn('Deniz seviyesi', self.cevap('gündemde faizle ilgili ne var?'))
        self.assertIn('Kitap fuarı', self.cevap('kitap fuarı haberi var mı?'))
        for soz in ('kardeşimden haber var mı?', 'sence gündem nasıl?', 'gündemi sen belirle', 'naber', 'Deniz ne dedi?', 'annem ne yaptı?', 'ekonomi gündeminde ne var?',
                    'eski defterleri karıştırdım, ne var ne yok baktım'):
            self.assertNotIn('example.org', self.cevap(soz), soz)

    def test_kendi_yazimiz_bilgi_gibi_gosterilmez(self):
        for soz, var in (('Arı kovanı bakımı nasıl yapılır?', 'ilkbaharda'), ('arı kovanına nasıl bakılır?', 'ilkbaharda'), ('arı kovanı kaç kilo bal verir?', '20 kilo')):
            cevap = self.cevap(soz)
            self.assertTrue(cevap.startswith('Kendi yazımızda şöyle geçiyor: “') and var in cevap and 'doğrulanmış bilgi değil' in cevap and 'Kaynak' not in cevap, cevap)
        for soz in ('arı kovanı nasıl taşınır?', 'deniz feneri nasıl çalışır?', 'arı kovanı yazısı nasıl olmuş?', 'bal nasıl yapılır?', 'sence arı kovanı bakımı zor mu?'):
            self.assertNotIn('Kendi yazımızda', self.cevap(soz), soz)

    def test_kasadaki_makale(self):
        for soz in ('uyku ve hafıza üzerine makale var mı?', 'hafıza hakkında yayın var mı?'):
            self.assertIn('Sleep and memory (2020)', self.cevap(soz), soz)
        for soz in ('kahve üzerine makale var mı?', 'makale var mı?', 'uyku farz mı?'):
            self.assertNotIn('Sleep', self.cevap(soz), soz)


if __name__ == '__main__':
    unittest.main()
