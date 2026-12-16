"""Gemini 4 Hydrogen: ücretsiz katmanda ajan/oda modeli; kota bitince ücretsiz Flash. L5: ücretliye yalnız oda ya da
Meczup kapsamında geçer (oda aylık bütçenin %80'ine kadar); kapsamsız iş (tarama vb.) ücretsiz kotada kalır."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import autonomy_policy
import model_usage
import workspace_tools as studio

HYD = model_usage.HYDROGEN


class Dec2026(model_usage.datetime):
    """3.8 Flash tanıtım fiyatı dönemi (Hydrogen ücretlisi Flash'tan pahalı); 2027'de eşitlenir (S27)."""
    @classmethod
    def now(cls, tz=None):
        return model_usage.datetime(2026, 12, 4, tzinfo=model_usage.timezone.utc)


def answer(text='Taslak'):
    return {'usageMetadata': {'promptTokenCount': 1000, 'candidatesTokenCount': 200, 'thoughtsTokenCount': 0},
            'candidates': [{'content': {'parts': [{'text': text}]}}]}


class HydrogenTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         API_KEY_PAID='', GEMINI_CATALOG=None))
        self.enterContext(patch.object(model_usage, 'datetime', Dec2026))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Deneme klibi', 'kind': 'Video', 'rooms': ['Kurgu']})
            model_usage.save_budget(db, {'work': self.work, 'micros': 50_000_000})
        self.flash = atolye.hydrogen_fallback_model()

    def rows(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT model, state, micros, note FROM model_usage ORDER BY rowid')]

    def test_catalog_rate_matches_google_price(self):
        self.assertTrue(model_usage.is_priced(HYD))
        self.assertEqual(model_usage.estimate(HYD, 1_000_000, 0), 1_500_000)
        self.assertEqual(model_usage.estimate(HYD, 0, 1_000_000), 7_500_000)
        # Ücretlisi Flash'tan pahalı: kota bitince Hydrogen'in ücretlisine değil Flash'a düşülür.
        self.assertGreater(model_usage.estimate(HYD, 1000, 1000), model_usage.estimate(self.flash, 1000, 1000))

    def test_agents_use_hydrogen_on_free_tier_only(self):
        pick = atolye.choose_zero_token_stage_model('publishing', 'Sosyal Medya Koordinatörü', 'paylaşım metni hazırla')
        self.assertEqual((pick['model'], pick['tier']), (HYD, 'standard'))
        self.assertIn('Hydrogen', pick['reason'])
        # Meczup Pro; odalar Meczup üzerinden gelse de Pro'ya kendiliğinden çıkmaz (sahip, 5 Aralık); açık Flash seçimi Flash.
        self.assertNotEqual(atolye.choose_zero_token_stage_model('Meczup', 'Meczup', 'x')['model'], HYD)
        with patch.object(atolye, 'current_budget_level', return_value='ok'):
            room = atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'beste', route='meczup')
        self.assertEqual((room['tier'], room['model']), ('standard', HYD))
        with patch.object(atolye, 'API_KEY_PAID', 'paid'):  # Pro yalnız ücretli anahtarla
            self.assertEqual(atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'beste', explicit_model='pro')['tier'],
                             'strong')
        self.assertEqual(atolye.choose_zero_token_stage_model('x', 'y', 'z', explicit_model='flash')['model'], self.flash)
        # Oda denetimi (ajanı Pro olsa da) ücretsiz katmanda Hydrogen.
        self.assertEqual(atolye.choose_zero_token_stage_model('Müzisyen', '', 'oda denetimi',
                                                              explicit_model='room_default')['model'], HYD)
        # S3 düşürmesi (doğrudan oda işi) de Hydrogen'e iner.
        direct = atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'beste', route='room')
        self.assertEqual((direct['tier'], direct['model']), ('standard', HYD))
        # Ücretsiz anahtar yoksa ya da canlı katalogda Hydrogen yoksa Flash.
        with patch.object(atolye, 'API_KEY', ''):
            self.assertNotEqual(atolye.choose_zero_token_stage_model('publishing', 'x', 'metin')['model'], HYD)
            self.assertNotEqual(atolye.choose_zero_token_stage_model('a', '', 'oda denetimi',
                                                                     explicit_model='room_default')['model'], HYD)
        with patch.object(atolye, 'GEMINI_CATALOG', {'gemini-3.8-flash', 'gemini-3.5-flash-lite'}):
            self.assertEqual(atolye.choose_zero_token_stage_model('publishing', 'x', 'metin')['model'], 'gemini-3.8-flash')
        with patch.object(atolye, 'GEMINI_CATALOG', {HYD, 'gemini-3.8-flash'}):
            self.assertEqual(atolye.choose_zero_token_stage_model('publishing', 'x', 'metin')['model'], HYD)

    def test_free_key_call_is_recorded_at_zero(self):
        # Ücretsiz katmanda ayrı token sayımı yok (tek gidiş-dönüş; ücret 0).
        with patch.object(atolye, 'gemini_request', side_effect=[answer()]) as req:
            self.assertEqual(atolye.ask_gemini(HYD, 'İstem', self.work), 'Taslak')
        self.assertEqual([(c.args[0], c.args[1]) for c in req.call_args_list], [(HYD, 'generateContent')])
        self.assertEqual([c.args[3] for c in req.call_args_list], ['free-key'])
        row = self.rows()[-1]
        self.assertEqual((row['model'], row['state'], row['micros']), (HYD, 'Tamamlandı', 0))
        self.assertIn('Ücretsiz', row['note'])

    def test_quota_exhausted_falls_back_to_cheaper_flash(self):
        quota = atolye.GeminiHTTPError(429, 'Gemini HTTP 429. Kota veya hız sınırı.')
        with patch.object(atolye, 'gemini_request', side_effect=[quota, answer('Flash')]) as req:
            self.assertEqual(atolye.ask_gemini(HYD, 'İstem', self.work), 'Flash')
        # L5 (Ö16): ayrı token sayımı yok; Flash da ücretsiz anahtarla gider.
        self.assertEqual([(c.args[0], c.args[1], c.args[3]) for c in req.call_args_list],
                         [(HYD, 'generateContent', 'free-key'), (self.flash, 'generateContent', 'free-key')])
        first, second = self.rows()
        # L5 (Ö46): reddedilen istek "Tamamlandı" sayılmaz; ücretsiz anahtarla Flash 0 $ yazılır.
        self.assertEqual((first['model'], first['state'], first['micros']), (HYD, 'İşlenmedi', 0))
        self.assertIn('429', first['note'])
        self.assertEqual((second['model'], second['state'], second['micros']), (self.flash, 'Tamamlandı', 0))
        self.assertIn('Ücretsiz', second['note'])

    def test_missing_model_falls_back_other_errors_raise(self):
        with patch.object(atolye, 'gemini_request',
                          side_effect=[atolye.GeminiHTTPError(404, 'yok'), answer('Flash')]):
            self.assertEqual(atolye.ask_gemini(HYD, 'İstem', self.work), 'Flash')
        with patch.object(atolye, 'gemini_request',
                          side_effect=[atolye.GeminiHTTPError(403, 'anahtar')]) as req:
            with self.assertRaises(RuntimeError):
                atolye.ask_gemini(HYD, 'İstem', self.work)
        self.assertEqual(len(req.call_args_list), 1)

    def test_unscoped_work_stays_free_scoped_room_goes_paid(self):
        quota = atolye.GeminiHTTPError(429, 'kota')
        # Ücretsiz anahtar varken kapsamsız iş (tarama, gece öğrenmesi…) kota bitince ücretliye geçmez.
        with patch.object(atolye, 'API_KEY_PAID', 'paid-key'), \
             patch.object(atolye, 'gemini_request', side_effect=[quota, quota]) as req:
            with self.assertRaises(atolye.GeminiHTTPError):
                atolye.ask_gemini(HYD, 'İstem', self.work)
        self.assertEqual({c.args[3] for c in req.call_args_list}, {'free-key'})
        # Oda kapsamında en ucuz uygun ücretli modele geçer (Aralık 2026: 3.8 Flash'ın tanıtım fiyatı).
        with patch.object(atolye, 'API_KEY_PAID', 'paid-key'), atolye.paid_scope('room'), \
             patch.object(atolye, 'gemini_request', side_effect=[quota, quota, answer('Ücretli')]) as req:
            self.assertEqual(atolye.ask_gemini(HYD, 'İstem', self.work), 'Ücretli')
        self.assertEqual(req.call_args_list[-1].args[0], self.flash)
        self.assertEqual(req.call_args_list[-1].args[3], 'paid-key')
        self.assertEqual(self.rows()[-1]['micros'], model_usage.estimate(self.flash, 1000, 200))
        with atolye.database() as db:
            purpose = db.execute('SELECT purpose FROM model_usage ORDER BY rowid DESC LIMIT 1').fetchone()[0]
        self.assertIn('ücretsiz kota doldu', purpose)

    def test_no_free_key_uses_cheapest_paid(self):
        # Ücretsiz anahtar yok, yalnız ücretli: Hydrogen'in ücretlisi yerine (daha ucuz) Flash.
        with patch.multiple(atolye, API_KEY='', API_KEY_PAID='paid-key'), \
             patch.object(atolye, 'gemini_request', side_effect=[answer()]) as req:
            atolye.ask_gemini(HYD, 'İstem', self.work)
        self.assertEqual({c.args[0] for c in req.call_args_list}, {self.flash})
        self.assertEqual({c.args[3] for c in req.call_args_list}, {'paid-key'})
        # Kitap metni taşıyan eser (6e): yalnız ücretli anahtar → Flash, ücret gerçek tarifeyle.
        with patch.object(atolye, 'API_KEY_PAID', 'paid-key'), \
             patch.object(autonomy_policy, 'text_protected', return_value=True), \
             patch.object(atolye, 'gemini_request', side_effect=[answer()]) as req:
            atolye.ask_gemini(HYD, 'İstem', self.work)
        self.assertEqual({(c.args[0], c.args[3]) for c in req.call_args_list}, {(self.flash, 'paid-key')})
        self.assertGreater(self.rows()[-1]['micros'], 0)

    def test_free_brake_still_applies(self):
        with atolye.database() as db:
            db.execute('INSERT OR REPLACE INTO orchestra_free_limits VALUES (?,?,?,?,?,?)',
                       ('gemini_free', 'Gemini ücretsiz', 'daily', 2, 1, studio.stamp()))
        with patch.object(atolye, 'gemini_request', side_effect=[]):
            with self.assertRaisesRegex(RuntimeError, '%99'):
                atolye.ask_gemini(HYD, 'İstem', self.work)


if __name__ == '__main__':
    unittest.main()
