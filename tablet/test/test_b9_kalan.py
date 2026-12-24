"""B9'un kalanı (ADR-036; GEL-027 §4.2 ve §4.4): model yokken sayıya ve sahibin koyduğu sınıra dayalı hüküm, eş anlamlı söz, iki
kaydı birleştirme, modelin cevabından kalan kısa bilgi, akademik kapılar. İlk sınıflar sohbetten, son sınıf zor sözlerle."""
import unittest
from datetime import date

import atolye
import bilgi_kasasi
import cikarim
import kiyas
import memory_unify
import modelsiz
import test_workflow_operations as fixtures
import vade
import workspace_tools as studio
from deneme_duzeni import MAKALELER, Atolye
from test_b10_oda_verisi import kayitlar
from test_b9_modelsiz_cevap import Deneme, kota_dolu


class Hukum(Deneme):
    def test_iki_donem_ve_sahibin_siniri(self):
        """"Bu ay geçen aydan çok mu harcadık?": kayıttaki iki sayı, farkı ve hüküm; modele gidilmez."""
        with Atolye(key=False, ag=True) as a:
            work = a.eser('Matbaa', rooms=('ledger',))
            for step in ({'action': 'limit', 'cents': 200_000}, {'action': 'cost', 'cents': 90_000, 'note': 'Kâğıt'}):
                self.assertNotIn('hata', a.api('/api/ekip-butce', {'work': work, **step}))
            a.gun_gecsin(vade.today().day + 10, tablolar=('company_costs',))  # geçen ay girilmiş gider
            kayitlar(a)
            self.fiyat_bekle(a)
            self.soyle(a, 'Karar: Kıyı Bülteni eserinde marj %25’in altına inmesin')
            wrong = {}
            for said, marks in (
                    ('bu ay geçen aydan çok mu harcadık?', ('Evet', '1.847,50 TL', '900 TL', '947,50 TL', '%105 fazla')),
                    ('geçen aya göre daha az mı harcadık?', ('Hayır', '1.847,50 TL', '900 TL')),
                    ('bitcoin geçen aya göre arttı mı?', ('Evet', '98.765,00')),
                    ('%16 marjla iş alalım mı?', ('%25’in altına inmesin', '%16', '9 puan altında', 'uymuyor')),
                    ('%30 marjla iş alalım mı?', ('%30', 'kuralına uyuyor')),
                    ('Kıyı Bülteni bütçesini aştık mı?', ('Hayır', '9.000 TL', '7.765,50 TL kaldı'))):
                reply = self.soyle(a, said)
                wrong[said] = [m for m in marks if m not in reply]
            self.assertEqual({k: v for k, v in wrong.items() if v}, {})
            self.assertEqual(a.istemler(''), [])


class Birlestirme(Deneme):
    def test_es_anlam_ve_iki_kayit(self):
        with Atolye(key=False) as a:
            for said in ('Yeğenimin adı Deniz', 'yeğenim İzmir’de oturuyor', 'Deniz bu yıl liseye başladı', 'tekneyi 2019 yılında almıştım',
                         'kardeşim 1990 doğumlu', 'babam eskiden hekimdi', 'bugün hava çok güzel'):
                self.soyle(a, said)
            today = vade.today()
            grade = 9 + (0 if today.month >= 9 else 1) + 1 - (0 if today.month >= 9 else 1)
            wrong = {}
            for said, marks in (
                    ('yeğenim nerede yaşıyor?', ('İzmir’de oturuyor',)),
                    ('Deniz nerede yaşıyor?', ('İzmir’de oturuyor', 'Deniz')),
                    ('Deniz gelecek yıl kaçıncı sınıfta olacak?', ('bu yıl liseye başladı', f'{grade}. sınıfta')),
                    ('yeğenim gelecek yıl kaçıncı sınıfta olacak?', ('bu yıl liseye başladı', f'{grade}. sınıfta')),
                    ('tekneyi alalı kaç yıl oldu?', ('2019', f'{today.year - 2019} yıl')),
                    ('kardeşim kaç yaşında?', ('1990 doğumlu', str(today.year - 1990))),
                    ('babam doktor muydu?', ('hekimdi',))):
                reply = self.soyle(a, said)
                wrong[said] = [m for m in marks if m not in reply]
            self.assertEqual({k: v for k, v in wrong.items() if v}, {})


