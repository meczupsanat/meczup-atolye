"""GEL-026-A4: Meczup Pro-altı model merdiveni tamiri ve öğrenme basamakları testleri."""
import json
import unittest
from unittest.mock import patch

import atelier_hierarchy
import atolye
import meczup_planner
import model_learning
import test_m2b_meczup_sureci as m2b
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals
from test_s25b_ajanlar_ve_eszamanli import FakeModel, drive

HYDROGEN = 'gemini-4-hydrogen'
LITE = 'gemini-3.5-flash-lite'
PRO = 'gemini-3.1-pro-preview'


def std_resolver(room, agent, text, *, explicit_model='', route=''):
    if explicit_model in ('lite', 'learned_lite', 'cheap', 'flash-lite'):
        return {'provider': 'gemini', 'model': LITE, 'tier': 'cheap', 'reason': 'Flash-Lite'}
    if explicit_model == 'pro':
        return {'provider': 'gemini', 'model': PRO, 'tier': 'strong', 'reason': 'Manuel Pro'}
    return {'provider': 'gemini', 'model': HYDROGEN, 'tier': 'standard', 'reason': 'Oda ücretsiz'}


class Gel026A4ModelLadderTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work

    def _run_round(self, goal, *, decision='approve', room='', agent='', explicit_model=''):
        payload = {'goal': goal, 'route': 'agent' if agent else 'room', 'room': room or 'Kurgu', 'work': self.work}
        if agent:
            payload['agent'] = agent
        if explicit_model:
            payload['model'] = explicit_model
        launched = atelier_hierarchy.launch_chain(
            atolye.database, atolye.asset_root(), payload,
            api_key='test-key', default_gemini_model=HYDROGEN, model_resolver=std_resolver,
        )
        self.assertEqual(drive(FakeModel())['kind'], 'awaiting_owner_approval')
        data = {'run': launched['run'], 'decision': decision, 'confirmed': True}
        if decision == 'revise':
            data.update(room=launched['stages'][0]['room'], note='Düzelt')
        atelier_hierarchy.decide_owner_package(
            atolye.database, atolye.asset_root(), data,
            api_key='test-key', default_gemini_model=HYDROGEN, model_resolver=std_resolver,
        )
        return launched

    def _ops(self, run):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(
                'SELECT tool,args FROM personal_tool_operations WHERE run=? ORDER BY position,ordinal', (run,))]

    def test_standard_tier_mechanical_job_descends_to_flash_lite_then_local_template(self):
        goal = 'Bölüm 2 altyazısını çıkar'
        for _ in range(model_learning.DESCEND_AFTER):
            r = self._run_round(goal, room='Kurgu', agent='Video Kurgucusu')
            agent_ops = [json.loads(o['args']) for o in self._ops(r['run'])
                         if o['tool'] == 'model_draft' and json.loads(o['args']).get('_agent_step')]
            self.assertTrue(agent_ops and all(a['model'] == HYDROGEN for a in agent_ops))

        with atolye.database() as db:
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Video Kurgucusu', 'altyazi'), 1)

        # Level 1 -> Flash-Lite ile çalışır ve CODE_AFTER (8) onayda level 2'ye iner
        for _ in range(model_learning.CODE_AFTER):
            r = self._run_round(goal, room='Kurgu', agent='Video Kurgucusu')
            agent_ops = [json.loads(o['args']) for o in self._ops(r['run'])
                         if o['tool'] == 'model_draft' and json.loads(o['args']).get('_agent_step')]
            self.assertTrue(agent_ops and all(a['model'] == LITE for a in agent_ops))

        with atolye.database() as db:
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Video Kurgucusu', 'altyazi'), 2)

        # Level 2 -> 0-token yerel şablon (hiç model_draft yok, doğrudan specialist_synthesis)
        nxt = self._run_round(goal, room='Kurgu', agent='Video Kurgucusu')
        ops = self._ops(nxt['run'])
        self.assertEqual([o['tool'] for o in ops], ['specialist_synthesis'])
        with atolye.database() as db:
            calls = db.execute("SELECT model,tier,level,outcome FROM learning_calls WHERE run=?", (nxt['run'],)).fetchall()
            self.assertEqual(len(calls), 1)
            self.assertEqual((calls[0]['model'], calls[0]['tier'], calls[0]['level'], calls[0]['outcome']),
                             ('', 'local', 2, 'approved'))

    def test_creative_jobs_never_descend_even_after_many_approvals(self):
        for idx, (room, agent, goal) in enumerate((
            ('Müzisyen', 'Müzisyen', 'Yeni beste ve aranje yap'),
            ('Redaktör', 'Şair', 'Eşik Bölüm 2 şiirini yaz'),
            ('Kurgu', 'Görsel Yönetmen', 'Bölüm için kapak görseli tasarla'),
            ('social', 'Sosyal Medya', 'Instagram reels paylaşım metni hazırla'),
            ('Redaktör', 'Çevirmen', 'Bölüm metnini İngilizceye çeviri yap'),
            ('Tasarı', 'Araştırmacı', 'Yeni trend ve gündem araştırması yap'),
        )):
            with atolye.database() as db:
                kind = model_learning.kind_of(room, goal)[0]
                for i in range(12):
                    db.execute(
                        'INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (f'{idx}-{room}-{i}', '2026-12-05T10:00:00+00:00', f'r-{idx}-{room}-{i}', 0, 0, self.work,
                         room, agent, kind, 'solo', HYDROGEN, 'standard', 0, 'approved',
                         f'2026-12-05T10:{i:02d}:00+00:00'),
                    )
                out = model_learning.evaluate(db, [(room, agent, kind)])
                self.assertEqual(out, [], (room, kind, out))
                self.assertEqual(model_learning.level(db, room, agent, kind), 0)
                plan = model_learning.stage_plan(db, {'room': room}, goal, [agent], 'standard')
                self.assertFalse(plan['agents'][agent]['smaller'])
                self.assertFalse(plan['agents'][agent]['local_template'])

    def test_step_back_from_level_2_to_1_to_0_on_corrections(self):
        with atolye.database() as db:
            db.execute("INSERT INTO learning_levels VALUES('Kurgu','Video Kurgucusu','altyazi',2,1,0,1,'')")
            for i in range(model_learning.STEP_BACK_CORRECTED):
                db.execute(
                    'INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (f'l2-{i}', '2026-12-05T10:00:00+00:00', f'rl2-{i}', 0, 0, self.work, 'Kurgu', 'Video Kurgucusu',
                     'altyazi', 'solo', '', 'local', 2, 'corrected', f'2026-12-05T10:0{i}:00+00:00'),
                )
            out1 = model_learning.evaluate(db, [('Kurgu', 'Video Kurgucusu', 'altyazi')])
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Video Kurgucusu', 'altyazi'), 1)
            self.assertTrue(out1 and 'Flash-Lite ile' in out1[0])

            for i in range(model_learning.STEP_BACK_CORRECTED):
                db.execute(
                    'INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (f'l1-{i}', '2026-12-05T11:00:00+00:00', f'rl1-{i}', 0, 0, self.work, 'Kurgu', 'Video Kurgucusu',
                     'altyazi', 'solo', LITE, 'cheap', 1, 'corrected', f'2026-12-05T11:0{i}:00+00:00'),
                )
            out0 = model_learning.evaluate(db, [('Kurgu', 'Video Kurgucusu', 'altyazi')])
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Video Kurgucusu', 'altyazi'), 0)
            self.assertTrue(out0 and 'olağan modelle' in out0[0])

    def test_meczup_planner_material_and_pro_below_tiers(self):
        with atolye.database() as db:
            db.execute("INSERT INTO learning_levels VALUES('Kurgu','Video Kurgucusu','altyazi',2,1,0,1,'')")
            work_row = atolye.studio.work_row(db, self.work)
            mat = meczup_planner.material(db, work_row, 'Bölüm 2 altyazısını çıkar')
        self.assertIn('öğrenme_karnesi', mat)
        self.assertEqual(mat['öğrenme_karnesi'][0]['basamak'], 2)

        parsed = meczup_planner.parse(json.dumps({
            'odalar': [
                {'oda': 'Redaktör', 'ajan': 'Şair', 'kademe': 'pro', 'neden': 'şiir yazımı', 'bekler': []},
                {'oda': 'Kurgu', 'ajan': 'Video Kurgucusu', 'kademe': 'yerel', 'neden': 'altyazı', 'bekler': ['Redaktör']},
                {'oda': 'social', 'ajan': 'Sosyal Medya', 'kademe': 'lite', 'neden': 'başlık ve etiket', 'bekler': []},
            ],
            'açılmayanlar': [],
            'özet': 'Kademeli plan',
        }, ensure_ascii=False))
        self.assertEqual(parsed['tiers']['Redaktör'], 'standard')  # Pro odada engellenir
        self.assertEqual(parsed['tiers']['Kurgu'], 'local')
        self.assertEqual(parsed['tiers']['social'], 'cheap')

        # Yaratıcı işe Meczup yanlışlıkla 'yerel' yazsa bile stage_operations bunu yerel şablona indirmez.
        with atolye.database() as db:
            st = {'room': 'Müzisyen', 'agent': 'Müzisyen', 'agents': ['Müzisyen'],
                  'title': 'Müzik Atölyesi · Yeni beste yap', 'focus': 'Yeni beste yap', 'planned_tier': 'local'}
            ctx = {'api_key': 'test-key', 'default_gemini_model': HYDROGEN, 'model_resolver': std_resolver,
                   'explicit_model': '', 'route': 'meczup', 'gateway_cfgs': [], 'cap': None,
                   'pref': {}, 'global_sensitive': False}
            ops = atelier_hierarchy.stage_operations(db, atolye.asset_root(), self.work, st,
                                                     'Yeni beste yap', 0, 1, ctx)
            self.assertEqual(ops[0]['tool'], 'model_draft')
            self.assertEqual(ops[0]['args']['model'], HYDROGEN)


if __name__ == '__main__':
    unittest.main()
