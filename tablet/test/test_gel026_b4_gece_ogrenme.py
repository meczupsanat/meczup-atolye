"""GEL-026-B4 · Gece öğrenmesi: ağır öğrenme gece (01–06, Wi-Fi + şarj) bir kez — bekleyen kural önerisi ücretsiz
modelle damıtılır, etkin kurala rağmen gelen düzeltmeler yeni sürüm önerisi açar, kalıcı kurala dönüşmüş notlar
emekliye ayrılır; sabah Bugün özetinde tek satır (Geri al notları döndürür). Kendiliğinden etkinleşen yok (§6.2)."""
import json
import unittest
from datetime import datetime, timezone

import test_workflow_operations as fixtures
import agent_skills
import atolye
import gece_ogrenme
import learning_loop
import memory_layers
import owner_actions
import trust_system

ROOM, AGENT = 'Redaktör', 'Redaktör'
NIGHT = datetime(2026, 12, 9, 0, 30, tzinfo=timezone.utc)   # İstanbul 03:30
DAY = datetime(2026, 12, 9, 11, 0, tzinfo=timezone.utc)
OK = {'wifi': True, 'charging': True}


class B4NightTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('UPDATE works SET title=?, rooms=? WHERE id=?', ('Eşik', json.dumps(['Redaktör']), self.fx.work))
        self.calls = []

    def model(self, prompt):
        self.calls.append(prompt)
        return 'Övgü sıfatı (muhteşem, eşsiz, büyüleyici) yazma; nesneyi ve olayı düz cümleyle söyle.'

    def correct(self, note, i):
        with atolye.database() as db:
            return memory_layers.lesson_from_correction(db, work=self.fx.work, room=ROOM, agent=AGENT, subject=f's{i}',
                                                        note=note, evidence=f'e{i}')

    def three(self, start=0):
        for i, note in enumerate(('Abartılı sıfat kullanma.', 'Abartılı sıfatları kullanma.', 'Sıfat abartısı kullanma.')):
            got = self.correct(note, start + i)
        return got['skill_candidate']['id']

    def run_night(self, **kw):
        return gece_ogrenme.cycle(atolye.database, model_call=kw.pop('model', self.model), conditions=kw.pop('cond', OK),
                                  now=kw.pop('now', NIGHT), local_hour=kw.pop('hour', 3), **kw)

    def test_only_at_night_on_wifi_and_charging_once(self):
        self.three()
        self.assertEqual(self.run_night(now=DAY, hour=14)['kind'], 'not_due')
        self.assertEqual(self.run_night(cond={'wifi': False, 'charging': True})['kind'], 'waiting')
        self.assertEqual(self.run_night()['kind'], 'done')
        self.assertEqual(self.run_night()['kind'], 'not_due')   # aynı gece ikinci kez yok
        self.assertEqual(len(self.calls), 1)

    def test_pending_rule_is_distilled_and_morning_line_written(self):
        cand = self.three()
        got = self.run_night()
        self.assertEqual(got['distilled'], 1)
        with atolye.database() as db:
            row = db.execute('SELECT * FROM skill_growth_candidates WHERE id=?', (cand,)).fetchone()
            notes = [n['text'] for n in owner_actions.notices(db, limit=5)]
        self.assertTrue(row['proposed_instructions'].startswith('Damıtılmış kural: Övgü sıfatı'))
        self.assertIn('Kural: ', row['proposed_instructions'])           # yerel kanıt kalır
        self.assertEqual(row['state'], 'pending')                         # kendiliğinden etkinleşmez
        self.assertIn('Gece öğrenmesi: 1 kural önerisi damıtıldı.', notes)

    def test_model_call_runs_without_holding_the_database_lock(self):
        # Yol haritası 35: ağ çağrısı sürerken başka bir iş veritabanına yazabilmeli.
        import sqlite3
        cand = self.three()
        writable = []

        def model(prompt):
            other = sqlite3.connect(atolye.DB, timeout=0)
            try:
                other.execute('BEGIN IMMEDIATE'); other.execute('ROLLBACK'); writable.append(True)
            except sqlite3.OperationalError:
                writable.append(False)
            finally:
                other.close()
            return self.model(prompt)

        got = self.run_night(model=model)
        self.assertEqual(got['distilled'], 1)
        self.assertEqual(writable, [True])
        with atolye.database() as db:
            row = db.execute('SELECT proposed_instructions FROM skill_growth_candidates WHERE id=?', (cand,)).fetchone()
        self.assertTrue(row['proposed_instructions'].startswith('Damıtılmış kural: '))

    def test_owner_decision_during_model_call_is_not_overwritten(self):
        cand = self.three()

        def model(prompt):
            with atolye.database() as db:
                db.execute("UPDATE skill_growth_candidates SET state='rejected' WHERE id=?", (cand,))
            return self.model(prompt)

        got = self.run_night(model=model)
        self.assertEqual(got['distilled'], 0)
        with atolye.database() as db:
            row = db.execute('SELECT proposed_instructions,state FROM skill_growth_candidates WHERE id=?', (cand,)).fetchone()
        self.assertEqual(row['state'], 'rejected')
        self.assertFalse(row['proposed_instructions'].startswith('Damıtılmış kural: '))

    def test_without_free_model_nothing_is_called_and_no_line(self):
        self.three()
        got = self.run_night(model=None)
        self.assertEqual((got['distilled'], got['evolved'], got['pruned']), (0, 0, 0))
        with atolye.database() as db:
            self.assertFalse([n for n in owner_actions.notices(db) if n['text'].startswith('Gece öğrenmesi')])

    def test_corrections_despite_active_rule_open_a_new_version(self):
        cand = self.three()
        with atolye.database() as db:
            learning_loop.decide_skill_growth(db, {'work': self.fx.work, 'id': cand, 'decision': 'approved', 'confirmed': True})
        self.correct('Yine abartılı sıfat kullanmışsın, kullanma.', 10)
        self.correct('Abartılı sıfat kullanma dedim.', 11)
        got = self.run_night(model=None)
        self.assertEqual(got['evolved'], 1)
        with atolye.database() as db:
            new = db.execute("SELECT * FROM skill_growth_candidates WHERE state='pending'").fetchone()
            self.assertIn('yeni sürüm', new['skill_name'])
            learning_loop.decide_skill_growth(db, {'work': self.fx.work, 'id': new['id'], 'decision': 'approved', 'confirmed': True})
            self.assertEqual(db.execute('SELECT state FROM skill_growth_candidates WHERE id=?', (cand,)).fetchone()[0], 'superseded')
            active = [s for s in agent_skills.active_room_skills(db, ROOM, AGENT, prefer_work=self.fx.work) if s.get('custom')]
            self.assertEqual(active[0]['version'], '2')

    def test_notes_absorbed_by_a_permanent_rule_retire_and_come_back_with_undo(self):
        cand = self.three()
        with atolye.database() as db:
            learning_loop.decide_skill_growth(db, {'work': self.fx.work, 'id': cand, 'decision': 'approved', 'confirmed': True})
            for i in range(5):
                trust_system.record(db, domain='job', subject_kind='company_job', subject_id=f'i{i}', outcome='clean',
                                    room=ROOM, agent=AGENT)
            self.assertEqual(db.execute('SELECT state FROM skill_gates WHERE candidate=?', (cand,)).fetchone()[0], 'kalici')
            before = db.execute("SELECT COUNT(*) FROM memory WHERE source LIKE 'lesson:%'").fetchone()[0]
        got = self.run_night(model=None)
        self.assertEqual(got['pruned'], 3)
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM memory WHERE source LIKE 'lesson:%'").fetchone()[0], before - 3)
            key = next(n['id'] for n in owner_actions.notices(db) if n['text'].startswith('Gece öğrenmesi'))
        back = self.fx.api('/api/model-bildirim', {'id': key, 'action': 'undo'})
        self.assertIn('yerine kondu', back['text'])
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM memory WHERE source LIKE 'lesson:%'").fetchone()[0], before)


if __name__ == '__main__':
    unittest.main()
