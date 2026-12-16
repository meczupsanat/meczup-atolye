"""S27: model kimlikleri canlı listeden, rol başına en yeni kararlı; 404'te sıradaki; fiyatsız yeni
model ailesinin en pahalısıyla; kapanan modeli gösteren bekleyen işler taşınır (geri alınır);
Meczup sohbeti ücretsiz (Hydrogen), iş anları Pro; elle seçilen model işin Meczup adımlarına geçer."""
import json
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import desk_overview
import dubbing_studio
import meczup_final_read
import model_catalog
import model_usage
import orchestra_ops
import workspace_tools as studio

HYD = model_usage.HYDROGEN
LIVE = {'gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.5-pro', 'gemini-3-flash-preview',
        'gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-3.1-flash-lite', 'gemini-3.1-pro-preview',
        'gemini-4-neon', 'gemini-4-argon', 'gemini-4-carbon', HYD, 'gemini-3.8-flash-tts',
        'gemini-3.8-flash-lite-tts', 'gemini-flash-latest'}


def answer(text='Yanıt'):
    return {'usageMetadata': {'promptTokenCount': 1000, 'candidatesTokenCount': 100, 'thoughtsTokenCount': 0},
            'candidates': [{'content': {'parts': [{'text': text}]}}]}


class CatalogRulesTest(unittest.TestCase):
    def test_newest_stable_by_version_number_preview_only_without_stable(self):
        live = LIVE | {'gemini-3.10-flash', 'gemini-3.9-flash-preview', 'gemini-3.9-flash-lite-preview'}
        self.assertEqual(model_catalog.pick('flash', live), 'gemini-3.10-flash')  # 3.10 > 3.8, ad sırası değil
        self.assertEqual(model_catalog.pick('lite', live), 'gemini-3.5-flash-lite')  # kararlı önizlemeden önce
        self.assertEqual(model_catalog.pick('lite', {'gemini-3.9-flash-lite-preview'}), 'gemini-3.9-flash-lite-preview')
        self.assertEqual(model_catalog.pick('tts', live), 'gemini-3.8-flash-tts')
        self.assertIsNone(model_catalog.parse('gemini-flash-latest'))  # takma ad hiç seçilmez
        self.assertIsNone(model_catalog.parse('gemini-3.1-flash-image'))

    def test_meczup_work_chain_pro_then_neon_then_hydrogen(self):
        self.assertEqual(model_catalog.chain('pro', LIVE)[:3], ['gemini-3.1-pro-preview', 'gemini-4-neon', HYD])
        self.assertEqual(model_catalog.pick('pro', LIVE | {'gemini-3.2-pro'}), 'gemini-3.2-pro')
        self.assertEqual(model_catalog.pick('pro', LIVE - {'gemini-3.1-pro-preview'}), 'gemini-4-neon')
        self.assertEqual(model_catalog.pick('pro', {HYD, 'gemini-3.8-flash'}), HYD)
        self.assertEqual(model_catalog.pick('advisor', LIVE), 'gemini-4-argon')
        self.assertTrue(model_catalog.paid_only('gemini-4-neon'))
        self.assertFalse(model_catalog.paid_only(HYD))

    def test_fallback_list_only_without_catalog(self):
        self.assertEqual(model_catalog.pick('pro', None), 'gemini-3.1-pro-preview')
        self.assertEqual(model_catalog.pick('flash', None), 'gemini-3.8-flash')
        self.assertEqual(model_catalog.pick('lite', None), 'gemini-3.5-flash-lite')
        self.assertEqual(model_catalog.pick('tts', None), 'gemini-3.8-flash-tts')
        legacy = ('gemini-2.0', 'gemini-2.5', '-latest', 'gemini-3-pro-preview', 'flash-lite-preview')
        for role, ids in model_catalog.FALLBACK.items():
            for model in ids:
                self.assertFalse(any(token in model for token in legacy), model)
        for model in model_usage.RATES:
            self.assertFalse(any(token in model for token in legacy), model)

    def test_unknown_new_model_priced_at_family_maximum_and_reported(self):
        self.assertFalse(model_usage.price_verified('gemini-3.10-flash'))
        self.assertEqual(model_usage.rate_for('gemini-3.10-flash'), model_usage.rate_for('gemini-4-hydrogen'))
        self.assertEqual(model_usage.rate_for('gemini-4-xenon'), (400, 2000))  # rolü belirsiz: en pahalı metin
        self.assertIsNone(model_usage.rate_for('claude-deneme'))
        with tempfile.TemporaryDirectory() as data:
            with patch.object(atolye, 'DB', Path(data) / 'atolye.sqlite3'):
                atolye.initialize()
                model_catalog.set_catalog(LIVE | {'gemini-3.10-flash', 'gemini-4-xenon'})
                try:
                    with atolye.database() as db:
                        lines = desk_overview.daily_brief(db)['lines']
                finally:
                    model_catalog.set_catalog(None)
        self.assertTrue(any('gemini-3.10-flash' in l and 'fiyatı doğrulanmadı' in l for l in lines), lines)
        self.assertTrue(any('gemini-4-xenon' in l and 'rolü belirsiz' in l for l in lines), lines)

    def test_orchestra_tiers_follow_live_roles(self):
        model_catalog.set_catalog(LIVE | {'gemini-3.10-flash'})
        try:
            route = orchestra_ops.route_model('uretim', risk='R2')
            self.assertEqual(route['model'], 'gemini-3.10-flash')
        finally:
            model_catalog.set_catalog(None)


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='free-key',
                                         API_KEY_PAID='paid-key', GEMINI_CATALOG=set(LIVE)))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Deneme', 'kind': 'Video', 'rooms': ['Kurgu']})
            model_usage.save_budget(db, {'work': self.work, 'micros': 50_000_000})

    def test_tiers_skip_old_ids_still_in_catalog(self):
        self.assertEqual(atolye.resolve_live_gemini_tier('standard'), 'gemini-3.8-flash')
        self.assertEqual(atolye.resolve_live_gemini_tier('cheap'), 'gemini-3.5-flash-lite')
        self.assertEqual(atolye.resolve_live_gemini_tier('strong'), 'gemini-3.1-pro-preview')
        options = atolye.gemini_model_options()
        self.assertEqual((options['hafif'], options['kapsamli']), ('gemini-3.5-flash-lite', 'gemini-3.8-flash'))
        self.assertNotIn('gemini-flash-latest', options.values())
        self.assertNotIn('gemini-3.8-flash-tts', options.values())

    def test_404_moves_to_next_model_of_role_once_and_notifies(self):
        def request(model, action, payload, key):
            if model == 'gemini-3.1-pro-preview':
                raise atolye.GeminiHTTPError(404, 'Gemini HTTP 404.')
            return {'totalTokens': 1000} if action == 'countTokens' else answer('Neon')
        with patch.object(atolye, 'gemini_request', side_effect=request) as req:
            self.assertEqual(atolye.ask_gemini('gemini-3.1-pro-preview', 'İstem', self.work), 'Neon')
        self.assertIn('gemini-4-neon', [c.args[0] for c in req.call_args_list])
        self.assertEqual(req.call_args_list[-1].args[3], 'paid-key')  # Neon yalnız ücretli anahtarla
        with atolye.database() as db:
            rows = [dict(r) for r in db.execute('SELECT model,state,micros,purpose FROM model_usage ORDER BY rowid')]
            notice = db.execute("SELECT * FROM model_notices WHERE kind='gone'").fetchone()
        # L5: ayrı token sayımı yok; 404 alan Pro "İşlenmedi" (0 $) yazılır, Neon tamamlanır.
        self.assertEqual([(r['model'], r['state'], r['micros']) for r in rows][0], ('gemini-3.1-pro-preview', 'İşlenmedi', 0))
        self.assertEqual([r['model'] for r in rows], ['gemini-3.1-pro-preview', 'gemini-4-neon'])
        self.assertIn('gemini-3.1-pro-preview yok → gemini-4-neon', rows[-1]['purpose'])
        self.assertEqual((notice['model'], notice['replacement']), ('gemini-3.1-pro-preview', 'gemini-4-neon'))

    def test_saved_choice_of_closed_model_resolves_to_role(self):
        self.assertEqual(atolye.gemini_model({'model': 'gemini-2.0-flash'}), 'gemini-3.8-flash')

    def test_pending_operations_migrate_and_undo(self):
        args = {'provider': 'gemini', 'model': 'gemini-2.0-flash', 'tariff_fingerprint': 'eski'}
        with atolye.database() as db:
            db.execute("INSERT INTO personal_tool_operations(run,position,ordinal,tool,args,state,attempt,result,error) "
                       "VALUES('r',1,1,'model_draft',?,'pending',0,'','')", (json.dumps(args),))
        atolye.catalog_changed(set(LIVE))
        with atolye.database() as db:
            moved = json.loads(db.execute('SELECT args FROM personal_tool_operations').fetchone()[0])
            brief = desk_overview.daily_brief(db)
        self.assertEqual(moved['model'], 'gemini-3.8-flash')
        self.assertEqual(moved['tariff_fingerprint'], model_usage.rate_fingerprint('gemini-3.8-flash'))
        notice = brief['model_notices'][0]
        self.assertIn('gemini-2.0-flash → gemini-3.8-flash', notice['text'])
        with atolye.database() as db:
            model_catalog.undo(db, notice['id'], model_usage.rate_fingerprint)
            back = json.loads(db.execute('SELECT args FROM personal_tool_operations').fetchone()[0])
            self.assertEqual(desk_overview.daily_brief(db)['model_notices'], [])
        self.assertEqual(back['model'], 'gemini-2.0-flash')

    def test_meczup_chat_free_work_pro_and_owner_choice_reaches_final_read(self):
        self.assertEqual(atolye.meczup_chat_model(), HYD)
        self.assertEqual(atolye.live_default_gemini_model(prefer_pro=True), 'gemini-3.1-pro-preview')
        run_row = {'contract': json.dumps({'meczup_model': 'gemini-4-carbon'})}
        self.assertEqual(meczup_final_read.owner_model(run_row), 'gemini-4-carbon')
        self.assertEqual(meczup_final_read.owner_model({'contract': '{}'}), '')

    def test_paid_fallback_is_cheapest_suitable_model(self):
        # L5 (K14): kota bitince en ucuz uygun ücretli model; fiyat tarihe değil tarifeye bakılarak seçilir.
        class Before(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2026, 12, 4, tzinfo=timezone.utc)

        class After(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2027, 1, 2, tzinfo=timezone.utc)
        flash = atolye.hydrogen_fallback_model()
        with patch.object(model_usage, 'datetime', Before):
            self.assertEqual(atolye.paid_fallback_model(HYD), flash)  # 3.8 Flash'ın tanıtım fiyatı
        with patch.object(model_usage, 'datetime', After):
            self.assertEqual(atolye.paid_fallback_model(HYD), HYD)  # fiyat eşit: Gemini 4 Hydrogen
            calls = []

            def request(model, action, payload, key):
                calls.append((model, action, key))
                if key == 'free-key':
                    raise atolye.GeminiHTTPError(429, 'kota')
                return answer('Ücretli H')
            with patch.object(atolye, 'gemini_request', side_effect=request), atolye.paid_scope('room'):
                self.assertEqual(atolye.ask_gemini(HYD, 'İstem', self.work), 'Ücretli H')
        self.assertEqual(calls, [(HYD, 'generateContent', 'free-key'), (flash, 'generateContent', 'free-key'),
                                 (HYD, 'generateContent', 'paid-key')])


class TtsTest(unittest.TestCase):
    def test_tts_chain_falls_back_on_quota_and_keeps_riff_wav(self):
        used = []

        def requester(key, text, voice, model='', style=''):
            used.append((model, style))
            if model == 'gemini-3.8-flash-tts':
                raise urllib.error.HTTPError('u', 429, 'kota', {}, None)
            return dubbing_studio._pcm_to_wav_bytes(b'\0\0' * 2400)
        model_catalog.set_catalog(LIVE)
        try:
            wav, duration, model = dubbing_studio.synthesize('k', 'Merhaba <breath>', 'Orus', 'fısıltı',
                                                             requester=requester)
        finally:
            model_catalog.set_catalog(None)
        self.assertEqual(model, 'gemini-3.8-flash-lite-tts')
        self.assertEqual(used[0], ('gemini-3.8-flash-tts', 'fısıltı'))
        self.assertEqual(wav[:4], b'RIFF')
        self.assertEqual(duration, 100)


if __name__ == '__main__':
    unittest.main()
