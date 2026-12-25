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


class MoreJobsSameWay(Fixture):
    """M17-d2b: eser aç/güncelle, sahne listesi, Drive'dan esere al, sanal işlem, sonucu işe bağla — aynı yol."""

    def test_open_and_update_a_work_from_a_sentence(self):
        self.answers = ['Açıyorum.\n⟦kaydet|eser|Tecrit|ad=Tecrit; tür=Video; odalar=Kurgu, Müzik⟧']
        self.assertIn('Tecrit eserini açtım', self.meczup('Tecrit adında video eseri aç, Kurgu ve Müzik olsun'))
        with atolye.database() as db:
            row = db.execute("SELECT kind,rooms FROM works WHERE title='Tecrit'").fetchone()
        self.assertEqual((row['kind'], json.loads(row['rooms'])), ('Video', ['Kurgu', 'Müzisyen']))
        self.answers = ['Tamam.\n⟦kaydet|eser|Tecrit|odalar=Pazarlama⟧']
        self.assertIn('Tecrit eserini güncelledim', self.meczup('Tecrit’e Pazarlama da açılsın'))
        self.assertEqual(self.meczup('geri al'), 'Tamam, geri aldım.')
        with atolye.database() as db:
            self.assertNotIn('marketing', db.execute("SELECT rooms FROM works WHERE title='Tecrit'").fetchone()[0])
        self.assertEqual(len(self.calls), 2)

    def test_scene_steps(self):
        scenes = [{'description': str(i)} for i in range(1, 5)]
        out = sohbet_eylem._scene_ops(scenes, 'taşı 3 son; sil 1; ekle 1: gece sokağı')
        self.assertEqual([s['description'] for s in out], ['2', 'gece sokağı', '4', '3'])
        self.assertEqual(out[1]['source_kind'], 'flow_pending')
        with self.assertRaises(ValueError):
            sohbet_eylem._scene_ops(scenes, '9. sahneyi uçur')

    def test_drive_one_match_is_taken_many_are_asked(self):
        files = [{'id': 'aaaaaaaa1', 'name': 'Eşik notları.docx'}, {'id': 'bbbbbbbb2', 'name': 'Eşik taslak.pdf'}]
        taken = []
        with patch.object(atolye.dis_servisler, 'drive_search', return_value=files), \
                patch.object(atolye, 'drive_import_work', side_effect=lambda w, f: taken.append(f) or {'imported': True}):
            self.answers = ['Bakıyorum.\n⟦kaydet|drive|Eşik|Eşik⟧']
            reply = self.meczup('Drive’dan Eşik dosyalarını esere al')
            self.assertIn('2 dosya buldum: 1) Eşik notları.docx · 2) Eşik taslak.pdf', reply)
            self.assertIn('ilk metin sürümü oldu', self.meczup('ikincisi'))
        self.assertEqual(taken, ['bbbbbbbb2'])
        self.assertEqual(len(self.calls), 1)

    def test_virtual_trade(self):
        # L18: tek sanal portföy; eser adı gerekmez.
        import finance_desk
        import sanal_portfoy
        with atolye.database() as db:
            finance_desk.initialize(db)
            finance_desk.store_series(db, {'BTC': {'2026-12-01': 90000.0}})
        self.answers = ['Kaydediyorum.\n⟦kaydet|sanal işlem||al BTC 0.01⟧']
        self.assertIn('Sanal portföye kaydettim: 0.01 Bitcoin alış', self.meczup('0.01 BTC sanal al'))
        with atolye.database() as db:
            row = db.execute('SELECT * FROM sanal_portfoy_islem').fetchone()
        self.assertEqual((row['instrument'], row['side'], row['units'], row['source']), ('BTC', 'al', '0.01', 'sahip'))

    def test_result_link_without_open_result_says_so(self):
        self.answers = ['Bakıyorum.\n⟦kaydet|sonuç|Eşik|Kurgu⟧']
        self.assertIn('bağlanmayı bekleyen üretim sonucu yok', self.meczup('bu sonucu Kurgu işine bağla'))
