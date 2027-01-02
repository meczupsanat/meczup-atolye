"""ADR-070: gereksiz iş sorusu, durum sözünün işe dönmesi, işin adı, "şifre" geçen haber."""
import unittest

import atolye
import meczup_intent
import owner_waiting
import trust_system
from deneme_duzeni import Atolye


class SozTest(unittest.TestCase):
    def test_ne_yapilacagi_belli_olmayan_soz_is_sorulmaz(self):
        for soz in ('yarın yapalım', 'öyle yapsak güzel olur', 'sen ne yaparsan yap güzel olur', 'bunu sonra yazalım'):
            self.assertEqual(meczup_intent.classify(soz)['kind'], 'chat', soz)
        for soz in ('bir kapak hazırlayalım', 'deniz fenerleri üzerine yazalım', 'yeni şiir yazmam lazım', 'şu haberi inceleyelim', 'bunu araştırır mısın'):
            self.assertEqual(meczup_intent.classify(soz)['kind'], 'ask', soz)

    def test_durum_sozu(self):
        for soz in ('Model şu an cevap vermiyor: Hydrogen az önce ücretsiz kota doldu.', 'İşi aldım. Ücretsiz kota şu an dolu; açılınca kendim başlarım.',
                    'Tamam, başlıyorum. Eser: Kıyı. Sonucu buraya getireceğim.'):
            self.assertTrue(meczup_intent.durum_sozu(soz), soz)
        for soz in ('Fener için üç bölümlük bir yazı dizisi öneririm; ilki bekçiyi anlatır.', 'Bu modelin dansı güzel, kapağa koyabiliriz.'):
            self.assertFalse(meczup_intent.durum_sozu(soz), soz)

    def test_sifre_gecen_haber(self):
        hesap = lambda t: any(rx.search(trust_system._folded(t)) for rx in trust_system.TEXT_RULES['hesap'])
        self.assertFalse(hesap('Kuantum bilgisayarlar şifreleri kırabilir mi?'))
        self.assertFalse(hesap('Uzmanlar şifreleme göçünün takvimini anlattı'))
        self.assertTrue(hesap('Şifremi unuttum') and hesap('Şifreni değiştir') and hesap('hesabımı kapatıyorum'))


class SohbetTest(unittest.TestCase):
    def test_gecilen_soru_onayda_birikmez_ve_sonucta_isin_adi_var(self):
        with Atolye(kural=True) as a:
            sorular = lambda: [i for i in a.api('/api/bugun')['items'] if i['kind'] == 'chat_offer']
            a.soyle('Deniz fenerleri için bir kapak hazırlayalım')
            self.assertEqual(len(sorular()), 1)
            a.soyle('Bugün hava çok güzel')
            self.assertEqual(sorular(), [])
            a.ver('Kuş evleri üzerine kısa bir yazı yaz')
            state = a.bekle(lambda: (s := a.api('/api/meczup-sohbet'))['isler'] and s, 20)
            self.assertIn('Kuş evleri', str(state['isler']))

    def test_durum_sozu_ise_cevrilemez(self):
        with Atolye() as a:
            a.gemini.tepki = lambda model: (0, 429)
            a.soyle('Kuş evleri hakkında ne düşünüyorsun?')
            a.soyle('Deniz fenerleri üzerine kısa bir yazı hazırla')
            kimlik, cevap = a.oku("SELECT id,answer FROM meczup_conversation WHERE answer LIKE 'İşi aldım%'")[0]
            once = a.oku('SELECT COUNT(*) FROM meczup_plan_waits')
            out = a.api('/api/hiyerarsi-islem', {'action': 'chat_convert', 'conversation': 'meczup', 'items': [{'turn': kimlik, 'side': 'answer', 'text': cevap}]})
            self.assertIn('işe çevrilecek bir şey yok', str(out))
            self.assertEqual(a.oku('SELECT COUNT(*) FROM meczup_plan_waits'), once)


if __name__ == '__main__':
    unittest.main()
