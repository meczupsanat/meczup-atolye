"""L8 (Ö6, Ö12, Ö13, Ö21'in kabul bildirimi, Ö32'nin sohbet satırları, Ö49): ara rapor yok, sonuç ayrı.

Sahip kararı (8 Aralık): iş verildiğinde yalnız sonucu görmek istiyor; ara soru, plan onayı, durum raporu yok.
- Kabul olayları sohbete "Kabul: … İyi miydi?" diye düşmez; sihirbazda sorulur. "Birden çok oda" yalnız gerçekten
  iki ayrı odaya gidilen zincirde sayılır.
- İşin sonucu sohbette "Meczup · sonuç" olarak bildirimden ayrılır.
- Ham SUNO →/FLOW → satırları sonuçta ve sohbette görünmez (iş ve kartı ayrıca açılır).
- ÖNGÖRÜ →/ÖNERİ → satırı sohbette "kayda geçti" diye sade görünür; kayıt yine yapılır.
- İş başlarken cevapta plan/model durumu yok; o iş satırında durur.
"""
import unittest

import acceptance_wizard as wizard
import atelier_hierarchy
import atolye
import chain_voice
import finance_desk
import kabul_kendisi
import meczup_dialogue
import meczup_intent
import meczup_self
import personal_runtime
import workspace_tools as studio
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · zincir sahte modelle yürür
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

TEXT = ('Göç üzerine deneme: insanın yer değiştirirken taşıdığı eşyalar ve bıraktığı sesler üzerine bir paragraf.\n'
        'SUNO → işlem: üret · başlık: Göç · tarz: akustik · vokal: suno\n'
        'FLOW → Sahne 1 · 6 sn · dikey · ses: yok · istem: a road at dusk')


class NoInterimReportTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def notices(self):
        return [t for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['mode'] == 'bildirim']

    def test_result_is_marked_and_carries_no_raw_production_lines(self):
        run = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                             {'goal': 'göç üzerine kısa bir deneme yaz', 'route': 'meczup',
                                              'work': self.fx.work},
                                             api_key='k', default_gemini_model='gemini-3.8-flash')['run']
        for _ in range(10):
            out = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker='w',
                                         model_call=lambda *a: TEXT)
            if out.get('kind') in ('blocked', 'idle', 'awaiting_owner_approval'):
                break
        self.assertEqual(out['kind'], 'awaiting_owner_approval')
        with atolye.database() as db:
            chain_voice.sync(db)
        turns = self.notices()
        results = [t for t in turns if t['model'] == chain_voice.RESULT]
        self.assertEqual(len(results), 1, turns)
        self.assertIn('Göç üzerine deneme', results[0]['answer'])
        for raw in ('SUNO →', 'FLOW →'):
            self.assertNotIn(raw, results[0]['answer'])
        # Sonuçtan başka sohbet satırı yok: plan, Pro durumu, kabul sorusu düşmedi.
        joined = ' '.join(t['answer'] for t in turns)
        for interim in ('Kabul:', 'İyi miydi', 'Modele ulaştım', 'ulaşılamadı', 'Meczup planı'):
            self.assertNotIn(interim, joined)
        self.assertTrue(run)

    def test_acceptance_events_stay_in_the_wizard(self):
        self.fx.api('/api/kabul', {'action': 'start'})
        with atolye.database() as db:
            now = studio.stamp()
            # Tek odalık zincir: Sen → Meczup ve Meczup → Yazı Atölyesi. "Birden çok oda" değil.
            db.execute("INSERT INTO hierarchy_events VALUES('a1','r1','w',1,'Sen','Meczup','owner_to_meczup',"
                       "'dispatch','x',?)", (now,))
            db.execute("INSERT INTO hierarchy_events VALUES('a2','r1','w',2,'Meczup','Yazı Atölyesi','meczup_to_room',"
                       "'dispatch','x',?)", (now,))
            # Düzeltme turunda aynı odaya ikinci kez gitmek de "birden çok oda" değil.
            db.execute("INSERT INTO hierarchy_events VALUES('a3','r1','w',3,'Meczup','Yazı Atölyesi','meczup_to_room',"
                       "'inter_dispatch','x',?)", (now,))
            self.assertIsNone(kabul_kendisi._parallel(db, ''))
            db.execute("INSERT INTO hierarchy_events VALUES('b1','r2','w',1,'Meczup','Yazı Atölyesi','meczup_to_room',"
                       "'dispatch','x',?)", (now,))
            db.execute("INSERT INTO hierarchy_events VALUES('b2','r2','w',2,'Meczup','Görsel ve Kurgu',"
                       "'meczup_to_room','inter_dispatch','x',?)", (now,))
            self.assertEqual(kabul_kendisi._parallel(db, ''), 'Bir zincirde birden çok oda çalıştı (1 zincir).')
            sweep = wizard.sweep_open(db, atolye.acceptance_context())
            self.assertIn('s25-eszamanli', sweep['occurred'])
            self.assertFalse(db.execute("SELECT 1 FROM meczup_conversation WHERE answer LIKE 'Kabul:%'").fetchone())

    def test_forecast_line_reads_plainly_and_is_still_recorded(self):
        answer = ('Altın bu ay güçlü görünüyor.\n'
                  'ÖNGÖRÜ → varlık: ALTIN · yön: yukarı · ufuk: 30 gün · güven: düşük · gerekçe: faiz beklentisi\n'
                  'ÖNGÖRÜ → varlık: BTC · yön: aşağı · ufuk: 7 gün · güven: orta · gerekçe: veri yok')
        with atolye.database() as db:
            finance_desk.initialize(db)
            db.execute("INSERT INTO finance_series VALUES('ALTIN','2026-12-15',2650.0,'coinbase',?)", (studio.stamp(),))
            claim = {'request_id': 'a' * 32, 'mode': 'model', 'model': 'gemini-4-hydrogen',
                     'context': {'message': 'altın ne olur?', 'shared': False, 'digest': 'd'}}
            done = meczup_dialogue.complete(db, claim, answer)
            saved = db.execute('SELECT answer FROM meczup_conversation WHERE id=?', (done['id'],)).fetchone()[0]
            recorded = [r[0] for r in db.execute('SELECT instrument FROM finance_forecasts')]
        self.assertEqual(recorded, ['ALTIN'])  # kayıt ham satırdan
        self.assertNotIn('ÖNGÖRÜ →', saved)
        self.assertIn('Öngörü kayda geçti: Altın yukarı, 30 gün.', saved)
        self.assertIn('Öngörü kayda geçmedi (Bitcoin için kayıtlı veri yok).', saved)  # BTC verisi yok: yalan yok
        self.assertEqual(done['reply'], saved)

    def test_launch_reply_has_no_plan_or_model_state(self):
        reply = meczup_intent.launched_reply(
            'Göç', "Meczup planı (Hydrogen): Yazı Atölyesi (deneme) · Pro'ya ulaşılamadı (ücretli anahtar yok) · "
                   'plan ücretsiz Hydrogen ile kuruldu')
        self.assertEqual(reply, 'Tamam, işi başlattım. Eser: Göç. Sonucu buraya getireceğim. '
                                'Yanlış anladıysam “Geri al”a dokun.')
        # Sahibe soru (oda önerisi) cevapta kalır.
        asked = meczup_intent.launched_reply('Göç', "Meczup planı (Pro): Yazı Atölyesi (deneme) · "
                                                    "Kapak için Görsel ve Kurgu'yu da ekleyeyim mi?")
        self.assertIn("Kapak için Görsel ve Kurgu'yu da ekleyeyim mi? Sonucu buraya getireceğim.", asked)
        self.assertNotIn('Meczup planı', asked)

    def test_production_lines_are_hidden_only_with_an_arrow(self):
        self.assertEqual(meczup_self.hide_production_lines('Plan hazır.\n- SUNO → işlem: üret\nFLOW -> Sahne 1\nBitti.'),
                         'Plan hazır.\nBitti.')
        self.assertEqual(meczup_self.hide_production_lines('Flow: Google’ın video aracı.'),
                         'Flow: Google’ın video aracı.')
        self.assertEqual(meczup_self.hide_production_lines('```\nSUNO → kod içinde\n```'),
                         '```\nSUNO → kod içinde\n```')


if __name__ == '__main__':
    unittest.main()
