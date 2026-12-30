"""S25-b (7d): oda ajan seçer, ajanlar ayrı çalışır, oda gerçekten denetler, bağımsız odalar aynı
anda, düzeltme turu yalnız bağlı aşamalarda, son paket okuması tek sefer."""
import json
import threading
import time
import unittest
from unittest.mock import patch

import atelier_hierarchy
import meczup_intent
import stopped_runs
import atolye
import meczup_final_read
import personal_runtime
import room_agents
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

GOAL = 'Eşik Bölüm 2 için klip hazırla, açıklamasını da yaz'
MODEL = 'gemini-3.8-flash'


class AgentSelectionRules(unittest.TestCase):
    def test_creative_room_picks_draft_and_critic(self):
        sel = room_agents.select('Müzisyen', 'Eşik için klip müziği hazırla', 'Müzisyen')
        self.assertEqual(sel['agents'], ['Müzisyen', 'Aranjör'])
        self.assertEqual(sel['mode'], 'review')
        self.assertIn('taslak → eleştiri', room_agents.line('Müzik Atölyesi', sel))

    def test_signals_add_specialists_up_to_three(self):
        sel = room_agents.select('Müzisyen', 'aranjmanı kur, miks ve master seviyesini ayarla, isrc künyesini yaz', 'Müzisyen')
        self.assertEqual(len(sel['agents']), 3)
        self.assertEqual(sel['agents'][:2], ['Müzisyen', 'Aranjör'])

    def test_non_creative_room_stays_solo_and_direct_agent_is_fixed(self):
        self.assertEqual(room_agents.select('social', 'Paylaşım metni hazırla', 'Sosyal Medya Koordinatörü')['agents'],
                         ['Sosyal Medya Koordinatörü'])
        fixed = room_agents.select('Müzisyen', 'aranjmanı kur', 'Ses Prodüktörü', fixed=True)
        self.assertEqual(fixed['agents'], ['Ses Prodüktörü'])

    def test_dependents_are_transitive(self):
        stages = [{'waits_positions': []}, {'waits_positions': []}, {'waits_positions': [0]}, {'waits_positions': [2]}]
        self.assertEqual(atelier_hierarchy.dependents(stages, 0), [2, 3])
        self.assertEqual(atelier_hierarchy.dependents(stages, 1), [])
        self.assertIsNone(atelier_hierarchy.dependents([{}, {}], 0))


class FakeModel:
    """Ajan / eleştiri / oda denetimi istemlerine göre yanıt verir; istemleri ve eş zamanlılığı kaydeder."""

    def __init__(self, review=None, delay=0.0, fail_review=False):
        self.prompts, self.lock = [], threading.Lock()
        self.active = self.peak = 0
        self.review = review or {}
        self.delay = delay
        self.fail_review = fail_review

    def __call__(self, model, prompt, work, subject, cap, maximum):
        with self.lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
            self.prompts.append(prompt)
        try:
            if self.delay:
                time.sleep(self.delay)
            head = prompt[:400]
            if 'odasısın. Ajanlarının son teslimini' in head:
                if self.fail_review:
                    raise RuntimeError('Gemini ücretsiz sınırının %99 tavanına ulaşıldı')
                room = next((r for r in self.review if f"'{r}'" in head or f" {r} odası" in head), '')
                verdict = self.review.get(room)
                if isinstance(verdict, list):
                    verdict = verdict.pop(0) if verdict else 'GEÇTİ'
                return ('KARAR: DÜZELT\n- Tempo haritası eksik; bölüm başına BPM ekle.' if verdict == 'DÜZELT'
                        else 'KARAR: GEÇTİ\n- Hedefle uyumlu.')
            agent = head.split('odasındaki ')[1].split(' ajanısın')[0] if ' ajanısın' in head else 'Ajan'
            room = head.split("Atölye'nin '")[1].split("'")[0] if "Atölye'nin '" in head else ''
            if 'Odanın denetimi teslimde şu sorunları buldu' in prompt:
                return f'## Düzeltilmiş teslim\n{room} ODA DÜZELTMESİ: tempo haritası eklendi, bölüm başına 72 BPM.'
            if 'sen taslağı yazıyorsun' in head or 'yalnız seni seçti' in head:
                return f'{room} TASLAK ({agent}): akustik gitar girişi, yumuşak piyano, sıcak orta bölge vokal.'
            return (f'## Eleştiri\n- Giriş uzun.\n## Düzeltilmiş teslim\n{room} DÜZELTİLMİŞ TESLİM ({agent}): '
                    'giriş kısaltıldı, nakarat vurgusu güçlendi, amber lamba sahnesi korunur.')
        finally:
            with self.lock:
                self.active -= 1


