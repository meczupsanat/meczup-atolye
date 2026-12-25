"""S25-c (7e): takılan oda Meczup üzerinden başka odaya en çok bir soru sorar; bütçe freni, döngü yok,
cevap gelmezse iş durmaz, soru ve cevap kartta ve olaylarda tek satır, yerel kipte soru yok."""
import json
import unittest
from unittest.mock import patch
from unittest import mock

import atelier_hierarchy
import atolye
import autonomy_policy
from test_s25b_ajanlar_ve_eszamanli import GOAL, FakeModel, SeparateAgentsAndParallelRooms, drive


class QuestionParsing(unittest.TestCase):
    def test_question_line_variants_and_room_match(self):
        q = atelier_hierarchy.parse_room_question('SORU → Müzik Atölyesi: Şarkının temposu kaç BPM?\nAçıklama taslağı...')
        self.assertEqual(q['target'], 'Müzisyen')
        self.assertEqual(q['question'], 'Şarkının temposu kaç BPM?')
        self.assertEqual(q['rest'], 'Açıklama taslağı...')
        self.assertEqual(atelier_hierarchy.parse_room_question('**SORU -> görsel ve kurgu: Kapak rengi ne?**')['target'], 'Kurgu')
        self.assertEqual(atelier_hierarchy.parse_room_question('SORU → Uzay Odası: ne?')['target'], '')
        self.assertIsNone(atelier_hierarchy.parse_room_question('Taslak: SORU → Müzik Atölyesi: ilk satır değil'))
        self.assertIsNone(atelier_hierarchy.parse_room_question(''))


class AskingModel(FakeModel):
    """FakeModel + istenen ajan ilk satıra soru yazar; cevap istemine oda cevap verir (ya da hata)."""

    def __init__(self, ask=None, fail_answer=False, **kw):
        super().__init__(**kw)
        self.ask = dict(ask or {})  # ajan adı -> soru satırı (bir kez)
        self.fail_answer = fail_answer

    def __call__(self, model, prompt, work, subject, cap, maximum):
        head = prompt[:400]
        if 'odasısın. Meczup, başka bir odanın sorusunu' in head:
            with self.lock:
                self.prompts.append(prompt)
            if self.fail_answer:
                raise RuntimeError('Gemini ücretsiz sınırının %99 tavanına ulaşıldı')
            return 'Tempo 72 BPM, nakarat 0:48de başlar.'
        out = super().__call__(model, prompt, work, subject, cap, maximum)
        agent = head.split('odasındaki ')[1].split(' ajanısın')[0] if ' ajanısın' in head else ''
        if agent in self.ask and 'Odanın denetimi' not in prompt and 'sorduğun soruya cevap geldi' not in prompt:
            return self.ask.pop(agent) + '\n' + out
        if 'sorduğun soruya cevap geldi' in prompt:
            return '## Düzeltilmiş teslim\nCEVABA GÖRE GÜNCEL TESLİM: 72 BPM temposuna göre paylaşım saati ve metin.'
        return out


ASK_MUSIC = 'SORU → Müzik Atölyesi: Şarkının temposu ve nakaratın başladığı an nedir?'


