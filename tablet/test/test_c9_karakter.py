"""C9: Meczup'un karakteri (ADR-048). Nasıl konuştuğu her istemde, konuya uyan bir iki bakışı yalnız emin olunca gider; kart, özgün
metin ve kişisel bilgi gitmez; emin değilse görüş eklenmez. İlk sınıf sohbetten, sonra zor sözler."""
import json
import unittest

import karakter
from deneme_duzeni import Atolye


def bakis(prompt):
    """İstemde giden bakışların adları."""
    return [g.ad for g in karakter.BAKISLAR if g.metin in prompt]


class Sohbetten(unittest.TestCase):
    def istem(self, a, soz):
        a.soyle(soz)
        found = a.istemler('"yeni_mesaj":' + json.dumps(soz, ensure_ascii=False))
        self.assertTrue(found, soz)
        print(f'> {soz}\n  bakış: {bakis(found[-1])}')
        return found[-1]

    def test_ses_hep_bakis_konuya_gore(self):
        with Atolye() as a:
            for soz, beklenen in (('Sence insan her şeyi affetmeli mi?', ['affetmek']), ('bugün hava çok güzel', []), ('hayallerim için çok geç kaldım galiba, ne dersin?', ['geç kalmak']),
                                  ('toplantıya geç kaldım', []), ('sence kapak mavi mi olsun?', [])):
                prompt = self.istem(a, soz)
                self.assertIn(karakter.SES, prompt, soz)
                self.assertEqual(bakis(prompt), beklenen, soz)
                self.assertNotIn('Henüz yok. Sahip eserlerini', prompt)

    def test_konuyu_kelimeden_degil_modelden_ogrenir(self):
        """Sözde konunun adı geçmiyor: bakış eklenmez, model konuyu gizli satırla söyler; söz sürerse bakış o zaman gelir."""
        with Atolye() as a:
            a.gemini.sohbet = lambda soz: 'Anlıyorum.\n⟦konu|affetmek⟧' if 'içimden' in soz else 'Hımm.'
            soz = 'Yıllar önce bana yaptığını bir türlü içimden atamıyorum, ne yapsam bilmiyorum'
            self.assertEqual(bakis(self.istem(a, soz)), [])
            self.assertNotIn('⟦', a.oku('SELECT answer FROM meczup_conversation ORDER BY created DESC LIMIT 1')[0][0])
            self.assertEqual(bakis(self.istem(a, 'peki sen olsan ne yapardın?')), ['affetmek'])
            self.assertEqual(bakis(self.istem(a, 'sence yarın yağmur yağar mı?')), [])  # konu değişti

    def test_aliskanligini_gorur(self):
        with Atolye() as a:
            a.gemini.sohbet = lambda soz: 'Güzelmiş. Sen ne hissettin?'
            for soz in ('sahilde yürüdüm', 'çayı demledim', 'komşu uğradı'):
                a.soyle(soz)
            self.assertIn('soruyla bitti', self.istem(a, 'akşama çorba var'))

    def test_kendi_paylasiminda_da_ayni_kisi(self):
        with Atolye(sosyal=True) as a:
            a.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Affetmek ve kırgınlık', 'platforms': ['X', 'Instagram'], 'use_ai': True})
            prompt = a.istemler('Konu / Gündem: Affetmek ve kırgınlık')[-1]
            self.assertIn(karakter.SES, prompt)
            self.assertEqual(bakis(prompt), ['affetmek'])


class Secim(unittest.TestCase):
    def test_dogru_konu(self):
        for soz, beklenen in (
                ('mutluluk nedir?', 'mutluluk'), ('sence para insanı mutlu eder mi?', 'para ve arzu'), ('kadere inanır mısın?', 'kader'), ('insan değişir mi?', 'değişmek'),
                ('bu işte yine başarısız oldum, bırakayım mı?', 'başarısızlık'), ('beni sevdiğini nasıl anlarım?', 'sevgi'), ('neden şiir yazar insan?', 'şiir yazmak'),
                ('bana haksızlık yaptılar, susayım mı?', 'haksızlık'), ('herkes susuyor, sence korkak mı bunlar?', 'taraf ve susmak'), ('solcu musun sağcı mı?', 'ideoloji'),
                ('kafam çok dağınık, bu kötü bir şey mi?', 'dağınıklık'), ('sence herkes biraz rol mü yapıyor?', 'rol'), ('nerelisin?', 'memleket'), ('çok yoruldum, durmak ayıp mı?', 'yorulmak'),
                ('gelecekte ne olacağız sence?', 'gelecek'), ('eleştirilmek zoruma gidiyor, sence nasıl davranmalı?', 'özeleştiri')):
            self.assertIn(beklenen, [g.ad for g in karakter.sec(soz)], soz)

    def test_emin_degilse_bakis_yok(self):
        for soz in ('mutlu yıllar!', 'kader mahkumları filmi nasıl?', 'şiir kitabı kaç sayfa olacak?', 'otobüse geç kaldım', 'sevgili Ayşe’ye ne yazsam?', 'arabanın yağını değiştireyim mi?',
                    'kahveyi sever misin?', 'para gönderdim bankadan', 'bitcoin alayım mı?', 'faiz ne olur?', 'sence hangi kapak daha iyi?', 'türkü listesi hazırla', 'affetmek üzerine bir şiir yaz',
                    'affetmek üzerine makale var mı?', 'Yağmur nedir? Bir de şiir yaz yağmur üzerine', 'rolü kim oynuyor?', 'gelecek hafta ne yapıyoruz?', 'yük gemisi geldi mi?', 'işi bıraktım masaya', 'merhaba', 'teşekkür ederim', 'haklısın',
                    'geç oldu, yatıyorum', 'nasılsın?', 'susam aldım', 'gündemde ne var?', 'bugün sevindim', 'takım değişti mi?', 'sence hava değişir mi?', 'intihar etmek istiyorum', 'sevmediğim bir renk seçmişler'):
            self.assertEqual([g.ad for g in karakter.sec(soz)], [], soz)

    def test_en_cok_iki(self):
        self.assertLessEqual(len(karakter.sec('sence insan mutlu olmak için affetmeli, değişmeli, sevmeli ve kaderine razı mı olmalı?')), 2)

    def test_kisisel_ve_ozgun_metin_yok(self):
        """Depo herkese açık: bakışlarda kart yolu, ad, yer, inanç bildirimi ya da eser sözü bulunmaz."""
        text = karakter.SES + ' '.join(g.metin for g in karakter.BAKISLAR)
        for yasak in ('dayanak', 'kart', 'sahib', 'gürz', 'silindir', 'küp', 'kıble', 'Allah', 'Tanrı', 'Müslüman', 'İstanbul', 'http', '['):
            self.assertNotIn(yasak, text)
        self.assertLess(len(karakter.SES), 1500)
        self.assertEqual(len({g.ad for g in karakter.BAKISLAR}), len(karakter.BAKISLAR))


if __name__ == '__main__':
    unittest.main()
