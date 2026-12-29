"""Meczup'un cevap sırası (sahip, 25 Aralık: "konu ne olursa olsun"; ADR-047). Model açıkken de önce kendi hafızası ve depoları, sonra
kendi taraması (toplam en çok beş saniye), en son Gemini. Bulduğu tam uyuyorsa cevabı kendisi verir; anlatmak gerekiyorsa bulduğunu
Gemini'ye verir ve kaynağı yazar; bulamazsa bunu söyler. Hepsi sohbetten; son sınıf zor sözler."""
import time
import unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import atolye
import bilgi_kasasi
import cevap_sirasi
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import ANSIKLOPEDI, HABERLER, ISTENEN, MAKALELER, YAVAS, Atolye

UYKU = 'Uyku, bilincin geçici olarak kapandığı dinlenme hâlidir. Uyku sırasında beyin gün içinde öğrenilenleri hafızaya yerleştirir.'
ACIK = ('wikipedia.org', 'wikidata.org', 'crossref.org', 'openalex.org', 'arxiv.org', 'news.google')


class Duzen(unittest.TestCase):
    def setUp(self):
        for kap in (HABERLER, ISTENEN):
            kap.clear()
        self.addCleanup(MAKALELER.clear)
        self.addCleanup(YAVAS.clear)
        self.addCleanup(HABERLER.clear)
        self.addCleanup(ANSIKLOPEDI.pop, 'uyku', None)

    def sor(self, a, soz):
        """→ (cevap, bu sözle Gemini'ye giden istemler, saniye)."""
        n, start = len(a.istemler('"yeni_mesaj"')), time.monotonic()
        cevap = a.soyle(soz)
        took = time.monotonic() - start
        self.assertNotIn('hata', cevap, f'{soz}: {cevap}')
        istem = a.istemler('"yeni_mesaj"')[n:]
        print(f'> {soz}\n  < {cevap["reply"][:420]!r} · Gemini {len(istem)} · {took:.1f} sn')
        return cevap['reply'], istem, took

    @staticmethod
    def disari():
        return [u for u in ISTENEN if any(k in u for k in ACIK)]


