"""M15 (sahip, 5 Aralık 2026 16:01): sahibi bekleyen her şey sohbete bağlı kalmasın.

* "İş olarak başlatayım mı?" ve "Hangi eser için?" Bugün'de "Onay bekliyor" altında ve telefonda Onay'da da
  görünür; hangi yerden cevaplanırsa öteki kapanır (aynı kayıt).
* "Plan bekliyor" Bugün'de "Kuyrukta ve yürüyen" altında (karar istemez) + Geri al.
* Duran iş (kendiliğinden yeniden denenmeyecek) telefonun Onay listesinde; kendiliğinden denenecek olan değil.
* Bildirim: karar bekleyen yeni şey + sahip bakmıyorsa bir kez; bakarken görülen sonradan bildirilmez;
  bekleyen kalmayınca bildirim kalkar.
"""
import json
import unittest
from datetime import datetime, timedelta, timezone

import android_atolye
import atolye
import meczup_planner
import owner_waiting
import stopped_runs
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

ASK = 'Eşik için kısa bir tanıtım metni yazabilir misin?'


class OwnerWaitingTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        owner_waiting._presence['phone'] = 0.0
        self.addCleanup(owner_waiting._presence.__setitem__, 'phone', 0.0)

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier()})

    def launch_line(self, turn):
        return next(t for t in self.fx.api('/api/meczup-sohbet')['turns'] if t['id'] == turn)['launch']

    def today(self):
        with atolye.database() as db:
            return atolye.today_queue(db, '', False)['items']

    def notice(self, visible=False):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            return owner_waiting.notice(db, visible=visible)

    def test_chat_question_is_in_today_and_phone_and_answering_there_closes_the_chat_line(self):
        asked = self.say(ASK)
        self.assertEqual(asked['launch']['state'], 'offered')
        turn = asked['id']
        row = next(i for i in self.today() if i['kind'] == 'chat_offer')
        self.assertEqual((row['id'], row['lane'], row['status'], row['detail'], row['work']),
                         (turn, 'approval', 'İş olarak başlatayım mı?', 'Meczup sohbeti', self.fx.work))
        self.assertEqual(row['title'], ASK)
        self.assertNotRegex(row['when'], r'\d{4}-\d{2}-\d{2}T')  # Türkiye saati, insan diliyle
        phone = self.fx.api('/api/telefon-ozet')
        self.assertEqual([q['id'] for q in phone['owner_questions']], [turn])
        self.assertGreaterEqual(phone['status']['pending_total'], 1)
        self.assertIn('soru:' + turn, phone['decision_keys'])
        # Bugün'den / telefondan "Başlat" → sohbet satırı "İş başladı", soru Onay'dan kalkar.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': turn, 'work': row['work']})
        self.assertEqual(self.launch_line(turn)['state'], 'launched')
        self.assertFalse([i for i in self.today() if i['kind'] == 'chat_offer'])
        self.assertEqual(self.fx.api('/api/telefon-ozet')['owner_questions'], [])

    def test_stay_as_chat_from_today_and_yes_in_chat_both_close_the_other_side(self):
        first = self.say(ASK)['id']
        self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_dismiss', 'turn': first})
        self.assertEqual(self.launch_line(first)['label'], 'Sohbet olarak kaldı')
        self.assertFalse([i for i in self.today() if i['kind'] == 'chat_offer'])
        second = self.say(ASK)['id']
        self.assertTrue([i for i in self.today() if i['kind'] == 'chat_offer' and i['id'] == second])
        self.say('evet')
        self.assertEqual(self.launch_line(second)['state'], 'accepted')
        self.assertFalse([i for i in self.today() if i['kind'] == 'chat_offer'])

    def test_unclear_work_asks_which_work_in_today_too(self):
        other = self.fx.api('/api/eser', {'title': 'Ses ve Yankı', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            atolye.meczup_routing.set_context(db, 'free', '')
        turn = self.say('kısa bir tanıtım metni yaz')['id']
        row = next(i for i in self.today() if i['kind'] == 'chat_offer')
        self.assertEqual(row['id'], turn)
        self.assertEqual(row['work'], '')
        self.assertEqual({w['id'] for w in row['choice']['works']}, {self.fx.work, other})
        phone = self.fx.api('/api/telefon-ozet')['owner_questions'][0]
        self.assertEqual(phone['question'], 'Hangi eser için başlatayım?')
        # Eser seçimiyle başlatılır; seçilen esere bağlanır.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': turn, 'work': other})
        line = self.launch_line(turn)
        self.assertEqual((line['state'], line['work']), ('launched', other))

    def test_old_questions_stay_in_chat_only(self):
        turn = self.say(ASK)['id']
        old = (datetime.now(timezone.utc) - timedelta(days=owner_waiting.OFFER_DAYS + 1)).isoformat()
        with atolye.database() as db:
            db.execute('UPDATE meczup_chat_launches SET created=? WHERE turn=?', (old, turn))
        self.assertFalse([i for i in self.today() if i['kind'] == 'chat_offer'])
        self.assertEqual(self.launch_line(turn)['state'], 'offered')

    def test_plan_wait_is_shown_in_today_and_can_be_cancelled_there(self):
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            wait = meczup_planner.hold(db, {'goal': 'Eşik Bölüm 3’ü üret', 'route': 'meczup'},
                                       'Pro’ya ulaşılamadı', work=self.fx.work)
        row = next(i for i in self.today() if i['kind'] == 'plan_wait')
        self.assertEqual((row['id'], row['lane'], row['status'], row['title']),
                         (wait, 'running', 'Plan bekliyor', 'Eşik Bölüm 3’ü üret'))
        self.assertIn('modele ulaşınca kendim başlatacağım', row['detail'])
        out = self.fx.api('/api/hiyerarsi-islem', {'action': 'plan_wait_cancel', 'id': wait})
        self.assertIn('iptal edildi', out['message'])
        self.assertFalse([i for i in self.today() if i['kind'] == 'plan_wait'])
        self.assertIn('plan_wait_cancel', atolye.PHONE_CHAT_ACTIONS['/api/hiyerarsi-islem'])

    def stop(self, error):
        launched = self.say('antropoloji üzerine kısa bir yazı yaz')['launch']['run']
        with atolye.database() as db:
            db.execute("UPDATE personal_runs SET state='blocked',error=? WHERE id=?", (error, launched))
            db.execute("UPDATE personal_tool_operations SET state='blocked' WHERE run=?", (launched,))
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            stopped_runs.cycle(db)
        return launched

    def test_stopped_work_needing_owner_is_a_phone_decision_but_auto_retry_is_not(self):
        # M26: ücretsiz katmanda zaman aşımı da kendiliğinden denenir; sahibe kalan, denemeyle düzelmeyen neden.
        run = self.stop('Gemini HTTP 403. Anahtarın bu modele izni yok.')
        phone = self.fx.api('/api/telefon-ozet')
        self.assertEqual([s['id'] for s in phone['stopped_decisions']], [run])
        self.assertIn('izni yok', phone['stopped_decisions'][0]['reason'])
        self.assertIn('durdu:' + run, phone['decision_keys'])
        self.fx.api('/api/hiyerarsi-islem', {'action': 'chain_undo', 'run': run})
        self.assertEqual(self.fx.api('/api/telefon-ozet')['stopped_decisions'], [])

    def test_quota_stop_retried_by_itself_is_not_a_decision(self):
        self.stop('Gemini HTTP 429. Ücretsiz kota ya da hız sınırı doldu.')
        self.assertEqual(self.fx.api('/api/telefon-ozet')['stopped_decisions'], [])
        self.stop('Gemini 90 saniye içinde cevap vermedi.')  # M26: ücretsiz katmanda bu da kendiliğinden
        self.assertEqual(self.fx.api('/api/telefon-ozet')['stopped_decisions'], [])

    def test_notification_once_when_away_never_while_looking_and_cleared_when_done(self):
        self.assertEqual(self.notice(), {'show': False, 'clear': True, 'count': 0})
        turn = self.say(ASK)['id']
        out = self.notice()
        self.assertTrue(out['show'])
        self.assertEqual((out['count'], out['key']), (1, 'soru:' + turn))
        self.assertEqual(out['title'], 'Kararını bekleyen bir şey var')
        self.assertIn('Meczup sohbeti: İş olarak başlatayım mı? Eşik için', out['text'])
        self.assertFalse(self.notice()['show'])  # aynı şey ikinci kez bildirilmez
        # Sahip bakarken sorulan: görüldü sayılır, sonradan bildirilmez.
        second = self.say('Eşik için kısa bir özet yazabilir misin?')['id']
        self.assertEqual(self.notice(visible=True)['show'], False)
        self.assertFalse(self.notice()['show'])
        # Telefonda sayfa açıkken de bildirim yok.
        self.fx.api('/api/telefon-ozet')
        third = self.say('Eşik için bir paylaşım metni yazabilir misin?')['id']
        self.assertFalse(self.notice()['show'])
        owner_waiting._presence['phone'] = 0.0
        self.assertFalse(self.notice()['show'])
        # Hepsi cevaplanınca bildirim kalkar.
        for t in (turn, second, third):
            self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_dismiss', 'turn': t})
        self.assertEqual(self.notice(), {'show': False, 'clear': True, 'count': 0})
        # Aynı anahtar yeniden doğarsa (yeni soru) yeniden bildirilir.
        fourth = self.say(ASK)['id']
        self.assertEqual(self.notice()['key'], 'soru:' + fourth)

    def test_information_is_not_a_notification(self):
        self.say('antropoloji üzerine kısa bir yazı yaz')  # iş başladı: haber, karar değil
        self.assertEqual(self.notice()['count'], 0)

    def test_light_count_endpoint_and_android_bridge(self):
        self.say(ASK)
        self.assertIn('/api/sahip-bekleyen', atolye.PHONE_UNIFIED_READ)
        data = self.fx.api('/api/sahip-bekleyen')
        self.assertEqual(data['count'], 1)
        self.assertTrue(data['first'].startswith('Meczup sohbeti: İş olarak başlatayım mı?'))
        self.assertEqual(owner_waiting._presence['phone'], 0.0)  # gizliyken yoklama "bakıyor" sayılmaz
        # Android köprüsü: sunucu bu işlemde çalışmıyorsa sessiz boş cevap.
        self.assertEqual(json.loads(android_atolye.owner_notice(False))['show'], False)


if __name__ == '__main__':
    unittest.main()
