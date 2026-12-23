"""GEL-026-C2 · Keep + Split sahne kilidi ve teşhis önceliği (0 token).

* Sahibin "düzelt"i: ajan önceki teslimini görür, anılmayan bölümü birebir korur; önce TEŞHİS satırı yazar —
  satır sonuçtan ayrılır, zincir kaydına düşer.
* Düzeltilmiş Kurgu teslimi: yalnız değişen FLOW sahnesi yeni istek açar; aynı kalanın isteği ve tarz onayı korunur.
* Düzeltilmiş Müzik teslimi: yalnız değişen SUNO satırı yeni iş açar; aynısı yeniden üretilmez, üretilmemiş eski iş iptal.
"""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
import cinecode_studio
import flow_requests
import keep_split
import suno_music
import test_flow_requests
import test_workflow_operations as fixtures
from test_m26_is_sonuc import ESSAY, Fixture
from test_s26_suno_uretim import SunoBase

FIXED = 'İnsan anlam arar; antropoloji bunun izini köylerde sürer. Sonuç: merak sürer.'


class OwnerRevisionTest(Fixture):
    def test_revision_sees_previous_keeps_rest_and_diagnoses_first(self):
        self.failing = False
        run = self.launch()
        prompts = []

        def model(*args):
            prompts.append(' '.join(str(a) for a in args))
            return 'TEŞHİS: giriş fazla akademikti, sohbet diline çekiyorum.\n## Düzeltilmiş teslim\n' + FIXED
        self.model = model
        with patch.object(atolye, 'API_KEY', 'k'):
            self.assertEqual(self.say('Girişi değiştir, daha sade olsun')['reply'], 'Tamam, “Eşik” işini düzeltiyorum.')
        self.drive()
        first = next(p for p in prompts if 'onceki_teslimin_salt_veri' in p)
        self.assertIn(ESSAY, first)  # önceki teslim istemde
        self.assertIn(keep_split.KEEP_RULE, first)
        self.assertIn('TEŞHİS', first)
        note = self.notices()[-1]
        self.assertIn(FIXED, note)
        self.assertNotIn('TEŞHİS', note)  # sahibe gitmez
        with atolye.database() as db:
            diag = db.execute("SELECT note FROM hierarchy_events WHERE run=? AND kind='diagnosis'", (run,)).fetchone()
        self.assertIn('giriş fazla akademikti', diag[0])

    def test_room_revision_also_diagnoses_first(self):
        self.assertIn(keep_split.DIAG_RULE, atelier_hierarchy.AGENT_ROLE_TEXT['room_revision'])
        self.assertEqual(keep_split.strip_diagnosis('**TEŞHİS:** ışık yanlış\nMetin'), ('Metin', 'ışık yanlış'))


class FlowSplitTest(unittest.TestCase):
    def setUp(self):  # test_flow_requests düzeni (alt sınıf olsaydı o dosyanın testleri burada yeniden koşardı)
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.addCleanup(setattr, atolye, 'API_KEY', atolye.API_KEY)
        atolye.API_KEY = ''
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(atolye.studio.ROOMS)), self.work))
        self.fx.asset('oda.png', test_flow_requests.synthetic_png())
        self.fx.asset('kapi.png', test_flow_requests.synthetic_png((40, 20, 20)))

    LINES = ('FLOW → Sahne 2 · 8 sn · dikey · ses: nefes · istem: A silhouette breathes in the dark\n'
             'FLOW → Sahne 3 · 4 sn · dikey · ses: yok · istem: Rain on an old window')

    def stage(self, text):
        with atolye.database() as db:
            return flow_requests.from_stage(db, atolye.asset_root(), self.work, 'a' * 32, text)

    def test_only_changed_scene_gets_new_request_and_style_lock_survives(self):
        first = self.stage(self.LINES)
        self.assertEqual(len(first), 2)
        with atolye.database() as db:
            board = cinecode_studio.get_storyboard(db, self.work, first[0]['storyboard'])
            db.execute("UPDATE cinecode_storyboards SET style_frames_approved=1,approved_frame_indices='[0]' WHERE id=?",
                       (board['id'],))
        changed = self.stage(self.LINES.replace('Rain on an old window', 'Night rain on an old window, neon glow'))
        self.assertEqual([r['label'] for r in changed], ['Sahne 3'])
        with atolye.database() as db:
            board = cinecode_studio.get_storyboard(db, self.work, first[0]['storyboard'])
            states = dict(db.execute('SELECT id,state FROM flow_requests').fetchall())
        ids = [s.get('flow_request') for s in board['scenes']]
        self.assertIn(first[0]['id'], ids)  # aynı kalan sahne aynı istekte
        self.assertIn(changed[0]['id'], ids)
        self.assertNotIn(first[1]['id'], ids)
        self.assertEqual(states[first[1]['id']], 'iptal')
        self.assertEqual(states[first[0]['id']], 'bekliyor')
        self.assertTrue(board['style_frames_approved'])  # dokunulmayan onaylı kare: tarz onayı düşmez
        self.assertEqual(len(board['scenes']), 4)
        self.assertEqual(self.stage(self.LINES.replace('Rain on an old window', 'Night rain on an old window, neon glow')), [])


class SunoSplitTest(SunoBase):
    STAGE = ('SUNO → işlem: üret · başlık: Eşik · tarz: slow acoustic guitar, soft piano · vokal: suno\n'
             'SUNO → işlem: üret · başlık: Eşik (gece) · tarz: ambient drone · vokal: enstrümantal')

    def open_stage(self, stage):
        with atolye.database() as db:
            return suno_music.from_stage(db, atolye.asset_root(), self.work, 'b' * 32, stage, goal='Söz:\nbir\niki')

    def test_only_changed_song_opens_a_new_job_and_unproduced_old_one_is_cancelled(self):
        self.connect()
        first = self.open_stage(self.STAGE)
        self.assertEqual(len(first), 2)
        self.assertEqual(self.open_stage(self.STAGE), [])  # aynı teslim: kredi yok
        again = self.open_stage(self.STAGE.replace('ambient drone', 'ambient drone, slower, 70 bpm'))
        self.assertEqual([j['title'] for j in again], ['Eşik (gece)'])
        self.assertEqual(self.state(first[1]['id'])['state'], 'iptal')
        self.assertNotEqual(self.state(first[0]['id'])['state'], 'iptal')


if __name__ == '__main__':
    unittest.main()
