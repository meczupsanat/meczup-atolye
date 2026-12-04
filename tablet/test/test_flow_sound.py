"""S26-b: Flow klibinin sesini Atölye dinler; beğenmediği insan sesini Gemini TTS ile, insan dışı efekti ElevenLabs
ile yeniden üretir; katmanlar sahneye zaman koduyla girer, özgün ses yalnız o aralıkta kısılır; tek dokunuşla Geri al.
ElevenLabs yoksa gerekçeli öneri (bir kez), %80 kredi freni, kredi aşımı hiç başlamaz."""
import io
import json
import struct
import tempfile
import unittest
import wave
from pathlib import Path
from urllib.parse import urlencode

import atolye
import cinecode_studio
import elevenlabs
import flow_sound
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_cinecode_and_mcp_production import synthetic_png, synthetic_beat_wav
from test_flow_requests import FFMPEG, clip_bytes


def tiny_wav(ms=600):
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b'\x00\x10' * int(16 * ms))
    return buf.getvalue()


REVIEW = json.dumps({'verdict': 'sorunlu', 'issues': [
    {'kind': 'voice', 'start_ms': 500, 'end_ms': 1500, 'what': 'fısıltı anlaşılmıyor', 'tts_text': 'Gel <breath> buraya',
     'style': 'fısıltı'},
    {'kind': 'sfx', 'start_ms': 2000, 'end_ms': 3000, 'what': 'kapı sesi metalik', 'sfx': 'old wooden door creak'}]})


class ElevenLabsUnitTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.dir.chmod(0o700)

    def requester(self, used, limit=30000):
        calls = []

        def fake(path, key, body=None, timeout=60, raw=False):
            calls.append(path)
            if path.startswith('/v1/user/subscription'):
                return {'character_count': used, 'character_limit': limit, 'tier': 'starter'}
            return b'\x01\x00' * 24000
        return fake, calls

    def test_no_key_brake_and_overrun(self):
        with self.assertRaises(elevenlabs.NeedsKey):
            elevenlabs.sound_effect(self.dir, 'door', 1)
        fake, _ = self.requester(1000)
        elevenlabs.connect(self.dir, 'sk_' + 'a' * 40, requester=fake)
        self.assertTrue(elevenlabs.key(self.dir).startswith('sk_'))
        wav, cost = elevenlabs.sound_effect(self.dir, 'door', 1.0, requester=fake)
        self.assertTrue(wav.startswith(b'RIFF'))
        self.assertEqual(cost, 40)
        braked, calls = self.requester(25000)
        with self.assertRaises(elevenlabs.Brake):
            elevenlabs.sound_effect(self.dir, 'door', 1.0, requester=braked)
        self.assertFalse(any('sound-generation' in c for c in calls))
        wav, _ = elevenlabs.sound_effect(self.dir, 'door', 1.0, allow_over_brake=True, requester=braked)
        full, calls = self.requester(29990)
        with self.assertRaises(elevenlabs.Brake):  # kredi aşımı "devam" ile de başlamaz
            elevenlabs.sound_effect(self.dir, 'door', 1.0, allow_over_brake=True, requester=full)
        self.assertFalse(any('sound-generation' in c for c in calls))

    def test_parse_review_clamps_and_limits(self):
        verdict, issues = flow_sound.parse_review('Yanıt: ' + REVIEW, 2500)
        self.assertEqual(verdict, 'sorunlu')
        self.assertEqual(issues[1]['end_ms'], 2500)
        self.assertEqual(flow_sound.parse_review('{"verdict":"iyi","issues":[]}', 4000), ('iyi', []))


