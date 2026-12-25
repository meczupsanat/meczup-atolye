"""L17 (Ö34): Flow sahneleri tamamlanınca Atölye klibi kendisi kurgular; sonuç işin tek onayı olarak gelir."""
import json
import shutil
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode

import atolye
import atelier_hierarchy
import cinecode_studio
import kendi_kurgu
import media_container_probe
import workspace_tools as studio
import yayin_plani
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · zincir sahte modelle yürür
from test_cinecode_and_mcp_production import synthetic_png
from test_flow_requests import clip_bytes
from deneme_duzeni import PLATFORM_METNI, _platformlar
from test_m26_is_sonuc import Fixture

PLAN = ('Kurgu planı hazır.\n'
        'FLOW → Sahne 1 · 4 sn · dikey · ses: yok · istem: a road at dusk\n'
        'FLOW → Sahne 2 · 4 sn · dikey · ses: rüzgâr · istem: wind over a field\n')
JURY = json.dumps({'score': 7, 'answers': {k: {'timecode': '00:01', 'note': 'Sahne okunuyor.'} for k, _ in cinecode_studio.JURY_QUESTIONS},
                   'fixes': [{'timecode': '00:04', 'change': 'İkinci sahneyi kısalt', 'impact': 'ritim'}]})


@unittest.skipUnless(shutil.which('ffmpeg'), 'FFmpeg yok')
class KendiKurguTests(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = PLAN
        for patcher in (patch.object(atelier_hierarchy, 'local_specialist_synthesis', lambda *a, **k: PLAN),
                        patch.object(atolye, 'kick_flow_sound', lambda *a, **k: None),
                        patch.object(atolye, 'kick_flow_polish', lambda: None)):
            patcher.start()
            self.addCleanup(patcher.stop)
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(studio.ROOMS)), self.fx.work))

    def video_job(self):
        run = atelier_hierarchy.launch_chain(
            atolye.database, atolye.asset_root(),
            {'goal': 'Kısa klibi hazırla', 'route': 'agent', 'target': 'Kurgu', 'work': self.fx.work},
            api_key='k', default_gemini_model='gemini-3.8-flash')['run']
        for _ in range(12):
            out = self.drive()
            if out.get('kind') in ('product_pending', 'idle'):
                break
        self.assertEqual(self.state(run)[0], 'product', out)
        return run

    def requests(self):
        return self.fx.api('/api/flow-istek?' + urlencode({'work': self.fx.work}))['requests']

    def bring(self, request, seconds=5):
        return self.fx.api('/api/eser-dosya?' + urlencode({'work': self.fx.work, 'name': f"{request['label']}.mp4",
                                                           'flow_request': request['id']}),
                           binary=clip_bytes(360, 640, seconds))

    def board(self):
        with atolye.database() as db:
            return cinecode_studio.list_storyboards(db, self.fx.work)[0]

    def turns(self):
        return [t for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['model'] == 'sonuc']

    def cycles(self, **kw):
        out = []
        while (did := kendi_kurgu.cycle(atolye.database, atolye.asset_root(), on_error=self.fail, **kw)):
            out.append(did)
        return out

    def test_last_clip_starts_the_edit_and_the_film_is_the_single_result(self):
        run = self.video_job()
        first, second = self.requests()
        self.bring(first)
        self.assertEqual(self.cycles(), [])  # ikinci sahne bekleniyor
        self.bring(second)
        self.assertEqual(self.cycles(jury=lambda prompt, work: JURY), ['kurgu', 'bitir'])
        board = self.board()
        film = atolye.asset_root() / board['rendered_mp4_asset']
        self.assertEqual(media_container_probe.video_size(film), (720, 1280))
        self.assertAlmostEqual(media_container_probe.probe_mp4(film)['duration_ms'], 8000, delta=200)  # 5 sn'lik klipler kırpıldı
        self.assertEqual(self.state(run), ('awaiting_owner_approval', 'awaiting_review'))
        [turn] = self.turns()  # tek sonuç; "paket" satırı ayrıca gelmez
        self.assertIn('klibi hazır: 8 sn, 2 sahne. Jüri: 7/10. Önerisi: 00:04 İkinci sahneyi kısalt', turn['answer'])
        self.assertNotIn('FLOW', turn['answer'])
        chat = self.fx.api('/api/meczup-sohbet')
        self.assertEqual(chat['videos'][turn['request_id']]['asset'], board['rendered_mp4_asset'])
        today = self.fx.api('/api/bugun')
        self.assertEqual([i['id'] for i in today['items'] if i['lane'] == 'approval'], [run])
        self.assertEqual(today['approvals'], 1)
        self.assertEqual(self.cycles(), [])  # bir kez

    def test_share_gives_the_film_not_a_raw_clip_or_internal_text(self):
        run = self.video_job()
        for request in self.requests():
            self.bring(request)
        self.cycles()
        with patch.object(atolye, 'platform_call', lambda work='': lambda prompt: json.dumps({p: PLATFORM_METNI[p] for p in _platformlar(prompt)})):  # B7: her platformun kendi metni
            self.assertIn(PLATFORM_METNI['TikTok'], self.say('Paylaş')['reply'])
        self.assertIn('“Eşik” işini paylaşıma verdim', self.say('evet')['reply'])
        self.assertEqual(self.state(run)[0], 'approved')
        film = self.board()['rendered_mp4_asset']
        with atolye.database() as db:
            rows = db.execute('SELECT platform,body,asset FROM publication').fetchall()
        self.assertEqual({r['platform'] for r in rows}, set(studio.PLATFORMS))
        self.assertEqual({r['asset'] for r in rows}, {film})
        self.assertEqual({r['platform']: r['body'] for r in rows}, {p: PLATFORM_METNI[p] for p in studio.PLATFORMS})

    def test_changed_scene_makes_a_new_cut_and_a_new_message(self):
        run = self.video_job()
        for request in self.requests():
            self.bring(request)
        self.cycles()
        old = self.board()['rendered_mp4_asset']
        self.fx.api('/api/flow-istek', {'action': 'undo', 'id': self.requests()[0]['id']})
        self.assertEqual(self.cycles(), [])
        self.bring(next(r for r in self.requests() if r['state'] == 'bekliyor'), seconds=4)
        self.assertEqual(self.cycles(), ['kurgu', 'bitir'])
        self.assertNotEqual(self.board()['rendered_mp4_asset'], old)
        self.assertEqual(len(self.turns()), 2)
        with atolye.database() as db:
            self.assertEqual(yayin_plani.product(db, atolye.asset_root(), run, 1)['media'][0]['asset'],
                             self.board()['rendered_mp4_asset'])

    def test_thanks_closes_and_delete_removes_the_job(self):
        run = self.video_job()
        for request in self.requests():
            self.bring(request)
        self.cycles()
        self.say('teşekkürler')
        self.assertEqual(self.state(run)[0], 'approved')
        self.say('sil')
        self.assertEqual(self.state(run)[0], 'removed')

    def test_revision_reopens_only_the_changed_scene_and_comes_back_as_a_film(self):
        run = self.video_job()
        for request in self.requests():
            self.bring(request)
        self.cycles()
        self.answer = PLAN.replace('a road at dusk', 'a narrow street under heavy rain at night')
        with patch.object(atelier_hierarchy, 'local_specialist_synthesis', lambda *a, **k: self.answer):
            self.say('düzelt: ilk sahne yağmurlu bir sokak olsun')
            for _ in range(6):
                self.drive()
        self.assertEqual(self.state(run)[0], 'product')
        waiting = [r for r in self.requests() if r['state'] == 'bekliyor']
        self.assertEqual([r['label'] for r in waiting], ['Sahne 1'])
        self.bring(waiting[0])
        self.assertEqual(self.cycles(), ['kurgu', 'bitir'])
        self.assertEqual(self.state(run)[0], 'awaiting_owner_approval')
        self.assertEqual(len(self.turns()), 2)

    def test_jury_never_invents_a_score_without_a_model(self):
        self.video_job()
        for request in self.requests():
            self.bring(request)

        def down(prompt, work):
            raise RuntimeError('kota')
        self.cycles(jury=down)
        self.assertNotIn('Jüri', self.turns()[0]['answer'])
        self.assertEqual(self.board()['jury_reviews'], [])

    def test_sound_review_is_waited_for_but_not_forever(self):
        self.video_job()
        for request in self.requests():
            self.bring(request)
        self.assertEqual(self.cycles(listening=True), [])  # Sahne 2'nin sesi inceleniyor
        with atolye.database() as db:
            db.execute("UPDATE flow_sound SET updated='2020-01-01'")
        self.assertEqual(self.cycles(listening=True), ['kurgu', 'bitir'])

    def test_board_changed_during_the_render_does_not_get_the_old_film(self):
        self.video_job()
        for request in self.requests():
            self.bring(request)
        real = cinecode_studio.tools.native

        def slow(cmd, **kw):
            if 'concat' in cmd:
                with atolye.database() as db:
                    db.execute('UPDATE cinecode_storyboards SET version=version+1')
            return real(cmd, **kw)
        with patch.object(cinecode_studio.tools, 'native', slow):
            kendi_kurgu.cycle(atolye.database, atolye.asset_root(), on_error=self.fail)
        self.assertEqual(self.board()['rendered_mp4_asset'], '')
        self.assertEqual(self.cycles(), ['kurgu', 'bitir'])

    def test_failure_waits_is_logged_and_retried(self):
        self.video_job()
        for request in self.requests():
            self.bring(request)
        seen = []
        with patch.object(cinecode_studio, 'render_mp4', side_effect=RuntimeError('disk dolu')):
            self.assertEqual(kendi_kurgu.cycle(atolye.database, atolye.asset_root(), on_error=seen.append), '')
            self.assertEqual(kendi_kurgu.cycle(atolye.database, atolye.asset_root(), on_error=seen.append), '')
        self.assertEqual(len(seen), 1)
        with atolye.database() as db:
            db.execute("UPDATE kendi_kurgu SET next_at=''")
        self.assertEqual(self.cycles(), ['kurgu', 'bitir'])

    def test_painted_only_plan_waits_for_the_owner_look_then_is_cut(self):
        frame = self.fx.asset('oda.png', synthetic_png())
        board = self.fx.api('/api/cinecode-islem', {'action': 'create', 'work': self.fx.work, 'title': 'Oda', 'scenes': [
            {'asset': frame, 'duration_ms': 1000}, {'asset': frame, 'duration_ms': 1000}]})
        self.assertEqual(self.cycles(), [])
        self.fx.api('/api/cinecode-islem', {'action': 'approve_style_frames', 'work': self.fx.work,
                                            'storyboard': board['id'], 'frame_indices': [0, 1], 'confirmed': True})
        self.assertEqual(self.cycles(), ['kurgu', 'bitir'])
        self.assertEqual(len(self.turns()), 1)

    # ------------------------------------------------------------ FFmpeg olmayan cihaz (tablet)

    def tablet(self):
        patcher = patch.object(cinecode_studio, 'ffmpeg_available', lambda: False)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.video_job()
        for request in self.requests():
            self.bring(request)
        self.assertEqual(self.cycles(), [])
        return self.board()

    def act(self, action, board, **values):
        return self.fx.api('/api/cinecode-islem', {'action': action, 'work': self.fx.work, 'storyboard': board['id'], **values})

    def send(self, board, version=None):
        return self.fx.api('/api/cinecode-webm?' + urlencode({
            'work': self.fx.work, 'storyboard': board['id'], 'version': version or board['version']}),
            binary=clip_bytes(720, 1280, 8))

    def test_tablet_screen_records_once_and_the_film_comes(self):
        board = self.tablet()
        record = self.fx.api('/api/kendi-kurgu')['record']
        self.assertEqual((record['board'], record['seconds']), (board['id'], 8))
        self.assertTrue(any('klibini kurguluyorum' in line for line in self.fx.api('/api/bugun')['brief']['lines']))
        self.assertTrue(self.act('record_take', board)['taken'])
        self.assertFalse(self.act('record_take', board)['taken'])  # ikinci ekran başlamaz
        self.assertIsNone(self.fx.api('/api/kendi-kurgu')['record'])
        with self.assertRaises(HTTPError):  # kayıt sürerken plan değiştiyse eski video alınmaz
            self.send(board, version=board['version'] + 1)
        self.send(board)
        self.assertEqual(self.cycles(), ['bitir'])
        self.assertEqual(len(self.turns()), 1)

    def test_hidden_screen_does_not_count_three_real_failures_go_to_the_computer(self):
        board = self.tablet()
        self.act('record_take', board)
        self.act('record_drop', board, reason='Ekran kapandı.', retry=True)
        self.assertTrue(self.fx.api('/api/kendi-kurgu')['record'])
        for _ in range(3):
            with atolye.database() as db:
                db.execute("UPDATE kendi_kurgu SET next_at=''")
            self.assertTrue(self.act('record_take', board)['taken'])
            self.act('record_drop', board, reason='Kodlayıcı yok.')
        self.assertIsNone(self.fx.api('/api/kendi-kurgu')['record'])
        self.assertEqual(self.cycles(), [])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM mp4_station_jobs').fetchone()[0], 'queued')
        self.assertEqual(len([n for n in self.notices() if 'bu cihazda kaydedemedim' in n]), 1)


if __name__ == '__main__':
    unittest.main()
