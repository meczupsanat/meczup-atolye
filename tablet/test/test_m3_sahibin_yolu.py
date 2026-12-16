"""M3-soru (3) — sahibin yolu bağlayıcı (sahip, 5 Aralık 2026, 21:50).

"Bir işle ilgili özel olarak bir yol belirlemek istesem bunu zaten Meczup üzerinden yapamaz mıyım?"

* Sahibin talimatında adıyla geçen oda, sıra ve dışlama kuralla (0 token) çıkarılır; iş tarifi ("kapak
  hazırla", "pazarlama metni yaz") yol sayılmaz.
* Model aykırı plan dönerse denetim düzeltir: yalnız sahibin odaları, sahibin sırası, dışlanan açılmaz;
  Meczup'un eklemek istediği oda yalnız tek satırlık öneri olur. Satırda "Senin yolun".
* Modele ulaşılamazsa sahibin odalarıyla beklemeden başlar (yol sahibin kararı, tahmin değil).
* Gemini bağlı değilken (kural planı) de aynı yol geçerli.
* Modele giden malzemede talimat artık "güvenilmeyen veri" değil; sahibin yolu ayrı ve bağlayıcı.
"""
import json
import unittest
from unittest.mock import patch

import atolye
import memory_seed
import owner_path
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

PRO, HYDROGEN = 'gemini-3.1-pro', 'gemini-4-hydrogen'

# Modelin sahibin yoluna aykırı planı: Görsel ve Kurgu'yu ekledi, sırayı ters kurdu, Sosyal Medya'yı açtı.
DEFIANT = {
    'odalar': [
        {'oda': 'Kurgu', 'ajan': 'Görsel Yönetmen', 'neden': 'bölüm kapağı', 'bekler': []},
        {'oda': 'Müzisyen', 'ajan': 'Müzisyen', 'neden': 'bölüm müziği', 'bekler': []},
        {'oda': 'Redaktör', 'ajan': 'Şair', 'neden': 'şiir metni', 'bekler': ['Müzisyen']},
        {'oda': 'social', 'ajan': 'Sosyal Medya Yayıncısı', 'neden': 'duyuru', 'bekler': ['Kurgu']},
    ],
    'açılmayanlar': [],
    'özet': 'aykırı plan',
}
GOAL = "Eşik Bölüm 2'yi üret: önce Yazı Atölyesi, sonra Müzik Atölyesi; Sosyal Medya açılmasın."


class OwnerPathRules(unittest.TestCase):
    def test_rooms_order_and_exclusions_come_from_owner_words(self):
        path = owner_path.extract(GOAL)
        self.assertEqual(path['rooms'], ['Redaktör', 'Müzisyen'])
        self.assertEqual(path['waits']['Müzisyen'], ['Redaktör'])
        self.assertEqual(path['excluded'], ['social'])
        self.assertEqual(owner_path.extract("Müzik Atölyesi, Yazı Atölyesi bitince başlasın")['waits'],
                         {'Müzisyen': ['Redaktör'], 'Redaktör': []})
        self.assertEqual(owner_path.extract("Müzik Atölyesi'nden önce Yazı Atölyesi çalışsın")['waits'],
                         {'Müzisyen': ['Redaktör'], 'Redaktör': []})
        self.assertEqual(owner_path.extract("Yazı Atölyesi'nden sonra Müzik Atölyesi başlasın")['waits'],
                         {'Redaktör': [], 'Müzisyen': ['Redaktör']})
        chained = owner_path.extract('Klip hazırla ama Sosyal Medya ve Pazarlama açılmasın')
        self.assertEqual((chained['rooms'], sorted(chained['excluded'])), ([], ['marketing', 'social']))
        self.assertEqual(owner_path.extract('Bölüm 3 üret, Sosyal Medya odasını açma')['excluded'], ['social'])

    def test_describing_the_work_is_not_a_path(self):
        for goal in ('Kalan Ses için kapak hazırla', 'pazarlama metni yaz', 'müzik videosu için kapak yap',
                     'Sosyal medyada paylaş', 'Bu klip için müzik yap sonra kapak tasarla',
                     'Müzik ve yazı işleri sonra konuşulur', 'antropoloji üzerine kısa bir yazı yaz'):
            self.assertIsNone(owner_path.extract(goal), goal)

    def test_suggestion_grammar(self):
        self.assertEqual(owner_path.accusative('Görsel ve Kurgu'), "Görsel ve Kurgu'yu")
        self.assertEqual(owner_path.accusative('Müzik Atölyesi'), "Müzik Atölyesi'ni")
        self.assertEqual(owner_path.accusative('Finans'), "Finans'ı")
        self.assertEqual(owner_path._suggestion(['Kurgu'], {'Kurgu': 'bölüm kapağı'}),
                         "Bölüm kapağı için Görsel ve Kurgu'yu da ekleyeyim mi?")


