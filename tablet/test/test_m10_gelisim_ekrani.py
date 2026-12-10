"""M10 · Gelişim ekranı: 18 Kasım statik listesi yerine canlı model öğrenme basamakları,
S28 sahip dokunuşu karnesi, Sonraki tur kutusu ve Hata kaydı; Meczup'un Hafızası'nda 4 katmanlı hafıza.
"""
import json
import re
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import atolye
import model_learning
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals
from test_phone_deliveries import PhoneDeliveriesTest

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class M10GelisimEkraniTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_gelisim_durumu_endpoint_returns_clean_learning_summary(self):
        with atolye.database() as db:
            for i in range(model_learning.DESCEND_AFTER):
                db.execute(
                    'INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (f'm10-{i}', '2026-12-06T10:00:00+00:00', f'rm10-{i}', 0, 0, self.fx.work,
                     'Kurgu', 'Video Kurgucusu', 'altyazi', 'solo', 'gemini-4-hydrogen', 'standard',
                     0, 'approved', f'2026-12-06T10:0{i}:00+00:00'),
                )
            model_learning.evaluate(db, [('Kurgu', 'Video Kurgucusu', 'altyazi')])

        data = self.fx.api('/api/gelisim-durumu')
        self.assertIn('weekly_line', data)
        self.assertTrue(data['items'])
        first = data['items'][0]
        self.assertEqual(first['label'], 'Görsel ve Kurgu · Video Kurgucusu · altyazı')
        self.assertIn('Flash-Lite ile', first['how'])
        self.assertEqual(first['level'], 1)
        self.assertEqual(first['calls'], model_learning.DESCEND_AFTER)
        self.assertEqual(first['approval_pct'], 100)
        dumped = json.dumps(data, ensure_ascii=False)
        self.assertNotRegex(dumped, r'gemini-|GEL-\d+|\b(?:pending|approved|rejected|failed)\b')

    def test_phone_session_cannot_access_gelisim_durumu(self):
        phone = PhoneDeliveriesTest('test_paired_phone_reviews_exact_audio_version_delivery_and_subtitle_files_only')
        phone.setUp()
        self.addCleanup(phone.doCleanups)
        phone.rejected('/api/gelisim-durumu', status=404)
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(phone.fx.address + '/api/gelisim-durumu',
                            headers={'Authorization': f'Bearer {phone.code}'}), timeout=5)
        self.assertEqual(err.exception.code, 401)

    def test_gel005_uses_live_gelisim_durumu_and_has_no_legacy_register_form(self):
        code = (WEB / 'gel005.js').read_text(encoding='utf-8')
        self.assertIn('/api/gelisim-durumu', code)
        self.assertIn('renderScorecardSection', code)
        self.assertIn('renderNextRoundSection', code)
        self.assertIn('renderErrorLogSection', code)
        self.assertIn('renderMemorySection', code)
        self.assertNotIn('/api/gelisim-kayitlari', code)
        self.assertNotIn('Geliştirme izine not ekle', code)
        self.assertNotIn('18 Kasım tarihli', code)


if __name__ == '__main__':
    unittest.main()
