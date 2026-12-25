"""S26 (4 Aralık 2026): Flow sahne isteği kartı, klibin kendiliğinden yerleşmesi, biçim/süre/ses denetimi,
kırparak sığdırma + döngü (bilgisayar MP4) ve klip sesinin şarkının altına karışması."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode

import atolye
import cinecode_studio
import flow_requests
import media_container_probe
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_cinecode_and_mcp_production import synthetic_beat_wav, synthetic_png

FFMPEG = shutil.which('ffmpeg')


def clip_bytes(width, height, seconds, audio=True):
    """Gerçek H.264(+AAC) MP4; FFmpeg yoksa testler atlanır."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / 'c.mp4'
        cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i',
               f'color=c=navy:s={width}x{height}:d={seconds}:r=24']
        if audio:
            cmd += ['-f', 'lavfi', '-i', f'sine=frequency=440:duration={seconds}', '-c:a', 'aac', '-shortest']
        cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(out)]
        subprocess.run(cmd, check=True)
        return out.read_bytes()


class FlowStageParseTests(unittest.TestCase):
    def test_flow_lines_are_parsed_locally_without_tokens(self):
        text = ('## Kurgu planı\nSahne akışı…\n'
                'FLOW → Sahne 2 · 6 sn · dikey · ses: fısıltı, kapı gıcırtısı · istem: A faceless silhouette opens a door\n'
                '- FLOW: Sahne 4 · 8 sn · yatay · ses: yok · istem: Rain on a dark window\n'
                'Bu satır FLOW değil.')
        rows = flow_requests.parse_stage_lines(text)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['label'], 'Sahne 2')
        self.assertEqual(rows[0]['scene_ms'], 6000)
        self.assertEqual(rows[0]['aspect'], '9:16')
        self.assertTrue(rows[0]['audio'])
        self.assertEqual(rows[0]['audio_note'], 'fısıltı, kapı gıcırtısı')
        self.assertTrue(rows[0]['prompt'].startswith('A faceless'))
        self.assertFalse(rows[1]['audio'])
        self.assertEqual(rows[1]['aspect'], '16:9')

    def test_flow_seconds_round_up_to_supported_lengths(self):
        self.assertEqual(flow_requests.flow_seconds(3000), 4)
        self.assertEqual(flow_requests.flow_seconds(5000), 6)
        self.assertEqual(flow_requests.flow_seconds(8000), 8)
        self.assertEqual(flow_requests.flow_seconds(12000), 8)

    def test_evaluate_orientation_duration_and_audio(self):
        req = {'aspect': '9:16', 'scene_ms': 8000, 'audio': True}
        ok = flow_requests.evaluate(req, {'clip_ms': 8000, 'width': 720, 'height': 1280, 'has_audio': True})
        self.assertTrue(ok['fits'])
        self.assertEqual(ok['fit'], 'tam')
        self.assertEqual(ok['clip_audio'], 'mix')
        self.assertIn('Klibin sesi şarkının altına karışır.', ok['lines'])
        alone = flow_requests.evaluate(req, {'clip_ms': 8000, 'width': 720, 'height': 1280, 'has_audio': True}, song=False)
        self.assertNotIn('şarkı', ' '.join(alone['lines']))  # L17: şarkısı olmayan eser
        wrong = flow_requests.evaluate(req, {'clip_ms': 8000, 'width': 1280, 'height': 720, 'has_audio': True})
        self.assertFalse(wrong['fits'])
        self.assertIn('Biçim uyumsuz', wrong['lines'][0])
        short = flow_requests.evaluate(req, {'clip_ms': 3000, 'width': 720, 'height': 1280, 'has_audio': False})
        self.assertEqual(short['fit'], 'döngü')
        self.assertEqual(short['clip_audio'], 'mute')
        self.assertTrue(any('yarısından kısa' in line for line in short['lines']))
        self.assertTrue(any('ses izi yok' in line for line in short['lines']))
        muted = flow_requests.evaluate({'aspect': '16:9', 'scene_ms': 4000, 'audio': False},
                                       {'clip_ms': 6000, 'width': 1920, 'height': 1080, 'has_audio': True})
        self.assertEqual(muted['clip_audio'], 'mute')
        self.assertEqual(muted['fit'], 'kırpma')


