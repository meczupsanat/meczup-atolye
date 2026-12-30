"""Tur 7 (ADR-059): tek model tıkanınca Atölye durmaz. Sohbetin son yedeği Flash-Lite'tır; odaların ve arka planın işi de geç
kalan modelden ücretsiz yedeğe geçer, az önce geç kalan modelden yeniden başlamaz. Gerçek sunucu, taklit model."""
import unittest
from unittest.mock import patch

import atolye
import model_hali
from test_t1_sohbet_takilmasin import FLASH, HELIUM, HYDROGEN, Duzen

LITE = 'gemini-3.5-flash-lite'


class SohbetinSonYedegi(unittest.TestCase):
    def test_hepsi_hata_verirse_flash_lite_konusur(self):
        """Gerçekte görüldü (30 Kasım 2026): Hydrogen ve Flash 503 verirken Flash-Lite aynı anahtarla cevap veriyordu."""
        with Duzen() as a:
            a.gemini.tepki = lambda model: (0, 200 if model == LITE else 503)
            reply, _, calls = a.sohbet()
            self.assertIn('Seni duydum', reply)
            self.assertEqual([c['model'] for c in calls], [HELIUM, HYDROGEN, FLASH, LITE])
            self.assertEqual(a.cubuk()['level'], 'ok')

    def test_ikisi_susarsa_flash_lite_konusur(self):
        with Duzen() as a:
            a.gemini.tepki = lambda model: (0 if model == LITE else 8, 200)
            reply, took, calls = a.sohbet()
            self.assertIn('Seni duydum', reply)
            self.assertEqual([c['model'] for c in calls], [HELIUM, FLASH, LITE])
            self.assertLess(took, 9)


class IsDeGecer(unittest.TestCase):
    """Sohbet dışındaki çağrı (oda işi, gündem, planlama)."""
    def setUp(self):
        model_hali.sifirla()
        self.addCleanup(model_hali.sifirla)
        for name, value in {'API_KEY': 'ucretsiz', 'API_KEY_PAID': 'ucretli', 'GEMINI_CATALOG': frozenset((HELIUM, HYDROGEN, FLASH, LITE))}.items():
            self.enterContext(patch.object(atolye, name, value))
        self.enterContext(patch.object(atolye, 'gemini_key_for', lambda *a, **k: atolye.API_KEY))

    def sor(self, cevap, **kw):
        asked = []

        def once(model, *a, key=None, **k):
            asked.append((model, key))
            out = cevap(model)
            if isinstance(out, Exception):
                if isinstance(out, atolye.GeminiTimeout):
                    model_hali.yaz(model, 'sure')
                raise out
            return out
        with patch.object(atolye, '_ask_gemini_once', once):
            try:
                return atolye._ask_gemini_routed(HELIUM, 'Yazıyı hazırla', **kw), asked
            except RuntimeError as exc:
                return exc, asked

    def test_gec_kalan_modelin_isini_yedek_yapar(self):
        cevap = lambda m: atolye.GeminiTimeout('geç') if m == HELIUM else 'oldu'
        self.assertEqual(self.sor(cevap), ('oldu', [(HELIUM, 'ucretsiz'), (FLASH, 'ucretsiz')]))
        # sonraki iş geç kalan modeli yeniden beklemez
        out, asked = self.sor(cevap)
        self.assertEqual((out, len(asked)), ('oldu', 1))
        self.assertNotEqual(asked[0][0], HELIUM)

    def test_en_cok_iki_model_beklenir_ucretliye_gecilmez(self):
        with atolye.paid_scope('meczup'):
            out, asked = self.sor(lambda m: atolye.GeminiTimeout('geç'))
        self.assertIsInstance(out, atolye.GeminiTimeout)
        self.assertEqual(asked, [(HELIUM, 'ucretsiz'), (FLASH, 'ucretsiz')])

    def test_dosyali_is_eskisi_gibi_bekler(self):
        """Ses ve görüntü okuyan uzun iş, süre dolunca başka modele yeniden yüklenmez."""
        out, asked = self.sor(lambda m: atolye.GeminiTimeout('geç'), media_parts=[{'inlineData': {}}])
        self.assertIsInstance(out, atolye.GeminiTimeout)
        self.assertEqual(asked, [(HELIUM, 'ucretsiz')])


if __name__ == '__main__':
    unittest.main()