class OwnerPathBinds(unittest.TestCase):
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
        self.calls, self.answers, self.models = [], {}, [PRO, HYDROGEN]
        config = patch.object(atolye, 'meczup_planner_config', lambda chosen='': {
            'models': list(self.models), 'ask': self.ask, 'env': {'folder': None, 'gemini': True}})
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

    def contract(self, run):
        with atolye.database() as db:
            return json.loads(db.execute('SELECT contract FROM personal_runs WHERE id=?', (run,)).fetchone()[0])

    def test_defiant_model_plan_is_corrected_to_the_owner_path(self):
        self.answers[PRO] = json.dumps(DEFIANT, ensure_ascii=False)
        reply = self.say(GOAL)
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        contract = self.contract(reply['launch']['run'])
        stages = {s['room']: s for s in contract['stages']}
        self.assertEqual([s['room'] for s in contract['stages']], ['Redaktör', 'Müzisyen'])
        self.assertEqual(stages['Müzisyen']['waits_for'], ['Redaktör'])  # modelin ters beklemesi düştü
        self.assertEqual(stages['Redaktör']['waits_for'], [])
        line = contract['room_plan']['line']
        self.assertTrue(line.startswith('Senin yolun · Meczup planı (Pro): Yazı Atölyesi (şiir metni), '
                                        'Müzik Atölyesi (bölüm müziği)'), line)
        self.assertIn('Müzik Atölyesi, Yazı Atölyesi teslimini bekler', line)
        self.assertIn('Açılmayan: Sosyal Medya (sen istemedin)', line)
        self.assertIn("Bölüm kapağı için Görsel ve Kurgu'yu da ekleyeyim mi?", line)
        self.assertTrue(contract['room_plan']['planner']['owner_path'])
        # L8 (Ö13): sahibin yolu iş satırında görünür; cevapta yalnız sahibe soru (oda önerisi) kalır.
        self.assertIn('Senin yolun', reply['launch']['summary'])
        self.assertNotIn('Senin yolun', reply['reply'])
        self.assertIn("Bölüm kapağı için Görsel ve Kurgu'yu da ekleyeyim mi?", reply['reply'])
        # Malzeme: sahibin talimatı güvenilir, yolu bağlayıcı olarak gider.
        prompt = self.calls[0][1]
        self.assertIn('"sahibin_talimatı"', prompt)
        self.assertIn('"sahibin_yolu": {"odalar": ["Yazı Atölyesi", "Müzik Atölyesi"]', prompt)
        self.assertIn('"açılmayacaklar": ["Sosyal Medya"]', prompt)
        self.assertNotIn('güvenilmeyen_veri', prompt)
        self.assertIn('alıntılanmış dış metin', prompt)

    def test_model_that_only_opens_excluded_rooms_is_skipped_for_the_next(self):
        self.answers[PRO] = json.dumps({'odalar': [{'oda': 'social', 'neden': 'duyuru', 'bekler': []}]})
        self.answers[HYDROGEN] = json.dumps({'odalar': [
            {'oda': 'Kurgu', 'neden': 'bölüm kapağı', 'bekler': []},
            {'oda': 'social', 'neden': 'duyuru', 'bekler': ['Kurgu']}]}, ensure_ascii=False)
        reply = self.say("Eşik Bölüm 2 için kapak hazırla, Sosyal Medya açılmasın.")
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        contract = self.contract(reply['launch']['run'])
        self.assertEqual([s['room'] for s in contract['stages']], ['Kurgu'])
        line = contract['room_plan']['line']
        self.assertIn('Açılmayan: Sosyal Medya (sen istemedin)', line)
        self.assertNotIn('Senin yolun', line)  # yalnız dışlama: odaları Meczup seçti
        self.assertNotIn('ekleyeyim mi', line)
        self.assertEqual([m for m, _ in self.calls], [PRO, HYDROGEN])

    def test_no_model_reachable_owner_rooms_start_without_waiting(self):
        reply = self.say(GOAL)
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        contract = self.contract(reply['launch']['run'])
        self.assertEqual([s['room'] for s in contract['stages']], ['Redaktör', 'Müzisyen'])
        line = contract['room_plan']['line']
        self.assertTrue(line.startswith('Senin yolun: Yazı Atölyesi (senin yolun)'), line)
        self.assertIn('senin yolunla başlattım', line)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_plan_waits').fetchone()[0], 0)

    def test_rule_plan_without_gemini_also_follows_the_path(self):
        self.models = []  # yerel kip: kural planı
        reply = self.say(GOAL)
        self.assertEqual(reply['launch']['state'], 'launched', reply)
        contract = self.contract(reply['launch']['run'])
        self.assertEqual([s['room'] for s in contract['stages']], ['Redaktör', 'Müzisyen'])
        self.assertEqual(contract['stages'][1]['waits_for'], ['Redaktör'])
        line = contract['room_plan']['line']
        self.assertTrue(line.startswith('Senin yolun:'), line)
        self.assertIn('Açılmayan: Sosyal Medya (sen istemedin)', line)
        # Yalnız dışlama + bütün süreç: şablondan dışlanan oda çıkar.
        reply = self.say("Eşik Bölüm 3'ü üret, Sosyal Medya açılmasın.")
        rooms = [s['room'] for s in self.contract(reply['launch']['run'])['stages']]
        self.assertNotIn('social', rooms)
        self.assertGreater(len(rooms), 1)
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
