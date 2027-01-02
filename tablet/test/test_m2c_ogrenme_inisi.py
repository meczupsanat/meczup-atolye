"""M2c (sahip, 5 Aralık 2026): odalar çalıştıkça öğrenir, yapay zekâ ihtiyacı azalır.

* Meczup zincirindeki her model adımı (oda × ajan × iş türü) defterde; sonucu sahibin son paket kararından
  ve odanın denetiminden (0 token).
* Onaylı tekrar birikince iniş kendiliğinden: oda denetimi "geçti" deyip sahip de onayladıysa denetim
  modelsiz (kural denetimi); Pro ile yapılan oda işi ücretsiz modele. Bugün'de tek satır + Geri al.
* Geri al eski basamağa döner, aynı iniş hemen tekrar önerilmez; inilen basamakta düzeltme artarsa
  kendiliğinden bir basamak geri.
* Mekanik ve inecek yerel basamağı olmayan işte kod aracı önerisi Sonraki tur kutusuna.
* Gelişim: "Bu hafta model çağrısı N (geçen hafta M)".
* Meczup'un planları: aynı türden 3 iş aynı planla düzeltmesiz onaylanınca benzer işte modele sorulmaz;
  geri alınan ya da düzeltilen iş seriyi bozar, plan yine modelle kurulur; elle seçilen model öğrenilmiş
  planı devre dışı bırakır.
* Karakter önerileri: sohbet ya da onaylı işin son okumasındaki "Karakter önerisi:" satırı Bugün'de tek
  satır (Ekle / Hayır); eklenen kaynağıyla Meczup'un karakter bölümüne girer.
"""
import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone

import atelier_hierarchy
import atolye
import desk_overview
import meczup_final_read
import meczup_self
import model_learning
import test_m2b_meczup_sureci as m2b
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals
from test_s25b_ajanlar_ve_eszamanli import FakeModel, drive

PRO, FREE = 'gemini-3.1-pro-preview', 'gemini-4-hydrogen'
GOAL = 'Eşik için açıklama yaz'


def resolver(room, agent, text, *, explicit_model='', route=''):
    if explicit_model == 'room_default':
        return {'provider': 'gemini', 'model': FREE, 'tier': 'standard', 'reason': 'oda'}
    return {'provider': 'gemini', 'model': PRO, 'tier': 'strong', 'reason': 'Meczup izni'}


class KindRules(unittest.TestCase):
    def test_kind_from_instruction(self):
        self.assertEqual(model_learning.kind_of('Kurgu', 'Bölüm 2 altyazısını çıkar')[:2], ('altyazi', 'altyazı'))
        self.assertEqual(model_learning.kind_of('Redaktör', 'Eşik için açıklama yaz')[0], 'baslik')
        self.assertEqual(model_learning.kind_of('Kurgu', 'Bölüm 2 için kapak hazırla')[0], 'kapak')
        self.assertEqual(model_learning.kind_of('Redaktör', "Eşik Bölüm 2'yi üret")[0], 'bolum')
        self.assertEqual(model_learning.kind_of('ledger', 'ay sonu')[0], 'butce')
        self.assertFalse(model_learning.kind_of('Redaktör', "Eşik Bölüm 2'yi üret")[2])  # yaratıcı
        self.assertTrue(model_learning.kind_of('Kurgu', 'altyazı')[2])  # mekanik
        self.assertEqual(model_learning.kind_of('Kurgu', 'x', review=True)[0], model_learning.REVIEW)