def drive(model, worker='s25b', limit=60):
    last = None
    for _ in range(limit):
        last = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=worker, model_call=model)
        if isinstance(last, dict) and last.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
            break
    return last


class SeparateAgentsAndParallelRooms(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work

    def launch(self, goal=GOAL):
        return atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                              {'goal': goal, 'route': 'meczup', 'work': self.work},
                                              api_key='test-key', default_gemini_model=MODEL)

    def rows(self, sql, *args):
        with atolye.database() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def positions(self, launched):
        return {s['room']: i for i, s in enumerate(launched['stages'])}

    def chain(self, run):
        with atolye.database() as db:
            return next(c for c in atelier_hierarchy.list_chains(db, self.work, atolye.asset_root()) if c['id'] == run)

    def test_launch_starts_independent_rooms_and_plans_separate_agents(self):
        launched = self.launch()
        pos = self.positions(launched)
        self.assertEqual(set(pos), {'Müzisyen', 'Redaktör', 'Kurgu'})
        steps_ = {r['position']: r for r in self.rows(
            'SELECT s.* FROM autonomous_goal_steps s JOIN personal_runs r ON r.goal=s.goal WHERE r.id=?', launched['run'])}
        # Müzik ve Yazı hemen (iş açık), Görsel ve Kurgu Müzik'i bekler (iş yok).
        self.assertEqual(steps_[pos['Müzisyen']]['status'], 'assigned')
        self.assertEqual(steps_[pos['Redaktör']]['status'], 'assigned')
        self.assertEqual(steps_[pos['Kurgu']]['status'], 'pending')
        ops = self.rows('SELECT position,ordinal,args FROM personal_tool_operations WHERE run=? ORDER BY ordinal', launched['run'])
        music = [json.loads(o['args']) for o in ops if o['position'] == pos['Müzisyen']]
        self.assertEqual([a['_agent_step']['agent'] for a in music if '_agent_step' in a], ['Müzisyen', 'Aranjör'])
        self.assertEqual([a['_agent_step']['role'] for a in music if '_agent_step' in a], ['draft', 'critique'])
        self.assertTrue(music[-1].get('_room_review'))
        self.assertTrue(music[1]['chain_previous'])
        self.assertEqual(len({o['ordinal'] for o in ops}), len(ops))
        card = self.chain(launched['run'])
        self.assertIn('Müzik Atölyesi: Müzisyen → Aranjör', card['agent_line'])
        self.assertIn('Bekliyor: Görsel ve Kurgu → Müzik Atölyesi', card['live']['line'])
        events = [r['kind'] for r in self.rows('SELECT kind FROM hierarchy_events WHERE run=?', launched['run'])]
        self.assertIn('agent_selection', events)

    def test_two_workers_never_take_the_same_room_and_waiting_room_is_not_offered(self):
        launched = self.launch()
        pos = self.positions(launched)
        with atolye.database() as db:
            run = db.execute('SELECT * FROM personal_runs WHERE id=?', (launched['run'],)).fetchone()
            until, now = '2999-01-01T00:00:00+00:00', '2000-01-01T00:00:00+00:00'
            a = personal_runtime.pick_position(db, run, 'w1', until, now)
            b = personal_runtime.pick_position(db, run, 'w2', until, now)
            c = personal_runtime.pick_position(db, run, 'w3', until, now)
        self.assertEqual({a, b}, {pos['Müzisyen'], pos['Redaktör']})
        self.assertIsNone(c)  # Görsel ve Kurgu Müzik teslimini bekliyor
        self.assertIn('Çalışıyor: ', self.chain(launched['run'])['live']['line'])

    def test_agents_chain_room_review_revises_once_and_waiting_room_gets_only_final(self):
        launched = self.launch()
        pos = self.positions(launched)
        model = FakeModel(review={'Müzik Atölyesi': ['DÜZELT', 'DÜZELT']})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        critique = next(p for p in model.prompts if 'Müzisyen' in p[:300] and 'Aranjör ajanısın' in p[:300])
        self.assertIn('Önceki ajanın taslağı (Müzisyen)', critique)
        self.assertIn('Müzik Atölyesi TASLAK (Müzisyen)', critique)
        music = self.rows('SELECT ordinal,args,result FROM personal_tool_operations WHERE run=? AND position=? ORDER BY ordinal',
                          launched['run'], pos['Müzisyen'])
        roles = [json.loads(r['args']).get('_agent_step', {}).get('role') for r in music]
        self.assertEqual(roles.count('room_revision'), 1)  # tur sınırı: bir kez
        # Kurgu yalnız Müzik'in son (oda düzeltmesi sonrası) teslimini devraldı; Yazı'yı ve ara taslakları değil.
        kurgu = [json.loads(r['args']) for r in self.rows('SELECT args FROM personal_tool_operations WHERE run=? AND position=?',
                                                          launched['run'], pos['Kurgu'])]
        inherited = kurgu[0]['effective_prompt']
        self.assertIn('ODA DÜZELTMESİ', inherited)
        self.assertNotIn('TASLAK (Müzisyen)', inherited)
        self.assertNotIn('Yazı Atölyesi', inherited.split('Beklenen aşamanın')[-1])
        card = self.chain(launched['run'])
        music_pkg = next(d for d in card['owner_package']['deliverables'] if d['room'] == 'Müzisyen')
        self.assertIn('ODA DÜZELTMESİ', music_pkg['preview_text'])
        kinds = [(r['kind'], r['note']) for r in self.rows('SELECT kind,note FROM hierarchy_events WHERE run=? ORDER BY sequence', launched['run'])]
        self.assertTrue(any(k == 'room_revision' and 'Aranjör bir tur düzeltiyor' in n for k, n in kinds))
        self.assertTrue(any(k == 'room_review' and 'Yazı Atölyesi denetimi: Geçti' in n for k, n in kinds))
        # Düzeltmeden sonra da sorun gören oda uyarısı son pakete taşınır; son paket okuması tek sefer.
        self.assertTrue(any(k == 'room_review' and 'sorun sürüyor' in n for k, n in kinds))
        self.assertTrue(any(line.startswith('Denetim: Müzik Atölyesi') for line in card['owner_package']['brief']))
        self.assertIn('Önerim B', '\n'.join(card['owner_package']['brief']))
        self.assertEqual(len(self.rows('SELECT * FROM meczup_package_reads WHERE run=?', launched['run'])), 1)
        reviewers = [r['reviewer'] for r in self.rows('SELECT reviewer FROM delivery_reviews')]
        self.assertIn('Müzik Atölyesi denetimi', reviewers)

    def test_independent_rooms_really_run_at_the_same_time(self):
        launched = self.launch()
        model = FakeModel(delay=0.25)
        stop = threading.Event()

        def work(name):
            while not stop.is_set():
                step = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=name, model_call=model)
                if isinstance(step, dict) and step.get('kind') in ('awaiting_owner_approval', 'blocked'):
                    stop.set()
                elif isinstance(step, dict) and step.get('kind') in ('idle', 'position_busy', 'waiting'):
                    time.sleep(0.02)

        threads = [threading.Thread(target=work, args=(f'p{i}',)) for i in range(3)]
        for t in threads:
            t.start()
        deadline = time.time() + 60
        while not stop.is_set() and time.time() < deadline:
            time.sleep(0.05)
        stop.set()
        for t in threads:
            t.join(10)
        self.assertGreaterEqual(model.peak, 2)
        with atolye.database() as db:
            state = db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (launched['run'],)).fetchone()[0]
            reads = db.execute('SELECT COUNT(*) FROM meczup_package_reads WHERE run=?', (launched['run'],)).fetchone()[0]
            leases = db.execute('SELECT COUNT(*) FROM personal_position_leases').fetchone()[0]
        self.assertEqual(state, 'awaiting_owner_approval')
        self.assertEqual(reads, 1)
        self.assertEqual(leases, 0)

    def test_revision_reruns_only_linked_stages(self):
        launched = self.launch()
        pos = self.positions(launched)
        model = FakeModel()
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        before = {r['position']: r['version'] for r in self.rows('SELECT position,version FROM personal_stage_deliveries WHERE run=?', launched['run'])}

        # Yazı'yı düzelt: Müzik ve Kurgu teslimleri korunur, yalnız Yazı yeniden koşar.
        atelier_hierarchy.decide_owner_package(atolye.database, atolye.asset_root(),
                                               {'run': launched['run'], 'decision': 'revise', 'room': 'Redaktör',
                                                'note': 'Açıklama daha kısa olsun.'},
                                               api_key='test-key', default_gemini_model=MODEL)
        kept = {r['position'] for r in self.rows('SELECT position FROM personal_stage_deliveries WHERE run=?', launched['run'])}
        self.assertEqual(kept, {pos['Müzisyen'], pos['Kurgu']})
        model.prompts.clear()
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        self.assertTrue(model.prompts and all("'Yazı Atölyesi'" in p[:200] or 'Yazı Atölyesi odasısın' in p[:200]
                                              for p in model.prompts))
        after = {r['position']: r['version'] for r in self.rows('SELECT position,version FROM personal_stage_deliveries WHERE run=?', launched['run'])}
        self.assertEqual(after[pos['Müzisyen']], before[pos['Müzisyen']])
        self.assertEqual(after[pos['Kurgu']], before[pos['Kurgu']])
        self.assertGreater(after[pos['Redaktör']], before[pos['Redaktör']])
        scope = [r['note'] for r in self.rows("SELECT note FROM hierarchy_events WHERE run=? AND kind='revision_scope'", launched['run'])]
        self.assertIn('korunan teslimler', scope[0])
        self.assertEqual(len(self.rows('SELECT * FROM meczup_package_reads WHERE run=?', launched['run'])), 2)

        # Müzik'i düzelt: ona bağlı Görsel ve Kurgu da yeniden koşar, Yazı korunur.
        atelier_hierarchy.decide_owner_package(atolye.database, atolye.asset_root(),
                                               {'run': launched['run'], 'decision': 'revise', 'room': 'Müzisyen',
                                                'note': 'Tempo biraz daha ağır.'},
                                               api_key='test-key', default_gemini_model=MODEL)
        kept = {r['position'] for r in self.rows('SELECT position FROM personal_stage_deliveries WHERE run=?', launched['run'])}
        self.assertEqual(kept, {pos['Redaktör']})
        dependent_note = json.loads(self.rows('SELECT args FROM personal_tool_operations WHERE run=? AND position=? ORDER BY ordinal LIMIT 1',
                                              launched['run'], pos['Kurgu'])[0]['args'])['prompt_snapshot']
        self.assertIn('Müzik Atölyesi sahibin düzeltmesiyle yeniden çalıştı', dependent_note)
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')

    def test_room_review_failure_does_not_stop_the_chain(self):
        launched = self.launch('Eşik için açıklama yaz')
        model = FakeModel(fail_review=True)
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        notes = [r['note'] for r in self.rows("SELECT note FROM hierarchy_events WHERE run=? AND kind='room_review'", launched['run'])]
        self.assertTrue(notes and 'denetimi yapılamadı' in notes[0] and 'kural denetimi kaldı' in notes[0])

    def test_no_model_waits_without_template_and_resumes_when_model_comes(self):
        """L4 (K1): model yokken şablon teslim yazılmaz; aşama bekler, onaya bir şey gelmez. Model gelince
        aynı aşama gerçek ajan adımlarıyla kurulur ve sürer (eski 'yerel kip' testi bunun yerine)."""
        launched = atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': GOAL, 'route': 'meczup', 'work': self.work})
        tools = {r['tool'] for r in self.rows('SELECT tool FROM personal_tool_operations WHERE run=?', launched['run'])}
        self.assertEqual(tools, {'model_wait'})
        self.assertTrue(all(s['agent_mode'] == 'waiting' for s in launched['stages']))
        last = drive(None)
        self.assertEqual(last['kind'], 'blocked')
        self.assertEqual(last['reason'], atelier_hierarchy.NO_MODEL)
        self.assertFalse(self.rows("SELECT 1 FROM assets WHERE work=? AND name LIKE 'oda-uzman-teslimi%'", self.work))
        self.assertFalse(self.rows("SELECT 1 FROM company_deliveries d JOIN company_jobs j ON j.id=d.job WHERE j.work=?",
                                   self.work))
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            self.assertEqual(stopped_runs.cycle(db), [('waiting', launched['run'])])
            self.assertEqual(meczup_intent.progress(db, launched['run'])['text'], atelier_hierarchy.NO_MODEL)
            self.assertEqual(stopped_runs.wake_model_waits(db), 1)
            self.assertEqual(stopped_runs.cycle(db), [('retried', launched['run'])])
        ctx = lambda db, work, goal, explicit, route: atelier_hierarchy._stage_ctx(
            db, work, api_key='test-key', default_gemini_model=MODEL, model_resolver=None,
            explicit_model=explicit, route=route, goal_text=goal)
        with patch.object(atelier_hierarchy, 'STAGE_CTX', ctx):
            self.assertEqual(drive(FakeModel())['kind'], 'awaiting_owner_approval')
        tools = {r['tool'] for r in self.rows('SELECT tool FROM personal_tool_operations WHERE run=?', launched['run'])}
        self.assertEqual(tools, {'model_draft'})

if __name__ == '__main__':
    unittest.main()
