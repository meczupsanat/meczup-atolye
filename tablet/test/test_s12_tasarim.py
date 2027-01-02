"""S12 tasarım: Meczup niyeti anlar (geri alınabilir), canlı durum, günlük özet, eser kartları, QR."""
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import atolye
import desk_overview
import meczup_intent
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


WORKS = [{'id': 'a', 'title': 'Eşik'}, {'id': 'b', 'title': 'Tecrit'}]


class IntentTests(unittest.TestCase):
    def kind(self, text, works=WORKS, focus=''):
        return meczup_intent.classify(text, works, focus)['kind']

    def test_only_second_person_imperative_starts_work(self):
        for text in ('Eşik için klip girişi hazırla', 'Tecrit için kapak hazırlayın',
                     'Eşik videosunu kurgulayın', 'Eşik bölüm 2 için altyazıları çıkar lütfen',
                     'Eşik için bir metin yaz.', 'Eşik için şunu yap',
                     'Eşik için klip girişi hazırla. Sade olsun.', 'Eşik metnini Redaktör yazsın'):  # sonuncusu: ajana söylenen emir (ADR-038)
            self.assertEqual(self.kind(text), 'instruction', text)
        self.assertEqual(meczup_intent.classify('Tecrit için kapak hazırlayın', WORKS)['work'], 'b')

    def test_hortative_third_person_polite_and_suggestions_are_asked_not_started(self):
        # Sıkılaştırılmış kural (3 Aralık): bunlar iş başlatmaz, Meczup "İş olarak başlatayım mı?" diye sorar.
        for text in ('Tecrit için kapak hazırlayalım', 'Eşik için kapak tasarlayalım', 'Eşik metnini biri yazsın',
                     'Bir şarkı yazabilir misin?', 'Eşik için kapak hazırlar mısın', 'Eşik için yeni kapak lazım',
                     'Eşik için bunu yazmak gerek', 'Eşik için şöyle yapsak iyi olur', 'Eşik kapağı böyle güzel olur',
                     'Eşik için klip girişi hazırla. Ne dersin?'):
            self.assertEqual(self.kind(text), 'ask', text)

    def test_chat_never_starts_work(self):
        for text in ('Merhaba', 'Bu yaz çok sıcak', 'Eşik nasıl gidiyor?', 'Bunu hazırlasak mı?',
                     'Bugün ne yapalım?', 'Bence Eşik güzel oldu, tebrikler.', 'Eşik kapağını hazırlama',
                     'böyle güzel olur', 'Eşik için ne yapsak iyi olur?'):
            self.assertEqual(self.kind(text), 'chat', text)

    def test_unknown_work_and_ask_first_setting(self):
        # Yol haritası 8: eser belirsizse sorulmaz; iş yeni esere başlar, adını Atölye verir.
        unknown = meczup_intent.classify('klip girişi hazırla', WORKS)
        self.assertEqual((unknown['kind'], unknown['work'], unknown['work_why']),
                         ('instruction', '', meczup_intent.meczup_routing.NAMED_WHY))
        # Odaklanılan eser ya da tek eser varsa sorulmaz.
        self.assertEqual(self.kind('klip girişi hazırla', WORKS, focus='a'), 'instruction')
        self.assertEqual(self.kind('klip girişi hazırla', WORKS[:1]), 'instruction')
        # "Emir kipinde de önce sor" açıkken hiçbir şey kendiliğinden başlamaz.
        careful = meczup_intent.classify('Eşik için klip girişi hazırla', WORKS, ask_first=True)
        self.assertEqual((careful['kind'], careful['work']), ('ask', 'a'))

    def test_affirmation_only_short_yes(self):
        for text in ('evet', 'Evet.', 'evet başlat', 'başlat', 'olur', 'evet lütfen'):
            self.assertEqual(meczup_intent.affirmation(text, WORKS), {'work': ''}, text)
        self.assertEqual(meczup_intent.affirmation('evet, Tecrit', WORKS), {'work': 'b'})
        self.assertEqual(meczup_intent.affirmation('tamam', WORKS), {'work': '', 'son': True})  # ADR-074: yalnız en son soruya
        for text in ('evet ama önce konuşalım', 'evet, şunu da ekleyelim', 'Eşik için klip hazırla'):
            self.assertIsNone(meczup_intent.affirmation(text, WORKS), text)


class ChatLaunchTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def say(self, message, **extra):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': atolye.studio.identifier(), **extra})

    def runs(self):
        with atolye.database() as db:
            return db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0]

    def test_instruction_launches_and_one_tap_undo_and_relaunch(self):
        before = self.runs()
        reply = self.say('Eşik için klip girişi hazırla')
        self.assertEqual(reply['launch']['state'], 'launched')
        self.assertIn('işi başlattım', reply['reply'])
        self.assertEqual(self.runs(), before + 1)
        listed = self.fx.api('/api/meczup-sohbet')
        self.assertEqual(listed['turns'][-1]['launch']['state'], 'launched')
        run = reply['launch']['run']
        undone = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_undo', 'turn': reply['id']})
        self.assertEqual(undone['state'], 'undone')
        with atolye.database() as db:
            goal = db.execute('SELECT g.state FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal '
                              'WHERE r.id=?', (run,)).fetchone()[0]
            chain = db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (run,)).fetchone()[0]
            jobs = {r[0] for r in db.execute(
                'SELECT j.state FROM company_jobs j JOIN autonomous_goal_steps s ON s.job=j.id '
                'JOIN personal_runs r ON r.goal=s.goal WHERE r.id=?', (run,))}
        self.assertEqual((goal, chain), ('cancelled', 'cancelled'))
        self.assertTrue(jobs <= {'Geri alındı', 'Onay bekliyor', 'Onaylandı'}, jobs)
        # Geri alınan iş üst çubukta artık çalışıyor sayılmaz.
        with atolye.database() as db:
            self.assertEqual(desk_overview.live_status(db)['jobs'], 0)
        again = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': reply['id']})
        self.assertEqual(again['state'], 'launched')
        self.assertNotEqual(again['run'], run)
        with self.assertRaises(Exception):
            self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': reply['id']})

    def test_chat_and_questions_never_start_work(self):
        before = self.runs()
        reply = self.say('Merhaba, nasılsın?')
        self.assertNotIn('launch', reply)
        self.assertEqual(self.runs(), before)
        # Eski istemciler (auto_intent yok) için davranış aynı: görev açılmaz.
        legacy = self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': 'Eşik için klip girişi hazırla',
                                                    'include_shared': False, 'include_plan_status': False,
                                                    'request_id': atolye.studio.identifier()})
        self.assertNotIn('launch', legacy)
        self.assertEqual(self.runs(), before)

    def test_suggestion_is_offered_and_yes_starts_it_silence_does_nothing(self):
        before = self.runs()
        offered = self.say('Eşik için klip girişi hazırlayalım')
        self.assertEqual(offered['launch']['state'], 'offered')
        self.assertEqual(self.runs(), before)
        # Cevap yok: sonraki iki konuşmadan sonra "evet" artık eski soruya bağlanmaz.
        yes = self.say('evet')
        self.assertEqual(yes['launch']['state'], 'launched')
        self.assertEqual(yes['launch']['intent'], 'confirm')
        self.assertEqual(self.runs(), before + 1)
        listed = {t['id']: t.get('launch') for t in self.fx.api('/api/meczup-sohbet')['turns']}
        self.assertEqual(listed[offered['id']]['state'], 'accepted')
        self.say('Eşik metnini biri yazsın')
        self.say('Merhaba, nasılsın?')
        self.say('Bugün hava güzel.')
        late = self.say('evet')
        self.assertNotIn('launch', late)
        self.assertEqual(self.runs(), before + 1)

    def test_ask_first_setting_and_misread_suggestion(self):
        self.assertEqual(self.fx.api('/api/meczup-sohbet')['intent_state'], {'ask_first': False, 'suggestion': None})
        for index in range(3):
            reply = self.say(f'Eşik için klip girişi hazırla {index + 1}. kez'.replace(' 1. kez', '')
                             if index == 0 else f'Eşik için {index + 1}. klip girişini hazırla')
            self.assertEqual(reply['launch']['state'], 'launched', reply)
            undone = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_undo', 'turn': reply['id']})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_intent_misreads').fetchone()[0], 3)
        self.assertIn('Emir kipinde de önce sor', undone['intent_state']['suggestion']['text'])
        dismissed = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_suggestion_dismiss'})
        self.assertIsNone(dismissed['suggestion'])
        state = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_ask_first', 'enabled': True})
        self.assertEqual(state['ask_first'], True)
        before = self.runs()
        careful = self.say('Eşik için klip girişi hazırla')
        self.assertEqual(careful['launch']['state'], 'offered')
        self.assertIn('önce soruyorum', careful['reply'])
        self.assertEqual(self.runs(), before)
        started = self.say('evet')
        self.assertEqual(started['launch']['state'], 'launched')
        self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_ask_first', 'enabled': False})
        self.assertEqual(self.fx.api('/api/meczup-sohbet')['intent_state']['ask_first'], False)

    def test_unclear_work_starts_under_a_name_atolye_gives_and_owner_can_rename(self):
        # Yol haritası 8 (sahibin kararı, 14 Aralık): eser belirsizse iş başlar, adını Atölye verir,
        # sahibe adı ve nerede göreceği söylenir; ad sözle değişir (ADR-067).
        tecrit = self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu', 'Tasarı']})['id']
        before = self.runs()
        named = self.say('klip girişi hazırla')  # iki eser var, hangisi belli değil
        line = named['launch']
        self.assertEqual(line['state'], 'launched')
        self.assertNotIn(line['work'], {tecrit, self.fx.work})
        self.assertIn('Bu işe “Klip girişi” adını verdim; Eserler penceresinde görebilirsin.', named['reply'])
        self.assertEqual(self.runs(), before + 1)
        renamed = self.say('Klip girişi eserinin adını “Eşik giriş klibi” yap')  # ADR-067
        self.assertIn('artık “Eşik giriş klibi”', renamed['reply'])
        self.assertEqual(self.runs(), before + 1)
        with atolye.database() as db:
            row = db.execute('SELECT title,kind FROM works WHERE id=?', (line['work'],)).fetchone()
            self.assertEqual(tuple(row), ('Eşik giriş klibi', 'Video'))

    def test_name_atolye_gives_does_not_hide_the_room_signal(self):
        # Atölye'nin talimattan verdiği ad ("Kapak") ad sayılıp silinmez; oda yine işten seçilir.
        self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu', 'Tasarı']})
        said = self.say('kapak hazırla')
        self.assertIn('Bu işe “Kapak” adını verdim', said['reply'])
        self.assertEqual(said['launch']['summary'], ('Seçilen odalar: Görsel ve Kurgu (kapak)'))

    def test_ambiguous_request_is_offered_then_dismissed_or_started(self):
        self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu', 'Tasarı']})
        before = self.runs()
        offered = self.say('klip girişi hazırlar mısın')  # rica: sorulur
        self.assertEqual(offered['launch']['state'], 'offered')
        self.assertEqual(self.runs(), before)
        polite = self.say('Bir şarkı yazabilir misin?')
        self.assertEqual(polite['launch']['state'], 'offered')
        kept = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_dismiss', 'turn': polite['id']})
        self.assertEqual(kept['state'], 'dismissed')
        with atolye.database() as db:
            work = db.execute("SELECT id FROM works WHERE title='Tecrit'").fetchone()[0]
        started = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': offered['id'], 'work': work})
        self.assertEqual((started['state'], started['work']), ('launched', work))
        self.assertEqual(self.runs(), before + 1)