class LearningDescends(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work

    def rows(self, sql, *args):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def launch(self, goal=GOAL):
        return atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                              {'goal': goal, 'route': 'meczup', 'work': self.work},
                                              api_key='test-key', default_gemini_model=PRO, model_resolver=resolver)

    def round(self, decision='approve', room=''):
        launched = self.launch()
        self.assertEqual(drive(FakeModel())['kind'], 'awaiting_owner_approval')
        data = {'run': launched['run'], 'decision': decision, 'confirmed': True}
        if decision == 'revise':
            data.update(room=room or launched['stages'][0]['room'], note='Daha kısa olsun.')
        atelier_hierarchy.decide_owner_package(atolye.database, atolye.asset_root(), data,
                                               api_key='test-key', default_gemini_model=PRO, model_resolver=resolver)
        return launched

    def ops(self, run):
        return [json.loads(r['args']) for r in self.rows(
            "SELECT args FROM personal_tool_operations WHERE run=? AND tool='model_draft' ORDER BY position,ordinal", run)]

    def brief(self):
        with atolye.database() as db:
            return desk_overview.daily_brief(db)

    def test_ledger_records_each_step_with_kind_and_owner_outcome(self):
        launched = self.round()
        calls = self.rows('SELECT * FROM learning_calls WHERE run=?', launched['run'])
        self.assertTrue(calls)
        self.assertEqual({c['outcome'] for c in calls}, {'approved'})
        kinds = {c['kind'] for c in calls}
        self.assertIn('baslik', kinds)
        self.assertIn(model_learning.REVIEW, kinds)
        self.assertTrue(all(c['model'] == PRO for c in calls if c['kind'] != model_learning.REVIEW))
        self.assertFalse(self.rows('SELECT * FROM learning_notices'))  # tek iş: iniş yok

    def test_repeated_approvals_descend_and_owner_can_undo(self):
        for _ in range(model_learning.DESCEND_AFTER):
            self.round()
        notices = self.rows("SELECT * FROM learning_notices WHERE change='down'")
        rooms = {n['room'] for n in notices}
        self.assertTrue(rooms)
        review = next(n for n in notices if n['kind'] == model_learning.REVIEW)
        self.assertIn('artık modelsiz, kural denetimiyle (0 token) yapılıyor', review['text'])
        agent = next(n for n in notices if n['kind'] == 'baslik')
        self.assertIn('Flash-Lite ile', agent['text'])
        # Ekranda model kimliği ve iç tür anahtarı yok.
        for n in notices:
            self.assertNotIn('gemini-', n['text'])
            self.assertNotIn('baslik', n['text'])

        # Sonraki işte: oda denetimi model çağrısı yok, ajan ücretsiz modelle.
        room = review['room']
        nxt = self.launch()
        ops = [a for a in self.ops(nxt['run']) if (a.get('_stage_meta') or {}).get('room') == room]
        self.assertFalse(any(a.get('_room_review') for a in ops))
        self.assertTrue(ops[-1]['_learning'].get('review_local'))
        self.assertTrue(all(a['model'] == FREE for a in ops if a['_learning']['kind'] == 'baslik'))
        drive(FakeModel())
        local = self.rows("SELECT * FROM learning_calls WHERE run=? AND model=''", nxt['run'])
        self.assertTrue(local and local[0]['level'] == 2)

        # Bugün: tek satır + Geri al; haftalık model çağrısı satırı.
        brief = self.brief()
        lines = [n for n in brief['model_notices'] if n.get('kind') == 'learning']
        self.assertTrue(lines and all(n['undo'] for n in lines))
        with atolye.database() as db:  # ADR-066: sayaç yalnız Gelişim'de
            self.assertIn('modelsiz', model_learning.weekly_line(db))
        self.assertFalse([l for l in brief['lines'] if 'model çağrısı' in l])

        # Geri al: denetim yine modelle; aynı iniş hemen tekrar önerilmez.
        out = self.fx.api('/api/model-bildirim', {'id': review['id'], 'action': 'undo'})
        self.assertTrue(out['undone'])
        with atolye.database() as db:
            self.assertEqual(model_learning.level(db, room, '', model_learning.REVIEW), 0)
        again = self.launch()
        self.assertTrue(any(a.get('_room_review') for a in self.ops(again['run'])
                            if (a.get('_stage_meta') or {}).get('room') == room))
        with atolye.database() as db:
            hold = db.execute('SELECT hold_until FROM learning_levels WHERE room=? AND agent=? AND kind=?',
                              (room, '', model_learning.REVIEW)).fetchone()[0]
        self.assertGreaterEqual(hold, model_learning.DESCEND_AFTER + model_learning.UNDO_HOLD)

    def test_owner_manual_model_is_never_stepped_down(self):
        for _ in range(model_learning.DESCEND_AFTER):
            self.round()
        manual = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                {'goal': GOAL, 'route': 'meczup', 'work': self.work, 'model': 'pro'},
                                                api_key='test-key', default_gemini_model=PRO, model_resolver=resolver)
        agents = [a for a in self.ops(manual['run']) if a.get('_agent_step')]
        self.assertTrue(agents)
        self.assertTrue(all(a['model'] == PRO for a in agents))
        self.assertTrue(all(a['_learning']['tier'] == 'manual' for a in agents))

    def test_corrections_on_lower_level_step_back(self):
        with atolye.database() as db:
            db.execute("INSERT INTO learning_levels VALUES('Redaktör','','denetim',2,0,0,0,'')")
            for i in range(model_learning.STEP_BACK_CORRECTED):
                db.execute("INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (f'x{i}', '2026-12-05T10:00:00+00:00', f'r{i}', 0, 1000, self.work, 'Redaktör', '',
                            'denetim', 'review', '', 'local', 2, 'corrected', f'2026-12-05T10:0{i}:00+00:00'))
            out = model_learning.evaluate(db, [('Redaktör', '', 'denetim')])
            self.assertEqual(model_learning.level(db, 'Redaktör', '', 'denetim'), 0)
        self.assertTrue(out and out[0].startswith('Geri döndüm: Yazı Atölyesi denetimi'))
        self.assertIn('yeniden odanın modeliyle yapılıyor', out[0])

    def test_mechanical_descends_to_flash_lite_then_zero_token_local_template(self):
        with atolye.database() as db:
            for i in range(model_learning.DESCEND_AFTER):
                db.execute("INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (f'c{i}', '2026-12-05T10:00:00+00:00', f'r{i}', 0, 0, self.work, 'Kurgu', 'Altyazıcı',
                            'altyazi', 'solo', FREE, 'standard', 0, 'approved', f'2026-12-05T10:{i:02d}:00+00:00'))
            first = model_learning.evaluate(db, [('Kurgu', 'Altyazıcı', 'altyazi')])
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Altyazıcı', 'altyazi'), 1)
            for i in range(model_learning.CODE_AFTER):
                db.execute("INSERT INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (f'd{i}', '2026-12-05T11:00:00+00:00', f'r2_{i}', 0, 0, self.work, 'Kurgu', 'Altyazıcı',
                            'altyazi', 'solo', 'gemini-3.5-flash-lite', 'cheap', 1, 'approved', f'2026-12-05T11:{i:02d}:00+00:00'))
            second = model_learning.evaluate(db, [('Kurgu', 'Altyazıcı', 'altyazi')])
            third = model_learning.evaluate(db, [('Kurgu', 'Altyazıcı', 'altyazi')])
            self.assertEqual(model_learning.level(db, 'Kurgu', 'Altyazıcı', 'altyazi'), 2)
        self.assertEqual(len(first), 1)
        self.assertIn('Flash-Lite ile', first[0])
        self.assertEqual(len(second), 1)
        self.assertIn('modelsiz yerel şablonla (0 token)', second[0])
        self.assertEqual(third, [])

    def test_weekly_count_uses_turkey_week(self):
        now = datetime(2026, 12, 7, 6, 0, tzinfo=timezone.utc)  # Pazartesi 09:00 TR
        with atolye.database() as db:
            for i, when in enumerate((now - timedelta(hours=2), now - timedelta(hours=4), now - timedelta(days=3))):
                db.execute("INSERT INTO model_usage VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                           (f'u{i}', '', '', 'Sohbet', FREE, 'Tamamlandı', 0, 1, 1, '', when.isoformat()))
            w = model_learning.weekly(db, now)
            line = model_learning.weekly_line(db, now)
        # Pazartesi 00:00 TR = Pazar 21:00 UTC: 2 saat önce bu hafta, 4 saat önce (Pazartesi 05:00 TR) bu hafta,
        # 3 gün önce geçen hafta.
        self.assertEqual((w['this'], w['last']), (2, 1))
        self.assertEqual(line, 'Bu hafta model çağrısı 2 (geçen hafta 1).')


class LearnedPlans(unittest.TestCase):
    setUp = m2b.MeczupPlansTheProcess.setUp
    ask = m2b.MeczupPlansTheProcess.ask
    say = m2b.MeczupPlansTheProcess.say
    rooms_of = m2b.MeczupPlansTheProcess.rooms_of
    contract = m2b.MeczupPlansTheProcess.contract

    def approve(self, reply, *, revised=False):
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        with atolye.database() as db:
            db.execute("UPDATE hierarchy_chains SET state='approved',revision_round=? WHERE run=?",
                       (2 if revised else 1, reply['launch']['run']))  # tur 1 ilk çalışmadır (B12)

    def episode(self, n, **extra):
        plan = json.loads(json.dumps(m2b.EPISODE_PLAN, ensure_ascii=False).replace('Bölüm 2', f'Bölüm {n}'))
        self.answers[m2b.PRO] = json.dumps(plan, ensure_ascii=False)
        if not extra:
            return self.say(f"Eşik Bölüm {n}'i üret")
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': f"Eşik Bölüm {n}'i üret",
                                                  'include_shared': False, 'include_plan_status': False,
                                                  'auto_intent': True, 'request_id': atolye.studio.identifier(),
                                                  **extra})

    def test_after_three_clean_approvals_meczup_reuses_the_plan_without_the_model(self):
        for n in (2, 3, 4):
            self.approve(self.episode(n))
        self.assertEqual(len(self.calls), 3)
        self.calls.clear()
        reply = self.episode(5)
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        self.assertEqual(self.calls, [])  # modele sorulmadı (0 token)
        self.assertEqual(self.rooms_of(reply['launch']['run']), ['Redaktör', 'Kurgu'])
        line = self.contract(reply['launch']['run'])['room_plan']['line']
        self.assertTrue(line.startswith('Öğrenilmiş plan (son 3 benzer iş bu planla düzeltmesiz onaylandı; '
                                        'modele sorulmadı): Yazı Atölyesi (Bölüm 5 şiir bölümü)'), line)
        # L8 (Ö13): planın kaynağı iş satırında; sohbet cevabında plan durumu yok.
        self.assertIn('Öğrenilmiş plan', reply['launch']['summary'])
        self.assertNotIn('plan', reply['reply'])
        # Sahip geri aldı: seri bozuldu, sonraki benzer iş yine modelle planlanır.
        undone = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_undo', 'turn': reply['id']})
        self.assertEqual(undone['state'], 'undone', undone)
        self.episode(6)
        self.assertEqual([m for m, _ in self.calls], [m2b.PRO])

    def test_a_revised_job_breaks_the_streak_and_manual_model_wins(self):
        for n, revised in ((2, False), (3, True), (4, False), (5, False)):
            self.approve(self.episode(n), revised=revised)
        self.calls.clear()
        self.approve(self.episode(6))  # son üçün biri düzeltilmişti → modelle
        self.assertEqual(len(self.calls), 1)
        # Şimdi son üç (6, 5, 4) düzeltmesiz; ama model elle seçildiyse öğrenilmiş plan kullanılmaz.
        with atolye.database() as db:
            work = db.execute("SELECT id FROM works WHERE title='Eşik'").fetchone()[0]

        def plan_with(chosen):
            self.calls.clear()
            planner = {'models': [m for m in (chosen, m2b.PRO) if m], 'ask': self.ask, 'chosen': chosen,
                       'env': {'folder': None, 'gemini': True}}
            plan, _ = atelier_hierarchy._meczup_model_plan(atolye.database, planner, {}, "Eşik Bölüm 7'i üret",
                                                           work_id=work, work_choice='', focus='')
            return plan
        self.answers[m2b.NEON] = self.answers[m2b.PRO]
        self.assertFalse(plan_with(m2b.NEON).get('learned'))
        self.assertEqual([m for m, _ in self.calls], [m2b.NEON])
        self.assertEqual(plan_with('')['learned'], 3)
        self.assertEqual(self.calls, [])

