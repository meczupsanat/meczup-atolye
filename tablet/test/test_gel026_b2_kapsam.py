"""GEL-026-B2 · Beceri kapsam mirası: onaylı beceri/kural "yalnız bu eser", "bu seri" ya da "oda geneli" geçerlidir.
B1 kuralının kapsamı düzeltmelerden çıkar (bu esere/kapağa özel söz → eser; seri adı → seri; yoksa oda geneli);
zincir istemi (active_room_skills) yalnız kapsamı hedef esere ulaşan becerileri alır. Eski beceriler oda geneli kalır."""
import json
import unittest

import test_workflow_operations as fixtures
import agent_skills
import atolye
import learning_loop
import project_center
import workspace_tools as studio

ROOM, AGENT = 'Redaktör', 'Redaktör'


class B2ScopeTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        rooms = json.dumps(['Redaktör', 'social'])
        with atolye.database() as db:
            db.execute('UPDATE works SET title=?, rooms=? WHERE id=?', ('Eşik', rooms, self.fx.work))
            self.esik = self.fx.work
            self.tecrit = self._work(db, 'Tecrit', rooms)
            self.iz = self._work(db, 'Barış Manço', rooms)
            self.seri = self._work(db, 'Ses ve Yankı', rooms)
            project_center.profile(db, {'work': self.esik, 'parent': self.seri, 'series': 'Ses ve Yankı'})
            project_center.profile(db, {'work': self.tecrit, 'parent': self.seri, 'series': 'Ses ve Yankı'})
            project_center.profile(db, {'work': self.iz, 'series': 'İz ve Gölge'})

    @staticmethod
    def _work(db, title, rooms):
        identity = studio.identifier()
        db.execute('INSERT INTO works VALUES (?,?,?,?,?)', (identity, title, 'Video', rooms, studio.stamp()))
        return identity

    def rule(self, notes_works):
        with atolye.database() as db:
            for note, work in notes_works:
                made = learning_loop.capture(db, work=work, room=ROOM, agent=AGENT, source='Düzeltme', note=note,
                                             before='Muhteşem ve eşsiz bir metin.', after='Bir metin.')
            return made, dict(db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (made['candidate'],)).fetchone())

    def approve(self, cand):
        with atolye.database() as db:
            return learning_loop.decide_skill_growth(db, {'work': cand['work'], 'id': cand['id'],
                                                          'decision': 'approved', 'confirmed': True})

    def reaches(self, work):
        with atolye.database() as db:
            return [s['id'] for s in agent_skills.active_room_skills(db, ROOM, AGENT, prefer_work=work) if s.get('custom')]

    def test_room_wide_rule_reaches_every_work_including_new_ones(self):
        made, cand = self.rule([('Abartılı sıfat kullanma.', self.esik), ('Abartılı sıfatları kullanma, sade yaz.', self.tecrit),
                                ('Sıfat abartısı kullanma.', self.esik)])
        self.assertEqual(made['scope'], 'oda')
        self.assertIn('(oda geneli)', cand['skill_name'])
        self.assertIn('Kapsam: oda geneli', cand['proposed_instructions'])
        self.approve(cand)
        with atolye.database() as db:
            new = self._work(db, 'Yeni eser', json.dumps(['Redaktör']))
        for work in (self.esik, self.tecrit, self.iz, new):
            self.assertEqual(self.reaches(work), [cand['skill_id']])

    def test_work_only_rule_stays_in_its_work(self):
        made, cand = self.rule([('Bu kapakta abartılı sıfat kullanma.', self.esik),
                                ('Bu kapak için sıfat abartısı kullanma.', self.esik),
                                ('Kapakta abartılı sıfat kullanma; bu esere özel.', self.esik)])
        self.assertEqual(made['scope'], 'eser')
        self.assertIn('(yalnız bu eser)', cand['skill_name'])
        self.assertIn('Kapsam: yalnız Eşik', cand['proposed_instructions'])
        self.approve(cand)
        self.assertEqual(self.reaches(self.esik), [cand['skill_id']])
        self.assertEqual(self.reaches(self.tecrit), [])
        self.assertEqual(self.reaches(self.iz), [])

    def test_series_rule_reaches_only_the_series(self):
        made, cand = self.rule([('Ses ve Yankı serisinde abartılı sıfat kullanma.', self.esik),
                                ('Seride abartılı sıfat kullanma.', self.tecrit),
                                ('Bu seride sıfat abartısı kullanma.', self.esik)])
        self.assertEqual(made['scope'], 'seri')
        self.approve(cand)
        self.assertEqual(self.reaches(self.esik), [cand['skill_id']])
        self.assertEqual(self.reaches(self.tecrit), [cand['skill_id']])
        self.assertEqual(self.reaches(self.iz), [])

    def test_workless_corrections_open_a_room_wide_rule(self):
        made, cand = self.rule([('Abartılı sıfat kullanma.', ''), ('Abartılı sıfatları kullanma.', ''),
                                ('Sıfat abartısı kullanma.', '')])
        self.assertEqual(made['scope'], 'oda')
        self.assertTrue(cand['work'])  # beceri odanın açık olduğu bir esere yazılır, kapsam oda geneli
        self.approve(cand)
        self.assertEqual(self.reaches(self.iz), [cand['skill_id']])

    def test_legacy_skill_without_scope_stays_room_wide(self):
        with atolye.database() as db:
            prop = agent_skills.propose(db, {'work': self.esik, 'room': ROOM, 'agent': AGENT, 'skill_id': 'ozel-eski-beceri',
                                             'name': 'Eski', 'description': 'Eski beceri',
                                             'instructions': 'Her teslimde dize kırılmalarını koru ve yazım denetimini '
                                                             'teslimden önce yap; sorunlu satırı işaretle.'})
            agent_skills.approve_proposal(db, {'id': prop['id'], 'confirmed': True})
            self.assertEqual(agent_skills.scope_of(db, self.esik, ROOM, AGENT, 'ozel-eski-beceri')['scope'], 'oda')
        self.assertEqual(self.reaches(self.iz), ['ozel-eski-beceri'])


if __name__ == '__main__':
    unittest.main()
