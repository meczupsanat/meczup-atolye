"""M18 + ajan ihtiyacını Meczup yönetir (sahip, 9 Aralık 2026).

(a) Ajanın sorusu zincirde olmayan bir odaya gidiyorsa Meczup K1 devrini kendisi yapar: oda esere açılır,
tek odalık işin denetimi Meczup'a geçer, önceki adımlar kapanmaz, katkı soran aşamaya döner; elle
"Meczup'a devret" düğmesi yok.
(b) Ajan sahipten malzeme ya da para/geri alınamaz onay isterse (İHTİYAÇ → Sahip) aşama bekler, Meczup işin
verildiği sohbete tek satır sorar + Bugün'e düşer; doğal cevap / dosya ajana gider, "hayır" varsayımla sürdürür.
(c) Meczup'un "…'yu da ekleyeyim mi?" önerisi sohbet + Bugün'de; "evet" odayı çalışan zincire ekler (önceki
adımlar kapanmaz; sahip sıra vermediyse aynı anda).
"""
import json
import pathlib
import unittest
from unittest import mock

import atelier_hierarchy
import atolye
import owner_path
import chain_voice
import meczup_ihtiyac
import owner_waiting
import test_s25c_odalar_arasi_soru as s25c
from test_s25c_odalar_arasi_soru import ASK_MUSIC, AskingModel
from test_s25b_ajanlar_ve_eszamanli import drive

WEB = pathlib.Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class K1JoinsOutsideRoom(s25c.RoomQuestions):
    def test_question_to_room_outside_chain_joins_it_without_closing_steps(self):
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(['social']), self.work))
        launched = self.launch_social()
        run = launched['run']
        self.assertEqual(launched['supervisor'], 'Sosyal Medya')
        agent = launched['stages'][0]['agents'][0]
        model = AskingModel(ask={agent: ASK_MUSIC})
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        # Katkı istemi: oda bu işte yoktu, Meczup kattı.
        answer_prompt = next(p for p in model.prompts if 'başka bir odanın sorusunu' in p[:400])
        self.assertIn('Katkını en çok 200 kelimeyle', answer_prompt)
        self.assertIn('Meczup seni bu katkı için işe kattı', answer_prompt)
        # Önceki adımlar kapanmadı: aynı aşama soru → katkı → güncelleme → denetim ile sürdü.
        roles = [o['a'].get('_agent_step', {}).get('role') or ('soru' if '_room_question' in o['a'] else 'denetim')
                 for o in self.ops(run, 0)]
        self.assertEqual(roles, ['solo', 'soru', 'question_revision', 'denetim'])
        self.assertTrue(self.ops(run, 0)[1]['a']['_room_question']['joined'])
        # K1: denetim Meczup'ta, oda esere açıldı, olaylarda tek satır.
        chain = self.rows('SELECT supervisor FROM hierarchy_chains WHERE run=?', run)[0]
        self.assertEqual(chain['supervisor'], 'Meczup')
        contract = json.loads(self.rows('SELECT contract FROM personal_runs WHERE id=?', run)[0]['contract'])
        self.assertEqual((contract['supervisor'], contract['meczup_cc']), ('Meczup', False))
        rooms = json.loads(self.rows('SELECT rooms FROM works WHERE id=?', self.work)[0]['rooms'])
        self.assertIn('Müzisyen', rooms)
        self.assertEqual(len(self.events(run, 'k1_escalation')), 1)
        self.assertIn('kendiliğinden devraldı', self.events(run, 'k1_escalation')[0])
        self.assertEqual(len(self.events(run, 'k1_join')), 1)
        card = self.chain(run)
        self.assertIn('CEVABA GÖRE GÜNCEL TESLİM', card['owner_package']['deliverables'][0]['preview_text'])

    def test_question_inside_chain_does_not_escalate(self):
        launched = self.launch('Eşik için açıklama yaz')
        run = launched['run']
        model = AskingModel(ask={'Yazar': 'SORU → Yazı Atölyesi: kendime?'})
        drive(model)
        self.assertEqual(self.events(run, 'k1_escalation'), [])
        self.assertEqual(self.events(run, 'k1_join'), [])

    def test_manual_escalate_button_is_gone(self):
        self.assertNotIn('Meczup’a Devret', (WEB / 'personal-studio.js').read_text(encoding='utf-8'))



NEED = 'İHTİYAÇ → Sahip: Seslendirme için kendi ses kaydını ekler misin?'


class NeedingModel(AskingModel):
    """İstenen ajan ilk satıra ihtiyaç yazar; cevap gelince teslimini günceller."""

    def __init__(self, need=None, **kw):
        super().__init__(**kw)
        self.need = dict(need or {})

    def __call__(self, model, prompt, work, subject, cap, maximum):
        head = prompt[:400]
        if 'Sahipten istediğin şeye' in prompt:
            with self.lock:
                self.prompts.append(prompt)
            return '## Düzeltilmiş teslim\nKAYDA GÖRE GÜNCEL TESLİM: sahibin kaydıyla seslendirme planı ve paylaşım metni.'
        out = super().__call__(model, prompt, work, subject, cap, maximum)
        agent = head.split('odasındaki ')[1].split(' ajanısın')[0] if ' ajanısın' in head else ''
        if agent in self.need and 'Odanın denetimi' not in prompt:
            return self.need.pop(agent) + '\n' + out
        return out


