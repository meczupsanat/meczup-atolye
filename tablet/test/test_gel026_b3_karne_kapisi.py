"""GEL-026-B3 · 5-iş karne kapısı: etkinleşen kural sonraki 5 işte ilk denemede onay oranıyla ölçülür (S18 ölçüm
defteri). Önceki işlere göre artmadıysa kendiliğinden geri çekilir ve Bugün özetinde söylenir ("Geri al" yeniden
açar); arttıysa sessizce kalıcı olur. Zincirde düzeltilen aşama da artık defterde "düzeltildi" sayılır."""
import json
import unittest

import test_workflow_operations as fixtures
import agent_skills
import atolye
import learning_loop
import owner_actions
import trust_system
import workspace_tools as studio

ROOM, AGENT = 'Redaktör', 'Redaktör'


class B3GateTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('UPDATE works SET title=?, rooms=? WHERE id=?', ('Eşik', json.dumps(['Redaktör']), self.fx.work))
        self.n = 0

    def job(self, first_ok):
        """Karara bağlanmış bir iş: ilk denemede onay ya da düzeltilip onay."""
        self.n += 1
        sid = f'is-{self.n}'
        with atolye.database() as db:
            if first_ok:
                trust_system.record(db, domain='job', subject_kind='company_job', subject_id=sid, outcome='clean',
                                    room=ROOM, agent=AGENT)
            else:
                trust_system.record(db, domain='job', subject_kind='company_job', subject_id=sid, outcome='revised',
                                    room=ROOM, agent=AGENT)
                trust_system.record(db, domain='job', subject_kind='company_job', subject_id=sid, outcome='fixed',
                                    room=ROOM, agent=AGENT)

    def activate(self):
        with atolye.database() as db:
            for note in ('Abartılı sıfat kullanma.', 'Abartılı sıfatları kullanma.', 'Sıfat abartısı kullanma.'):
                made = learning_loop.capture(db, work=self.fx.work, room=ROOM, agent=AGENT, source='Düzeltme', note=note)
            learning_loop.decide_skill_growth(db, {'work': self.fx.work, 'id': made['candidate'],
                                                   'decision': 'approved', 'confirmed': True})
            return made['candidate']

    def state(self, cand):
        with atolye.database() as db:
            gate = dict(db.execute('SELECT * FROM skill_gates WHERE candidate=?', (cand,)).fetchone())
            active = [s for s in agent_skills.active_room_skills(db, ROOM, AGENT, prefer_work=self.fx.work) if s.get('custom')]
            notes = [n['text'] for n in owner_actions.notices(db, limit=10)]
        return gate, active, notes

    def test_rule_that_does_not_reduce_corrections_is_withdrawn_and_owner_can_bring_it_back(self):
        for ok in (True, False, True, False):          # önce %50
            self.job(ok)
        cand = self.activate()
        gate, active, _ = self.state(cand)
        self.assertEqual((gate['base_ok'], gate['base_n'], gate['state']), (2, 4, 'olcum'))
        for ok in (True, False, False, True):          # 4 iş: henüz karar yok
            self.job(ok)
        gate, active, _ = self.state(cand)
        self.assertEqual((gate['state'], len(active)), ('olcum', 1))
        self.job(False)                                 # 5. iş: %40 ≤ %50 → geri çekilir
        gate, active, notes = self.state(cand)
        self.assertEqual(gate['state'], 'geri_cekildi')
        self.assertEqual(active, [])
        line = next(t for t in notes if t.startswith('Kural geri çekildi'))
        self.assertIn('%40', line)
        self.assertIn('%50', line)
        with atolye.database() as db:
            key = next(n['id'] for n in owner_actions.notices(db, limit=10) if n['text'].startswith('Kural geri çekildi'))
        back = self.fx.api('/api/model-bildirim', {'id': key, 'action': 'undo'})
        self.assertIn('yeniden etkin', back['text'])
        gate, active, _ = self.state(cand)
        self.assertEqual((gate['state'], len(active)), ('sahip', 1))

    def test_rule_that_helps_stays_silently(self):
        for ok in (True, False, False, False):          # önce %25
            self.job(ok)
        cand = self.activate()
        for ok in (True, True, False, True, True):      # sonra %80
            self.job(ok)
        gate, active, notes = self.state(cand)
        self.assertEqual(gate['state'], 'kalici')
        self.assertEqual(len(active), 1)
        self.assertFalse([t for t in notes if t.startswith('Kural geri çekildi')])

    def test_cold_start_without_history_withdraws_only_if_nothing_got_better(self):
        cand = self.activate()                           # önce iş yok: taban %0
        for ok in (False, False, False, False, False):
            self.job(ok)
        gate, active, _ = self.state(cand)
        self.assertEqual((gate['base_n'], gate['state'], active), (0, 'geri_cekildi', []))

    def test_other_agents_jobs_do_not_count(self):
        cand = self.activate()
        with atolye.database() as db:
            for i in range(6):
                trust_system.record(db, domain='job', subject_kind='company_job', subject_id=f'baska-{i}',
                                    outcome='clean', room='Kurgu', agent='Video Kurgucusu')
        gate, _, _ = self.state(cand)
        self.assertEqual((gate['after_n'], gate['state']), (0, 'olcum'))


if __name__ == '__main__':
    unittest.main()
