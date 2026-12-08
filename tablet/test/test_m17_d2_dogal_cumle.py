"""M17-d2 (sahip, 9 Aralık 2026): Meczup doğal cümleyi anlar; sahip komut/kalıp bilmez.

"Eşik'te dublaj olmasın" → Meczup bunun karar olduğunu kendisi anlar, kaydeder, sohbette tek satır söyler
("Eşik kararlarına ekledim"). Emin değilse tek satır sorar; "evet / hayır / eser adı / geri al" 0 token sonuçlanır.
Anlama zaten yapılan sohbet çağrısına biner (istemde kural + yanıt sonunda gizli satır); ayrı çağrı yok.
Oda/ajan sohbetinde de aynı.
"""
import json
import unittest
from unittest.mock import patch

import atolye
import sohbet_eylem
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class Tags(unittest.TestCase):
    def test_hidden_lines_are_parsed_and_removed(self):
        clean, tags = sohbet_eylem.parse_tags('Anladım.\n⟦kaydet|karar|Eşik|dublaj olmasın⟧\n[[sor|not||yarın mix]]')
        self.assertEqual(clean, 'Anladım.')
        self.assertEqual(tags, [('kaydet', 'decision', 'Eşik', 'dublaj olmasın'), ('sor', 'note', '', 'yarın mix')])

    def test_unknown_kind_is_dropped_but_never_shown(self):
        clean, tags = sohbet_eylem.parse_tags('Tamam. ⟦kaydet|uçur|Eşik|x⟧')
        self.assertEqual((clean, tags), ('Tamam.', []))

    def test_rule_is_in_both_prompts_and_teaches_no_syntax_to_owner(self):
        rule = sohbet_eylem.prompt_rule()
        self.assertIn('sahibe kayıt biçimi öğretme', rule)
        source = (atolye.Path(atolye.__file__).parent / 'sohbet_eylem.py').read_text(encoding='utf-8')
        self.assertNotIn('Örnek: “oda aç', source)
        self.assertNotIn('Meczup’un Hafızası’nda', source)  # cevap sahibi ekrana yönlendirmez


class Fixture(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        atolye.API_KEY = 'AIza-d2-test'
        atolye.GEMINI_CATALOG = {'gemini-3.1-pro-preview', 'gemini-3.8-flash', 'gemini-4-hydrogen'}
        self.calls, self.answers = [], []

        def fake(model, prompt, *a, **k):
            self.calls.append(prompt)
            return self.answers.pop(0) if self.answers else 'Peki.'
        patcher = patch.object(atolye, 'ask_gemini', side_effect=fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def meczup(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'gemini', 'message': message, 'include_shared': False,
                                                  'k4_direct': True, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})['reply']

    def decisions(self, state='active'):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM memory_decisions WHERE scope_key=? AND state=?',
                                                (self.fx.work, state))]


class MeczupUnderstands(Fixture):
    def test_natural_sentence_becomes_a_decision_in_the_same_call(self):
        self.answers = ['Anlaşıldı, Eşik dublajsız kalacak.\n⟦kaydet|karar|Eşik|Eşik’te dublaj olmasın⟧']
        reply = self.meczup('Eşik’te dublaj olmasın')
        self.assertEqual(len(self.calls), 1)  # ayrı anlama çağrısı yok
        self.assertIn('Kayıt (gizli satır)', self.calls[0])
        self.assertNotIn('⟦', reply)
        self.assertIn('Eşik kararlarına ekledim', reply)
        self.assertEqual(len(self.decisions()), 1)
        self.assertIn('dublaj', self.decisions()[0]['note'])

    def test_owner_can_take_it_back_in_words(self):
        self.answers = ['Tamam.\n⟦kaydet|karar|Eşik|Eşik’te dublaj olmasın⟧']
        self.meczup('Eşik’te dublaj olmasın')
        self.assertEqual(self.meczup('geri al'), 'Tamam, geri aldım.')
        self.assertEqual(len(self.calls), 1)  # 0 token
        self.assertFalse(self.decisions())
        self.assertEqual(len(self.decisions('revoked')), 1)

    def test_unsure_asks_one_line_then_yes_saves_without_a_model(self):
        self.answers = ['Bunu Eşik kararı olarak ekleyeyim mi?\n⟦sor|karar|Eşik|Eşik’te dublaj olmasın⟧']
        reply = self.meczup('Eşik’te dublaj olmasa iyi olabilir')
        self.assertEqual(reply, 'Bunu Eşik kararı olarak ekleyeyim mi?')
        self.assertFalse(self.decisions())
        self.assertIn('Eşik kararlarına ekledim', self.meczup('evet'))
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(len(self.decisions()), 1)

    def test_no_drops_the_question(self):
        self.answers = ['Ekleyeyim mi?\n⟦sor|karar|Eşik|dublaj olmasın⟧']
        self.meczup('Eşik’te dublaj olmasa iyi olabilir')
        self.assertEqual(self.meczup('hayır'), 'Tamam, kaydetmedim.')
        self.assertFalse(self.decisions())

    def test_unknown_work_is_asked_and_the_name_finishes_it(self):
        self.answers = ['Tamam.\n⟦kaydet|karar|Yok Böyle Eser|dublaj olmasın⟧']
        reply = self.meczup('Yok Böyle Eser’de dublaj olmasın')
        self.assertIn('eser bulamadım; hangi esere ekleyeyim?', reply)
        self.assertIn('Eşik kararlarına ekledim', self.meczup('Eşik'))
        self.assertEqual(len(self.calls), 1)

    def test_plain_talk_saves_nothing(self):
        self.answers = ['Dublaj konusunu konuşabiliriz; ne düşünüyorsun?']
        self.meczup('Dublaj hakkında ne düşünüyorsun?')
        self.assertFalse(self.decisions())
        with atolye.database() as db:
            self.assertFalse(db.execute('SELECT 1 FROM chat_actions').fetchall())


class RoomUnderstands(Fixture):
    def room(self, message):
        self.fx.api('/api/sohbet', {'work': self.fx.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                                    'mode': 'local', 'message': message})
        return self.fx.api('/api/sohbet?' + atolye.urllib.parse.urlencode(
            {'work': self.fx.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu'}))['turns'][-1]['replies'][0]['text']

    def test_room_chat_saves_from_a_natural_sentence(self):
        self.answers = [json.dumps([{'agent': 'Video Kurgucusu', 'text': 'Olur, altyazıyı beyaz tutarım.\n'
                                     '⟦kaydet|karar||Eşik videolarında altyazı beyaz olsun⟧'}], ensure_ascii=False)]
        with patch.object(atolye, 'free_agent_model', return_value='gemini-4-hydrogen'), \
                patch.object(atolye, 'free_tier_call', return_value=True):
            text = self.room('Altyazılar hep beyaz olsun')
            self.assertIn('Kayıt (gizli satır)', self.calls[0])
            self.assertNotIn('⟦', text)
            self.assertIn('Eşik kararlarına ekledim', text)
            self.assertEqual(len(self.decisions()), 1)
            self.assertEqual(self.room('karar değil'), 'Tamam, geri aldım.')
        self.assertEqual(len(self.calls), 1)
        self.assertFalse(self.decisions())


if __name__ == '__main__':
    unittest.main()
