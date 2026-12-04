"""S8: tablette MP4 önceliği, bilgisayar MP4 istasyonu (eşleştirme, kuyruk, zincir adımları, geri al)."""
import importlib.util
import json
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
import wave
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import backup_archive
import cinecode_studio
import desk_overview
import local_studio_tools as tools
import mp4_station
import personal_runtime as runtime
import test_workflow_operations as fixtures

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


def load_station():
    spec = importlib.util.spec_from_file_location('mp4_istasyonu_fixture', ROOT / 'mp4_istasyonu.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wav(seconds=1.0, rate=8000):
    import math
    raw = BytesIO()
    with wave.open(raw, 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        out.writeframes(b''.join(struct.pack('<h', round(3000 * math.sin(i * .2))) for i in range(round(seconds * rate))))
    return raw.getvalue()


def png(color='blue'):
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / 'f.png'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', f'color={color}:s=320x180',
                        '-frames:v', '1', str(out)], check=True)
        return out.read_bytes()


def clip(kind, audio=True, fragmented=False):
    """Kısa gerçek video: MediaRecorder çıktısına benzer (WebM VP8+Opus ya da parçalı MP4 H.264+AAC)."""
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / ('c.' + kind)
        cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'color=red:s=160x90:d=1']
        if audio:
            cmd += ['-f', 'lavfi', '-i', 'sine=d=1']
        if kind == 'webm':
            cmd += ['-c:v', 'libvpx', '-b:v', '200k'] + (['-c:a', 'libopus'] if audio else [])
        else:
            cmd += ['-c:v', 'libx264', '-pix_fmt', 'yuv420p'] + (['-c:a', 'aac'] if audio else [])
            if fragmented:
                cmd += ['-movflags', 'frag_keyframe+empty_moov+default_base_moof']
        cmd += ['-shortest', str(out)]
        subprocess.run(cmd, check=True)
        return out.read_bytes()


def unavailable(*ids):
    real = tools.capabilities

    def caps():
        return [{**c, 'available': False} if c['id'] in ids else c for c in real()]
    return caps


class StationBase(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.api = self.fx.api
        self.station = load_station()
        conf = patch.dict('os.environ', {'MECZUP_ISTASYON_DIZINI': str(self.fx.base / 'istasyon')})
        conf.start()
        self.addCleanup(conf.stop)

    def req(self, token, data):
        with atolye.database() as db:
            return mp4_station.request(db, atolye.asset_root(), token, data)

    def pair(self, caps=None):
        code = self.api('/api/mp4-istasyonu', {'action': 'code'})['code']
        with patch.object(self.station, 'capabilities', return_value=caps or {'ffmpeg': True, 'tesseract': False, 'whisper': False}):
            return self.station.pair(self.fx.address, code)

    def client(self, config):
        return self.station.Client(config['url'], config['token'])

    def board(self, audio=True):
        f1 = self.fx.asset('sahne-1.png', png('blue'))
        f2 = self.fx.asset('sahne-2.png', png('green'))
        data = {'action': 'create', 'work': self.work, 'title': 'Eşik 2.5D', 'aspect': '16:9', 'snap_to_bars': False,
                'scenes': [{'asset': f1, 'source_kind': 'painted_frame', 'duration_ms': 1000, 'camera': 'dolly_in', 'atmosphere': 'amber_lamp'},
                           {'asset': f2, 'source_kind': 'painted_frame', 'duration_ms': 1000, 'camera': 'slow_breathe', 'atmosphere': 'night_dust'}]}
        if audio:
            data['audio_asset'] = self.fx.asset('ses.wav', wav(2.0))
        board = self.api('/api/cinecode-islem', data)
        self.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.work, 'storyboard': board['id'],
                                         'frame_indices': [0, 1], 'confirmed': True})
        return board

    def record(self, board, raw):
        import urllib.request
        req = urllib.request.Request(
            f"{self.fx.address}/api/cinecode-webm?work={self.work}&storyboard={board['id']}", data=raw, method='POST',
            headers={'Authorization': 'Bearer ' + atolye.TOKEN, 'Content-Type': 'application/octet-stream'})
        with fixtures.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())


@unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
class TabletRecordingTests(StationBase):
    def test_tablet_mp4_is_final_and_needs_no_station(self):
        board = self.board()
        saved = self.record(board, clip('mp4', fragmented=True))   # MediaRecorder MP4'ü parçalıdır
        self.assertEqual(saved['format'], 'mp4')
        self.assertEqual(saved['storyboard']['rendered_mp4_asset'], saved['video']['asset'])
        self.assertEqual(saved['storyboard']['rendered_webm_asset'], '')
        self.assertIn('doğrudan MP4', saved['notice'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM mp4_station_jobs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT kind FROM room_files WHERE asset=?', (saved['video']['asset'],)).fetchone()[0], 'Teslimler')

    def test_webm_queues_station_job_and_card_says_so(self):
        board = self.board()
        saved = self.record(board, clip('webm'))
        self.assertEqual(saved['format'], 'webm')
        self.assertTrue(saved['storyboard']['rendered_webm_asset'])
        self.assertEqual(saved['station'], 'MP4: bilgisayar istasyonunda sırada (eşli bilgisayar yok)')
        listing = self.api('/api/cinecode?' + urlencode({'work': self.work}))
        self.assertEqual(listing['station_lines'][board['id']], saved['station'])
        # Aynı sürüm ikinci kez kaydedilirse ikinci iş açılmaz.
        self.record(board, clip('webm'))
        status = self.api('/api/mp4-istasyonu')
        self.assertEqual(status['waiting'], 1)
        self.assertIn('Eşli bilgisayar yok · 1 iş bekliyor', status['line'])

    def test_recording_without_audio_track_is_rejected_and_nothing_saved(self):
        board = self.board(audio=True)
        with atolye.database() as db:
            before = db.execute('SELECT COUNT(*) FROM assets').fetchone()[0]
        with self.assertRaises(Exception):
            self.record(board, clip('mp4', audio=False))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0], before)
            self.assertEqual(db.execute("SELECT rendered_mp4_asset FROM cinecode_storyboards").fetchone()[0], '')


class PairingTests(StationBase):
    def test_code_is_single_use_limited_and_revocable(self):
        code = self.api('/api/mp4-istasyonu', {'action': 'code'})
        self.assertRegex(code['code'], r'^[A-Z2-9]{4}-[A-Z2-9]{4}$')
        for _ in range(mp4_station.CODE_ATTEMPTS):
            with self.assertRaises(self.station.Unpaired):
                self.station.pair(self.fx.address, 'AAAA-AAAA')
        with self.assertRaises(self.station.Unpaired):   # beş yanlıştan sonra doğru kod da geçmez
            self.station.pair(self.fx.address, code['code'])
        config = self.pair()
        self.assertTrue(self.station.config_path().is_file())
        code2 = self.api('/api/mp4-istasyonu', {'action': 'code'})['code']
        self.station.pair(self.fx.address, code2)
        with self.assertRaises(self.station.Unpaired):   # tek kullanımlık
            self.station.pair(self.fx.address, code2)
        status = self.api('/api/mp4-istasyonu')
        self.assertEqual(len(status['stations']), 2)
        self.api('/api/mp4-istasyonu', {'action': 'revoke', 'station': config['station']})
        self.assertEqual(self.station.run(config, once=True), 2)   # eşleşme kalktı → çık

    def test_address_policy_only_tailscale_or_https(self):
        check = self.station.check_address
        self.assertEqual(check('http://100.101.102.103:8766/'), 'http://100.101.102.103:8766')
        self.assertEqual(check('https://tablet.ag.ts.net'), 'https://tablet.ag.ts.net')
        self.assertEqual(check('http://127.0.0.1:8765'), 'http://127.0.0.1:8765')
        for bad in ('http://192.168.1.5:8766', 'http://tablet.ag.ts.net', 'http://100.200.1.1:8766',
                    'https://x.ts.net/telefon', 'ftp://100.101.102.103'):
            with self.assertRaises(ValueError):
                check(bad)

    def test_station_token_has_no_owner_rights(self):
        config = self.pair()
        import urllib.request
        from urllib.error import HTTPError
        req = urllib.request.Request(self.fx.address + '/api/mp4-istasyonu', headers={'Authorization': 'Bearer ' + config['token']})
        with self.assertRaises(HTTPError):
            fixtures.urlopen(req, timeout=5)

    def test_autostart_is_written_and_removed(self):
        home = self.fx.base / 'ev'
        for name in ('mac', 'windows'):
            with patch.object(self.station, 'system', return_value=name), \
                 patch.object(self.station.Path, 'home', return_value=home), \
                 patch.dict('os.environ', {'APPDATA': str(home / 'AppData')}), \
                 patch.object(self.station.subprocess, 'run') as launch:
                path = self.station.install_autostart()
                self.assertTrue(path.is_file())
                self.assertIn('mp4_istasyonu.py', path.read_text(errors='ignore') if name == 'windows' else path.read_bytes().decode())
                self.assertEqual(self.station.remove_autostart(), [path])
                self.assertFalse(path.exists())
                if name == 'mac':
                    self.assertEqual(launch.call_args_list[0].args[0][:2], ['launchctl', 'load'])


@unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
class StoryboardStationTests(StationBase):
    def test_pc_renders_mp4_directly_from_scenes_and_delivers(self):
        board = self.board()
        self.record(board, clip('webm'))
        config = self.pair()
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        listing = self.api('/api/cinecode?' + urlencode({'work': self.work}))
        done = listing['storyboards'][0]
        self.assertTrue(done['rendered_mp4_asset'])
        self.assertEqual(listing['station_lines'][board['id']], '')
        path = atolye.asset_root() / done['rendered_mp4_asset']
        info = tools.probe(path)
        self.assertEqual({s['codec_type'] for s in info['streams']}, {'video', 'audio'})
        self.assertAlmostEqual(float(info['format']['duration']), 2.0, delta=0.3)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT kind FROM room_files WHERE asset=?', (done['rendered_mp4_asset'],)).fetchone()[0], 'Teslimler')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mp4_station_uploads").fetchone()[0], 1)
            mp4_station.cleanup(db, atolye.asset_root())
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mp4_station_uploads").fetchone()[0], 0)
        status = self.api('/api/mp4-istasyonu')
        job = status['jobs'][0]
        self.assertEqual(job['state'], 'done')
        self.assertEqual(job['result']['execution'], 'station')
        self.assertIn('sıra boş', status['line'])
        # Geri al: MP4 sahne planından ayrılır, dosya eserde kalır; ikinci geri al reddedilir.
        self.api('/api/mp4-istasyonu', {'action': 'undo', 'job': job['id']})
        self.assertEqual(self.api('/api/cinecode?' + urlencode({'work': self.work}))['storyboards'][0]['rendered_mp4_asset'], '')
        self.assertTrue(path.is_file())
        with self.assertRaises(Exception):
            self.api('/api/mp4-istasyonu', {'action': 'undo', 'job': job['id']})

    def test_station_without_ffmpeg_never_claims_and_job_waits(self):
        board = self.board()
        self.record(board, clip('webm'))
        config = self.pair({'ffmpeg': False, 'tesseract': False, 'whisper': False})
        with patch.object(self.station, 'capabilities', return_value={'ffmpeg': False, 'tesseract': False, 'whisper': False}):
            self.assertEqual(self.station.cycle(self.client(config)), 0)
        status = self.api('/api/mp4-istasyonu')
        self.assertIn('FFmpeg yok', status['line'])
        self.assertEqual(status['jobs'][0]['state'], 'queued')

    def test_pc_off_midway_requeues_without_counting_failure_and_stale_version_cancels(self):
        board = self.board()
        self.record(board, clip('webm'))
        config = self.pair()
        packet = self.req(config['token'], {'action': 'claim'})
        self.assertEqual(packet['kind'], 'storyboard')
        with atolye.database() as db:
            db.execute("UPDATE mp4_station_jobs SET lease_until='2000-01-01T00:00:00+00:00'")
        with self.assertRaises(ValueError):   # eski kira sonuç yazamaz
            self.req(config['token'], {'action': 'heartbeat', 'job': packet['job'], 'claim': packet['claim']})
        status = self.api('/api/mp4-istasyonu')
        self.assertEqual(status['jobs'][0]['state'], 'queued')
        with atolye.database() as db:
            self.assertEqual(tuple(db.execute('SELECT requeues,failures FROM mp4_station_jobs').fetchone()), (1, 0))
        # Sahne planı değişirse (yeni sürüm) bekleyen iş iptal olur.
        self.api('/api/cinecode-islem', {'action': 'update_scenes', 'work': self.work, 'storyboard': board['id'],
                                         'scenes': board['scenes'][:1] + board['scenes'][1:]})
        status = self.api('/api/mp4-istasyonu')
        self.assertEqual(status['jobs'][0]['state'], 'cancelled')
        self.assertEqual(status['waiting'], 0)

    def test_queued_job_undo_and_brief_line_after_a_day(self):
        board = self.board()
        self.record(board, clip('webm'))
        with atolye.database() as db:
            self.assertEqual(mp4_station.brief_line(db), '')   # bir günden kısa bekleyen iş özete düşmez
            old = (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()
            db.execute('UPDATE mp4_station_jobs SET created=?', (old,))
            line = mp4_station.brief_line(db)
            self.assertIn('MP4 istasyonu: 1 iş bir günden uzun süredir bilgisayarı bekliyor (eşli bilgisayar yok)', line)
            self.assertIn(line, json.dumps(desk_overview.daily_brief(db), ensure_ascii=False))
        job = self.api('/api/mp4-istasyonu')['jobs'][0]
        self.api('/api/mp4-istasyonu', {'action': 'undo', 'job': job['id']})
        self.assertEqual(self.api('/api/mp4-istasyonu')['jobs'][0]['state'], 'cancelled')
        with atolye.database() as db:
            self.assertEqual(mp4_station.brief_line(db), '')


def identity():
    return uuid.uuid4().hex


@unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
class ChainStepStationTests(StationBase):
    def setUp(self):
        super().setUp()
        self.api('/api/eser', {'id': self.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['Müzisyen', 'Kurgu', 'Redaktör', 'Tasarı']})
        nocaps = patch.object(tools, 'capabilities', side_effect=unavailable('render_video', 'audio_convert'))
        nocaps.start()
        self.addCleanup(nocaps.stop)

    def begin(self, operations):
        data = {'request_id': identity(), 'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                'goal': 'Sahne ve sesten video hazırla.', 'duration_seconds': 3600, 'operations': operations}
        preview = self.api('/api/kisisel-calisma-onizle', data)
        return self.api('/api/kisisel-calisma', {**data, 'approval': preview['approval'], 'confirmed': True})

    def cycle(self):
        return runtime.cycle(atolye.database, atolye.asset_root())

    def status(self, run):
        return self.api('/api/kisisel-calisma?' + urlencode({'work': self.work, 'id': run['id']}))

    def render_ops(self):
        audio = self.fx.asset('ses.wav', wav(1.2))
        image = self.fx.asset('kare.png', png())
        return [{'tool': 'render_video', 'args': {'audio': audio, 'scenes': [{'asset': image, 'start_ms': 0, 'end_ms': 1200}]}}]

    def test_without_station_step_stays_on_old_manual_path(self):
        run = self.begin(self.render_ops())
        with patch.object(tools, 'execute', side_effect=ValueError('ffmpeg bu yürütücüde kurulu değil.')):
            self.assertEqual(self.cycle()['kind'], 'blocked')
        self.assertIsNone(self.status(run)['station'])
        with atolye.database() as db:
            caps = runtime._planner_capabilities(db)
        self.assertFalse(next(c for c in caps if c['id'] == 'render_video')['available'])

    def test_paired_station_runs_chain_step_and_chain_continues(self):
        config = self.pair()
        with atolye.database() as db:
            caps = runtime._planner_capabilities(db)
        planned = next(c for c in caps if c['id'] == 'render_video')
        self.assertTrue(planned['available'])
        self.assertEqual(planned['execution'], 'station')
        run = self.begin(self.render_ops())
        self.assertEqual(self.cycle()['kind'], 'station_waiting')
        state = self.status(run)
        self.assertEqual(state['state'], 'remote_waiting')
        self.assertEqual(state['operations'][0]['state'], 'station')
        self.assertIn('Bilgisayar istasyonu bekleniyor', state['error'])
        self.assertEqual(state['station']['state'], 'queued')
        self.assertEqual(self.cycle()['kind'], 'idle')   # bilgisayar kapalıyken iş bekler, engellenmez
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        state = self.status(run)
        self.assertEqual(state['operations'][0]['state'], 'done')
        self.assertEqual(state['operations'][0]['result']['execution'], 'station')
        self.assertEqual(state['state'], 'running')
        outputs = state['operations'][0]['result']['outputs']
        self.assertEqual({o['name'] for o in outputs}, {'sahne-kurgusu.mp4', 'kurgu-kaynaklari.json'})
        info = tools.probe(atolye.asset_root() / next(o['asset'] for o in outputs if o['name'].endswith('.mp4')))
        self.assertEqual({s['codec_type'] for s in info['streams']}, {'video', 'audio'})
        for _ in range(6):
            if self.cycle()['kind'] == 'delivered':
                break
        else:
            self.fail('Zincir teslim üretmedi.')

    def test_station_failure_twice_blocks_step_and_undo_then_retry_requeues(self):
        config = self.pair()
        run = self.begin(self.render_ops())
        self.assertEqual(self.cycle()['kind'], 'station_waiting')
        for expected in ('requeued', 'failed'):
            packet = self.req(config['token'], {'action': 'claim'})
            result = self.req(config['token'], {'action': 'fail', 'job': packet['job'], 'claim': packet['claim'], 'error': 'ffmpeg çöktü'})
            self.assertTrue(result[expected])
        state = self.status(run)
        self.assertEqual(state['state'], 'blocked')
        self.assertEqual(state['operations'][0]['state'], 'blocked')
        self.assertIn('ffmpeg çöktü', state['error'])
        # Yeniden dene → adım yeniden istasyona gider; sıradaki iş geri alınınca adım engellenir.
        self.api('/api/kisisel-calisma', {'action': 'retry', 'id': run['id']})
        self.assertEqual(self.cycle()['kind'], 'station_waiting')
        job = self.status(run)['station']
        self.api('/api/mp4-istasyonu', {'action': 'undo', 'job': job['id']})
        state = self.status(run)
        self.assertEqual((state['state'], state['operations'][0]['state']), ('blocked', 'blocked'))
        self.assertIn('geri alındı', state['error'])

    def test_backup_restore_returns_station_steps_to_normal_path(self):
        config = self.pair()
        run = self.begin(self.render_ops())
        self.assertEqual(self.cycle()['kind'], 'station_waiting')
        self.req(config['token'], {'action': 'claim'})
        local = self.fx.base / 'kopya.sqlite3'
        with sqlite3.connect(atolye.DB) as src, sqlite3.connect(local) as dst:
            src.backup(dst)
        backup_archive.pause_external(local)
        with sqlite3.connect(local) as db:
            self.assertEqual(db.execute('SELECT state FROM personal_tool_operations').fetchone()[0], 'pending')
            self.assertEqual(db.execute('SELECT state,station FROM mp4_station_jobs').fetchone(), ('cancelled', ''))



class ParallelChainStationTests(unittest.TestCase):
    """7d paralel zincirde istasyonu bekleyen oda öteki odaları durdurmaz."""

    def setUp(self):
        from test_gel025_persistent_and_multiaccount import _reset_atolye_globals
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_station_stage_is_skipped_and_independent_room_still_picked(self):
        import atelier_hierarchy
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': 'Eşik Bölüm 2 için klip hazırla, açıklamasını da yaz',
                                                   'route': 'meczup', 'work': self.fx.work},
                                                  api_key='test-key', default_gemini_model='gemini-2.5-flash')
        pos = {s['room']: i for i, s in enumerate(launched['stages'])}
        until, now = '2999-01-01T00:00:00+00:00', '2000-01-01T00:00:00+00:00'
        with atolye.database() as db:
            db.execute("UPDATE personal_tool_operations SET state='station' WHERE run=? AND position=? AND ordinal="
                       "(SELECT MIN(ordinal) FROM personal_tool_operations WHERE run=? AND position=?)",
                       (launched['run'], pos['Müzisyen'], launched['run'], pos['Müzisyen']))
            run = db.execute('SELECT * FROM personal_runs WHERE id=?', (launched['run'],)).fetchone()
            first = runtime.pick_position(db, run, 'w1', until, now)
            second = runtime.pick_position(db, run, 'w2', until, now)
        self.assertEqual(first, pos['Redaktör'])
        self.assertIsNone(second)

if __name__ == '__main__':
    unittest.main()
