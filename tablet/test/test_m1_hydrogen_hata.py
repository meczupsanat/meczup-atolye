"""Hydrogen'le Meczup cevap vermedi (5 Aralık 2026, cihazda): nedenler ve düzeltme.

* Çıktı sınırı 1600 token düşünmeyi de kapsıyordu; düşünen model cevap yazamadan bitebiliyordu →
  Meczup sohbetinde 8192.
* Zaman aşımı sabit 45 sn → modele göre (Pro 150, diğerleri 90) ve Türkçe, açık neden.
* Hata nedeni kaydedilmiyordu → reddedilen/boş dönen istek nedeniyle "başarısız", zaman aşımı nedeniyle
  "belirsiz" (yeniden ücretlendirme yok).
Dış ağ çağrılmaz.
"""
import json
import socket
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import atolye
import model_usage
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class GeminiRequestTests(unittest.TestCase):
    def test_timeout_depends_on_model_and_is_reported_in_turkish(self):
        self.assertEqual(atolye.gemini_timeout('gemini-3.1-pro-preview', 'generateContent'), 150)
        self.assertEqual(atolye.gemini_timeout(model_usage.HYDROGEN, 'generateContent'), 90)
        self.assertEqual(atolye.gemini_timeout(model_usage.HYDROGEN, 'countTokens'), 20)
        with patch.object(atolye.urllib.request, 'urlopen', side_effect=socket.timeout()):
            with self.assertRaisesRegex(atolye.GeminiTimeout, '90 saniye içinde cevap vermedi'):
                atolye.gemini_request(model_usage.HYDROGEN, 'generateContent', {}, 'k')
        with patch.object(atolye.urllib.request, 'urlopen', side_effect=urllib.error.URLError(socket.timeout())):
            with self.assertRaises(atolye.GeminiTimeout):
                atolye.gemini_request(model_usage.HYDROGEN, 'generateContent', {}, 'k')
        with patch.object(atolye.urllib.request, 'urlopen', side_effect=urllib.error.URLError(OSError('ağ'))):
            with self.assertRaisesRegex(RuntimeError, 'ulaşılamadı'):
                atolye.gemini_request(model_usage.HYDROGEN, 'generateContent', {}, 'k')
        quota = urllib.error.HTTPError('u', 429, 'x', {}, None)
        with patch.object(atolye.urllib.request, 'urlopen', side_effect=quota):
            with self.assertRaisesRegex(atolye.GeminiHTTPError, 'Ücretsiz kota ya da hız sınırı'):
                atolye.gemini_request(model_usage.HYDROGEN, 'generateContent', {}, 'k')


class ChatFailureTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def send(self, fake, model='gemini-4-hydrogen'):
        request = atolye.studio.identifier()
        with patch.object(atolye, 'API_KEY', 'ucretsiz'), \
                patch.object(atolye, 'meczup_chat_model', lambda: model_usage.HYDROGEN), \
                patch.object(atolye, 'ask_gemini', fake):
            body = {'mode': 'gemini', 'model': model, 'message': 'Merhaba Meczup, bugün ne yapalım?',
                    'include_shared': False, 'include_plan_status': False, 'k4_direct': True,
                    'request_id': request}
            try:
                return request, self.fx.api('/api/meczup-sohbet', body), None
            except urllib.error.HTTPError as exc:
                return request, None, json.loads(exc.read().decode())['error']

    def state(self, request):
        with atolye.database() as db:
            return dict(db.execute('SELECT state,error FROM meczup_conversation_requests WHERE request_id=?',
                                   (request,)).fetchone())

    def test_explicit_hydrogen_chat_gets_room_to_think(self):
        seen = []

        def fake(model, prompt, work='', subject='', purpose='', **kw):
            seen.append((model, getattr(atolye.GEMINI_OUTPUT, 'limit', None)))
            return 'Buradayım.'
        _, reply, error = self.send(fake)
        self.assertIsNone(error)
        self.assertEqual(reply['reply'], 'Buradayım.')
        self.assertEqual(seen, [(model_usage.HYDROGEN, atolye.MECZUP_CHAT_OUTPUT)])
        self.assertGreaterEqual(atolye.MECZUP_CHAT_OUTPUT, 8192)
        self.assertIsNone(getattr(atolye.GEMINI_OUTPUT, 'limit', None))  # sınır yalnız o çağrıda

    def test_rejected_request_is_failed_with_reason_and_not_listed_as_unresolved(self):
        def fake(*a, **kw):
            raise atolye.GeminiHTTPError(403, 'Gemini HTTP 403. Anahtarın bu modele izni yok.')
        request, _, error = self.send(fake)
        self.assertIn('izni yok', error)
        state = self.state(request)
        self.assertEqual(state['state'], 'failed')
        self.assertIn('HTTP 403', state['error'])
        listed = self.fx.api('/api/meczup-sohbet')
        self.assertNotIn(request, [r['request_id'] for r in listed['unresolved_requests']])

    def test_full_quota_is_answered_from_own_records_instead_of_an_error(self):
        def full(*a, **kw):  # B9: kota dolunca hata değil, Meczup'un kendi bildiğiyle cevabı
            raise atolye.GeminiHTTPError(429, 'Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu; biraz sonra yeniden dene.')
        request, _, error = self.send(full)
        self.assertIsNone(error)
        self.assertEqual(self.state(request)['state'], 'done')
        self.assertNotIn('HTTP', self.fx.api('/api/meczup-sohbet')['turns'][-1]['answer'])

    def test_empty_answer_is_failed_and_timeout_is_uncertain_with_reason(self):
        def empty(*a, **kw):
            raise RuntimeError('Gemini cevabı yazmadan sınıra takıldı (düşünmeye ayrılan pay doldu).')
        request, _, error = self.send(empty)
        self.assertIn('sınıra takıldı', error)
        self.assertEqual(self.state(request)['state'], 'failed')

        def slow(*a, **kw):
            raise atolye.GeminiTimeout('Gemini 90 saniye içinde cevap vermedi (zaman aşımı).')
        request, _, error = self.send(slow)
        self.assertIn('zaman aşımı', error)
        state = self.state(request)
        self.assertEqual(state['state'], 'uncertain')
        self.assertIn('zaman aşımı', state['error'])
        self.assertIn('otomatik yeniden gönderilmedi', state['error'])


class EmptyAnswerTests(unittest.TestCase):
    def test_max_tokens_without_text_names_the_reason(self):
        thinking_only = {'usageMetadata': {'promptTokenCount': 10, 'candidatesTokenCount': 0,
                                           'thoughtsTokenCount': 1600},
                         'candidates': [{'finishReason': 'MAX_TOKENS',
                                         'content': {'parts': [{'text': 'düşünce', 'thought': True}]}}]}
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', GEMINI_CATALOG=None))
        atolye.initialize()
        with patch.object(atolye, 'API_KEY', 'ucretsiz'), patch.object(atolye, 'API_KEY_PAID', ''), \
                patch.object(atolye, 'gemini_request', return_value=thinking_only) as istek:
            with self.assertRaisesRegex(RuntimeError, 'düşünmeye ayrılan pay doldu'):
                atolye.ask_gemini(model_usage.HYDROGEN, 'İstem')
        self.assertEqual([c.args[2]['generationConfig']['maxOutputTokens'] for c in istek.call_args_list],
                         [model_usage.OUTPUT_LIMIT, atolye.GENIS_SINIR])  # ADR-068: geniş sınırla bir kez daha


if __name__ == '__main__':
    unittest.main()
