"""D10: S19'un yedek yolu — WebView kaydı Gemini ücretsiz katmanıyla yazıya; kayıt saklanmaz."""
import json
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import atolye
import model_usage
import voice_transcribe
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

SOUND = b'\x1aE\xdf\xa3' + bytes(2000)  # WebM başlığı + sessizlik


class VoiceTranscribeUnitTests(unittest.TestCase):
    def test_mime_is_reduced_to_a_gemini_audio_type_and_odd_types_are_refused(self):
        self.assertEqual(voice_transcribe.mime_of('audio/webm;codecs=opus'), 'audio/webm')
        self.assertEqual(voice_transcribe.mime_of('audio/mpeg'), 'audio/mp3')
        for bad in ('video/webm', 'application/octet-stream', ''):
            with self.assertRaises(ValueError):
                voice_transcribe.mime_of(bad)

    def test_without_key_no_network_and_a_one_line_reason(self):
        ask = mock.Mock()
        with self.assertRaisesRegex(ValueError, 'klavyenin mikrofonunu'):
            voice_transcribe.transcribe(SOUND, 'audio/webm', api_key='', model='m', ask=ask)
        ask.assert_not_called()

    def test_size_limits(self):
        ask = mock.Mock(return_value='x')
        for raw in (b'kisa', bytes(voice_transcribe.MAX_BYTES + 1)):
            with self.assertRaises(ValueError):
                voice_transcribe.transcribe(raw, 'audio/webm', api_key='k', model='m', ask=ask)
        ask.assert_not_called()

    def test_answer_is_cleaned_and_empty_speech_is_said(self):
        ask = mock.Mock(return_value='“Eşik için   kapak hazırla.”\n')
        result = voice_transcribe.transcribe(SOUND, 'audio/ogg;codecs=opus', api_key='k', model='hyd', ask=ask)
        self.assertEqual(result, {'text': 'Eşik için kapak hazırla.', 'model': 'hyd', 'notice': ''})
        _, kwargs = ask.call_args
        self.assertEqual(kwargs['media_parts'][0]['inlineData']['mimeType'], 'audio/ogg')
        self.assertIn('D10', kwargs['purpose'])
        self.assertEqual(voice_transcribe.clean('BOŞ'), '')
        self.assertEqual(voice_transcribe.clean('Metin: Tecrit'), 'Tecrit')
        self.assertEqual(len(voice_transcribe.clean('a ' * 5000)), voice_transcribe.MAX_TEXT)


class VoiceEndpointTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def post(self, raw, kind='audio/webm;codecs=opus'):
        headers = {'Authorization': f'Bearer {atolye.TOKEN}', 'Content-Type': kind}
        with urlopen(Request(self.fx.address + '/api/ses-yazi', raw, headers), timeout=5) as response:
            return json.load(response)

    def test_free_chat_model_writes_the_sentence_and_nothing_is_stored(self):
        calls = []

        def ask(model, prompt, work='', subject='', purpose='', **kw):
            calls.append((model, purpose, kw['media_parts'][0]['inlineData']['mimeType']))
            return 'Eşik için kapak hazırla'
        with mock.patch.object(atolye, 'API_KEY', 'free-key'), mock.patch.object(atolye, 'ask_gemini', ask), \
                mock.patch.object(atolye, 'meczup_chat_model', return_value=model_usage.HYDROGEN):
            result = self.post(SOUND)
        self.assertEqual(result['text'], 'Eşik için kapak hazırla')
        self.assertEqual(calls, [(model_usage.HYDROGEN, voice_transcribe.PURPOSE, 'audio/webm')])
        root = atolye.asset_root()
        self.assertEqual([p for p in root.rglob('*') if p.suffix in ('.webm', '.ogg')], [], 'kayıt diske yazılmaz')

    def test_without_key_the_owner_gets_one_line(self):
        with mock.patch.object(atolye, 'API_KEY', ''):
            with self.assertRaises(HTTPError) as raised:
                self.post(SOUND)
        self.assertEqual(raised.exception.code, 400)
        self.assertIn('Gemini anahtarı gerekli', json.load(raised.exception)['error'])

    def test_wrong_type_is_refused(self):
        with mock.patch.object(atolye, 'API_KEY', 'k'), self.assertRaises(HTTPError) as raised:
            self.post(SOUND, 'application/json')
        self.assertEqual(raised.exception.code, 400)


if __name__ == '__main__':
    unittest.main()
