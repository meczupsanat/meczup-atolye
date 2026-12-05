"""M20 (M3b-3'te bulundu): otomatik görsel jüri Kurgu odasının işi; M2c-b gereği Pro'ya kendiliğinden çıkmaz.

Ücretsiz katmanda Gemini 4 Hydrogen (0 $), Hydrogen yoksa Flash; ücretsiz kota dolunca Flash'a geçişi çağrı yolu
(_ask_gemini_routed) yapar. Eskiden resolve_live_gemini_tier('strong') ile Pro'ya gidiyordu; ücretsiz anahtarla
çalışmıyordu ve kurala aykırıydı.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atolye
import model_catalog
import model_usage
import test_workflow_operations as fixtures
from test_gel024_living_atelier import make_png
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

JURY = json.dumps({
    'score': 7,
    'answers': {key: {'timecode': '00:01.0', 'note': 'Somut not.'} for key in
                ('hook', 'hero_moment', 'generic', 'weakest_five_seconds', 'sound_on_picture', 'words')},
    'fixes': [{'timecode': '00:02.0', 'change': 'İkinci sahneyi kısalt.', 'impact': 'ritim'}],
})


class GorselJuriUcretsizKatmanda(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        _reset_atolye_globals()
        self.addCleanup(_reset_atolye_globals)
        frame = self.fx.asset('sahne-1.png', make_png((20, 28, 46)))
        self.board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.fx.work, 'title': 'Jüri denemesi', 'aspect': '16:9',
            'scenes': [{'asset': frame, 'source_kind': 'painted_frame', 'duration_ms': 2500, 'camera': 'dolly_in'}],
        })

    def jury(self, catalog=None):
        seen = []

        def fake_ask(model, prompt, **kwargs):
            seen.append((model, kwargs.get('purpose')))
            return JURY
        with atolye.GEMINI_CATALOG_LOCK:
            atolye.API_KEY = 'ucretsiz-anahtar'
            atolye.GEMINI_CATALOG = catalog
        with patch.object(atolye, 'ask_gemini', side_effect=fake_ask):
            review = self.fx.api('/api/cinecode-islem', {
                'action': 'ai_jury', 'work': self.fx.work, 'storyboard': self.board['id'], 'use_ai': True})
        return review, seen

    def test_ucretsiz_anahtarla_hydrogen_kullanir_pro_degil(self):
        review, seen = self.jury()
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], model_usage.HYDROGEN)
        self.assertNotEqual(seen[0][0], model_catalog.pick('pro', None))
        self.assertEqual(review['score'], 7)
        self.assertEqual(len(review['answers']), 6)

    def test_hydrogen_katalogda_yoksa_flash_kullanir(self):
        flash = model_catalog.pick('flash', None)
        _review, seen = self.jury(catalog={flash: {}})
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], atolye.resolve_live_gemini_tier('standard'))
        self.assertFalse(model_catalog.paid_only(seen[0][0]), 'jüri ücretli-yalnız modele (Pro) gitmez')

    def test_hydrogen_kotasi_dolunca_cagri_yolu_flasha_gecer(self):
        # Jüri Hydrogen'i seçer; 429'da Flash'a geçiş _ask_gemini_routed'da (odaların ortak yolu).
        calls = []

        def once(model, prompt, work, subject, purpose, **kwargs):
            calls.append(model)
            if model == model_usage.HYDROGEN:
                raise atolye.GeminiHTTPError(429, 'kota')
            return JURY
        with atolye.GEMINI_CATALOG_LOCK:
            atolye.API_KEY = 'ucretsiz-anahtar'
        with patch.object(atolye, '_ask_gemini_once', side_effect=once), \
                patch.object(atolye, 'hydrogen_paid_ok', return_value=False):
            text = atolye._ask_gemini_routed(atolye.jury_review_model(), 'istem', purpose='6 Soruluk Görsel Jüri')
        self.assertEqual(text, JURY)
        self.assertEqual(calls[0], model_usage.HYDROGEN)
        self.assertEqual(calls[1], atolye.hydrogen_fallback_model())
        self.assertFalse(model_catalog.paid_only(calls[1]))


if __name__ == '__main__':
    unittest.main()
