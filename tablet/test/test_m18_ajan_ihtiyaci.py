"""M18 + ajan ihtiyacını Meczup yönetir (sahip, 9 Aralık 2026).

(a) Ajanın sorusu zincirde olmayan bir odaya gidiyorsa Meczup K1 devrini kendisi yapar: oda esere açılır,
tek odalık işin denetimi Meczup'a geçer, önceki adımlar kapanmaz, katkı soran aşamaya döner; elle
"Meczup'a devret" düğmesi yok.
"""
import json
import pathlib
import unittest

import atolye
from test_s25c_odalar_arasi_soru import ASK_MUSIC, AskingModel, RoomQuestions
from test_s25b_ajanlar_ve_eszamanli import drive

WEB = pathlib.Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class K1JoinsOutsideRoom(RoomQuestions):
    def test_question_to_room_outside_chain_joins_it_without_closing_steps(self):
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(['social']), self.work))
        launched = self.launch_social()
        run = launched['run']
        self.assertEqual(launched['supervisor'], 'Sosyal Medya')
        agent = launched['stages'][0]['agents'][0]
        model = AskingModel(ask={agent: ASK_MUSIC})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        # Katkı istemi: oda bu işte yoktu, Meczup kattı.
        answer_prompt = next(p for p in model.prompts if 'başka bir odanın sorusunu' in p[:400])
        self.assertIn('Katkını en çok 200 kelimeyle', answer_prompt)
        self.assertIn('Meczup seni bu katkı için işe kattı', answer_prompt)
        # Önceki adımlar kapanmadı: aynı aşama soru → katkı → güncelleme → denetim ile sürdü.
        roles = [o['a'].get('_agent_step', {}).get('role') or ('soru' if '_room_question' in o['a'] else 'denetim')
                 for o in self.ops(run, 0)]
        self.assertEqual(roles, ['solo', 'soru', 'question_revision', 'denetim'])
        self.assertTrue(self.ops(run, 0)[1]['a']['_room_question']['joined'])
        # K1: denetim Meczup'ta, oda esere açıldı, olaylarda tek satır.
        chain = self.rows('SELECT supervisor FROM hierarchy_chains WHERE run=?', run)[0]
        self.assertEqual(chain['supervisor'], 'Meczup')
        contract = json.loads(self.rows('SELECT contract FROM personal_runs WHERE id=?', run)[0]['contract'])
        self.assertEqual((contract['supervisor'], contract['meczup_cc']), ('Meczup', False))
        rooms = json.loads(self.rows('SELECT rooms FROM works WHERE id=?', self.work)[0]['rooms'])
        self.assertIn('Müzisyen', rooms)
        self.assertEqual(len(self.events(run, 'k1_escalation')), 1)
        self.assertIn('kendiliğinden devraldı', self.events(run, 'k1_escalation')[0])
        self.assertEqual(len(self.events(run, 'k1_join')), 1)
        card = self.chain(run)
        self.assertIn('CEVABA GÖRE GÜNCEL TESLİM', card['owner_package']['deliverables'][0]['preview_text'])

    def test_question_inside_chain_does_not_escalate(self):
        launched = self.launch('Eşik için açıklama yaz')
        run = launched['run']
        model = AskingModel(ask={'Yazar': 'SORU → Yazı Atölyesi: kendime?'})
        drive(model)
        self.assertEqual(self.events(run, 'k1_escalation'), [])
        self.assertEqual(self.events(run, 'k1_join'), [])

    def test_manual_escalate_button_is_gone(self):
        self.assertNotIn('Meczup’a Devret', (WEB / 'personal-studio.js').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