class OwnerNeed(s25c.RoomQuestions):
    def start(self, need=NEED):
        launched = self.launch_social()
        agent = launched['stages'][0]['agents'][0]
        model = NeedingModel(need={agent: need})
        drive(model, limit=12)
        return launched['run'], model

    def notices(self):
        return [r['answer'] for r in self.rows("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]

    def test_need_waits_asks_in_chat_and_today_then_answer_continues(self):
        run, model = self.start()
        self.assertIn('sahipten_ihtiyac', model.prompts[0])
        self.assertIn('İHTİYAÇ → Sahip', model.prompts[0])
        states = [o['state'] for o in self.ops(run, 0)]
        self.assertEqual(states, ['done', 'owner', 'pending'])  # ajan · bekleyen güncelleme · oda denetimi
        self.assertEqual(self.rows('SELECT state FROM hierarchy_chains WHERE run=?', run)[0]['state'], 'running')
        asked = self.notices()[-1]
        self.assertIn('senden şunu istiyor: Seslendirme için kendi ses kaydını ekler misin?', asked)
        self.assertNotIn('İHTİYAÇ', asked)
        with atolye.database() as db:
            items = meczup_ihtiyac.items(db)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]['need_kind'], 'need')
            self.assertTrue(any(d['key'] == 'ihtiyac:' + items[0]['id'] for d in owner_waiting.decisions(db)))
        self.assertEqual(len(self.events(run, 'owner_need')), 1)
        # Teslimden ihtiyaç satırı çıktı; aşama sahibi beklerken iş bitmez.
        self.assertNotEqual(drive(model, limit=5).get('kind'), 'awaiting_owner_approval')
        reply = meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'Kaydı ekledim, tempo 90 olsun.', 'meczup')
        self.assertIn('ilettim', reply)
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        revision = next(p for p in model.prompts if 'Sahipten istediğin şeye' in p)
        self.assertIn('Kaydı ekledim, tempo 90 olsun.', revision)
        card = self.chain(run)
        self.assertIn('KAYDA GÖRE GÜNCEL TESLİM', card['owner_package']['deliverables'][0]['preview_text'])
        with atolye.database() as db:
            self.assertEqual(meczup_ihtiyac.items(db), [])
        self.assertEqual(len(self.events(run, 'owner_need_answer')), 1)

    def test_no_means_continue_with_assumption(self):
        run, model = self.start()
        self.assertIn('varsayımıyla', meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'Hayır, gerek yok.', 'meczup'))
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        self.assertFalse(any('Sahipten istediğin şeye' in p for p in model.prompts))
        self.assertEqual([o['state'] for o in self.ops(run, 0)], ['done', 'done'])

    def test_reply_only_when_question_is_the_latest_turn(self):
        run, model = self.start()
        with atolye.database() as db:
            chain_voice.post(db, 'baska:haber', 'Başka bir haber.')
        self.assertIsNone(meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'Kaydı ekledim.', 'meczup'))
        self.assertIsNone(meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'Hangi kayıt?', 'meczup'))
        # Bugün'den cevap aynı yolu kullanır.
        with atolye.database() as db:
            need = meczup_ihtiyac.items(db)[0]
        result = self.fx.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': need['id'], 'decision': 'answer',
                                                       'answer': 'Kayıt eserde: kayit.m4a'})
        self.assertIn('ilettim', result['message'])
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')

    def test_file_attached_in_chat_answers_material_need(self):
        run, model = self.start()
        reply = meczup_ihtiyac.answer_file(atolye.database, atolye.asset_root(), self.work, ['kayit.m4a'])
        self.assertIn('ilettim', reply)
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        revision = next(p for p in model.prompts if 'Sahipten istediğin şeye' in p)
        self.assertIn('Sahip dosya ekledi: kayit.m4a', revision)

    def test_one_need_per_stage(self):
        launched = self.launch('Eşik için açıklama yaz')
        model = NeedingModel(need={'Yazar': NEED, 'Editör': 'İHTİYAÇ → Sahip: Bütçe onayı verir misin?'})
        drive(model, limit=12)
        meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'Kaydı ekledim.', 'meczup')
        self.assertEqual(drive(model)['kind'], 'awaiting_owner_approval')
        self.assertEqual(len(self.events(launched['run'], 'owner_need')), 1)
        self.assertEqual(len(self.events(launched['run'], 'owner_need_skipped')), 1)

    def test_parse(self):
        self.assertEqual(meczup_ihtiyac.parse('**İHTİYAÇ → Sahip: Kayıt lazım**\nmetin')['text'], 'Kayıt lazım')
        self.assertEqual(meczup_ihtiyac.parse('ihtiyac: Onay ver')['rest'], '')
        self.assertIsNone(meczup_ihtiyac.parse('Taslak\nİHTİYAÇ → Sahip: ikinci satır'))