class RoomQuestions(SeparateAgentsAndParallelRooms):
    """7d fikstürü; 7d testleri burada yeniden koşmaz."""

    def events(self, run, kind):
        return [r['note'] for r in self.rows('SELECT note FROM hierarchy_events WHERE run=? AND kind=? ORDER BY sequence', run, kind)]

    def ops(self, run, position=None):
        sql = 'SELECT position,ordinal,args,result,state FROM personal_tool_operations WHERE run=?'
        args = [run]
        if position is not None:
            sql += ' AND position=?'
            args.append(position)
        return [{**r, 'a': json.loads(r['args'])} for r in self.rows(sql + ' ORDER BY position,ordinal', *args)]

    def test_draft_agent_asks_another_room_and_next_agent_sees_the_answer(self):
        launched = self.launch('Eşik için açıklama yaz')
        self.assertEqual([s['room'] for s in launched['stages']], ['Redaktör'])
        self.assertIn('SORU → <oda adı>', json.loads(self.ops(launched['run'])[0]['args'])['prompt_snapshot'])
        model = AskingModel(ask={'Yazar': ASK_MUSIC})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        answer_prompt = next(p for p in model.prompts if 'başka bir odanın sorusunu' in p[:400])
        self.assertIn("Sen Meczup Atölye'nin Müzik Atölyesi odasısın", answer_prompt)
        self.assertIn('Şarkının temposu', answer_prompt)
        editor = next(p for p in model.prompts if 'Editör ajanısın' in p[:300])
        self.assertIn('Meczup üzerinden odalar arası soru-cevap', editor)
        self.assertIn('Tempo 72 BPM', editor)
        roles = [o['a'].get('_agent_step', {}).get('role') or ('soru' if '_room_question' in o['a'] else 'denetim')
                 for o in self.ops(launched['run'])]
        self.assertEqual(roles, ['draft', 'soru', 'critique', 'denetim'])  # sonraki ajan olduğu için güncelleme adımı yok
        self.assertEqual(len({o['ordinal'] for o in self.ops(launched['run'])}), 4)
        q = self.events(launched['run'], 'room_question')
        self.assertEqual(q, ['Soru: Yazı Atölyesi → Meczup → Müzik Atölyesi · “Şarkının temposu ve nakaratın başladığı an nedir?”'])
        self.assertTrue(self.events(launched['run'], 'room_answer')[0].startswith('Cevap: Müzik Atölyesi → Meczup → Yazı Atölyesi'))
        card = self.chain(launched['run'])
        self.assertEqual(len(card['question_lines']), 1)
        self.assertIn('Soru: Yazı Atölyesi → Meczup → Müzik Atölyesi', card['question_lines'][0])
        self.assertIn('Cevap: “Tempo 72 BPM', card['question_lines'][0])
        self.assertEqual(card['question_note'], '')
        self.assertNotIn('SORU →', card['owner_package']['deliverables'][0]['preview_text'])

    def launch_social(self):
        return atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                              {'goal': 'Paylaşım metni hazırla', 'route': 'room', 'room': 'social',
                                               'work': self.work}, api_key='test-key', default_gemini_model='gemini-3.8-flash')

    def test_solo_agent_updates_its_delivery_once_with_the_answer(self):
        launched = self.launch_social()
        self.assertEqual(len(launched['stages'][0]['agents']), 1)
        agent = launched['stages'][0]['agents'][0]
        model = AskingModel(ask={agent: ASK_MUSIC})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        roles = [o['a'].get('_agent_step', {}).get('role') or ('soru' if '_room_question' in o['a'] else 'denetim')
                 for o in self.ops(launched['run'], 0)]
        self.assertEqual(roles, ['solo', 'soru', 'question_revision', 'denetim'])
        card = self.chain(launched['run'])
        self.assertIn('CEVABA GÖRE GÜNCEL TESLİM', card['owner_package']['deliverables'][0]['preview_text'])

    def test_one_question_per_stage(self):
        launched = self.launch('Eşik için açıklama yaz')
        model = AskingModel(ask={'Yazar': ASK_MUSIC, 'Editör': 'SORU → Görsel ve Kurgu: Kapakta hangi renk var?'})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        self.assertEqual(len(self.events(launched['run'], 'room_question')), 1)
        skipped = self.events(launched['run'], 'room_question_skipped')
        self.assertEqual(len(skipped), 1)
        self.assertIn('aşama başına bir soru hakkı kullanıldı', skipped[0])
        self.assertIn('Yazı Atölyesi elindekiyle devam ediyor', skipped[0])
        self.assertIn(skipped[0], self.chain(launched['run'])['question_lines'])

    def test_no_loop_room_cannot_ask_back(self):
        launched = self.launch()
        model = AskingModel(ask={'Yazar': ASK_MUSIC, 'Müzisyen': 'SORU → Yazı Atölyesi: Açıklamada hangi dize geçecek?'})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        asked = self.events(launched['run'], 'room_question')
        skipped = self.events(launched['run'], 'room_question_skipped')
        self.assertEqual(len(asked), 1)
        self.assertEqual(len(skipped), 1)
        self.assertIn('döngü:', skipped[0])

    def test_unanswered_question_does_not_stop_the_work(self):
        launched = self.launch_social()
        agent = launched['stages'][0]['agents'][0]
        model = AskingModel(ask={agent: ASK_MUSIC}, fail_answer=True)
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        notes = self.events(launched['run'], 'room_answer')
        self.assertTrue(notes[0].startswith('Cevap gelmedi: Müzik Atölyesi'))
        self.assertIn('elindekiyle devam ediyor', notes[0])
        roles = [o['a'].get('_agent_step', {}).get('role') for o in self.ops(launched['run'], 0)]
        self.assertNotIn('question_revision', roles)
        self.assertIn('cevap gelmedi', self.chain(launched['run'])['question_lines'][0])

    def test_budget_brake_skips_the_question(self):
        launched = self.launch('Eşik için açıklama yaz')
        model = AskingModel(ask={'Yazar': ASK_MUSIC})
        with mock.patch.object(autonomy_policy, 'budget_status', return_value={'level': 'warn'}):
            self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        self.assertEqual(self.events(launched['run'], 'room_question'), [])
        self.assertIn('bütçe freni', self.events(launched['run'], 'room_question_skipped')[0])
        self.assertFalse(any('_room_question' in o['a'] for o in self.ops(launched['run'])))

    def test_local_mode_says_questions_are_not_asked(self):
        # L4: yerel kip artık yalnız testlerin sahte modeli; not o kipte yazılır.
        with patch.object(atelier_hierarchy, 'TEST_STAND_IN', True):
            launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                      {'goal': GOAL, 'route': 'meczup', 'work': self.work})
        card = self.chain(launched['run'])
        self.assertEqual(card['question_note'], 'Odalar arası soru: yerel kipte sorulmaz (model yok).')
        self.assertEqual(self.events(launched['run'], 'room_question_policy'), [card['question_note']])
        self.assertEqual(card['question_lines'], [])


# 7d testleri kendi dosyasında koşar; burada yalnız 7e testleri.
for _name in [n for n in dir(SeparateAgentsAndParallelRooms) if n.startswith('test_')]:
    if not hasattr(RoomQuestions, _name) or getattr(RoomQuestions, _name) is getattr(SeparateAgentsAndParallelRooms, _name):
        setattr(RoomQuestions, _name, None)
del SeparateAgentsAndParallelRooms


if __name__ == '__main__':
    unittest.main()