@unittest.skipUnless(FFMPEG, 'FFmpeg yok')
class FlowSoundFlowTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.addCleanup(setattr, atolye, 'API_KEY', atolye.API_KEY)
        atolye.API_KEY = ''  # arka plan iş parçacığı kendiliğinden çalışmasın; testte elle çağrılır
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))
        self.wav = self.fx.asset('sarki.wav', synthetic_beat_wav(bpm=120, seconds=6))
        frame = self.fx.asset('kare.png', synthetic_png())
        self.board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Ses', 'aspect': '16:9', 'audio_asset': self.wav,
            'scenes': [{'asset': frame, 'duration_ms': 2000},
                       {'source_kind': 'flow_pending', 'duration_ms': 4000, 'description': 'Kapı açılır, fısıltı',
                        'audio': True, 'audio_note': 'fısıltı, kapı'}]})
        self.rid = self.board['scenes'][1]['flow_request']
        self.clip = self.fx.api('/api/eser-dosya?' + urlencode({'work': self.work, 'name': 'f.mp4', 'flow_request': self.rid}),
                                binary=clip_bytes(320, 180, 4))
        self.tts_calls, self.sfx_calls = [], []

    def tts(self, text, style='', work=''):
        self.tts_calls.append((text, style))
        return tiny_wav()

    def scene(self):
        with atolye.database() as db:
            return cinecode_studio.get_storyboard(db, self.work, self.board['id'])['scenes'][1]

    def test_review_regenerates_voice_and_effect_then_undo(self):
        def sfx(text, seconds, allow):
            self.sfx_calls.append((text, seconds, allow))
            return tiny_wav(), 40
        n = flow_sound.review_pending(atolye.database, atolye.asset_root(),
                                      ask_media=lambda p, raw, mime, work: REVIEW, tts=self.tts, sfx=sfx)
        self.assertEqual(n, 1)
        self.assertEqual(self.tts_calls, [('Gel <breath> buraya', 'fısıltı')])
        self.assertEqual(self.sfx_calls[0][0], 'old wooden door creak')
        self.assertAlmostEqual(self.sfx_calls[0][1], 1.0)
        scene = self.scene()
        self.assertEqual([l['kind'] for l in scene['layers']], ['voice', 'sfx'])
        self.assertEqual(scene['layers'][0]['offset_ms'], 500)
        self.assertEqual(scene['clip_mute'], [[500, 1500], [2000, 3000]])
        brief = self.fx.api('/api/bugun')['brief']['flow']
        self.assertIn('1 insan sesi, 1 efekt', brief['sound'][0]['text'])
        self.assertTrue(brief['sound'][0]['undo'])
        # Bilgisayar MP4: kısma aralıkları ve katmanlar gerçek FFmpeg'den geçer
        self.fx.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.work,
                                            'storyboard': self.board['id'], 'frame_indices': [0, 1], 'confirmed': True})
        out = self.fx.api('/api/cinecode-islem', {'action': 'render_mp4', 'work': self.work, 'storyboard': self.board['id']})
        self.assertAlmostEqual(float(out['probe']['format']['duration']), 6.0, delta=0.35)
        spec = self.fx.api('/api/cinecode-islem', {'action': 'player_spec', 'work': self.work, 'storyboard': self.board['id']})
        self.assertEqual(spec['scenes'][1]['clip_mute'], [[500, 1500], [2000, 3000]])
        self.assertEqual(len(spec['scenes'][1]['layers']), 2)
        undone = self.fx.api('/api/flow-ses', {'action': 'undo', 'id': self.rid})
        self.assertIn('özgün sesine', undone['notice'])
        scene = self.scene()
        self.assertNotIn('layers', scene)
        self.assertNotIn('clip_mute', scene)
        self.assertEqual(scene['clip_audio'], 'mix')

    def test_no_elevenlabs_offers_once_and_connect_retries_effects(self):
        def sfx(text, seconds, allow):
            return elevenlabs.sound_effect(None, text, seconds)
        flow_sound.review_pending(atolye.database, atolye.asset_root(),
                                  ask_media=lambda *a: REVIEW, tts=self.tts, sfx=sfx)
        brief = self.fx.api('/api/bugun')['brief']['flow']
        self.assertIn('ElevenLabs', brief['offer']['text'])
        self.assertIn('Almak senin kararın', brief['offer']['text'])
        self.assertIn('1 efekt ElevenLabs bekliyor', brief['sound'][0]['text'])
        self.assertEqual([l['kind'] for l in self.scene()['layers']], ['voice'])
        # sahip aboneliği aldı: bekleyen efekt üretilir, insan sesi tekrar üretilmez
        made = []

        def sfx_ok(text, seconds, allow):
            made.append(text)
            return tiny_wav(), 40
        self.assertEqual(flow_sound.retry_effects(atolye.database, atolye.asset_root(), tts=self.tts, sfx=sfx_ok), 1)
        self.assertEqual(made, ['old wooden door creak'])
        self.assertEqual(len(self.tts_calls), 1)
        self.assertEqual([l['kind'] for l in self.scene()['layers']], ['voice', 'sfx'])
        # Geri al ilk halden önceki duruma (katmansız) döner
        self.fx.api('/api/flow-ses', {'action': 'undo', 'id': self.rid})
        self.assertNotIn('layers', self.scene())
        # öneri "Şimdilik değil" ile bir daha gelmez
        self.fx.api('/api/flow-ses', {'action': 'dismiss_offer'})
        self.assertIsNone(self.fx.api('/api/bugun')['brief']['flow']['offer'])

    def test_good_sound_and_model_failure_keep_original(self):
        flow_sound.review_pending(atolye.database, atolye.asset_root(),
                                  ask_media=lambda *a: '{"verdict":"iyi","issues":[]}', tts=self.tts, sfx=None)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM flow_sound WHERE request=?', (self.rid,)).fetchone()[0], 'iyi')
            flow_sound.queue(db, {**dict(id=self.rid, work=self.work), 'state': 'yerlesti', 'checks': {'clip_audio': 'mix'}})

        def boom(*a):
            raise RuntimeError('kota doldu')
        flow_sound.review_pending(atolye.database, atolye.asset_root(), ask_media=boom, tts=self.tts, sfx=None)
        with atolye.database() as db:
            row = db.execute('SELECT state,note FROM flow_sound WHERE request=?', (self.rid,)).fetchone()
        self.assertEqual(row[0], 'atlandi')
        self.assertIn('özgün sesi kaldı', row[1])
        self.assertNotIn('layers', self.scene())


if __name__ == '__main__':
    unittest.main()