class ModelAcikken(Duzen):
    def test_once_kendisi_sonra_gemini(self):
        ANSIKLOPEDI['uyku'] = UYKU
        MAKALELER['uyku'] = [('Uyku eksikliği ve hafıza', 2021)]
        with Atolye(ag=True) as a:
            a.gemini.sohbet = lambda soz: 'Uyku sırasında gün içinde öğrenilenler yerleşir.⟦kaynak|1⟧' if 'nasıl' in soz else ''
            a.soyle('Yeğenimin adı Deniz')
            # (c) tam uyan: kendisi, Gemini'siz
            for soz, isaret in (('yeğenimin adı neydi?', 'Deniz'), ('Yağmur nedir?', 'yoğunlaşıp'),
                                ('Uyku üzerine makale var mı?', 'https://doi.org/10.1234/')):
                cevap, istem, _ = self.sor(a, soz)
                self.assertIn(isaret, cevap, soz)
                self.assertEqual(len(istem), 0, soz)
            # (d) anlatmak gerekiyor: bulduğu isteme girer, Gemini bir kez, kaynağı yazılır
            cevap, istem, _ = self.sor(a, 'Uyku hafızayı nasıl etkiler?')
            self.assertEqual(len(istem), 1)
            self.assertIn('hafızaya yerleştirir', istem[0])
            self.assertIn('Uyku eksikliği ve hafıza', istem[0])
            self.assertNotIn('⟦', cevap)
            self.assertIn('Kaynak:', cevap)
            self.assertRegex(cevap, r'https://(?:tr\.wikipedia|doi)\.org/')
            # (e) hiçbir yerde yok: Gemini cevaplar, Meczup söyler
            cevap, istem, _ = self.sor(a, 'Zürafalar neden az uyur gezer?')
            cevap, istem, _ = self.sor(a, 'Martılar neden bağırır?')
            self.assertEqual(len(istem), 1)
            self.assertIn('kaynak bulamadım', cevap)
            # (e) makale soruldu, yok: uydurulmaz, Gemini'ye hiç gidilmez
            cevap, istem, _ = self.sor(a, 'Kaktüs budama üzerine makale var mı?')
            self.assertEqual(len(istem), 0)
            self.assertIn('bulamadım', cevap)
            self.assertNotIn('http', cevap)
            # (f) dertleşme ve fikir: dışarı bakılmaz
            n = len(self.disari())
            for soz in ('Canım sıkkın', 'canım çok sıkkın, ne yapsam?', 'sence deniz kenarında yaşamak insanı değiştirir mi?', 'neden bu kadar yorgunum?'):
                cevap, istem, _ = self.sor(a, soz)
                self.assertEqual(len(istem), 1, soz)
                self.assertNotIn('kaynak', cevap.lower(), soz)
            self.assertEqual(self.disari()[n:], [])
            cevap, istem, _ = self.sor(a, 'Kaç soruyu Gemini’siz cevapladın?')
            self.assertEqual(len(istem), 0)
            self.assertRegex(cevap, r'\b4\b')  # yeğen, yağmur, iki makale sorusu
            print(a.oku('SELECT yol,adet FROM cevap_sayimi'))

    def test_uzun_sohbetin_cikardiklari(self):
        """Sahip düzeltince eski söz cevap olmaz; "ilkini anlat" yeni iş açmaz; "kaynağın ne?" dışarıda aranmaz."""
        ANSIKLOPEDI['uyku'] = UYKU
        MAKALELER['uyku'] = [('Uyku eksikliği ve hafıza', 2021)]
        with Atolye(ag=True) as a:
            a.gemini.sohbet = lambda soz: 'Yerleştirir. ⟦kaynak|1⟧' if 'etkiler' in soz else ''
            a.soyle('yeğenim İzmir’de oturuyor')
            self.assertIn('İzmir', self.sor(a, 'Yeğenim nerede oturuyor?')[0])
            a.soyle('yok artık orada değil, Bursa’ya taşındı')
            self.assertEqual(len(self.sor(a, 'Yeğenim nerede oturuyor?')[1]), 1)  # hangisinin geçerli olduğunu model konuşmadan okur
            self.sor(a, 'Uyku üzerine makale var mı?')
            self.assertIn('1 tane saymıştım', self.sor(a, 'ikincisini anlat')[0])
            self.assertIn('doi.org', self.sor(a, 'ilkini anlat')[0])
            self.assertEqual(a.oku('SELECT COUNT(*) FROM works')[0][0], 0)
            self.sor(a, 'Uyku hafızayı nasıl etkiler?')
            n = len(self.disari())
            cevap, istem, _ = self.sor(a, 'kaynağın ne?')
            self.assertEqual(len(istem), 0)
            self.assertRegex(cevap, r'https://(?:tr\.wikipedia|doi)\.org/')
            a.soyle('sahilde yürüdüm')
            self.assertIn('kaynağım yok', self.sor(a, 'kaynağın ne?')[0])
            self.assertNotIn('kaynak bulamadım', self.sor(a, 'peki geçen ay kaçtı?')[0])
            self.assertEqual(self.disari()[n:], [])

    def test_bes_saniyeden_cok_bekletmez(self):
        ANSIKLOPEDI['uyku'] = UYKU
        YAVAS['wikipedia.org'] = YAVAS['crossref.org'] = 7
        with Atolye(ag=True) as a:
            cevap, istem, sure = self.sor(a, 'Uyku nedir?')
            self.assertLess(sure, 6.5)
            self.assertEqual(len(istem), 1)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM kasa_kaynak WHERE tur='wikipedia'"), 30), 'tarama arkada bitmedi')
            cevap, istem, _ = self.sor(a, 'Uyku nedir?')  # bulduğu artık kasada: kaynaksız eski cevap yinelenmez
            self.assertIn('dinlenme hâlidir', cevap)
            self.assertEqual(len(istem), 0)

    def test_eskiyen_haber_yeniden_taranir(self):
        now = datetime.now(timezone(timedelta(hours=3)))  # Meczup Türkiye gününü sayar; UTC ile 00.00–03.00 arası bir gün kayar
        gun = lambda n: format_datetime(now - timedelta(days=n))
        with Atolye(ag=True) as a:
            HABERLER[:] = [('Merkez Bankası politika faizini yüzde 38’e indirdi', 'https://example.org/eski', gun(9))]
            cevap, istem, _ = self.sor(a, 'Merkez Bankası faizi yüzde kaç?')
            self.assertEqual(len(istem), 0)
            self.assertIn('38', cevap)
            self.assertIn('9 gün önce', cevap)  # eski olduğunu söyler
            HABERLER.insert(0, ('Merkez Bankası politika faizini yüzde 35’e indirdi', 'https://example.org/yeni', gun(0)))
            a.gun_gecsin(1, tablolar=('kasa_arama',))
            cevap, istem, _ = self.sor(a, 'Merkez Bankası faizi yüzde kaç?')
            self.assertEqual(len(istem), 0)
            self.assertIn('35', cevap)
            self.assertNotIn('38', cevap)


