import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import model_catalog
import model_usage


class GeminiCatalogTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(model_catalog.set_catalog, None)  # S27: canlı katalog modül düzeyinde de tutulur

    def test_catalog_filters_and_follows_next_page(self):
        def model(name, method='generateContent'):
            return {'name': 'models/' + name, 'supportedGenerationMethods': [method]}

        pages = [
            {'models': [model('gemini-3.1-pro-preview'), model('gemini-3.1-flash-image-preview'),
                        model('gemini-embedding-001', 'embedContent')], 'nextPageToken': 'next+page'},
            {'models': [model('gemini-4-argon'), model('gemini-3.5-flash-lite')]},
        ]
        with patch.object(atolye.urllib.request, 'urlopen',
                          side_effect=[io.BytesIO(json.dumps(page).encode()) for page in pages]) as request:
            with patch.multiple(atolye, API_KEY='test-key', GEMINI_CATALOG=None):
                result = atolye.refresh_gemini_catalog('test-key')
                self.assertEqual(atolye.gemini_model({'model': 'gemini-3.1-pro-preview'}), 'gemini-3.1-pro-preview')
                self.assertEqual(atolye.gemini_model({'model': 'hafif'}), 'gemini-3.5-flash-lite')
        self.assertEqual(result, {'hafif': 'gemini-3.5-flash-lite',
                                  'gemini-3.1-pro-preview': 'gemini-3.1-pro-preview',
                                  'gemini-4-argon': 'gemini-4-argon'})
        second = request.call_args.args[0]
        self.assertIn('pageToken=next%2Bpage', second.full_url)
        self.assertEqual(second.get_header('X-goog-api-key'), 'test-key')
        self.assertIsNone(second.data)

    def test_stale_session_cannot_replace_current_catalog(self):
        original = {'gemini-3.5-flash-lite'}
        with patch.multiple(atolye, API_KEY='new-key', GEMINI_CATALOG=original):
            with patch.object(atolye, 'fetch_gemini_catalog', return_value={'gemini-4-argon'}):
                with self.assertRaisesRegex(ValueError, 'oturumu değişti'):
                    atolye.refresh_gemini_catalog('old-key')
            self.assertEqual(atolye.GEMINI_CATALOG, original)

    def test_unpriced_model_is_visible_and_priced_at_highest_known(self):
        # S27: fiyatı bilinmeyen yeni model kullanılabilir; temkinli olarak en pahalı fiyatla sayılır.
        model = 'gemini-future-preview'
        with patch.object(atolye, 'GEMINI_CATALOG', {model}):
            self.assertEqual(atolye.gemini_model_options(), {model: model})
            self.assertEqual(atolye.gemini_model({'model': model}), model)
        self.assertFalse(model_usage.price_verified(model))
        self.assertEqual(model_usage.rate_for(model), (400, 2000))

    def test_pro_token_threshold(self):
        model = 'gemini-3.1-pro-preview'
        self.assertEqual(model_usage.estimate(model, 200_000, 1000), 412_000)
        self.assertEqual(model_usage.estimate(model, 200_001, 1000), 818_004)
