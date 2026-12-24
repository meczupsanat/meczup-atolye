"""S11 — Dublaj ayarı (SON_HAL 6z): proje başına seçilebilir; varsayılan İz ve Gölge açık, Eşik ile Ses ve Yankı kapalı.

Dublaj ve Flow insan sesi TTS çağrıları model kullanım defterine (``model_usage``) yazılır (6t gözlem a): bütçe ve
%99 ücretsiz fren önceden; 404/429 alan istek 0 $ "işlenmedi"; başarılı çağrı süreye göre tahmini maliyetle.
"""
import io
import struct
import unittest
import urllib.error
import wave
from unittest.mock import patch

import atolye
import dubbing_studio
import model_catalog
import model_usage
import test_workflow_operations as fixtures


def tiny_wav(ms=1000):
    frames = int(24000 * ms / 1000)
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(struct.pack('<' + 'h' * frames, *([800] * frames)))
    return buf.getvalue()


class DubbingSettingTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.addCleanup(model_catalog.set_catalog, None)
        model_catalog.set_catalog({'gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts', 'gemini-3.8-flash'})

    def work(self, title):
        return self.fx.api('/api/eser', {'title': title, 'kind': 'Video', 'rooms': ['Redaktör', 'Kurgu']})['id']

    def test_defaults_by_series_and_title(self):
        iz = self.work('İz ve Gölge · Barış Manço')
        esik = self.work('Eşik')
        other = self.work('Kısa belgesel sohbeti')  # eski anahtar kelime kuralı dublaj açıyordu; artık yalnız İz ve Gölge
        tecrit = self.work('Tecrit')
        for work, enabled, strategy in ((iz, True, 'dub_and_subtitle'), (esik, False, 'subtitle_only'),
                                        (other, False, 'subtitle_only'), (tecrit, False, 'subtitle_only')):
            data = self.fx.api('/api/dublaj?work=' + work)
            self.assertEqual((data['setting']['enabled'], data['setting']['origin']), (enabled, 'varsayılan'))
            self.assertEqual(data['recommended']['strategy'], strategy)
        self.assertIn('Ses ve Yankı / Eşik', self.fx.api('/api/dublaj?work=' + esik)['setting']['reason'])

    def test_default_looks_at_whole_words_not_substrings(self):
        for title, series in (('Kesik', False), ('Desiklik', False), ('Eşik Bölüm 2', True), ('Eşik’in sesi', True)):
            reason = self.fx.api('/api/dublaj?work=' + self.work(title))['setting']['reason']
            self.assertEqual('Ses ve Yankı / Eşik' in reason, series, title)
        self.assertFalse(self.fx.api('/api/dublaj?work=' + self.work('Deniz ve Gölge'))['setting']['enabled'])
        self.assertTrue(self.fx.api('/api/dublaj?work=' + self.work('Kısa · İz ve Gölge 4'))['setting']['enabled'])

    def test_series_profile_turns_on_default(self):
        work = self.work('Bölüm 3')
        with atolye.database() as db:
            with patch.object(dubbing_studio, '_series', return_value='İz ve Gölge'):
                self.assertTrue(dubbing_studio.setting(db, work)['enabled'])
            with patch.object(dubbing_studio, '_series', return_value='Ses ve Yankı'):
                self.assertFalse(dubbing_studio.setting(db, work)['enabled'])

    def test_owner_toggle_one_touch_and_back_to_default(self):
        esik = self.work('Eşik')
        on = self.fx.api('/api/dublaj', {'action': 'setting', 'work': esik, 'enabled': True})
        self.assertEqual((on['enabled'], on['origin']), (True, 'sahip'))
        self.assertEqual(on['notice'], 'Bu eserde dublaj açıldı.')
        self.assertEqual(on['line'], 'Dublaj açık · senin seçimin (varsayılan: kapalı)')
        back = self.fx.api('/api/dublaj', {'action': 'setting', 'work': esik, 'enabled': False})
        self.assertEqual((back['enabled'], back['origin']), (False, 'varsayılan'))
        self.assertIn('varsayılana döndü', back['notice'])
        self.assertIn('Dublaj ayarını', self.fx.rejected('/api/dublaj', {'action': 'setting', 'work': esik, 'enabled': 'evet'}))

    def test_generation_blocked_when_off_and_ledgered_when_on(self):
        # Ses ve Yankı eseri kitabın şiirini taşır: ücretsiz anahtarla sesi de üretilmez; dublajı kapalı sıradan eser ayrı durur.
        for title, reason in (('Eşik', 'Bu eser kitap metni taşıyor'), ('Kısa belgesel sohbeti', 'Bu eserde dublaj kapalı')):
            with patch.object(atolye, 'API_KEY', 'AIza-test'), \
                 patch.object(dubbing_studio, '_gemini_tts_request', side_effect=AssertionError('kapalıyken çağrılmamalı')):
                error = self.fx.rejected('/api/dublaj', {'work': self.work(title), 'language': 'en', 'text': 'Hello'})
            self.assertIn(reason, error)
        iz = self.work('İz ve Gölge · Bölüm 1')
        calls = []

        def requester(key, text, voice, model='', style=''):
            calls.append(model)
            if model == 'gemini-3.8-flash-tts':
                raise urllib.error.HTTPError('u', 429, 'kota', {}, None)
            return tiny_wav(2000), 2000

        with patch.object(atolye, 'API_KEY', 'AIza-test'), patch.object(dubbing_studio, '_gemini_tts_request', requester):
            created = self.fx.api('/api/dublaj', {'work': iz, 'language': 'en', 'text': 'Welcome to Trace and Shadow.'})
        self.assertEqual(calls, ['gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts'])
        self.assertEqual(created['model'], 'gemini-3.8-flash-lite-tts')
        with atolye.database() as db:
            rows = [dict(r) for r in db.execute("SELECT * FROM model_usage WHERE subject='tts' ORDER BY created")]
        self.assertEqual([(r['model'], r['state'], r['work']) for r in rows],
                         [('gemini-3.8-flash-tts', 'Tamamlandı', iz), ('gemini-3.8-flash-lite-tts', 'Tamamlandı', iz)])
        self.assertEqual(rows[0]['micros'], 0)
        self.assertIn('İstek işlenmedi (HTTP 429)', rows[0]['note'])
        self.assertEqual(rows[1]['purpose'], 'Dublaj (en)')
        self.assertEqual(rows[1]['output_tokens'], 64)  # 2 sn × 32 ses tokenı
        self.assertEqual(rows[1]['micros'], model_usage.estimate('gemini-3.8-flash-lite-tts', rows[1]['input_tokens'], 64))
        self.assertGreater(rows[1]['micros'], 0)

    def test_budget_brake_stops_tts_before_call(self):
        iz = self.work('İz ve Gölge · Bölüm 2')
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': iz, 'micros': 0})
        with patch.object(atolye, 'API_KEY', 'AIza-test'), \
             patch.object(dubbing_studio, '_gemini_tts_request', side_effect=AssertionError('fren önce durdurmalı')):
            error = self.fx.rejected('/api/dublaj', {'work': iz, 'language': 'de', 'text': 'Willkommen.'})
        self.assertIn('Model bütçesi sıfır', error)

    def test_flow_tts_goes_to_ledger_with_work(self):
        work = self.work('Kısa belgesel sohbeti')  # Flow insan sesi dublaj değildir: dublaj kapalı eserde de üretilir
        with patch.object(atolye, 'API_KEY', 'AIza-test'), \
             patch.object(dubbing_studio, '_gemini_tts_request', return_value=(tiny_wav(500), 500)):
            wav = atolye.flow_tts('<breath> Hı.', 'fısıltı', work=work)
        self.assertEqual(wav[:4], b'RIFF')
        with atolye.database() as db:
            row = db.execute("SELECT * FROM model_usage WHERE subject='tts'").fetchone()
        self.assertEqual((row['work'], row['purpose'], row['state']), (work, 'Flow insan sesi (TTS)', 'Tamamlandı'))

    def test_episode_plan_rejects_dub_languages_when_off(self):
        import episode_package
        esik = self.work('Eşik')
        with atolye.database() as db:
            with self.assertRaisesRegex(ValueError, 'Bu eserde dublaj kapalı'):
                episode_package.save_plan(db, {'work': esik, 'languages': ['tr', 'en'], 'source_language': 'tr',
                                               'dubbing_languages': ['en'], 'sources': {'master': 'x'}}, atolye.asset_root())


if __name__ == '__main__':
    unittest.main()