class Sozler(unittest.TestCase):
    """Zor sözler (sunucusuz, ağ kapalı): neye kendisi cevap verir, neyi modele bırakır."""

    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        with atolye.database() as db:
            for n, (ad, tur, metin) in enumerate((
                    ('Ankara', 'wikipedia', 'Ankara, Türkiye’nin başkentidir. Ankara 1923 yılında başkent oldu.'), ('Kahve', 'wikipedia', 'Kahve, kavrulmuş çekirdekten yapılan içecektir. Kahve uykuyu kaçırır.'),
                    ('Uyku', 'wikipedia', 'Uyku, bilincin kapandığı dinlenme hâlidir. Yetişkin bir insan günde 8 saat uyur.'), ('Deniz', 'wikipedia', 'Deniz, tuzlu su kütlesidir. Deniz tuzludur çünkü ırmaklar tuz taşır.'),
                    ('İntihar', 'wikipedia', 'İntihar, kişinin kendi canına kıymasıdır.'), ('Uyku eksikliği ve hafıza', 'crossref', 'Uyku eksikliği ve hafıza (2021) · Dergi'))):
                bilgi_kasasi.yaz(db, f'deneme:{n}', tur, [('', metin)], ad=ad, url=f'https://example.org/{n}', imza='1')
            for n, soz in enumerate(('Yeğenimin adı Deniz', 'yeğenime hediye alacağım', 'kardeşim 1990 doğumlu')):
                tur = studio.identifier()
                db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)', (tur, tur, soz, 'Anladım.', 'gemini', '', 0, '', f'2026-12-2{n}T10:00:00+00:00'))

    def bak(self, soz, onceki=''):
        return cevap_sirasi.once(atolye.database, soz, onceki=onceki)

    def test_kendisi_cevaplar(self):
        for soz, var in (('Türkiye’nin başkenti neresi?', 'Ankara'), ('Ankara ne zaman başkent oldu?', '1923'), ('kahve nedir?', 'kavrulmuş'), ('insan günde kaç saat uyur?', '8 saat'),
                         ('yeğenimin adı neydi?', 'Deniz'), ('kardeşim kaç yaşında?', '1990 doğumlu'), ('uyku üzerine ne araştırılmış?', 'example.org/5'),
                         ('uyku hakkında hangi araştırmalar var?', 'example.org/5'), ('uyku üzerine makale önerir misin?', 'example.org/5'), ('bu ay ne kadar harcadık?', 'kaydında')):
            self.assertIn(var, (self.bak(soz) or {'metin': ''})['metin'], soz)
        self.assertIn('example.org/5', self.bak('bu konuda makale var mı?', onceki='uyku ve hafıza')['metin'])

    def test_alinti_cevabin_tamami_degilse_modele_kalir(self):
        """İki soru, evet/hayır, eksik konu, görüş, dertleşme, kişiye soru: kendi başına alıntıyla geçiştirilmez."""
        for soz in ('Kahve nedir ve uykuyu neden kaçırır?', 'Merhaba. Kahve nedir?', 'başkenti neresi?', 'kahve uykuyu kaçırır mı?', 'yeğenime hediye aldım mı?', 'yeğenime ne hediye alsam?',
                    'sen günde kaç saat uyursun?', 'Deniz neden tuzludur?', 'kahveyi anlat', 'sence en güzel şehir Ankara mı?', 'Canım sıkkın', 'uykusuzum, ne yapayım?', 'nasılsın?', 'sen kimsin?',
                    'intihar nedir?', 'intihar üzerine makale var mı?', 'ölmek istiyorum, uyku ilacı nedir?', 'uyku farz mı?', 'uyku üzerine makale yaz', 'hayatın anlamı nedir?'):
            self.assertEqual((self.bak(soz) or {'metin': ''})['metin'], '', soz)
        bulunan = self.bak('Deniz neden tuzludur?')
        self.assertEqual(bulunan['kaynaklar'], [('Vikipedi · Deniz', 'https://example.org/3')])
        self.assertIn('ırmaklar tuz taşır', bulunan['ek'])
        for soz in ('Canım sıkkın', 'uykusuzum, ne yapayım?', 'intihar nedir?', 'sen kimsin?', 'uyku farz mı?'):
            self.assertIsNone(self.bak(soz), soz)

    def test_kaynak_satiri(self):
        iki = {'kaynaklar': [('Vikipedi · Deniz', 'https://example.org/3'), ('Crossref · Tuz', 'https://example.org/9')], 'suren': False}
        for cevap, bulunan, var, yok, yol in (
                ('Tuzludur.\n⟦kaynak|2⟧', iki, ('Kaynak: Crossref · Tuz\nhttps://example.org/9',), ('Vikipedi', '⟦'), 'kaynakli'),
                ('Tuzludur. ⟦kaynak|yok⟧', iki, (cevap_sirasi.KAYNAKSIZ,), ('Vikipedi', '⟦'), 'kaynaksiz'),
                ('Tuzludur. ⟦kaynak|7⟧', iki, (cevap_sirasi.KAYNAKSIZ,), ('⟦',), 'kaynaksiz'),
                ('Tuzludur.', iki, ('Baktığım kaynaklar: Vikipedi · Deniz', 'example.org/9'), (), 'kaynakli'),  # numara yazmadı: "dayandım" denmez
                ('Tuzludur.', {'kaynaklar': [], 'suren': True}, ('sürdürüyorum',), (), 'kaynaksiz'),
                ('Tuzludur. ⟦kaynak|1⟧', None, ('Tuzludur.',), ('kaynak', '⟦'), 'model')):
            metin, nasil = cevap_sirasi.kaynakla(cevap, bulunan)
            self.assertEqual([x for x in var if x not in metin] + [x for x in yok if x in metin], [], metin)
            self.assertEqual(nasil, yol)


if __name__ == '__main__':
    unittest.main()
