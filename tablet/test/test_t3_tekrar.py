"""Tur 3, 0. madde (sahip, 29 Aralık 2026): Meczup son paylaşımlarında kullandığı girişi, kapanışı ve göze çarpan sözleri görür, yenisinde
tekrarlamaz. Yasak söz listesi yoktur; ölçü kendi son metinleridir, haberin kendi sözleri tekrar sayılmaz.

Örneklerdeki haberler uydurmadır."""
import unittest

import deneme_duzeni
from deneme_duzeni import Atolye
from test_yer_secimi import acik, tara

KOPRU, KEDI, SAAT = 'Eski köprü yeniden yaya yolu oluyor', 'Mahalleli sokak kedilerine kışlık yuva yaptı', 'Meydandaki saat kulesi on yıl sonra çalıştı'
BIR = ('Bak şimdi, yıllarca üstünden arabayla geçtiğimiz köprüyü yürüyenlere geri veriyorlar. Geç mi, evet, geç. Vebali de orada '
       'düşenleri görmeyenlerin boynuna.')
IKI = 'Bak şimdi, koca mahalle bir araya gelmiş, sokaktaki kedilere kışlık yuva yapmış. Ben okurken üşüdüğümü unuttum.'
IKI_YENI = 'Sokaktaki kedilere kışlık yuva yapmış bir mahalle var. Okurken üşüdüğümü unuttum, eline sağlık hepsinin.'
UC = 'Meydandaki saat kulesi on yıldır duruyordu, sonunda çalıştırmışlar. Geçen on yılın vebali kimde, onu da biri söylesin.'
UC_YENI = 'Meydandaki saat kulesi on yıldır duruyordu, sonunda çalıştırmışlar. Ben o kulenin altında birini bekleyenleri düşündüm.'


def yaz(**metinler):
    """Konuya göre X metni: ilk istemde ilki, sonrakilerde sıradaki. Öteki yerde söz yoktur."""
    kalan = {konu: list(sira) for konu, sira in metinler.items()}

    def platform(place, prompt):
        haber = prompt.split('HABER (Meczup')[-1].split('>>>')[0] if 'HABER (Meczup' in prompt else ''
        sira = next((s for konu, s in kalan.items() if globals()[konu] in haber), None)
        if place != 'X' or not sira:
            return {'uymuyor': 'sözüm yok'}
        return {'soz': 'kendi sözüm', 'metin': sira.pop(0) if len(sira) > 1 else sira[0]}
    return platform


def x_metni(a, konu):
    card = acik(a, konu)
    return card and [p['body'] for p in card['posts']]


class Sohbetsiz(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)

    def test_son_metinlerini_gorur_girisini_ve_sozunu_tekrarlamaz(self):
        with Atolye(ag=True, sosyal=True, tekrar=True) as a:
            a.gemini.haber = lambda _: ['paylasim']
            a.gemini.platform = yaz(KOPRU=[BIR], KEDI=[IKI, IKI_YENI], SAAT=[UC, UC_YENI])
            a.hesap('x', 'threads')
            tara(a, KOPRU)
            self.assertEqual(x_metni(a, KOPRU), [BIR])
            tara(a, KEDI)
            asked = next(p for p in a.istemler('PLATFORM METİNLERİ') if 'Kaynak başlık: ' + KEDI in p)
            self.assertIn('Geç mi, evet, geç. Vebali', asked)  # yazarken kendi son metni önünde
            self.assertEqual(x_metni(a, KEDI), [IKI_YENI])
            again = [p for p in a.istemler('YENİDEN YAZ') if KEDI in p]
            self.assertEqual(len(again), 1)
            self.assertIn('“bak şimdi”', again[0].lower())

    def test_goze_carpan_tek_sozu_okurken_yakalar(self):
        """Hangi sözün göze çarptığına Meczup okurken karar verir; son metinleri ve onlarla ortak sözler önüne konur."""
        with Atolye(ag=True, sosyal=True, tekrar=True) as a:
            a.gemini.haber = lambda _: ['paylasim']
            a.gemini.platform = yaz(KOPRU=[BIR], SAAT=[UC, UC_YENI])
            a.hesap('x', 'threads')
            tara(a, KOPRU)
            a.gemini.denetim = lambda p: {'X': '“vebal” sözünü az önce de kullandın'} if BIR in p and 'vebali' in p.split(UC)[-1].split('ortak sözler')[-1][:40] else {}
            tara(a, SAAT)
            self.assertEqual(x_metni(a, SAAT), [UC_YENI])


class YerelTekrar(unittest.TestCase):
    """0 token: giriş, kapanış ve dört sözlük kalıp."""

    def tekrar(self, metin, *son, haber=''):
        import meczup_sesi
        return meczup_sesi.tekrar(metin, son, haber)

    def test_tekrarlar(self):
        for metin, son, soz in (
                (IKI, BIR, 'bak şimdi'), ('BAK ŞİMDİ arkadaşlar, bu da oldu.', BIR, 'bak şimdi'),
                ('Dün akşam okudum. Çok mu geç, bilmem; ama geç mi evet geç.', BIR, 'geç mi evet geç'),
                ('Kimse sormuyor. Yoksa biz mi yanlış biliyoruz görevin ölçüsünü?', 'Bu iş böyle mi olur? Biz mi yanlış biliyoruz?', 'biz mi yanlış biliyoruz'),
                ('Yuvalar yapılmış. Siz ne diyorsunuz buna?', 'Köprü açılmış. Peki, siz ne diyorsunuz buna?', 'ne diyorsunuz buna')):
            self.assertIn(soz, self.tekrar(metin, son).lower(), metin)

    def test_tekrar_sayilmayanlar(self):
        haber = 'Merkez Bankası politika faizini yüzde 30 seviyesinde sabit tuttu.'
        for metin, son in (
                (IKI_YENI, BIR), (UC, BIR),  # tek söz yerelde kesilmez, okumaya kalır
                ('Merkez Bankası politika faizini yine değiştirmedi. Cebime baktım, o değişmiş.', 'Merkez Bankası politika faizini açıkladı. Dinledim, anlamadım.'),
                ('Bu kez sevindim. Ne güzel iş.', 'Bu iş canımı sıktı. Bir türlü anlatamadım.'), (BIR, 'Kilidin de ömrü var.')):
            self.assertEqual(self.tekrar(metin, son, haber=haber), '', metin)

    def test_ornek_sozler_kaliba_donusmesin_denir_yasak_listesi_yoktur(self):
        import karakter
        ilk = karakter.paylasim('Köprü', 'Köprü açıldı.')
        self.assertIn('Bak şimdi', ilk)  # hiç kullanmadığı söz serbest
        self.assertNotIn('SON YAZDIKLARIN', ilk)
        self.assertIn(IKI, karakter.paylasim('Köprü', 'Köprü açıldı.', [IKI]))


if __name__ == '__main__':
    unittest.main()