@unittest.skipUnless(FFMPEG, 'FFmpeg yok')
class VideoSizeTests(unittest.TestCase):
    def test_mp4_dimensions_are_read_without_ffmpeg(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'v.mp4'
            path.write_bytes(clip_bytes(720, 1280, 1))
            self.assertEqual(media_container_probe.video_size(path), (720, 1280))


class FlowRequestFlowTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.addCleanup(setattr, atolye, 'API_KEY', atolye.API_KEY)
        atolye.API_KEY = ''  # istem cilası modele gitmesin (yerel istem)
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))
        self.frame1 = self.fx.asset('oda.png', synthetic_png())
        self.frame2 = self.fx.asset('kapi.png', synthetic_png((40, 20, 20)))

    def board_with_pending(self, aspect='9:16', audio=True, audio_asset=''):
        return self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Eşik Flow', 'aspect': aspect,
            'audio_asset': audio_asset,
            'scenes': [
                {'asset': self.frame1, 'duration_ms': 2000, 'camera': 'dolly_in'},
                {'source_kind': 'flow_pending', 'duration_ms': 4000, 'description': 'Yüzü görünmeyen siluet kapıyı açar',
                 'audio': audio, 'audio_note': 'kapı gıcırtısı'},
                {'asset': self.frame2, 'duration_ms': 2000, 'camera': 'slow_breathe'},
            ]})

    def upload(self, name, content, **query):
        return self.fx.api('/api/eser-dosya?' + urlencode({'work': self.work, 'name': name, **query}), binary=content)

    def test_pending_slot_opens_card_blocks_render_and_shows_in_today(self):
        board = self.board_with_pending()
        pending = board['scenes'][1]
        self.assertEqual(pending['source_kind'], 'flow_pending')
        self.assertTrue(pending['flow_request'])
        data = self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))
        self.assertEqual(len(data['requests']), 1)
        req = data['requests'][0]
        self.assertEqual(req['aspect'], '9:16')
        self.assertEqual(req['seconds'], 4)
        self.assertTrue(req['audio'])
        self.assertIn('Dikey 9:16', req['headline'])
        self.assertIn('kapı gıcırtısı', req['prompt'])
        self.assertIn('vertical 9:16', req['prompt'])
        self.assertEqual(req['label'], 'Sahne 2')
        # tarz onayı verilse de Flow sahnesi gelmeden video üretilmez
        self.fx.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.work,
                                            'storyboard': board['id'], 'frame_indices': [0, 2], 'confirmed': True})
        self.assertIn('Flow sahnesi', self.fx.rejected('/api/cinecode-islem', {
            'action': 'render_mp4', 'work': self.work, 'storyboard': board['id']}))
        spec = self.fx.api('/api/cinecode-islem', {'action': 'player_spec', 'work': self.work, 'storyboard': board['id']})
        self.assertEqual(spec['flow_pending'], 1)
        self.assertEqual(spec['scenes'][1]['asset'], '')
        today = self.fx.api('/api/bugun')
        self.assertEqual(len(today['brief']['flow']['requests']), 1)
        self.assertIn('Flow’da üretilecek 1 sahne', today['brief']['lines'][0])
        # sahneyi plandan çıkarmak isteği kapatır
        self.fx.api('/api/cinecode-islem', {'action': 'update_scenes', 'work': self.work, 'storyboard': board['id'],
                                            'scenes': [{'asset': self.frame1, 'duration_ms': 2000}]})
        self.assertEqual(self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['requests'], [])

    def test_manual_edit_keeps_flow_link(self):
        board = self.board_with_pending()
        rid = board['scenes'][1]['flow_request']
        updated = self.fx.api('/api/cinecode-islem', {
            'action': 'update_scenes', 'work': self.work, 'storyboard': board['id'],
            'scenes': [{'asset': self.frame1, 'duration_ms': 2000},
                       {'source_kind': 'flow_pending', 'flow_request': rid, 'duration_ms': 6000,
                        'description': 'Yüzü görünmeyen siluet kapıyı açar', 'audio': True}]})
        self.assertEqual(updated['scenes'][1]['flow_request'], rid)
        req = self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['requests'][0]
        self.assertEqual(req['id'], rid)
        self.assertEqual(req['seconds'], 6)

    @unittest.skipUnless(FFMPEG, 'FFmpeg yok')
    def test_clip_from_card_lands_in_its_scene_and_undo_restores_slot(self):
        board = self.board_with_pending()
        rid = board['scenes'][1]['flow_request']
        result = self.upload('flow.mp4', clip_bytes(720, 1280, 4), flow_request=rid)
        self.assertTrue(result['flow_placed'])
        self.assertIn('Sahne 2 sahnesine yerleşti', result['flow_notice'])
        self.assertIn('Klibin kendi sesi kullanılır', result['flow_notice'])  # L17: planda şarkı yok
        with atolye.database() as db:
            placed = cinecode_studio.get_storyboard(db, self.work, board['id'])
        scene = placed['scenes'][1]
        self.assertEqual(scene['source_kind'], 'flow_clip')
        self.assertEqual(scene['asset'], result['id'])
        self.assertEqual(scene['clip_audio'], 'mix')
        self.assertEqual(scene['flow_request'], rid)
        self.assertGreater(placed['version'], board['version'])
        # elle düzenleme (arayüz yalnız temel alanları gönderir) klip sesi ve istek bağını korur
        kept = self.fx.api('/api/cinecode-islem', {
            'action': 'update_scenes', 'work': self.work, 'storyboard': board['id'],
            'scenes': [{'asset': self.frame1, 'duration_ms': 2000},
                       {'asset': result['id'], 'source_kind': 'flow_clip', 'duration_ms': 4000, 'flow_request': rid}]})
        self.assertEqual(kept['scenes'][1]['clip_audio'], 'mix')
        # geri al
        undone = self.fx.api('/api/flow-istek', {'action': 'undo', 'id': rid})
        self.assertEqual(undone['request']['state'], 'bekliyor')
        with atolye.database() as db:
            back = cinecode_studio.get_storyboard(db, self.work, board['id'])
        self.assertEqual(back['scenes'][1]['source_kind'], 'flow_pending')
        self.assertNotIn('clip_audio', back['scenes'][1])

    @unittest.skipUnless(FFMPEG, 'FFmpeg yok')
    def test_wrong_orientation_waits_then_force_places(self):
        board = self.board_with_pending()
        rid = board['scenes'][1]['flow_request']
        result = self.upload('yatay.mp4', clip_bytes(1280, 720, 4), flow_request=rid)
        self.assertFalse(result['flow_placed'])
        self.assertIn('Biçim uyumsuz', result['flow_notice'])
        req = self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['requests'][0]
        self.assertEqual(req['state'], 'uyumsuz')
        forced = self.fx.api('/api/flow-istek', {'action': 'force', 'id': rid, 'asset': result['id']})
        self.assertTrue(forced['placed'])

    @unittest.skipUnless(FFMPEG, 'FFmpeg yok')
    def test_generic_upload_auto_matches_single_open_request(self):
        board = self.board_with_pending(audio=False)
        result = self.upload('flow-indir.mp4', clip_bytes(720, 1280, 4))
        self.assertTrue(result['flow_placed'])
        self.assertIn('kısıldı', result['flow_notice'])
        with atolye.database() as db:
            placed = cinecode_studio.get_storyboard(db, self.work, board['id'])
        self.assertEqual(placed['scenes'][1]['clip_audio'], 'mute')

    @unittest.skipUnless(FFMPEG, 'FFmpeg yok')
    def test_ambiguous_upload_asks_which_scene(self):
        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'İki Flow', 'aspect': '9:16',
            'scenes': [{'source_kind': 'flow_pending', 'duration_ms': 4000, 'description': 'Kapı'},
                       {'source_kind': 'flow_pending', 'duration_ms': 4000, 'description': 'Pencere'}]})
        result = self.upload('belirsiz.mp4', clip_bytes(720, 1280, 4))
        self.assertFalse(result.get('flow_placed'))
        asked = self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['unmatched']
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(asked[0]['options']), 2)
        second = board['scenes'][1]['flow_request']
        picked = self.fx.api('/api/flow-istek', {'action': 'attach', 'id': second, 'asset': result['id']})
        self.assertTrue(picked['placed'])
        self.assertEqual(self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['unmatched'], [])

    def test_kurgu_stage_lines_build_board_with_slots_and_keep_prompt(self):
        with atolye.database() as db:
            opened = flow_requests.from_stage(db, atolye.asset_root(), self.work, 'a' * 32,
                                              'FLOW → Sahne 2 · 8 sn · dikey · ses: nefes · istem: A silhouette breathes in the dark')
            # GEL-026-C2: aynı teslim ikinci kez işlenirse sahne aynı kalır (Keep); değişen sahne ayrı testte.
            again = flow_requests.from_stage(db, atolye.asset_root(), self.work, 'a' * 32,
                                             'FLOW → Sahne 2 · 8 sn · dikey · ses: nefes · istem: A silhouette breathes in the dark')
            board = cinecode_studio.get_storyboard(db, self.work, opened[0]['storyboard'])
        self.assertEqual(again, [])
        self.assertEqual(len(opened), 1)
        self.assertTrue(opened[0]['prompt'].startswith('A silhouette breathes'))
        self.assertEqual(opened[0]['source'], 'kurgu')
        self.assertEqual(board['aspect'], '9:16')
        kinds = [s['source_kind'] for s in board['scenes']]
        self.assertEqual(kinds, ['painted_frame', 'flow_pending', 'painted_frame'])
        self.assertEqual(board['scenes'][1]['flow_request'], opened[0]['id'])

    def test_polish_translates_plan_prompt_outside_transaction(self):
        self.board_with_pending()
        calls = []

        def fake(prompt, work):
            calls.append(prompt)
            return 'A faceless silhouette slowly opens a creaking wooden door, vertical framing.'
        self.assertEqual(flow_requests.polish(atolye.database, fake), 1)
        req = self.fx.api('/api/flow-istek?' + urlencode({'work': self.work}))['requests'][0]
        self.assertTrue(req['prompt'].startswith('A faceless silhouette'))
        self.assertIn('[9:16 · 4s · sound on]', req['prompt'])
        self.assertIn('Yüzü görünmeyen siluet', calls[0])
        self.assertEqual(flow_requests.polish(atolye.database, fake), 0)


