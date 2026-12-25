"""GEL-026-B5 · Klasör başı DURUM.md: her eser havuzu ve oda klasörünün başında ≤40 satırlık canlı özet (burada ne
var, son kararlar, duran / sıradaki iş, son teslim; odada açık işler ve etkin kurallar). Ajan işe başlarken tazelenir
ve zincir istemine `durum_karti` olarak girer. 0 token."""
import json
import unittest

import test_workflow_operations as fixtures
import atelier_hierarchy
import atolye
import company_ops
import learning_loop
import memory_layers
import room_files


class B5StatusCardTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        with atolye.database() as db:
            db.execute('UPDATE works SET title=?, rooms=? WHERE id=?', ('Eşik', json.dumps(['Redaktör', 'Kurgu']), self.work))
            memory_layers.add_decision(db, {'scope_kind': 'work', 'scope_key': 'Eşik', 'title': 'Vokal',
                                            'note': 'Fısıltı yok, sıcak ve merkezi erkek sesi.', 'confirmed': True})
            self.job = company_ops.make_job(db, {'work': self.work, 'room': 'Redaktör', 'agent': 'Redaktör',
                                                 'title': 'Tanıtım metni', 'brief': 'Kısa tanıtım yaz.'})
            company_ops.delivery_action(db, {'job': self.job, 'version': 0, 'action': 'deliver',
                                             'note': 'Eşik, bir kapının önünde bekleyen sesin hikâyesi.'},
                                        atolye.asset_root(), auto=True)

    def test_work_card_says_what_is_here_decisions_and_waiting_work(self):
        with atolye.database() as db:
            path = room_files.write_status(db, atolye.asset_root(), work=self.work)
        text = path.read_text(encoding='utf-8')
        self.assertEqual(path.name, 'DURUM.md')
        self.assertEqual(path.parent.name, 'Eşik')
        self.assertTrue(text.startswith('# Eşik · DURUM'))
        self.assertIn('## Burada ne var', text)
        self.assertIn('Vokal: Fısıltı yok', text)
        self.assertIn('Tanıtım metni · Yazı Atölyesi · Redaktör · onayını bekliyor', text)
        self.assertIn('bir kapının önünde', text)
        self.assertLessEqual(len(text.splitlines()), room_files.STATUS_LINES)

    def test_room_card_lists_open_work_and_active_rules_with_scope(self):
        with atolye.database() as db:
            for note in ('Abartılı sıfat kullanma.', 'Abartılı sıfatları kullanma.', 'Sıfat abartısı kullanma.'):
                made = learning_loop.capture(db, work=self.work, room='Redaktör', agent='Redaktör', source='D', note=note)
            learning_loop.decide_skill_growth(db, {'work': self.work, 'id': made['candidate'], 'decision': 'approved',
                                                   'confirmed': True})
            path = room_files.write_status(db, atolye.asset_root(), room='Redaktör')
        text = path.read_text(encoding='utf-8')
        self.assertEqual(path.parent.name, 'Yazı Atölyesi')
        self.assertIn('Tanıtım metni · Eşik · Redaktör · onayını bekliyor', text)
        self.assertIn('## Etkin kurallar ve beceriler', text)
        self.assertIn('oda geneli', text)

    def test_agent_start_refreshes_cards_and_prompt_carries_them(self):
        root = atolye.asset_root()
        with atolye.database() as db:
            room_files.stage_for_agent(db, root, self.work, 'Redaktör', 'Redaktör')
            self.assertTrue((room_files.pool_folder(root, 'Eşik') / 'DURUM.md').is_file())
            self.assertTrue((root.parent / 'Meczup Havuzu' / 'Odalar' / 'Yazı Atölyesi' / 'DURUM.md').is_file())
            prompt = atelier_hierarchy._specialist_prompt(
                db, self.work, {'room': 'Redaktör', 'agent': 'Redaktör', 'title': 'Metin', 'focus': 'Tanıtım'},
                'Tanıtım metni yaz', 0, 1, root=root)
        self.assertIn('durum_karti', prompt)
        self.assertIn('# Eşik · DURUM', prompt)
        self.assertIn('# Yazı Atölyesi · DURUM', prompt)

    def test_card_is_capped_at_forty_lines(self):
        with atolye.database() as db:
            for i in range(30):
                memory_layers.add_decision(db, {'scope_kind': 'work', 'scope_key': 'Eşik', 'title': f'Karar {i}',
                                                'note': f'Kural {i}.', 'confirmed': True})
                company_ops.make_job(db, {'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                                          'title': f'İş {i}', 'brief': 'x'})
            text = room_files.status_text(db, work=self.work)
        self.assertLessEqual(len(text.splitlines()), 40)


if __name__ == '__main__':
    unittest.main()
