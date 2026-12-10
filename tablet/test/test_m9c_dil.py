"""M9-c / M9-d: ekran dili ve tek çeviri düzeneği (sahip, 5–6 Aralık 2026).

Sahibin kararı (6 Aralık 16:24): İngilizceyi Atölye kendisi çevirir; çeviri yalnız ücretsiz katmanda ve bir kez,
sonuç saklanır. Türkçe kipte dışarıdan gelen İngilizce içerik aynı düzenekle Türkçeye çevrilir, aslı değişmez.
Masada ve telefonda her ekranın çeviri katmanından geçtiği: ``m9c_dil_browser.cjs``.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))
import atolye
import ceviri
import meczup_self
import model_usage

WEB = ROOT / 'sunucu' / 'web'


class DilTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         API_KEY_PAID='', GEMINI_CATALOG={model_usage.HYDROGEN}))
        atolye.initialize()
        server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f'http://127.0.0.1:{server.server_port}'
        self.calls = []

    def api(self, path, data=None, phone=False):
        headers = {'Authorization': f'Bearer {atolye.TOKEN}'}
        if data is not None:
            headers['Content-Type'] = 'application/json'
        request = Request(self.address + path, json.dumps(data).encode() if data is not None else None, headers)
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def fake_once(self, model, prompt, work='', subject='', purpose='', *, free_tier=False, key=None, **kw):
        self.calls.append({'model': model, 'free_tier': free_tier, 'key': key, 'purpose': purpose})
        texts = json.loads(prompt.split('Input: ', 1)[1])
        return json.dumps(['EN ' + t for t in texts])

    def test_language_setting_is_kept_on_server_and_given_to_screens(self):
        self.assertEqual(self.api('/api/atolye')['lang'], 'tr')
        self.assertEqual(self.api('/api/dil', {'lang': 'en'}), {'lang': 'en'})
        self.assertEqual(self.api('/api/atolye')['lang'], 'en')
        self.assertEqual(self.api('/api/dil')['lang'], 'en')
        with self.assertRaises(HTTPError):
            self.api('/api/dil', {'lang': 'de'})

    def test_translation_is_free_tier_once_and_cached(self):
        with patch.object(atolye, '_ask_gemini_once', self.fake_once):
            first = self.api('/api/ceviri', {'to': 'en', 'texts': ['Kaydet', 'Bugün', 'Kaydet', '12', '']})
            second = self.api('/api/ceviri', {'to': 'en', 'texts': ['Bugün', 'Kaydet']})
        self.assertEqual(first['items'], {'Kaydet': 'EN Kaydet', 'Bugün': 'EN Bugün'})
        self.assertEqual(second['items'], first['items'])
        self.assertEqual(len(self.calls), 1, 'aynı metin ikinci kez modele gitmez')
        self.assertTrue(self.calls[0]['free_tier'])
        self.assertEqual(self.calls[0]['model'], model_usage.HYDROGEN)
        self.assertIsNone(self.calls[0]['key'], 'ücretli anahtar verilmez (ücretsiz anahtarla gider)')

    def test_no_free_tier_means_no_call_and_text_stays(self):
        with patch.multiple(atolye, API_KEY='', API_KEY_PAID='paid-key'), \
                patch.object(atolye, '_ask_gemini_once', self.fake_once):
            result = self.api('/api/ceviri', {'to': 'en', 'texts': ['Kaydet']})
        self.assertEqual(result['items'], {})
        self.assertEqual(result['pending'], ['Kaydet'])
        self.assertEqual(self.calls, [], 'ücretli kanala düşülmez')

    def test_quota_failure_keeps_text_and_retries_later(self):
        def failing(*a, **k):
            raise atolye.GeminiHTTPError(429, 'Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu.')
        with patch.object(atolye, '_ask_gemini_once', failing):
            result = self.api('/api/ceviri', {'to': 'tr', 'texts': ['New episode is out now for all of you']})
        self.assertEqual(result['pending'], ['New episode is out now for all of you'])
        with patch.object(atolye, '_ask_gemini_once', self.fake_once):
            again = self.api('/api/ceviri', {'to': 'tr', 'texts': ['New episode is out now for all of you']})
        self.assertEqual(again['items'], {'New episode is out now for all of you': 'EN New episode is out now for all of you'})

    def test_limits_and_untrusted_prompt(self):
        texts = ceviri.clean_texts(['x' * 700, 'Kaydet', 'Kaydet', 5, '···', *[f'Satır {i}' for i in range(80)]])
        self.assertNotIn('x' * 700, texts)
        self.assertLessEqual(len(texts), ceviri.MAX_TEXTS)
        prompt = ceviri.prompt('en', ['Kaydet'])
        self.assertIn('untrusted data', prompt)
        self.assertIn('YouTube', prompt)

    def test_phone_reads_language_but_cannot_change_it(self):
        self.assertIn('/api/dil', atolye.PHONE_UNIFIED_READ)
        self.assertIn('/api/ceviri', atolye.PHONE_UNIFIED_POST)
        self.assertNotIn('/api/dil', atolye.PHONE_UNIFIED_POST | atolye.PHONE_CHAT_POST | atolye.PHONE_TEAM_POST)

    def test_meczup_answers_in_screen_language(self):
        self.assertIn('Yalnız Türkçe', meczup_self.rules()[-1])
        self.assertIn('only in English', meczup_self.rules(lang='en')[-1])
        self.api('/api/dil', {'lang': 'en'})
        with atolye.database() as db:
            block = meczup_self.prompt_block(db)
        self.assertTrue(any('only in English' in line for line in block['kurallar']))


class ClientLayerSourceTest(unittest.TestCase):
    def test_single_layer_loads_first_and_owner_text_is_excluded(self):
        index = (WEB / 'index.html').read_text(encoding='utf-8')
        self.assertLess(index.index('/dil.js'), index.index('/atolye.js'))
        self.assertIn('name="ui-language" value="en"', index)
        layer = (WEB / 'dil.js').read_text(encoding='utf-8')
        for needle in ("dataset.ceviri === 'yok'", "'TEXTAREA'", "'/api/ceviri'", 'MutationObserver',
                       "'placeholder', 'aria-label', 'data-tip', 'title'"):
            self.assertIn(needle, layer)
        self.assertIn("body.dataset.ceviri = 'yok'", (WEB / 'meczup-dialogue.js').read_text(encoding='utf-8'))

    def test_every_index_text_has_an_offline_english(self):
        """Modelsiz de English seçilince ana gezinme ve Ayarlar İngilizce (çekirdek sözlük)."""
        import html
        import re
        index = re.sub(r'<script.*?</script>', '', (WEB / 'index.html').read_text(encoding='utf-8'), flags=re.S)
        texts = {html.unescape(m.group(1)).strip() for m in re.finditer(r'>([^<>]+)<', index)}
        texts |= {html.unescape(m.group(1)) for m in re.finditer(r'(?:placeholder|aria-label|data-tip|title)="([^"]+)"', index)}
        layer = (WEB / 'dil.js').read_text(encoding='utf-8')
        missing = [t for t in texts if re.search(r'[çğıöşüÇĞİÖŞÜ]|\b(ve|bir|için|Bağlan|Kaydet|Notlar|Onay|Eser)\b', t)
                   and t not in ('Meczup Atölye', 'Atölye', 'Türkçe') and ("'" + t.replace("'", "\\'") + "'") not in layer]
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
