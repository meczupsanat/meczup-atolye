"""M2b (sahip, 5 Aralık 2026): süreci Meczup belirlesin, şablon kodlanmasın.

* "Eşik Bölüm 2'yi üret" → odaları, sırayı ve ajanları Meczup'un iş modeli kurar; malzemede eserin/serinin
  geçerli kararları ("14 bölüm bitmeden yayın yok", bölüm yapısı) var, kitap metni yok. Şarkı şablonuna düşmez.
* Model sırası katalogdan: Pro'ya ulaşılamazsa ücretsiz modelle kurulur ve satırda söylenir.
* Hiçbir modele ulaşılamazsa tahminle başlatılmaz: aynı işin onaylı planı varsa o, yoksa iş bekler, modele
  ulaşınca kendisi başlar ve sohbette haber verir; "Geri al" bekleyeni iptal eder.
* Meczup'un son paket okuması da Pro'ya ulaşamazsa zincirin sıradakiyle okur ve söyler.
"""
import json
import unittest
from unittest.mock import patch

import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import meczup_final_read
import meczup_planner
import memory_seed
import personal_runtime
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

PRO, NEON, HYDROGEN = 'gemini-3.1-pro', 'gemini-3-neon', 'gemini-4-hydrogen'

EPISODE_PLAN = {
    'odalar': [
        {'oda': 'Redaktör', 'ajan': 'Şair', 'neden': 'Bölüm 2 şiir bölümü', 'bekler': [],
         'not': 'Bölümün şiir metnini asıl nüshaya dokunmadan hazırla.'},
        {'oda': 'Kurgu', 'ajan': 'Görsel Yönetmen', 'neden': 'gece sahneleri ve kurgu', 'bekler': ['Redaktör'],
         'not': 'Bütün sahneler gece.'},
    ],
    'açılmayanlar': [{'oda': 'social', 'neden': '14 bölüm bitmeden yayın yok'},
                     {'oda': 'Müzisyen', 'neden': 'beste 12. bölümde'}],
    'özet': 'Şiir bölümü: önce metin, sonra görsel.',
}


def _drive(worker, limit=30):
    last = None
    for _ in range(limit):
        last = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=worker)
        if isinstance(last, dict) and last.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
            break
    return last