class ModeldenKalan(Deneme):
    def test_modelin_cevabi_ozuyle_saklanir_kaynaksizsa_soylenir(self):
        """Model varken verilen genel bilgi, kota dolunca başka bir soruya da cevap olur; kaynağı yoksa bunu söyler."""
        cevaplar = {'Galata': 'Galata Kulesi 1348 yılında Cenevizliler tarafından yaptırıldı. Yüksekliği yaklaşık 67 metredir. İstersen tarihini de anlatırım.',
                    'yeğen': 'Yeğenin 12 yaşında olmalı.', 'sence': 'Bence Galata en güzeli.'}
        with Atolye(ag=True) as a:
            a.gemini.sohbet = lambda said: next((v for k, v in cevaplar.items() if k in said), '')
            for said in ('Galata Kulesi ne zaman yapıldı?', 'yeğenim kaç yaşında?', 'sence en güzel kule hangisi?'):
                self.soyle(a, said)
            saved = a.oku("SELECT metin,dogrula FROM kasa_parca p JOIN kasa_kaynak k ON k.ref=p.ref WHERE k.tur='cevap'")
            print('kasada:', saved)
            self.assertEqual(len(saved), 1)  # kişisel soru ve görüş saklanmaz
            self.assertIn('67 metre', saved[0][0])
            self.assertNotIn('İstersen', saved[0][0])
            a.gemini.status = kota_dolu
            reply = self.soyle(a, 'Galata Kulesi kaç metre?')
            self.assertIn('67 metre', reply)
            self.assertIn('doğrulanmalı', reply)

    def test_akademik_kapi_sohbette(self):
        MAKALELER['uyku'] = [('Uyku eksikliği ve hafıza', 2021), ('Uyku süresi ile hafıza arasındaki ilişki', 2018)]
        try:
            with Atolye(key=False, ag=True) as a:
                reply = self.soyle(a, 'uyku eksikliği hafızayı etkiler mi?')
                self.assertIn('Uyku eksikliği ve hafıza (2021)', reply)
                self.assertIn('https://doi.org/10.1234/', reply)
                self.assertIn('döneceğim', reply)  # yayının adı cevap değildir
                reply = self.soyle(a, 'uyku ve hafıza hakkında bilimsel makale var mı?')
                self.assertIn('https://doi.org/10.1234/', reply)
                self.assertNotIn('döneceğim', reply)
                n = a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='crossref'")[0][0]
                self.assertNotIn('doi.org', self.soyle(a, 'uyku farz mı?'))  # dinî hüküm sorusuna yayınla da cevap verilmez
                self.soyle(a, 'kardeşim neden uyku uyumuyor?')  # kişisel soru dışarı çıkmaz
                self.assertEqual(a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='crossref'")[0][0], n)
        finally:
            MAKALELER.clear()


class Sozler(unittest.TestCase):
    """Zor sözler: neye hüküm verir, neye susar (salt okunur; kayıtlar gerçek işlevlerle girilir)."""
    GUN = date(2026, 12, 24)

    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def konus(self, db, *turns):
        for said, day in turns:
            turn = studio.identifier()
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       (turn, turn, said, 'Anladım.', 'local', '', 0, '', day + 'T10:00:00+00:00'))

    def test_iki_kaydi_birlestirir_dayanagini_soyler(self):
        with atolye.database() as db:
            self.konus(db, ('Yeğenimin adı Deniz', '2025-09-10'), ('Deniz bu yıl liseye başladı', '2025-09-20'), ('Ela 8 yaşında', '2024-10-02'),
                       ('kardeşimin doğum günü 5 Mayıs', '2026-01-03'), ('ben 1980 doğumluyum', '2026-01-05'), ('yeğenim 2010 doğumlu', '2026-01-06'),
                       ('dün denize girdim', '2026-08-07'), ('toplantı 12 Ocak’ta', '2026-12-20'), ('Selin seneye liseye başlayacak', '2026-03-14'),
                       ('kızım 5. sınıfı bitirdi', '2026-06-20'), ('abim geçen yıl evlendi', '2026-03-11'), ('komşum Ayşe hemşire', '2026-03-06'),
                       ('komşum Veli emekli', '2026-03-07'), ('Veli 70 yaşında', '2026-03-07'), ('müşteri 16 yaşında bir çırak arıyor dedi', '2026-03-05'))
            for said, want in (('Deniz kaçıncı sınıfta?', '10. sınıfta'), ('yeğenim gelecek yıl kaça gidecek?', '11. sınıfta'), ('Deniz kaç yaşında?', '15 ya da 16'),
                               ('Ela kaç yaşında?', '10 ya da 11'), ('kaç yaşındayım?', '45 ya da 46'), ('yeğenim benden kaç yaş küçük?', '30 yaş küçük'),
                               ('kardeşimin doğum gününe kaç gün var?', '132 gün var: 5 Mayıs 2027'), ('toplantıya kaç gün kaldı?', '19 gün var: 12 Ocak 2027'),
                               ('denize gireli kaç gün oldu?', '140 gün'), ('Selin kaçıncı sınıfta?', ' 9. sınıfta'), ('kızım kaçıncı sınıfa geçti?', ' 6. sınıfta'),
                               ('abim evleneli kaç yıl oldu?', '1 yıl')):
                reply = cikarim.birlestir(db, said, self.GUN)
                self.assertIn(want, reply, said)
                self.assertIn('demiştin', reply, said)  # dayanağı her zaman yanında
            for said in ('komşum kaç yaşında?', 'çırak kaç yaşında?', 'dünya kaç yaşında?', 'Atatürk kaç yaşında öldü?', 'kaç yaşında ehliyet alınır?', 'Mete kaçıncı sınıfta?',
                         'işi bitirmeye kaç gün var?', 'kaç gün oldu?', 'yılbaşına kaç gün var?', 'pasta kaç dakikada pişer?'):
                self.assertEqual(cikarim.birlestir(db, said, self.GUN), '', said)

    def test_es_anlamli_soz_iki_yonde_bulunur_yanlisa_uymaz(self):
        with atolye.database() as db:
            self.konus(db, ('yeğenim İzmir’de oturuyor', '2026-01-01'), ('babam otomobili sattı', '2026-01-02'), ('karımın doğum günü 3 Mart', '2026-01-03'),
                       ('kardeşim bankada çalışıyor', '2026-01-04'), ('ağabeyim Bursa’da yaşıyor', '2026-01-05'), ('dayım yaşlandı artık', '2026-01-06'))
            for said, want in (('yeğenim nerede yaşıyor?', 'İzmir'), ('babam arabayı sattı mı?', 'otomobili'), ('eşimin doğum günü ne zaman?', '3 Mart'),
                               ('kardeşim nerede görevli?', 'bankada'), ('abim nerede oturuyor?', 'Bursa')):
                self.assertIn(want, modelsiz.konusma(db, said), said)
            for said in ('dayım nerede yaşıyor?', 'dayım kaç yaşında?', 'yeğenim nerede çalışıyor?'):
                self.assertEqual(modelsiz.konusma(db, said), '', said)

    def test_donem_karsilastirmasi_ve_sinir(self):
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Kıyı', 'kind': 'Diğer', 'rooms': ['Redaktör', 'ledger']})
            for n, (day, cents) in enumerate((('2026-12-10', 120_000), ('2026-11-03', 50_000), ('2026-11-28', 100_000), ('2026-10-05', 30_000))):
                db.execute('INSERT INTO company_costs VALUES(?,?,?,?,?)', (f'{n:032x}', work, cents, 'Matbaa', day + 'T09:00:00+00:00'))
            for note in ('marj %25’in altına inmesin', 'videolar sekiz dakikayı geçmesin', 'ayda 1.000 TL’den fazla harcamayalım', '3.000 TL altı iş kabul etmiyoruz'):
                memory_unify.save_from_chat(db, {'work': work, 'room': '', 'note': note})
            for said, want in (('bu ay geçen aydan çok mu harcadık?', 'Şimdilik hayır. '), ('geçen ay önceki aydan fazla mı harcadık?', 'Evet. '),
                               ('kasımda ekimden az mı harcadık?', 'Hayır. '), ('bu ayki giderleri geçen ayla karşılaştır', 'Bu ay (Aralık 2026): 1.200 TL'),
                               ('bu yıl geçen yıldan çok mu harcadık?', 'karşılaştıramam'), ('bu ay geçen aydan çok mu kazandık?', 'gelir kaydı yok')):
                reply = kiyas.donem(db, said, self.GUN)
                self.assertTrue(reply.startswith(want) or want in reply and not reply.startswith(('Evet', 'Hayır')), f'{said}: {reply}')
            for said in ('bugün hava dünden daha mı sıcak?', 'bu yıl geçen yıldan daha yorgunum', 'bu ay geçen aydan çok mu yağmur yağdı?', 'bu ay ne kadar harcadık?',
                         'bugün dünden daha iyiyim', 'harcamalar neden geçen aydan fazla?'):
                self.assertEqual(kiyas.donem(db, said, self.GUN), '', said)
            for said, want in (('marj %16 çıktı, girelim mi?', '9 puan altında'), ('Kıyı’da on dakikalık video olur mu?', '2 dakika üstünde'), ('yedi dakikalık video olur mu?', 'uyuyor'),
                               ('2.500 liraya iş alalım mı?', '500 TL altında'), ('bu ay harcama sınırını aştık mı?', 'Bu ay harcanan 1.200 TL sınırın 200 TL üstünde')):
                self.assertIn(want, kiyas.sinir(db, said, self.GUN), said)
            for said in ('enflasyon %40 mı?', 'yumurta sekiz dakikada haşlanır mı?', 'on dakika sonra çıkalım mı?', '%50 indirim var mı?', '3 TL kaç dolar?', 'marj nedir?'):
                self.assertEqual(kiyas.sinir(db, said, self.GUN), '', said)

    def test_sinir_cumlesi(self):
        for said, want in (('%25 altına girme', ('en az', 25, '%')), ('videolar sekiz dakikayı geçmesin', ('en çok', 8, 'dakika')), ('en çok iki paragraf olsun', ('en çok', 2, 'paragraf')),
                           ('giderler ayda 10 bin TL’yi aşmasın', ('en çok', 10_000, 'TL')), ('marj yüzde yirmi beşin altına düşmesin', ('en az', 25, '%')),
                           ('60 saniyeden kısa olmasın', ('en az', 60, 'saniye')), ('15.000 TL altı iş kabul etmiyoruz', ('en az', 15_000, 'TL')),
                           ('iki paragraf olsun', None), ('kapak iki renk olsun', None), ('üç günden önce yayınlama', None)):
            self.assertEqual(kiyas.kural(said), want, said)

    def test_kasadaki_kaynaklar_uyusuyor_mu(self):
        cards = (('Everest', 'wikipedia', 'Everest dünyanın en yüksek dağıdır. Everest’in yüksekliği 8.849 metredir.'), ('Everest Ölçümü', 'crossref', 'Everest yüksekliği 8.848 metre olarak ölçüldü.'),
                 ('Himalaya', 'haber', 'Everest yüksekliği 8.611 metre diye yazıldı.'), ('Matbaa', 'openalex', 'Matbaa 1450 yılında icat edildi.'), ('Matbaa Tarihi', 'crossref', 'Matbaa 1440 yılında icat edildi.'))
        with atolye.database() as db:
            for n, (title, kind, text) in enumerate(cards):
                bilgi_kasasi.yaz(db, f'acik:{kind}:{n}', kind, [('', text)], ad=title, url=f'https://example.org/{n}', imza='1')
            reply = modelsiz.kasadan(db, 'Everest’in yüksekliği kaç metre?')
            self.assertIn('Kasadaki 3 kaynağın 2 tanesi bunu söylüyor, 1 tanesi (haber) başka söylüyor', reply)
            self.assertNotIn('8.611', reply)  # dayanağı zayıf olanın sayısı öne çıkmaz (B3)
            reply = modelsiz.kasadan(db, 'matbaa ne zaman icat edildi?')  # aynı derecede iki kaynak: ikisi de görünür
            self.assertIn('Kaynaklar çelişiyor', reply)
            self.assertTrue('1450' in reply and '1440' in reply, reply)

    def test_modelin_cevabindan_ne_saklanir(self):
        def kasada():
            with atolye.database() as db:
                return db.execute("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='cevap'").fetchone()[0]
        for said, answer in (('oruç neden tutulur?', 'Oruç her Müslümana farzdır.'), ('kardeşim neden kızdı?', 'Kardeşin yorgun olduğu için kızmış olabilir.'),
                             ('sence ışık neden önemli?', 'Işık önemlidir çünkü görmeyi sağlar.'), ('martılar neden bağırır?', 'Bunu bilmiyorum, emin değilim.'),
                             ('bugün hava nasıl?', 'Hava bugün güneşli görünüyor, dışarı çık.'), ('merhaba', 'Merhaba, bugün nasılsın, neler yapıyorsun?')):
            self.assertEqual((modelsiz.ogren(atolye.database, said, answer), kasada()), (0, 0), said)
        self.assertEqual(modelsiz.ogren(atolye.database, 'martılar neden bağırır?', 'Martılar yerlerini haber vermek için bağırır. Kaynak: https://example.org/marti.'), 1)
        with atolye.database() as db:
            self.assertEqual(tuple(db.execute("SELECT p.dogrula,k.url FROM kasa_parca p JOIN kasa_kaynak k ON k.ref=p.ref WHERE k.tur='cevap'").fetchone()), (0, 'https://example.org/marti'))
        self.assertEqual(kasada(), 1)
        with atolye.database() as db:  # "yıl" sözü ortak diye genel soru bizim işimiz sayılmaz
            self.konus(db, ('tekneyi 2019 yılında almıştım', '2026-01-04'))
            self.assertTrue(modelsiz._genel(db, 'Galata Kulesi kaç yılında yapıldı?'))
            self.assertFalse(modelsiz._genel(db, 'tekne kaç yılında yapıldı?'))


if __name__ == '__main__':
    unittest.main()