class ProStaysWithMeczup(unittest.TestCase):
    """Sahip kararı (5 Aralık, M2c sonrası): Pro yalnız Meczup'ta; odalar kendiliğinden Pro'ya çıkmaz;
    hassas konuyu Meczup son paket okumasında ayrıca denetler."""

    def test_rooms_never_reach_pro_by_themselves(self):
        for room, agent, text in (('Müzisyen', 'Müzisyen', 'beste'), ('Kurgu', 'Görsel Yönetmen', 'telif kontrolü'),
                                  ('Redaktör', 'Şair', '6 Şubat anma şiiri')):
            pick = atolye.choose_zero_token_stage_model(room, agent, text, route='meczup', budget_level='ok')
            self.assertNotEqual(pick['tier'], 'strong', (room, pick))
        self.assertEqual(atolye.choose_zero_token_stage_model('Meczup', 'Meczup', 'plan')['tier'], 'strong')
        with patch.object(atolye, 'API_KEY_PAID', 'paid'):  # elle Pro yalnız ücretli anahtarla
            self.assertEqual(atolye.choose_zero_token_stage_model('Müzisyen', 'Müzisyen', 'beste', explicit_model='pro')['tier'],
                             'strong')

    def test_sensitive_topics_reach_meczups_final_read(self):
        self.assertEqual(meczup_final_read.sensitive_topics("Eşik Bölüm 2'yi üret", 'partisyon ve bölümünde dinleyici'), [])
        self.assertEqual(meczup_final_read.sensitive_topics('6 Şubat anma şiiri', 'başka şairin dizesinden alıntı'),
                         ['telif', '6 Şubat ve acı gündem'])


