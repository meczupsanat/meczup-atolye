"""ADR-074: Meczup "vereyim mi?" deyip "ver" cevabını alınca iş gerçekten açılır; açılmamış işe "veriyorum" demez.

Sahibin 1 Ocak 2027 gecesi tablette yaşadığı konuşma (yılbaşı mesajını paylaşamadı)."""
import unittest

import meczup_intent
from deneme_duzeni import Atolye

AC = '**Merhaba** eseri altında açık bir iş görünmüyor.\n\nYeni yıl ve ilk merhaba metnini Yazı Atölyesi ile Sosyal Medya odasına şimdi açmamı ister misin?'
VER = 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını şimdi Yazı ve Sosyal Medya odalarına vereyim mi?'
SOZ = 'Merhaba eserinin yeni yıl ve ilk merhaba metni için Yazı Atölyesi ile Sosyal Medya odasını devreye alıyorum. Taslaklar hazırlandığında masana gelecek.'
ISLER = 'SELECT g.goal,w.title FROM autonomous_goals g LEFT JOIN works w ON w.id=g.work'
ACIK = ('launched', 'waiting')  # waiting: iş alındı, planı arka planda kuruluyor


class Sohbet(unittest.TestCase):
    acik = None

    def kapat(self):
        if self.acik:
            self.acik, a = None, self.acik
            a.__exit__(None, None, None)

    def tearDown(self):
        self.kapat()

    def konus(self, soru, *sozler):
        self.kapat()
        self.acik = Atolye()
        a = self.acik.__enter__()
        a.eser('Merhaba')
        a.eser('Başka bir eser')
        a.gemini.sohbet = lambda p: soru
        a.soyle('Yeni yıl için bir şey yapsak mı, ne dersin?')
        a.gemini.sohbet = lambda p: SOZ
        for soz in sozler:
            cevap = a.soyle(soz)
        return a, cevap

    def test_kendi_sorusuna_verilen_cevap_isi_acar(self):
        for soru, soz in ((AC, 'başlat hadi hızlı'), (AC, 'Aç lan artık'), (VER, 'ver'), (VER, 'evet'), (VER, 'tamam hadi ver artık')):
            with self.subTest(soz=soz):
                a, cevap = self.konus(soru, soz)
                self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)
                isler = a.bekle(lambda: a.oku(ISLER), 30)
                self.assertEqual([t for _, t in isler], ['Merhaba'])
                self.assertIn('eni yıl ve ilk merhaba', isler[0][0].splitlines()[0])
                self.assertNotIn('lan', isler[0][0].splitlines()[0])  # sinirle söylenen söz işin adı olmaz

    def test_tam_cumle_de_isi_dogru_eserde_acar(self):
        a, cevap = self.konus('Buradayım.', 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını Yazı Atölyesi ve Sosyal Medya odalarına ver')
        self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)
        self.assertEqual([t for _, t in a.bekle(lambda: a.oku(ISLER), 30)], ['Merhaba'])

    def test_neden_baslatmadin_da_basla_demektir(self):
        a, cevap = self.konus(AC, '3 mesaj önce kararlaştırdık ya, neden başlatmadın işi ?')
        self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)

    def test_acilmamis_ise_actim_demez(self):
        a, cevap = self.konus('Yılbaşı güzel bir başlangıç olur.', 'Yılbaşı için aklımda bir şeyler var, bakalım')
        self.assertNotIn('devreye alıyorum', cevap['reply'])
        self.assertIn('Daha başlatmadım', cevap['reply'])
        self.assertEqual((cevap.get('launch') or {}).get('state'), 'offered')
        cevap = a.soyle('başlat hadi')
        self.assertIn((cevap.get('launch') or {}).get('state'), ACIK, cevap)
        self.assertIn('yeni yıl ve ilk merhaba', a.bekle(lambda: a.oku(ISLER), 30)[0][0])

    def test_araya_soz_girdiyse_tamam_eski_soruyu_baslatmaz(self):
        a, _ = self.konus('Yılbaşı güzel bir başlangıç olur.', 'Yılbaşı için aklımda bir şeyler var, bakalım')
        a.gemini.sohbet = lambda p: 'Evet, hava yarın soğuyor.'
        a.soyle('Hava soğudu mu orada?')
        cevap = a.soyle('tamam')
        self.assertNotIn((cevap.get('launch') or {}).get('state'), ACIK)
        self.assertEqual(a.oku(ISLER), [])

    def test_hayir_ve_baska_soz_isi_acmaz(self):
        for soz in ('hayır', 'Bugün hava çok güzel', 'ver ama önce bir şey soracağım'):
            with self.subTest(soz=soz):
                a, cevap = self.konus('Buradayım.' if soz.startswith('Bugün') else VER, soz)
                self.assertNotIn((cevap.get('launch') or {}).get('state'), ACIK)
                self.assertEqual(a.oku(ISLER), [])


class Soru(unittest.TestCase):
    def test_hangi_soru_is_teklifidir(self):
        for text, want in ((VER, 'Merhaba eseri için yeni yıl ve ilk merhaba taslaklarını şimdi Yazı ve Sosyal Medya odalarına ver'),
                           ('Olur.\n\nKapak metnini hazırlayayım mı?', 'Kapak metnini hazırla'), ('Kısa bir tanıtım yazısı yazmamı ister misin?', 'Kısa bir tanıtım yazısı yaz'),
                           ('Taslakları Yazı Atölyesi’ne doğrudan iş olarak kaydedeyim mi?', 'Taslakları Yazı Atölyesi’ne doğrudan iş olarak kaydet'),
                           ('İki klip için senaryo çıkarayım mı?', 'İki klip için senaryo çıkar')):
            self.assertEqual(meczup_intent.teklif(text), want)
        for text in ('Bunu paylaşayım mı?', 'Paylaşımı sileyim mi?', 'Metni yazayım mı, yoksa kapağı mı çizeyim?', 'Nasılsın?', 'Sana kısaca anlatayım mı?', 'Metni yazayım mı? Sen karar ver.',
                     'Pencereyi açayım mı?', 'Bunu Merhaba kararı olarak ekleyeyim mi?'):
            self.assertEqual(meczup_intent.teklif(text), '', text)

    def test_hangi_soz_onaydir(self):
        for soz in ('ver', 'evet', 'Aç lan artık', 'başlat hadi hızlı', 'tamam', 'olur yap', 'hadi başla ya', 'evet lütfen hemen', 'yaz bakalım', 'hala başlatmadın mı ?'):
            self.assertTrue(meczup_intent.onay(soz), soz)
        for soz in ('hayır', 'verme', 'artık', 'ver ama kısa olsun', 'evet mi hayır mı', 'ne dersin', 'başka zaman', 'tamam da sonra', 'vermeni istemedim'):
            self.assertFalse(meczup_intent.onay(soz), soz)


if __name__ == '__main__':
    unittest.main()