OFFER = "Kapak için Görsel ve Kurgu'yu da ekleyeyim mi?"


class RoomOffer(s25c.RoomQuestions):
    def launch_with_offer(self, goal='Eşik için açıklama yaz'):
        plan = {'rooms': ['Redaktör'], 'waits': {'Redaktör': []}, 'agents': {}, 'reasons': {'Redaktör': 'açıklama'},
                'notes': {}, 'tiers': {}, 'skipped': [], 'suggestion': OFFER, 'suggest_rooms': ['Kurgu'],
                'model': 'gemini-3.8-flash', 'model_label': 'Meczup', 'owner_path': True, 'owner_rooms': True}
        with mock.patch.object(atelier_hierarchy, '_meczup_model_plan', return_value=(plan, None)):
            return atelier_hierarchy.launch_chain(atolye.database, atolye.asset_root(),
                                                  {'goal': goal, 'route': 'meczup', 'work': self.work},
                                                  api_key='test-key', default_gemini_model='gemini-3.8-flash',
                                                  planner={'models': ['gemini-3.8-flash']})

    def test_enforce_keeps_the_dropped_room_as_structured_offer(self):
        path = owner_path.extract('Eşik için yalnız Yazı Atölyesi açıklama yazsın')
        result = owner_path.enforce({'rooms': ['Redaktör', 'Kurgu'], 'waits': {}, 'reasons': {'Kurgu': 'kapak'}},
                                    path)
        self.assertEqual(result['suggest_rooms'], ['Kurgu'])
        self.assertIn('ekleyeyim mi?', result['suggestion'])

    def test_yes_adds_room_to_running_chain_and_today_shows_offer(self):
        launched = self.launch_with_offer()
        run = launched['run']
        self.assertIn(OFFER, launched['room_plan']['line'])
        with atolye.database() as db:
            items = meczup_ihtiyac.items(db)
            self.assertEqual([(i['need_kind'], i['apply_label']) for i in items], [('room_offer', 'Ekle')])
            # Sohbetten başlamayan iş: öneri Meczup sohbetine de tek satır düşer.
            import memory_layers
            self.assertEqual(meczup_ihtiyac.post_offers(db, now=memory_layers.now() + memory_layers.timedelta(minutes=1)), 1)
        self.assertIn(OFFER, self.rows("SELECT answer FROM meczup_conversation WHERE mode='bildirim' "
                                       "ORDER BY created DESC LIMIT 1")[0]['answer'])
        reply = meczup_ihtiyac.reply(atolye.database, atolye.asset_root(), 'evet', 'meczup',
                                     add_room=lambda need: meczup_ihtiyac.add_room(
                                         atolye.database, atolye.asset_root(), need, api_key='test-key',
                                         default_gemini_model='gemini-3.8-flash'))
        self.assertEqual(reply, "Tamam, Görsel ve Kurgu'yu da ekledim; ötekilerle aynı anda çalışıyor.")
        steps_ = self.rows('SELECT s.position,s.room,s.status FROM autonomous_goal_steps s JOIN personal_runs r '
                           'ON r.goal=s.goal WHERE r.id=? ORDER BY s.position', run)
        self.assertEqual([s['room'] for s in steps_], ['Redaktör', 'Kurgu'])
        self.assertEqual(steps_[0]['status'], 'assigned')  # önceki adım kapanmadı
        self.assertEqual(self.ops(run, 1)[0]['a']['_agent_step']['role'], 'draft')
        self.assertEqual(drive(s25c.AskingModel())['kind'], 'awaiting_owner_approval')
        self.assertEqual(len(self.chain(run)['owner_package']['deliverables']), 2)
        self.assertEqual(len(self.events(run, 'room_added')), 1)
        with atolye.database() as db:
            self.assertEqual(meczup_ihtiyac.items(db), [])

    def test_no_keeps_chain_and_owner_order_makes_room_wait(self):
        launched = self.launch_with_offer('Eşik için önce Yazı Atölyesi açıklama yazsın, sonra Sosyal Medya paylaşsın')
        with atolye.database() as db:
            offer = meczup_ihtiyac.items(db)[0]['id']
        self.assertEqual(meczup_ihtiyac.decline(atolye.database, offer), 'Tamam, eklemiyorum.')
        launched = self.launch_with_offer('Eşik için önce Yazı Atölyesi açıklama yazsın, sonra Sosyal Medya paylaşsın')
        with atolye.database() as db:
            offer = meczup_ihtiyac.items(db)[0]['id']
        result = self.fx.api('/api/hiyerarsi-islem', {'action': 'need_reply', 'id': offer, 'decision': 'add'})
        self.assertIn('Yazı Atölyesi bitince başlıyor', result['message'])


# S25-c testleri kendi dosyasında koşar; burada yalnız M18 testleri.
for _cls in (K1JoinsOutsideRoom, OwnerNeed, RoomOffer):
    for _name in [n for n in dir(s25c.RoomQuestions) if n.startswith('test_')]:
        if _name not in _cls.__dict__:
            setattr(_cls, _name, None)
del _cls


if __name__ == '__main__':
    unittest.main()
