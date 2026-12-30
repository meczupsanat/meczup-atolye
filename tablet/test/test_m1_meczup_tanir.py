"""Madde 1 (devir notu 5 Aralık 2026): Meczup Atölye'yi, kendini ve kendi kaydını tanır.

İstemde yetenek haritası (odalar, ajanlar, bağlı/bağlı değil servisler, üretim yolları), karakter
(taban + cihazdaki özet) ve kendi kaydı (bu turun modeli, son turların maliyeti) bulunur; iş isteğine
benzeyen mesajda içeriği kendisi yazmaz, odaya sorar. Dış ağ ve gerçek model çağrılmaz.
"""
import json
import re
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import meczup_dialogue
import meczup_self
import model_usage
import workspace_tools as studio


class SelfBlockTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'atolye.db'

        @contextmanager
        def database():
            db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            db.row_factory = sqlite3.Row
            try:
                yield db
            finally:
                db.close()
        self.database = database
        with database() as db:
            studio.init(db)
            meczup_dialogue.initialize(db)
            meczup_self.initialize(db)
            model_usage.initialize(db)

    def block(self, prompt):
        return json.loads(prompt[prompt.index('{'):])['atölye_ve_ben']

    def test_prompt_knows_rooms_services_production_and_says_meczup_not_assistant(self):
        with self.database() as db:
            ctx = meczup_dialogue.context(db, {'message': 'Neler yapabiliyorsun?'}, None,
                                          {'model': 'gemini-4-hydrogen', 'gemini': True})
        prompt = ctx['prompt']
        self.assertNotIn('asistanısın', prompt)
        self.assertIn("Sen Meczup'sun", prompt)
        block = self.block(prompt)
        rooms = {r['oda']: r for r in block['atölye_yetenek_haritası']['odalar']}
        self.assertIn('Müzik Atölyesi', rooms)
        self.assertIn('Şair', rooms['Yazı Atölyesi']['ajanlar'])
        services = block['atölye_yetenek_haritası']['servisler']
        self.assertEqual(services['Gemini (yapay zekâ modeli)'], 'bağlı')
        self.assertTrue(services['Suno (müzik)'].startswith('bağlı değil · '))
        self.assertTrue(services['YouTube'].startswith('bağlı değil · '))
        production = block['atölye_yetenek_haritası']['üretim_yolları']
        self.assertIn('MP4', production['Video'])
        self.assertIn('Flow', production['Flow sahneleri'])
        # İç oda anahtarları bu bölümde yok (model sahibe yansıtmasın).
        raw = json.dumps(block, ensure_ascii=False)
        for key in ('"marketing"', '"finance"', '"social"', '"analysis"', '"ledger"', '"mail"'):
            self.assertNotIn(key, raw)
        self.assertFalse(re.search(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}', raw), raw)
        rules = ' '.join(block['kurallar'])
        self.assertIn('"API çağrısı yok"', rules)
        self.assertIn('yetenek haritasına bak', rules)

    def test_own_record_has_model_and_real_chat_costs_in_turkish_time(self):
        with self.database() as db:
            db.execute('INSERT INTO model_usage VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                       ('u1', '', 'a' * 32, 'Meczup serbest sohbet', 'gemini-3.1-pro', 'Tamamlandı',
                        23000, 100, 200, '', '2026-12-05T11:10:00+00:00'))
            record = meczup_self.own_record(db, 'gemini-4-hydrogen')
            local = meczup_self.own_record(db, '')
        self.assertEqual(record['bu_turun_modeli'], 'gemini-4-hydrogen')
        self.assertIn('model çağrısıdır', record['bu_cevabın_maliyeti'])
        self.assertEqual(record['son_sohbet_turları'], ['5 Ara 14:10 · gemini-3.1-pro · 0,02 $'])
        self.assertIn('Meczup sohbeti', record['bu_ay'])
        self.assertNotEqual(record['bu_ay'], 'bilinmiyor')
        self.assertIn('yerel', local['bu_turun_modeli'])

    def test_character_base_then_device_summary(self):
        with self.database() as db:
            empty = meczup_self.character(db)
            self.assertNotIn('dayanaklardan_özet', empty)  # C9: karakter kodda, cihazdaki özet isteğe bağlı
            self.assertIn('Adın Meczup', empty['nasıl_konuşursun'])
            self.assertTrue(any('gölge' in line and '[Başlangıç hafızası 1]' in line for line in empty['taban']))
            with self.assertRaises(ValueError):
                meczup_self.save_character(db, 'Kısa konuşur.', [])
            meczup_self.save_character(db, 'Kısa ve imgeli konuşur [001].', ['001 · Eşik'])
            saved = meczup_self.character(db)
        self.assertEqual(saved['dayanaklardan_özet'], 'Kısa ve imgeli konuşur [001].')
        self.assertEqual(saved['dayanak_sayısı'], 1)

    def test_work_like_message_names_the_room_and_chat_does_not(self):
        with self.database() as db:
            asked = self.block(meczup_dialogue.context(db, {'message': 'Bana bir şiir yazabilir misin?'})['prompt'])
            chat = self.block(meczup_dialogue.context(db, {'message': 'Bugün nasılsın?'})['prompt'])
        self.assertIn("\"Yazı Atölyesi'ne vereyim mi?\"", asked['kurallar'][-1])
        self.assertFalse(any('iş isteğine benziyor' in line for line in chat['kurallar']))
        self.assertEqual(meczup_self.likely_room('Eşik için bir şarkı besteleyelim'), "Müzik Atölyesi'ne")
        self.assertEqual(meczup_self.likely_room('Merhaba'), '')

    def test_broken_part_does_not_break_the_prompt(self):
        with self.database() as db:
            with patch.object(meczup_self, '_services', side_effect=RuntimeError('bozuk')):
                block = meczup_self.prompt_block(db, model='m')
        self.assertEqual(block['atölye_yetenek_haritası']['servisler'], {})
        self.assertTrue(block['atölye_yetenek_haritası']['odalar'])

    def test_humanize_times(self):
        self.assertEqual(meczup_self.humanize_times('Kayıt 2026-12-05T10:37:51.123456+00:00 saatinde.'),
                         'Kayıt 5 Ara 13:37 saatinde.')