class MessageToInstructionTests(unittest.TestCase):
    """Mesajdan talimata: Talimata çevir, Derle, çift iş önleme ve tek Geri al."""

    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def say(self, message):
        reply = self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                   'include_plan_status': False, 'auto_intent': True,
                                                   'request_id': atolye.studio.identifier()})
        return {**reply, 'message': message}

    def act(self, action, **data):
        return self.fx.api('/api/hiyerarsi-islem', {'action': action, **data})

    def run_states(self):
        with atolye.database() as db:
            return {r[0]: r[1] for r in db.execute('SELECT id,state FROM personal_runs')}

    def test_single_message_converts_in_one_tap_and_undo_counts_as_misread(self):
        turn = self.say('Görsel ekip için gece sahnesi düşünüyorum.')
        self.assertNotIn('launch', turn)
        before = len(self.run_states())
        done = self.act('chat_convert', conversation='meczup',
                        items=[{'turn': turn['id'], 'side': 'message', 'text': turn['message']}])
        self.assertEqual((done['state'], done['intent'], done['replaced']), ('launched', 'convert', 0))
        self.assertIn('İş başladı', done['message'])
        self.assertEqual(len(self.run_states()), before + 1)
        listed = {t['id']: t.get('launch') for t in self.fx.api('/api/meczup-sohbet')['turns']}
        self.assertEqual(listed[turn['id']]['intent'], 'convert')
        undone = self.act('chat_undo', turn=turn['id'])
        self.assertEqual(undone['state'], 'undone')
        self.assertEqual(self.run_states()[done['run']], 'cancelled')
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT intent FROM meczup_intent_misreads").fetchone()[0], 'convert')
        # Uydurma metin kabul edilmez.
        with self.assertRaises(Exception):
            self.act('chat_convert', conversation='meczup',
                     items=[{'turn': turn['id'], 'side': 'message', 'text': 'kayıtta olmayan cümle'}])

    def test_converting_a_message_that_already_started_work_replaces_it_and_one_undo_restores(self):
        auto = self.say('Eşik için klip girişi hazırla')
        old_run = auto['launch']['run']
        compiled = self.act('chat_compile', conversation='meczup',
                            items=[{'turn': auto['id'], 'side': 'message', 'text': auto['message']}])
        self.assertIn('onun yerine geçer', compiled['note'])
        self.assertEqual(compiled['draft'], 'Eşik için klip girişi hazırla')
        self.assertIn('Model bağlı değil', compiled['method'])
        done = self.act('chat_convert', conversation='meczup', text='Eşik için kısa ve sade bir klip girişi hazırla',
                        items=[{'turn': auto['id'], 'side': 'message', 'text': auto['message']}])
        self.assertEqual((done['intent'], done['replaced']), ('convert', 1))
        self.assertIn('yerine bu geçti', done['message'])
        states = self.run_states()
        self.assertEqual(states[old_run], 'cancelled')
        self.assertNotEqual(done['run'], old_run)
        with atolye.database() as db:
            goal = db.execute('SELECT goal FROM meczup_chat_launches WHERE turn=?', (auto['id'],)).fetchone()[0]
        self.assertEqual(goal, 'Eşik için kısa ve sade bir klip girişi hazırla')
        undone = self.act('chat_undo', turn=auto['id'])
        self.assertEqual(undone.get('restored'), 1)
        self.assertIn('önceki iş yeniden başladı', undone['message'])
        states = self.run_states()
        self.assertEqual(states[done['run']], 'cancelled')
        with atolye.database() as db:
            row = db.execute('SELECT intent,state,run,goal FROM meczup_chat_launches WHERE turn=?',
                             (auto['id'],)).fetchone()
        self.assertEqual((row[0], row[1], row[3]), ('instruction', 'launched', 'Eşik için klip girişi hazırla'))
        self.assertNotIn(row[2], (old_run, done['run']))
        self.assertNotIn(states.get(row[2], 'missing'), ('cancelled', 'missing'))

    def test_many_messages_and_parts_compile_with_pro_or_join_in_order(self):
        first = self.say('Eşik kapağı gece geçsin.')
        second = self.say('Renk koyu mor olsun, yüz görünmesin.')
        items = [{'turn': second['id'], 'side': 'message', 'text': 'yüz görünmesin'},
                 {'turn': first['id'], 'side': 'message', 'text': first['message']}]
        local = self.act('chat_compile', conversation='meczup', items=items)
        self.assertEqual(local['draft'], 'Eşik kapağı gece geçsin.\n\nyüz görünmesin')
        self.assertEqual(local['count'], 2)
        with patch.object(atolye, 'API_KEY', 'test-key'), patch.object(atolye, 'API_KEY_PAID', ''), \
                patch.object(atolye, 'live_default_gemini_model', return_value='gemini-3.1-pro-preview'), \
                patch.object(atolye, 'ask_gemini', return_value='Derlendi.') as ask:
            free = self.act('chat_compile', conversation='meczup', items=items)
        self.assertEqual(free['method'], 'Ücretsiz modelle derlendi')  # ADR-068: ücretli anahtar yokken Pro istenmez
        self.assertNotIn('pro', ask.call_args.args[0])
        with patch.object(atolye, 'API_KEY', 'test-key'), patch.object(atolye, 'API_KEY_PAID', 'ucretli'), \
                patch.object(atolye, 'live_default_gemini_model', return_value='gemini-3.1-pro-preview'), \
                patch.object(atolye, 'ask_gemini', return_value='Eşik için gece geçen, yüzü görünmeyen bir kapak hazırla.') as ask:
            pro = self.act('chat_compile', conversation='meczup', items=items)
        self.assertEqual(pro['method'], 'Pro ile derlendi')
        self.assertEqual(ask.call_args.args[0], 'gemini-3.1-pro-preview')
        self.assertIn('Sen: Eşik kapağı gece geçsin.', ask.call_args.args[1])
        done = self.act('chat_convert', conversation='meczup', items=items, text=pro['draft'])
        self.assertEqual(done['turn'], second['id'])  # "Geri al" en alttaki seçili mesajın altına düşer

    def test_room_chat_message_converts_to_room_chain(self):
        scope = {'work': self.fx.work, 'room': 'Kurgu', 'agent': ''}
        sent = self.fx.api('/api/sohbet', {**scope, 'message': 'Açılış planını sonra konuşalım.', 'mode': 'local',
                                           'include_memory': False, 'include_history': False})
        listing = self.fx.api('/api/sohbet?' + urlencode(scope))
        self.assertEqual(listing['conversation_key'], meczup_intent.room_key(self.fx.work, 'Kurgu', ''))
        turn = next(t for t in listing['turns'] if t['id'] == sent['id'])
        done = self.act('chat_convert', conversation=listing['conversation_key'],
                        items=[{'turn': turn['id'], 'side': 'message', 'text': turn['message']}])
        self.assertEqual((done['state'], done['conversation'], done['work']), ('launched', listing['conversation_key'], self.fx.work))
        self.assertIn('Görsel ve Kurgu', done['summary'])
        again = self.fx.api('/api/sohbet?' + urlencode(scope))
        self.assertEqual(again['launches'][turn['id']]['state'], 'launched')
        self.act('chat_undo', turn=turn['id'])
        relaunched = self.act('chat_launch', turn=turn['id'])
        self.assertEqual(relaunched['conversation'], listing['conversation_key'])


class DeskOverviewTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_top_bar_counts_active_workers_once(self):
        state = self.fx.api('/api/atolye')
        self.assertEqual(state['liveStatus']['label'], 'Sakin · 10 oda hazır')
        self.assertEqual(state['modelStatus']['level'], 'off')
        self.assertNotIn('Yerel Kip', state['modelStatus']['label'])
        self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': 'Eşik için klip girişi hazırla',
                                           'include_shared': False, 'include_plan_status': False,
                                           'auto_intent': True, 'request_id': atolye.studio.identifier()})
        live = self.fx.api('/api/atolye')['liveStatus']
        # Zincir hem koşu hem oda işi açar; tek iş sayılır.
        self.assertEqual(live['jobs'], 1)
        self.assertRegex(live['label'], r'^1 oda · \d+ ajan · 1 iş çalışıyor$')
        running = [k for k, v in live['rooms'].items() if v['running']]
        self.assertEqual(running, live['active_rooms'])

    def test_live_label_and_approval_suffix(self):
        status = {'jobs': 0, 'active_rooms': [], 'agents': 0, 'room_count': 10}
        self.assertEqual(desk_overview.live_label(status, approvals=2), 'Sakin · 10 oda hazır · 2 onay')
        status = {'jobs': 1, 'active_rooms': ['Kurgu', 'Tasarı'], 'agents': 3, 'room_count': 10}
        self.assertEqual(desk_overview.live_label(status), '2 oda · 3 ajan · 1 iş çalışıyor')

    def test_today_brief_replaces_zero_lanes(self):
        today = self.fx.api('/api/bugun')
        self.assertTrue(today['brief']['lines'])
        self.assertIn(today['brief']['greeting'], ('Günaydın.', 'İyi günler.', 'İyi akşamlar.', 'İyi geceler.'))
        self.assertTrue(all('.' not in line.split('$')[0].split()[-1] for line in today['brief']['lines']
                            if '$' in line), today['brief']['lines'])  # tutarlar Türkçe ondalıkla

    def test_work_cards_have_status_and_next_step(self):
        works = self.fx.api('/api/eserler')
        for work in works['works']:
            card = works['cards'][work['id']]
            self.assertTrue(card['status'] and card['next'])
            self.assertIn(card['tone'], ('idle', 'running', 'approval'))

    def test_phone_pairing_status_lets_qr_open_without_revoking(self):
        state = self.fx.api('/api/telefon-eslestir', {'action': 'status'})
        self.assertEqual(state['paired'], False)
