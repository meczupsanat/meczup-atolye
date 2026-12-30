"""S15 — Three.js 3B mekân (SON_HAL 6aa).

3B sahne (``space_3d``) eserin kendi görselleriyle kurulur: arka plan + en çok 3 ön katman. Tablette gerçek zamanlı
oynatılır ve mevcut kayıt yoluyla (MP4 ya da WebM) kaydedilir; WebM kalırsa bilgisayar istasyonu kaydı MP4'e çevirir
(3B FFmpeg'le sahnelerden çizilemez). Kütüphane gömülü: three.js r187 (MIT), ağ yok.
"""
import hashlib
import json
import unittest
from pathlib import Path
from urllib.parse import urlencode

import araclar
import atolye
import cinecode_studio
import local_studio_tools as tools
import mp4_station
from test_s8_mp4_istasyonu import FFMPEG, StationBase, clip, png, wav

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class LibraryTests(unittest.TestCase):
    def test_three_is_vendored_offline_with_license_and_served(self):
        core, module = (WEB / 'three.core.js').read_bytes(), (WEB / 'three.module.js').read_bytes()
        license_text = (WEB / 'three-LICENSE.txt').read_text()
        self.assertIn(hashlib.sha256(module).hexdigest(), license_text)
        self.assertIn(hashlib.sha256(core).hexdigest(), license_text)
        self.assertIn('The MIT License', license_text)
        self.assertIn(b"REVISION = '187'", core)
        self.assertIn(b"from './three.core.js'", module)
        for path in ('/uc-mekan.js', '/three.module.js', '/three.core.js', '/three-LICENSE.txt'):
            self.assertIn(path, atolye.ASSETS)
        space = (WEB / 'uc-mekan.js').read_text()
        self.assertIn("import * as THREE from '/three.module.js';", space)  # yerelden; CDN/ağ yok
        self.assertNotRegex(space, r'https?://')
        # Yalnız eserin görselleri: dış model/doku yükleyicisi yok.
        for loader in ('GLTFLoader', 'OBJLoader', 'TextureLoader(', 'fetch('):
            self.assertNotIn(loader, space)


class SceneTests(StationBase):
    def scene_plan(self, layers=2, webm=False):
        back = self.fx.asset('oda.png', png('blue'))
        sil = self.fx.asset('siluet.png', png('green'))
        lamp = self.fx.asset('lamba.png', png('red'))
        data = {'action': 'create', 'work': self.work, 'title': 'Eşik 3B', 'aspect': '16:9', 'snap_to_bars': False,
                'audio_asset': self.fx.asset('ses.wav', wav(2.0)),
                'scenes': [{'asset': back, 'source_kind': 'space_3d', 'duration_ms': 1000, 'camera': 'dolly_in',
                            'atmosphere': 'night_dust', 'depth_layers': [sil, lamp][:layers]},
                           {'asset': back, 'source_kind': 'painted_frame', 'duration_ms': 1000, 'camera': 'slow_breathe'}]}
        board = self.api('/api/cinecode-islem', data)
        self.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
                                         'frame_indices': [0, 1], 'confirmed': True})
        return board, (back, sil, lamp)

    def test_space_scene_validation_and_player_spec(self):
        araclar.gerek('ffmpeg')
        board, (back, sil, lamp) = self.scene_plan()
        scene = board['scenes'][0]
        self.assertEqual(scene['source_kind'], 'space_3d')
        self.assertEqual([l['asset'] for l in scene['depth_layers']], [sil, lamp])
        spec = self.api('/api/cinecode-islem', {'action': 'player_spec', 'work': self.work, 'storyboard': board['id']})
        self.assertEqual([(l['asset'], l['mime']) for l in spec['scenes'][0]['depth_layers']],
                         [(sil, 'image/png'), (lamp, 'image/png')])
        self.assertEqual(spec['scenes'][0]['camera_key'], 'dolly_in')  # mevcut kamera anahtarı 3B yola çevrilir
        self.assertEqual(spec['scenes'][1]['depth_layers'], [])
        video = self.fx.asset('klip.mp4', clip('mp4'))
        base = {'action': 'create', 'work': self.work, 'title': 'x', 'aspect': '16:9'}
        self.assertIn('arka plan eserin bir görseli', self.fx.rejected('/api/cinecode-islem', {
            **base, 'scenes': [{'asset': video, 'source_kind': 'space_3d', 'duration_ms': 1000}]}))
        self.assertIn('en çok 3 ön katman', self.fx.rejected('/api/cinecode-islem', {
            **base, 'scenes': [{'asset': back, 'source_kind': 'space_3d', 'duration_ms': 1000,
                                'depth_layers': [sil, lamp, back, sil]}]}))
        self.assertIn('ön katmanlar eserin görselleri', self.fx.rejected('/api/cinecode-islem', {
            **base, 'scenes': [{'asset': back, 'source_kind': 'space_3d', 'duration_ms': 1000, 'depth_layers': [video]}]}))

    @unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
    def test_space_board_mp4_comes_from_recording_on_pc_station(self):
        board, _ = self.scene_plan()
        with atolye.database() as db:
            current = cinecode_studio.get_storyboard(db, self.work, board['id'])
            self.assertIsNone(mp4_station.enqueue_storyboard(db, atolye.asset_root(), self.work, current))  # kayıt yok
            with self.assertRaisesRegex(ValueError, 'önce tarayıcıda kaydedilir'):
                cinecode_studio.render_mp4(db, atolye.asset_root(), self.work, board['id'])
        saved = self.record(board, clip('webm'))  # tablet WebM kaydetti (3B gerçek zamanlı çizildi)
        self.assertEqual(saved['format'], 'webm')
        with atolye.database() as db:
            job = db.execute("SELECT * FROM mp4_station_jobs WHERE ref=?", ('board:' + board['id'],)).fetchone()
        spec = json.loads(job['spec'])
        self.assertTrue(job['label'].startswith('3B kayıt → MP4 · Eşik 3B'))
        self.assertEqual([f['id'] for f in spec['files']], [saved['video']['asset']])  # yalnız kayıt gider
        config = self.pair()
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        done = self.api('/api/cinecode?' + urlencode({'work': self.work}))['storyboards'][0]
        self.assertTrue(done['rendered_mp4_asset'])
        info = tools.probe(atolye.asset_root() / done['rendered_mp4_asset'])
        codecs = {s['codec_type']: s['codec_name'] for s in info['streams']}
        self.assertEqual(codecs, {'video': 'h264', 'audio': 'aac'})
        source = tools.probe(atolye.asset_root() / saved['video']['asset'])
        self.assertAlmostEqual(float(info['format']['duration']), float(source['format']['duration']), delta=0.3)

    def test_painted_boards_keep_scene_render_path(self):
        araclar.gerek('ffmpeg')
        board = self.board()
        with atolye.database() as db:
            self.assertFalse(cinecode_studio.has_space(cinecode_studio.get_storyboard(db, self.work, board['id'])))


if __name__ == '__main__':
    unittest.main()