class CharacterProposals(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_chat_line_becomes_one_line_and_added_with_source(self):
        answer = ('Haklısın, öyle yapalım.\n**Karakter önerisi:** Meczup acıyı süslemez, olduğu gibi söyler.\n'
                  'Karakter önerisi: Meczup acıyı süslemez, olduğu gibi söyler.')
        with atolye.database() as db:
            added = meczup_self.capture_character(db, answer, source='sohbet, 5 Ara 14:10')
            again = meczup_self.capture_character(db, answer, source='sohbet, 5 Ara 14:20')
        self.assertEqual((len(added), again), (1, []))  # aynı öneri bir kez
        with atolye.database() as db:
            brief = desk_overview.daily_brief(db)
        line = next(n for n in brief['model_notices'] if n['kind'] == 'character')
        self.assertEqual(line['text'], 'Karakterime ekleyeyim mi: “Meczup acıyı süslemez, olduğu gibi söyler.” '
                                       '(sohbet, 5 Ara 14:10)')
        self.fx.api('/api/model-bildirim', {'id': line['id'], 'action': 'add'})
        with atolye.database() as db:
            block = meczup_self.character(db)
        self.assertEqual(block['sahibin_onayladığı_eklemeler'],
                         ['Meczup acıyı süslemez, olduğu gibi söyler. [sohbet, 5 Ara 14:10]'])
        with self.assertRaises(Exception):
            self.fx.api('/api/model-bildirim', {'id': line['id'], 'action': 'add'})

    def test_no_line_no_proposal_and_rejected_does_not_enter(self):
        with atolye.database() as db:
            self.assertEqual(meczup_self.capture_character(db, 'Karakter önerisi: kısa', source='x'), [])
            ident = meczup_self.capture_character(db, 'Karakter önerisi: Meczup gündemi şiirle okur.', source='x')[0]
        self.fx.api('/api/model-bildirim', {'id': ident, 'action': 'seen'})
        with atolye.database() as db:
            self.assertNotIn('sahibin_onayladığı_eklemeler', meczup_self.character(db))
            self.assertEqual(meczup_self.character_notices(db), [])


if __name__ == '__main__':
    unittest.main()
