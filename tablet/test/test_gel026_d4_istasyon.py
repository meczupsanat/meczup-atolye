"""GEL-026-D4: PC istasyonu — 9:16 dikey kesit, kayıtlar arası ölü boşluk, isteğe bağlı yerel ComfyUI."""
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import istasyon_araclari
import istasyon_isleri
import kapak
import kaynak_dunya
import local_studio_tools as tools
import meczup_ihtiyac
import mp4_station
import turev
import workspace_tools as studio
from test_s8_mp4_istasyonu import StationBase

FFMPEG = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
CAPS = {'ffmpeg': True, 'tesseract': False, 'whisper': False, 'comfyui': False}


def horizontal(seconds=6):
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp) / 'bolum.mp4'
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', f'testsrc=s=640x360:d={seconds}',
                        '-f', 'lavfi', '-i', f'sine=d={seconds}', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-shortest', str(out)], check=True)
        return out.read_bytes()


def speech(parts, rate=16000):
    """[(saniye, ses_var_mı)] → mono WAV."""
    raw = BytesIO()
    with wave.open(raw, 'wb') as out:
        out.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        for seconds, loud in parts:
            out.writeframes(b''.join(struct.pack('<h', round(6000 * math.sin(i * .3)) if loud else 0)
                                     for i in range(round(seconds * rate))))
    return raw.getvalue()


def seconds_of(path):
    return float(tools.probe(path)['format']['duration'])


SRT = ('1\n00:00:01,000 --> 00:00:02,500\nİlk söz\n\n2\n00:00:03,000 --> 00:00:04,000\nİkinci söz\n\n'
       '3\n00:00:05,500 --> 00:00:06,000\nDışarıda\n').encode()


class PureTests(unittest.TestCase):
    def test_srt_slice_shifts_and_clips_and_style_follows_c5_box(self):
        piece = istasyon_araclari.srt_slice(SRT, 1500, 4000).decode()
        self.assertIn('00:00:00,000 --> 00:00:01,000\nİlk söz', piece)
        self.assertIn('00:00:01,500 --> 00:00:02,500\nİkinci söz', piece)
        self.assertNotIn('Dışarıda', piece)
        self.assertEqual(istasyon_araclari.srt_slice(SRT, 7000, 9000), b'')
        style = istasyon_araclari.caption_style()
        # C5 9:16 kutusunun alt kenarı 0.72 → arayüzün (alttan %20) üstünde: 288 ölçeğinde MarginV 81
        self.assertIn('MarginV=81', style)
        self.assertIn('Alignment=2', style)

    def test_station_only_tools_stay_out_of_planner_capabilities(self):
        ids = {c['id'] for c in tools.capabilities()}
        self.assertFalse(ids & set(istasyon_araclari.NAMES))
        self.assertEqual(mp4_station._capabilities({'comfyui': 1, 'x': 1}),
                         {'ffmpeg': False, 'tesseract': False, 'whisper': False, 'comfyui': True})


@unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
class VerticalClipTests(StationBase):
    def clips(self, rows):
        with atolye.database() as db:
            turev.initialize(db)
            for no, (a, b) in enumerate(rows, 1):
                db.execute('INSERT INTO turevler(run,round,work,kind,no,text,start_ms,end_ms,created) '
                           'VALUES(?,?,?,?,?,?,?,?,?)', ('r1', 1, self.work, 'kesit', no, 'an', a, b, studio.stamp()))

    def test_kesit_queues_without_station_then_pc_cuts_9x16_with_safe_captions(self):
        self.clips([(1000, 3000), (3000, 5500)])
        with atolye.database() as db:
            self.assertEqual(istasyon_isleri.dikey(db, atolye.asset_root(), self.work), '')  # video yok: bekler
        self.fx.asset('bolum.mp4', horizontal())
        self.fx.asset('bolum.srt', SRT)
        with atolye.database() as db:
            line = istasyon_isleri.dikey(db, atolye.asset_root(), self.work)
            self.assertIn('Atölye ekranı açık kalınca tablette hazırlarım', line)  # ADR-082
            self.assertEqual(istasyon_isleri.dikey(db, atolye.asset_root(), self.work), '')  # ikinci kez kuyruğa girmez
            self.assertEqual({r[0] for r in db.execute("SELECT state FROM turevler WHERE kind='kesit'")}, {'sirada'})
        config = self.pair(CAPS)
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        with atolye.database() as db:
            rows = db.execute("SELECT id,name FROM assets WHERE work=? AND name LIKE 'dikey-kesit-%'", (self.work,)).fetchall()
            self.assertEqual(sorted(r['name'] for r in rows), ['dikey-kesit-1.mp4', 'dikey-kesit-2.mp4'])
            self.assertEqual({r[0] for r in db.execute("SELECT state FROM turevler WHERE kind='kesit'")}, {'kesildi'})
            said = db.execute("SELECT answer FROM meczup_conversation ORDER BY created DESC LIMIT 1").fetchone()[0]
            self.assertIn('Dikey kesitler hazır: 2 kısa video', said)
            proof = db.execute("SELECT id FROM assets WHERE work=? AND name='dikey-kesitler.json'", (self.work,)).fetchone()[0]
            # dikey çıktı yeni "yatay video" sayılmaz
            self.assertEqual(istasyon_isleri.horizontal_video(db, self.work)['name'], 'bolum.mp4')
        report = json.loads((atolye.asset_root() / proof).read_text())
        self.assertTrue(all(c['captions'] for c in report['clips']))
        first = atolye.asset_root() / next(r['id'] for r in rows if r['name'] == 'dikey-kesit-1.mp4')
        video = next(s for s in tools.probe(first)['streams'] if s['codec_type'] == 'video')
        self.assertEqual((video['width'], video['height']), (1080, 1920))
        self.assertAlmostEqual(seconds_of(first), 2.0, delta=0.2)

    def test_vertical_source_fails_and_owner_hears_once(self):
        self.clips([(0, 1500)])
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'v.mp4'
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=180x320:d=2',
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(out)], check=True)
            self.fx.asset('eski.mp4', out.read_bytes())
        config = self.pair(CAPS)
        with atolye.database() as db:
            self.assertIn('bilgisayar istasyonunda hazırlanıyor', istasyon_isleri.dikey(db, atolye.asset_root(), self.work))
        for _ in range(2):  # iki açık hata → iş düşer
            self.station.cycle(self.client(config))
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT state FROM mp4_station_jobs").fetchone()[0], 'failed')
            self.assertEqual(db.execute("SELECT state FROM turevler").fetchone()[0], 'hata')
            said = db.execute("SELECT answer FROM meczup_conversation ORDER BY created DESC LIMIT 1").fetchone()[0]
            self.assertIn('yatay değil', said)


@unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
class DeadAirTests(StationBase):
    def setUp(self):
        super().setUp()
        inceleme = patch.object(kaynak_dunya, 'is_inceleme', return_value=True)
        inceleme.start()
        self.addCleanup(inceleme.stop)
        self.first = self.fx.asset('kayit-1.wav', speech([(1.0, True), (3.0, False), (1.0, True), (3.0, False)]))
        self.second = self.fx.asset('kayit-2.wav', speech([(1.5, True)]))
        with atolye.database() as db:
            db.execute("UPDATE assets SET created='2026-01-01T00:00:00+00:00' WHERE id=?", (self.first,))
            kaynak_dunya.mark_owner(db, self.work, self.first, 'kayit-1.wav')
            kaynak_dunya.mark_owner(db, self.work, self.second, 'kayit-2.wav')

    def merged(self, name):
        with atolye.database() as db:
            asset = db.execute('SELECT id FROM assets WHERE work=? AND name=?', (self.work, name)).fetchone()[0]
        return atolye.asset_root() / asset

    def test_only_gaps_between_recordings_tighten_inner_silence_needs_owner_yes(self):
        config = self.pair(CAPS)
        with atolye.database() as db:
            self.assertEqual(istasyon_isleri.cycle(db, atolye.asset_root()), 1)
            self.assertEqual(istasyon_isleri.cycle(db, atolye.asset_root()), 0)
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        # kayıtların içi aynen: 8 sn + 0,7 sn boşluk + 1,5 sn
        self.assertAlmostEqual(seconds_of(self.merged('kayitlar-birlesik.wav')), 10.2, delta=0.05)
        with atolye.database() as db:
            report = json.loads((atolye.asset_root() / db.execute(
                "SELECT id FROM assets WHERE work=? AND name='bosluk-raporu.json'", (self.work,)).fetchone()[0]).read_text())
            self.assertEqual([(f['where'], f['name']) for f in report['inner_silences']],
                             [('iç', 'kayit-1.wav'), ('son', 'kayit-1.wav')])
            needs = meczup_ihtiyac.waiting(db)
            self.assertEqual([n['kind'] for n in needs], ['inner_silence'])
            self.assertIn('Kaydın kendisine dokunmadım', needs[0]['text'])
            item = [i for i in meczup_ihtiyac.items(db) if i['need_kind'] == 'inner_silence'][0]
            self.assertEqual(item['apply_label'], 'Kısalt')
        # Sohbette "evet" (Meczup'un sorusu son söz) → onaylı ikinci iş
        reply = meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'evet', 'meczup')
        self.assertIn('kısaltıyorum', reply)
        self.assertEqual(self.station.cycle(self.client(config)), 1)
        # yalnız iç sessizlik kısaldı (3 sn → 0,6 sn pay); sondaki sessizlik sorulmadı, aynen
        self.assertAlmostEqual(seconds_of(self.merged('kayitlar-birlesik-onayli.wav')), 7.8, delta=0.1)
        with atolye.database() as db:
            self.assertEqual(meczup_ihtiyac.waiting(db), [])

    def test_owner_no_keeps_recordings_untouched(self):
        config = self.pair(CAPS)
        with atolye.database() as db:
            istasyon_isleri.cycle(db, atolye.asset_root())
        self.station.cycle(self.client(config))
        with atolye.database() as db:
            need = meczup_ihtiyac.waiting(db)[0]['id']
        self.assertIn('dokunmuyorum', atolye.need_decide(need, 'decline'))
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT state FROM run_needs WHERE id=?", (need,)).fetchone()[0], 'declined')
            self.assertEqual(db.execute("SELECT COUNT(*) FROM mp4_station_jobs WHERE state='queued'").fetchone()[0], 0)


class ComfyUITests(StationBase):
    def choose_make(self):
        with atolye.database() as db:
            kapak.initialize(db)
            kapak.choose(db, self.work, 'r1', 1, {'no': 1, 'label': 'Üretilecek kare: eski plak, loş stüdyo', 'asset': ''})

    def test_without_comfyui_capability_cover_waits_on_flow_path(self):
        self.choose_make()
        self.pair(CAPS)
        with atolye.database() as db:
            self.assertEqual(istasyon_isleri.kapak_karesi(db, self.work), '')

    @unittest.skipUnless(FFMPEG, 'FFmpeg kurulu değil')
    def test_local_comfyui_frame_becomes_the_cover(self):
        from test_s8_mp4_istasyonu import png
        image = png('navy')
        calls = []

        def fake(path, data=None, timeout=30):
            calls.append((path, data))
            if path.startswith('/object_info'):
                return {'CheckpointLoaderSimple': {'input': {'required': {'ckpt_name': [['flux1-schnell.safetensors']]}}}}
            if path == '/prompt':
                return {'prompt_id': 'p1'}
            if path.startswith('/history'):
                return {'p1': {'outputs': {'9': {'images': [{'filename': 'meczup_0001.png', 'type': 'output'}]}}}}
            return image

        self.choose_make()
        caps = {**CAPS, 'comfyui': True}
        config = self.pair(caps)
        with atolye.database() as db:
            self.assertIn('ComfyUI', istasyon_isleri.kapak_karesi(db, self.work))
        with patch.object(self.station, 'capabilities', return_value=caps), \
                patch.object(istasyon_araclari, '_comfy', side_effect=fake):
            self.assertEqual(self.station.cycle(self.client(config)), 1)
        graph = next(d for p, d in calls if p == '/prompt')['prompt']
        self.assertEqual(graph['4']['inputs']['ckpt_name'], 'flux1-schnell.safetensors')
        self.assertIn('eski plak', graph['6']['inputs']['text'])
        with atolye.database() as db:
            sec = kapak.chosen(db, self.work)
            self.assertEqual(sec['state'], 'secildi')
            self.assertEqual(db.execute('SELECT name FROM assets WHERE id=?', (sec['asset'],)).fetchone()[0],
                             'comfyui-kapak.png')
            self.assertEqual(istasyon_isleri.kapak_karesi(db, self.work), '')


if __name__ == '__main__':
    unittest.main()