@unittest.skipUnless(FFMPEG, 'FFmpeg yok')
class FlowRenderTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))

    def test_short_clip_loops_and_clip_audio_mixes_under_song(self):
        wav = self.fx.asset('sarki.wav', synthetic_beat_wav(bpm=120, seconds=6))
        frame = self.fx.asset('kare.png', synthetic_png())
        clip = self.fx.asset('kisa.mp4', clip_bytes(320, 180, 1.5))
        board = self.fx.api('/api/cinecode-islem', {
            'action': 'create', 'work': self.work, 'title': 'Döngü', 'aspect': '16:9', 'audio_asset': wav,
            'scenes': [{'asset': frame, 'duration_ms': 2000},
                       {'asset': clip, 'source_kind': 'flow_clip', 'duration_ms': 3000, 'clip_audio': 'mix'}]})
        self.assertEqual(board['scenes'][1]['clip_audio'], 'mix')
        self.fx.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.work,
                                            'storyboard': board['id'], 'frame_indices': [0, 1], 'confirmed': True})
        out = self.fx.api('/api/cinecode-islem', {'action': 'render_mp4', 'work': self.work, 'storyboard': board['id']})
        duration = float(out['probe']['format']['duration'])
        # Kısa klip kesilmedi: toplam süre iki sahnenin toplamı (5 sn), şarkıdan kayma yok.
        self.assertAlmostEqual(duration, 5.0, delta=0.35)
        kinds = {s['codec_type'] for s in out['probe']['streams']}
        self.assertEqual(kinds, {'video', 'audio'})


if __name__ == '__main__':
    unittest.main()