class MeczupPlansTheProcess(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            if memory_seed.state(db)['state'] == 'pending':
                memory_seed.load(db, {'confirmed': True})
        self.calls = []
        self.answers = {}  # model → metin ya da istisna
        config = patch.object(atolye, 'meczup_planner_config', lambda chosen='': {
            'models': [m for m in (chosen, PRO, NEON, HYDROGEN) if m], 'ask': self.ask,
            'env': {'folder': None, 'gemini': True}})
        config.start()
        self.addCleanup(config.stop)
        # Bu takım planın kendisini sınar: sohbet cevabında eşzamanlı (M13'te sohbet planı arka planda kurar;
        # arka plan yolu test_m13_performans'ta).
        sync = patch.object(atolye, 'CHAT_PLAN_IN_BACKGROUND', False)
        sync.start()
        self.addCleanup(sync.stop)

    def ask(self, model, prompt):
        self.calls.append((model, prompt))
        answer = self.answers.get(model, RuntimeError('Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu.'))
        if isinstance(answer, Exception):
            raise answer
        return answer

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def rooms_of(self, run):
        with atolye.database() as db:
            return [r['room'] for r in db.execute("""SELECT s.room FROM autonomous_goal_steps s
                JOIN personal_runs r ON r.goal=s.goal WHERE r.id=? ORDER BY s.position""", (run,))]

    def contract(self, run):
        with atolye.database() as db:
            return json.loads(db.execute('SELECT contract FROM personal_runs WHERE id=?', (run,)).fetchone()[0])

    # ---------------------------------------------------------------------------------------------

    def test_episode_process_comes_from_meczup_model_with_decisions_not_a_template(self):
        self.answers[PRO] = '```json\n' + json.dumps(EPISODE_PLAN, ensure_ascii=False) + '\n```'
        reply = self.say("Eşik Bölüm 2'yi üret")
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        run = reply['launch']['run']
        self.assertEqual(self.rooms_of(run), ['Redaktör', 'Kurgu'])  # şarkı şablonunun 6 odası değil
        contract = self.contract(run)
        self.assertEqual((contract['template'], contract['room_plan']['mode']), ('', 'model'))
        kurgu = next(s for s in contract['stages'] if s['room'] == 'Kurgu')
        self.assertEqual(kurgu['waits_for'], ['Redaktör'])
        self.assertIn("Meczup'un notu: Bütün sahneler gece.", kurgu['focus'])
        line = contract['room_plan']['line']
        self.assertTrue(line.startswith('Meczup planı (Pro): Yazı Atölyesi (Bölüm 2 şiir bölümü)'), line)
        self.assertIn('Açılmayan: Sosyal Medya (14 bölüm bitmeden yayın yok), Müzik Atölyesi (beste 12. bölümde)',
                      line)
        # Sohbette tek satır; iç anahtar ya da model kimliği yok. L8 (Ö13): plan ve model durumu sohbette değil,
        # iş satırında (launch summary).
        self.assertNotIn('Meczup planı', reply['reply'])
        self.assertIn('Sonucu buraya getireceğim', reply['reply'])
        self.assertTrue(reply['launch']['summary'].startswith('Meczup planı (Pro)'), reply['launch'])
        for leak in ('social', 'Redaktör,', PRO, 'gufte'):
            self.assertNotIn(leak, reply['reply'])
        # Malzeme: eserin serisinin kararları geldi (eser seriye bağlı olmasa da adı kararda geçiyor); kitap yok.
        self.assertEqual([m for m, _ in self.calls], [PRO])
        prompt = self.calls[0][1]
        self.assertIn('14 bölüm bitmeden yayın yok', prompt)
        self.assertIn('Her eser 14 bölüm', prompt)
        self.assertIn('Bütün sahneler gece', prompt)
        self.assertIn('"eser": {"ad": "Eşik"', prompt)
        self.assertNotIn('Bir Asıldan Arta Kalan"; son hal', prompt.split('MALZEME:')[0])

    def test_pro_unreachable_free_model_plans_and_the_line_says_so(self):
        self.answers[PRO] = RuntimeError('ücretli anahtar yok')
        self.answers[NEON] = RuntimeError('ücretli anahtar yok')
        self.answers[HYDROGEN] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        reply = self.say("Eşik Bölüm 2'yi üret")
        self.assertEqual(reply['launch']['state'], 'launched')
        # L8 (Ö13): Pro'ya ulaşılamadığı iş satırında söylenir (5 Aralık: "bildirsin"); sohbete ara haber düşmez.
        self.assertIn("Pro'ya ulaşılamadı (ücretli anahtar yok) · plan ücretsiz Hydrogen ile kuruldu",
                      reply['launch']['summary'])
        self.assertIn('Meczup planı (Hydrogen)', reply['launch']['summary'])
        self.assertNotIn('ulaşılamadı', reply['reply'])

    def test_no_model_reachable_waits_then_starts_by_itself_and_tells_the_chat(self):
        reply = self.say("Eşik Bölüm 2'yi üret")
        self.assertEqual(reply['launch']['state'], 'waiting', reply)
        self.assertIn('iş tahminle başlatılmadı', reply['reply'])
        self.assertIn('kota ya da hız sınırı', reply['reply'])
        self.assertNotIn('işi başlattım', reply['reply'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0], 0)
            wait = db.execute('SELECT * FROM meczup_plan_waits').fetchone()
        self.assertEqual((wait['state'], wait['turn']), ('waiting', reply['id']))
        # Vakti gelmeden yeniden denenmez.
        self.calls.clear()
        atolye.plan_wait_cycle()
        self.assertEqual(self.calls, [])
        # Model geri geldi; vakit doldu → plan kurulur, iş başlar, satır ve sohbet güncellenir.
        self.answers[PRO] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        with atolye.database() as db:
            db.execute("UPDATE meczup_plan_waits SET next_try='2000-01-01T00:00:00+00:00'")
        atolye.plan_wait_cycle()
        listed = self.fx.api('/api/meczup-sohbet')
        launch = next(t for t in listed['turns'] if t['id'] == reply['id'])['launch']
        self.assertEqual(launch['state'], 'launched', launch)
        self.assertEqual(self.rooms_of(launch['run']), ['Redaktör', 'Kurgu'])
        self.assertEqual(launch['progress']['phase'], 'running')
        # L8 (Ö13): "Modele ulaştım; planı kurdum" ara haberi yok; iş satırı "İş başladı"ya döndü (yukarıda).
        notices = [t['answer'] for t in listed['turns'] if t['mode'] == 'bildirim']
        self.assertFalse(any('Modele ulaştım' in n for n in notices), notices)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM meczup_plan_waits').fetchone()[0], 'launched')
        # Aynı bekleme ikinci kez başlatılmaz.
        atolye.plan_wait_cycle()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0], 1)

    def test_undo_cancels_a_waiting_job(self):
        reply = self.say("Eşik Bölüm 2'yi üret")
        undone = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_undo', 'turn': reply['id']})
        self.assertEqual(undone['state'], 'undone')
        self.assertIn('bekleyen iş iptal edildi', undone['message'])
        self.answers[PRO] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        with atolye.database() as db:
            db.execute("UPDATE meczup_plan_waits SET next_try='2000-01-01T00:00:00+00:00'")
        atolye.plan_wait_cycle()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT state FROM meczup_plan_waits').fetchone()[0], 'cancelled')

    def test_without_model_the_same_jobs_approved_plan_is_used_but_never_a_different_episode(self):
        self.answers[PRO] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        first = self.say("Eşik Bölüm 2'yi üret")
        with atolye.database() as db:
            db.execute("UPDATE hierarchy_chains SET state='approved' WHERE run=?", (first['launch']['run'],))
        self.answers.clear()  # hiçbir modele ulaşılamıyor
        again = self.say("Eşik Bölüm 2'yi yeniden üret")
        self.assertEqual(again['launch']['state'], 'launched', again)
        # L8 (Ö13): planın kaynağı iş satırında; sohbet cevabında plan durumu yok.
        self.assertIn('Bu işin onaylı planıyla', again['launch']['summary'])
        self.assertIn('bu işin onaylı planını kullandım', again['launch']['summary'])
        self.assertNotIn('planı', again['reply'])
        self.assertEqual(self.rooms_of(again['launch']['run']), ['Redaktör', 'Kurgu'])
        other = self.say("Eşik Bölüm 12'yi üret")  # beste bölümü: yapısı farklı, tahmin yok
        self.assertEqual(other['launch']['state'], 'waiting', other)

    def test_previous_approved_and_undone_plans_reach_the_model(self):
        self.answers[PRO] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        first = self.say("Eşik Bölüm 2'yi üret")
        with atolye.database() as db:
            db.execute("UPDATE hierarchy_chains SET state='approved' WHERE run=?", (first['launch']['run'],))
        self.say("Eşik Bölüm 3'ü üret")
        prompt = self.calls[-1][1]
        material = json.loads(prompt.split('MALZEME:\n', 1)[1])
        approved = material['geçmiş_planlar']['onaylananlar']
        self.assertEqual([p['talimat'] for p in approved], ["Eşik Bölüm 2'yi üret"])
        self.assertEqual(approved[0]['odalar'], ['Yazı Atölyesi', 'Görsel ve Kurgu'])

    def test_model_output_is_validated(self):
        bad = {'odalar': [{'oda': 'Uzay', 'neden': 'x'}, {'oda': 'Yazı Atölyesi', 'ajan': 'Uydurma Ajan',
                                                          'neden': 'metin pazarlama_pr', 'bekler': ['Kurgu']},
                          {'oda': 'Kurgu', 'bekler': ['Redaktör']}]}
        plan = meczup_planner.parse(json.dumps(bad, ensure_ascii=False))
        self.assertEqual(plan['rooms'], ['Redaktör', 'Kurgu'])  # bilinmeyen oda düştü, ad anahtara çevrildi
        self.assertEqual(plan['agents']['Redaktör'], '')  # uydurma ajan düştü; odanın lideri seçer
        self.assertNotIn('pazarlama_pr', plan['reasons']['Redaktör'])
        self.assertEqual(plan['waits'], {'Redaktör': ['Kurgu'], 'Kurgu': []})  # döngü kurulmadı
        with self.assertRaises(ValueError):
            meczup_planner.parse('{"odalar": []}')
        # Okunamayan plan sıradaki modele geçer.
        result = meczup_planner.plan({'x': 1}, [PRO, HYDROGEN],
                                     lambda m, p: 'düz metin' if m == PRO else json.dumps(EPISODE_PLAN))
        self.assertEqual((result['model_label'], result['note']),
                         ('Hydrogen', "Pro'ya ulaşılamadı (plan okunamadı) · plan ücretsiz Hydrogen ile kuruldu"))
        # Ağ yoksa diğer modeller boşuna beklenmez.
        tried = []

        def offline(model, prompt):
            tried.append(model)
            raise RuntimeError("Gemini'ye ulaşılamadı (ağ bağlantısı yok ya da kesildi).")
        with self.assertRaises(meczup_planner.PlanUnavailable) as caught:
            meczup_planner.plan({}, [PRO, NEON, HYDROGEN], offline)
        self.assertEqual(tried, [PRO])
        self.assertIn('ağ bağlantısı yok', caught.exception.note)

    def test_work_models_follow_the_catalog_chain_without_advisors(self):
        with patch.object(atolye, 'API_KEY', 'ucretsiz'), patch.object(atolye, 'API_KEY_PAID', ''), \
                patch.object(atolye, 'GEMINI_CATALOG', [PRO, NEON, HYDROGEN, 'gemini-3-carbon', 'gemini-3-argon',
                                                         'gemini-3.8-flash']):
            models = atolye.meczup_work_models()
            self.assertEqual(models[:3], [PRO, NEON, HYDROGEN])
            self.assertFalse(any('carbon' in m or 'argon' in m for m in models), models)
            self.assertEqual(atolye.meczup_work_models('gemini-3-carbon')[0], 'gemini-3-carbon')  # yalnız elle
            with self.assertRaisesRegex(RuntimeError, 'ücretli anahtar yok'):
                atolye.meczup_work_ask('deneme')(PRO, 'x')
        with patch.object(atolye, 'API_KEY', ''), patch.object(atolye, 'API_KEY_PAID', ''):
            self.assertEqual(atolye.meczup_work_models(), [])  # yerel kip: kural planı

    def test_final_read_uses_the_next_model_when_pro_is_unreachable(self):
        self.answers[PRO] = json.dumps(EPISODE_PLAN, ensure_ascii=False)
        reply = self.say("Eşik Bölüm 2'yi üret")
        self.assertEqual(_drive('m2b-read')['kind'], 'awaiting_owner_approval')
        used = []

        def call(prompt, work, subject, model=None):
            used.append(model or PRO)
            if (model or PRO) in (PRO, NEON):
                raise RuntimeError('ücretli anahtar yok')
            return 'KARAR: HAZIR\n- Şiir ve gece sahneleri tutarlı.'
        done = meczup_final_read.process(atolye.database, atolye.asset_root(), model_call=call, model=PRO,
                                         alternates=[NEON, HYDROGEN], label=meczup_planner.model_label)
        self.assertEqual((done[0]['state'], done[0]['verdict']), ('done', 'HAZIR'))
        self.assertEqual(used, [PRO, NEON, HYDROGEN])
        with atolye.database() as db:
            line = meczup_final_read.latest(db, reply['launch']['run'])['line']
        self.assertIn('Pro okuması yapılamadı (ücretli anahtar yok) · son paketi Hydrogen ile okudum.', line)


if __name__ == '__main__':
    unittest.main()
