"""6v Suno-d: Müzik odası. FFmpeg ile yapılabilenler (kes, geçiş, denge, sıkıştırma, EQ, katman karışımı, konuşma altına
kısma, -16 LUFS) Atölye'de; tablette FFmpeg yok → S8 istasyonuna ``music`` işi. Yapılamayanlar (yeniden aranje, bölüm
değiştirme, uzatma, stem ayırma) Suno'ya: araç varsa Atölye, yoksa "Suno'da elle". Her adım geri alınır."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atolye
import local_studio_tools as tools
import mp4_station
import music_room
import suno_music
import workspace_tools as studio
from test_s8_mp4_istasyonu import FFMPEG, StationBase, wav

LINE = ('MİKS → kaynak: Eşik.wav · kes: 0:00-0:03 · geçiş: 0,5/1 · denge: -2 dB · sıkıştır · eq: sıcaklık · '
        'stem: piyano.wav (-6 dB), gitar.wav · konuşma: dış ses.wav · ses: -16 LUFS · yeniden aranje: string quartet · '
        'bölüm değiştir: 0:45-1:10')


class ParseTests(unittest.TestCase):
    def test_line_to_ffmpeg_ops_and_suno_jobs(self):
        ops, layers, suno = music_room.parse_line(LINE.split('→', 1)[1])
        self.assertEqual(ops, [{'op': 'kes', 'start': 0.0, 'end': 3.0}, {'op': 'gecis', 'in': 0.5, 'out': 1.0},
                               {'op': 'denge', 'db': -2.0}, {'op': 'sikistir'}, {'op': 'eq', 'preset': 'sicaklik'},
                               {'op': 'lufs', 'target': -16.0}])
        self.assertEqual(layers, {'source': 'Eşik.wav', 'stems': [{'name': 'piyano.wav', 'gain': -6.0}, {'name': 'gitar.wav', 'gain': 0.0}],
                                  'speech': 'dış ses.wav'})
        self.assertEqual([(s['kind'], s['params']) for s in suno], [('cover', {}), ('bolum', {'start': 45.0, 'end': 70.0})])
        self.assertEqual(suno[0]['style'], 'string quartet')

    def test_filter_graph_order_and_limits(self):
        graph = music_room.build_filter([{'op': 'lufs', 'target': -16}, {'op': 'kes', 'start': 1, 'end': 4},
                                         {'op': 'gecis', 'in': 0, 'out': 1}, {'op': 'sikistir'}],
                                        stems=[-6.0], duck=True)
        self.assertTrue(graph.startswith('[0:a]atrim=start=1.0:end=4.0,asetpts=PTS-STARTPTS,acompressor='))
        self.assertIn('[1:a]volume=-6.0dB[s1]', graph)
        self.assertIn('[2:a]apad,asplit=2[sp1][sp2]', graph)
        self.assertIn('sidechaincompress', graph)
        self.assertTrue(graph.endswith('afade=t=out:st=2.0:d=1.0,loudnorm=I=-16.0:TP=-1.5:LRA=11,aresample=48000[out]'))
        for bad in ({'op': 'denge', 'db': 30}, {'op': 'lufs', 'target': -3}, {'op': 'kes', 'start': 5, 'end': 2},
                    {'op': 'eq', 'preset': 'x'}, {'op': 'rm -rf'}):
            with self.assertRaises(ValueError):
                music_room.validate_ops([bad])
        with self.assertRaisesRegex(ValueError, 'süre'):
            music_room.build_filter([{'op': 'gecis', 'in': 0, 'out': 1}])

    @unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
    def test_real_render_trims_mixes_ducks_and_normalizes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, seconds in (('a', 4.0), ('b', 4.0), ('c', 2.0)):
                (root / name).write_bytes(wav(seconds, 16000))
            out = root / 'out.wav'
            music_room.render(root, {'asset': 'a', 'stems': [{'asset': 'b', 'gain': -6}], 'speech': {'asset': 'c'},
                                     'ops': [{'op': 'kes', 'start': 0.5, 'end': 3.5}, {'op': 'gecis', 'in': 0.2, 'out': 0.5},
                                             {'op': 'eq', 'preset': 'netlik'}, {'op': 'sikistir'}, {'op': 'lufs', 'target': -16}]}, out)
            info = tools.probe(out)
            stream = info['streams'][0]
            self.assertEqual((stream['codec_name'], stream['sample_rate'], stream['channels']), ('pcm_s16le', '48000', 2))
            self.assertAlmostEqual(float(info['format']['duration']), 3.0, delta=0.1)
            meter = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-i', str(out), '-af', 'ebur128', '-f', 'null', '-'],
                                   capture_output=True, text=True).stderr
            integrated = float(meter.rsplit('I:', 1)[1].split('LUFS')[0])
            self.assertAlmostEqual(integrated, -16.0, delta=2.0)


class MusicRoomFlowTests(StationBase):
    def setUp(self):
        super().setUp()
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.work))
        self.song = self.fx.asset('Eşik.wav', wav(4.0, 16000))
        self.piano = self.fx.asset('piyano.wav', wav(4.0, 16000))
        self.voice = self.fx.asset('dış ses.wav', wav(2.0, 16000))

    def open(self, line=LINE):
        with atolye.database() as db:
            return music_room.from_stage(db, atolye.asset_root(), self.work, 'c' * 32, 'Plan.\n' + line)

    def test_tablet_without_ffmpeg_queues_station_job_and_suno_gets_rest(self):
        ops, sunos = self.open()
        self.assertEqual(len(ops), 1)
        self.assertEqual(ops[0]['source_asset'], self.song)
        self.assertEqual(ops[0]['layers']['stems'], [{'asset': self.piano, 'gain': -6.0}])
        self.assertEqual(ops[0]['layers']['speech'], self.voice)
        self.assertIn('gitar.wav', ops[0]['note'])  # bulunamayan katman söylenir
        self.assertEqual({j['kind'] for j in sunos}, {'cover', 'bolum'})
        self.assertTrue(all(j['source_asset'] == self.song for j in sunos))
        self.assertEqual(self.open(), ([], []))  # teslim başına bir kez
        with patch.object(music_room, 'ffmpeg_here', return_value=False), atolye.database() as db:
            self.assertEqual(music_room.dispatch(db, atolye.asset_root()), [])
            job = db.execute("SELECT * FROM mp4_station_jobs WHERE kind='music'").fetchone()
            spec = json.loads(job['spec'])
            self.assertEqual((spec['tool'], spec['room']), ('music_process', 'Müzisyen'))
            self.assertEqual({f['id'] for f in spec['files']}, {self.song, self.piano, self.voice})
            self.assertEqual(music_room.item(db.execute('SELECT * FROM music_ops').fetchone())['state'], 'istasyon')
        # Suno MCP bağlı değil → cover/bölüm "Suno bağlantısı bekleniyor"
        suno_music.run_pending(atolye.database, atolye.asset_root(), caller=lambda *a, **k: None, sleep=lambda s: None)
        with atolye.database() as db:
            self.assertEqual({r['state'] for r in db.execute('SELECT state FROM suno_jobs')}, {'baglanti'})

    @unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
    def test_station_runs_music_job_and_undo_removes_output(self):
        self.open(LINE.split(' · yeniden')[0])
        with patch.object(music_room, 'ffmpeg_here', return_value=False), atolye.database() as db:
            music_room.dispatch(db, atolye.asset_root())
        config = self.pair()
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        with atolye.database() as db:
            op = music_room.item(db.execute('SELECT * FROM music_ops').fetchone())
            self.assertEqual(op['state'], 'tamam', op['note'])
            out = op['outputs'][0]
            self.assertEqual(out['name'], 'Eşik · müzik odası.wav')
            self.assertEqual(db.execute('SELECT room FROM room_files WHERE asset=?', (out['asset'],)).fetchone()[0], 'Müzisyen')
            brief = music_room.brief(db)
        self.assertIn('bilgisayar istasyonu', brief[0]['note'])
        path = atolye.asset_root() / out['asset']
        self.assertAlmostEqual(float(tools.probe(path)['format']['duration']), 3.0, delta=0.1)
        self.api('/api/muzik-odasi', {'action': 'undo', 'id': op['id']})
        self.assertFalse(path.exists())

    @unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
    def test_waits_for_suno_output_then_runs_locally_where_ffmpeg_exists(self):
        with atolye.database() as db:
            pending = suno_music.create(db, work=self.work, title='Eşik', style='folk', vocal='enstrumantal')
        ops, _ = self.open('MİKS → ses: -14 LUFS')
        self.assertEqual((ops[0]['state'], ops[0]['waits_on']), ('bekliyor-suno', pending['id']))
        saved = [{'asset': self.song}]
        with atolye.database() as db:
            self.assertEqual(music_room.on_suno_done(db, pending['id'], saved), 1)
            local = music_room.dispatch(db, atolye.asset_root())
        self.assertEqual(len(local), 1)
        music_room.run_local(atolye.database, atolye.asset_root(), *local[0])
        with atolye.database() as db:
            op = music_room.item(db.execute('SELECT * FROM music_ops').fetchone())
        self.assertEqual(op['state'], 'tamam')
        self.assertIn('yerel FFmpeg', op['note'])


if __name__ == '__main__':
    unittest.main()