class ChatEndpointTests(unittest.TestCase):
    def setUp(self):
        import atolye
        import test_workflow_operations as fixtures
        from test_gel025_persistent_and_multiaccount import _reset_atolye_globals
        _reset_atolye_globals()
        self.atolye = atolye
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_gemini_turn_sends_self_block_links_cost_and_humanizes_times(self):
        calls = []

        def fake(model, prompt, work='', subject='', purpose='Gemini', **kw):
            calls.append({'model': model, 'prompt': prompt, 'subject': subject, 'purpose': purpose})
            return 'Son yedek 2026-12-05T10:37:51+00:00 saatinde alındı.'
        request = self.atolye.studio.identifier()
        with patch.object(self.atolye, 'API_KEY', 'test-anahtar'), \
                patch.object(self.atolye, 'meczup_chat_model', lambda: 'gemini-4-hydrogen'), \
                patch.object(self.atolye, 'ask_gemini', fake):
            reply = self.fx.api('/api/meczup-sohbet', {'mode': 'gemini', 'message': 'Neler yapabiliyorsun?',
                                                       'include_shared': False, 'include_plan_status': False,
                                                       'k4_direct': True, 'request_id': request})
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['subject'], request)
        block = json.loads(calls[0]['prompt'][calls[0]['prompt'].index('{'):])['atölye_ve_ben']
        self.assertEqual(block['kendi_kaydım']['bu_turun_modeli'], 'gemini-4-hydrogen')
        self.assertEqual(block['atölye_yetenek_haritası']['servisler']['Gemini (yapay zekâ modeli)'], 'bağlı')
        self.assertEqual(reply['reply'], 'Son yedek 5 Ara 13:37 saatinde alındı.')


if __name__ == '__main__':
    unittest.main()
