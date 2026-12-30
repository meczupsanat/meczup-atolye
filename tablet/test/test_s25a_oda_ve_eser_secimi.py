"""S25-a (7c): Meczup oda seçimi + kim kimi bekler, eser seçimi kuralı, son paketin Pro okuması."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError

import atelier_hierarchy
import atolye
from sahte_model import setUpModule, tearDownModule  # noqa: F401 · L4: zincir mekaniği sahte modelle
import meczup_final_read
import meczup_routing
import personal_runtime
import test_workflow_operations as fixtures
import workspace_tools as studio
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


def _rooms(goal):
    return [r for r, _ in meczup_routing.detect_rooms(goal)]


class RoomSelectionRules(unittest.TestCase):
    """0 token oda seçimi ve bağımlılık (veritabanı gerektirmez)."""

    def plan(self, goal, **kw):
        return atelier_hierarchy.plan_rooms(None, None, goal, **kw)

    def test_clip_with_description_picks_three_rooms_and_visual_waits_for_music(self):
        plan = self.plan('Eşik Bölüm 2 için klip hazırla, açıklamasını da yaz')
        by_room = {s['room']: s for s in plan['stages']}
        self.assertEqual(plan['mode'], 'selected')
        self.assertEqual(set(by_room), {'Müzisyen', 'Redaktör', 'Kurgu'})
        self.assertEqual(by_room['Kurgu']['waits_for'], ['Müzisyen'])
        self.assertEqual(by_room['Müzisyen']['waits_for'], [])
        self.assertEqual(by_room['Redaktör']['waits_for'], [])
        # Bekleyen oda beklediğinden sonra gelir; beklenen sıra numarası doğru.
        order = [s['room'] for s in plan['stages']]
        self.assertLess(order.index('Müzisyen'), order.index('Kurgu'))
        self.assertEqual(by_room['Kurgu']['waits_positions'], [order.index('Müzisyen')])
        self.assertIn('Görsel ve Kurgu, Müzik Atölyesi teslimini bekler', plan['line'])
        self.assertIn('beklemeden başlar', plan['line'])
        self.assertIn('(açıklama)', plan['line'])

    def test_keyword_no_longer_opens_full_template(self):
        # 6k: "klip" anahtar kelimesi 6 odalı uçtan uca süreci açıyordu.
        plan = self.plan('Eşik için klip girişi hazırla')
        self.assertEqual([s['room'] for s in plan['stages']], ['Kurgu'])
        self.assertEqual(plan['template'], '')
        self.assertEqual(_rooms('Kalan Ses için kapak hazırla'), ['Kurgu'])  # eser adındaki "Ses" işaret değil
        self.assertEqual(_rooms('Eşik için yayın planı çıkar'), ['marketing', 'social'])
        self.assertEqual(_rooms('Eşik için poster tasarla'), ['Kurgu'])  # "poster" gönderi değil
        self.assertEqual(_rooms('Bu güfteyi bestele'), ['Müzisyen'])  # güfte burada girdi
        self.assertEqual(_rooms('Klibin kapağını tasarla'), ['Kurgu'])  # ilgi eki: dayanak, iş değil

    def test_full_template_only_on_explicit_whole_process(self):
        plan = self.plan('Eşik şarkısını uçtan uca yayına kadar hazırla')
        self.assertEqual((plan['mode'], plan['template']), ('template', 'gufte_uctan_uca'))
        self.assertEqual(len(plan['stages']), 6)
        by_room = {s['room']: s for s in plan['stages']}
        self.assertEqual(by_room['Kurgu']['waits_for'], ['Müzisyen'])
        self.assertEqual(set(by_room['social']['waits_for']), {'Kurgu', 'Redaktör', 'marketing'})
        self.assertTrue(plan['line'].startswith('Tam süreç (bütün süreç istendi)'))
        # Ekrandan açıkça seçilen şablon da tam süreçtir.
        chosen = self.plan('Eklenen dosyaları işle', template='lyric_to_release')
        self.assertEqual(chosen['template'], 'gufte_uctan_uca')

    def test_owner_order_and_cycles(self):
        plan = self.plan('Önce kapak tasarla, sonra açıklama yaz')
        by_room = {s['room']: s for s in plan['stages']}
        self.assertEqual(by_room['Redaktör']['waits_for'], ['Kurgu'])
        self.assertEqual([s['room'] for s in plan['stages']], ['Kurgu', 'Redaktör'])
        # Sahibin sırası varsayılanı ters çevirebilir; döngü oluşmaz.
        plan = self.plan('Önce klibin görsellerini hazırla, sonra müziğini yap')
        by_room = {s['room']: s for s in plan['stages']}
        self.assertEqual(by_room['Müzisyen']['waits_for'], ['Kurgu'])
        self.assertEqual(by_room['Kurgu']['waits_for'], [])  # varsayılan kural döngü yaratacağı için düştü

    def test_direct_room_stays_single_even_with_publication_words(self):
        plan = self.plan('Yayın için kapak hazırla', route='room', target_room='Kurgu')
        self.assertEqual((plan['mode'], [s['room'] for s in plan['stages']]), ('direct', ['Kurgu']))
        full = self.plan('Uçtan uca yayına kadar hazırla', route='room', target_room='social')
        self.assertEqual(full['mode'], 'template')
        # Hedef oda öne alınmaya çalışılır ama beklediği odaların önüne geçmez.
        order = [s['room'] for s in full['stages']]
        self.assertGreater(order.index('social'), order.index('Kurgu'))

    def test_no_signal_falls_back_to_planning_room(self):
        plan = self.plan('Bunu hallet')
        self.assertEqual([s['room'] for s in plan['stages']], ['Tasarı'])
        self.assertIn('önce Tasarı planlar', plan['line'])

    def test_measurement_waits_for_publication_transitively_reduced(self):
        plan = self.plan('Videonun YouTube açıklamasını ve paylaşım takvimini hazırla, sonra izlenme ölçüm planı yap')
        by_room = {s['room']: s for s in plan['stages']}
        self.assertEqual(by_room['analysis']['waits_for'], ['social'])  # dolaylı beklemeler düşer
        self.assertNotIn('Kurgu', by_room)  # "videonun": dayanak

    def test_final_read_parse(self):
        self.assertEqual(meczup_final_read.parse('KARAR: DÜZELT\n- Kurgu temposu müzikle uyuşmuyor')[0], 'DUZELT')
        self.assertEqual(meczup_final_read.parse('Karar: Hazır\n- Tutarlı')[0], 'HAZIR')
        self.assertEqual(meczup_final_read.parse('serbest metin')[0], '')


def _drive(worker, limit=20):
    last = None
    for _ in range(limit):
        last = personal_runtime.cycle(atolye.database, atolye.asset_root(), worker=worker)
        if isinstance(last, dict) and last.get('kind') in ('idle', 'awaiting_owner_approval', 'blocked'):
            break
    return last


class ChainAndWorkChoiceTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.esik = self.fx.work
        self.tecrit = self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu']})['id']

    def launch(self, **data):
        return self.fx.api('/api/hiyerarsi-islem', {'action': 'launch', 'route': 'meczup', **data})

    def rejected(self, **data):
        with self.assertRaises(HTTPError) as raised:
            self.launch(**data)
        self.assertEqual(raised.exception.code, 400)
        return json.load(raised.exception)

    def chains(self):
        with atolye.database() as db:
            return db.execute('SELECT COUNT(*) FROM hierarchy_chains').fetchone()[0]

    def test_ambiguous_work_gets_its_own_named_work_never_silently_latest(self):
        # Yol haritası 8 (sahibin kararı): eser belirsizse sorulmaz, son esere de bağlanmaz;
        # Atölye yeni eser açar ve adını talimattan kendisi verir.
        before = self.chains()
        named = self.launch(goal='kapak hazırla')
        self.assertEqual(self.chains(), before + 1)
        self.assertNotIn(named['work'], {self.esik, self.tecrit})
        self.assertEqual(named['work_source'], {'source': 'new', 'why': atolye.meczup_routing.NAMED_WHY})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT title FROM works WHERE id=?', (named['work'],)).fetchone()[0], 'Kapak')
            self.assertEqual(atolye.meczup_routing.auto_named(db, [named['work'], self.esik]), {named['work']})
            # "son eser" seçeneği elle yine var; en son iş yürütülen eserdir.
            self.assertEqual(atolye.meczup_routing.choice_payload(db)['last']['id'], named['work'])
        last = self.launch(goal='kapak hazırla', work_choice='last')
        self.assertEqual((last['work'], last['work_source']['source']), (named['work'], 'last'))
        research = self.launch(goal='Yeni bir yarışma için kaynak araştır', work_choice='research')
        with atolye.database() as db:
            kind = db.execute('SELECT kind FROM works WHERE id=?', (research['work'],)).fetchone()[0]
        self.assertEqual(kind, 'Araştırma')
        self.assertNotIn(research['work'], (self.esik, self.tecrit))

    def test_named_then_conversation_then_focus(self):
        named = self.launch(goal='Tecrit için kapak hazırla')
        self.assertEqual((named['work'], named['work_source']['source']), (self.tecrit, 'named'))
        # Sohbet bağlamı: az önce Eşik konuşuldu.
        with atolye.database() as db:
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       (studio.identifier(), studio.identifier(), 'Eşik’in finalini konuşalım', 'Olur.',
                        'local', '', 0, '', studio.stamp()))
        context = self.launch(goal='kapak hazırla', focus=self.tecrit)
        self.assertEqual((context['work'], context['work_source']['source']), (self.esik, 'conversation'))
        # Bağlam penceresi (3 saat) dışında kalan tur sayılmaz; odak devreye girer.
        old = (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
        with atolye.database() as db:
            db.execute('UPDATE meczup_conversation SET created=?', (old,))
            db.execute('UPDATE hierarchy_chains SET updated=?', (old,))
        focus = self.launch(goal='kapak hazırla', focus=self.tecrit)
        self.assertEqual((focus['work'], focus['work_source']['source']), (self.tecrit, 'focus'))

    def test_answer_to_package_goes_to_that_work(self):
        # Sohbetten verilen işin paketi gelince "kapağını da hazırla" o esere gider: sohbet turu o işe bağlı.
        # L6 (K4, K9): paketin kendisi artık bağlam değil; sohbet dışından gelen paket (ajana doğrudan verilen iş,
        # rutin) sohbetin eserini kaydırmaz.
        first = self.launch(goal='Eşik için açıklama yaz')
        self.assertEqual(_drive('s25-pkg')['kind'], 'awaiting_owner_approval')
        with atolye.database() as db:
            self.assertIsNone(meczup_routing.conversation_work(db))  # paket tek başına bağlam değil
            turn, stamp = studio.identifier(), studio.stamp()
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       (turn, studio.identifier(), 'Eşik için açıklama yaz', 'Tamam, işi başlattım.',
                        'local', '', 0, '', stamp))
            db.execute('INSERT INTO meczup_chat_launches(turn,intent,state,work,run,summary,goal,reason,created,'
                       "updated) VALUES(?,'instruction','launched',?,?,'','','',?,?)",
                       (turn, self.esik, first.get('run', ''), stamp, stamp))
            found = meczup_routing.conversation_work(db)
        self.assertEqual(found, {'work': self.esik, 'why': 'az önce konuştuğumuz eser'})
        follow = self.launch(goal='kapağını da hazırla')
        self.assertEqual(follow['work'], first['work'])

    def test_waiting_room_inherits_only_what_it_waits_for_and_card_shows_line(self):
        launched = self.launch(goal='Eşik Bölüm 2 için klip hazırla, açıklamasını da yaz')
        self.assertEqual(launched['work'], self.esik)
        stages = launched['stages']
        order = [s['room'] for s in stages]
        with atolye.database() as db:
            ops = {r['position']: json.loads(r['args']) for r in db.execute(
                'SELECT position,args FROM personal_tool_operations WHERE run=?', (launched['run'],))}
            run = db.execute('SELECT * FROM personal_runs WHERE id=?', (launched['run'],)).fetchone()
            events = [r[0] for r in db.execute('SELECT note FROM hierarchy_events WHERE run=? '
                                               "AND kind='room_selection'", (launched['run'],))]
        self.assertFalse(ops[order.index('Redaktör')]['inherit_previous'])  # Yazı kimseyi beklemez
        self.assertTrue(ops[order.index('Kurgu')]['inherit_previous'])
        self.assertEqual(personal_runtime.stage_sources(run, order.index('Kurgu')), [order.index('Müzisyen')])
        self.assertIsNone(personal_runtime.stage_sources(run, order.index('Redaktör')))
        self.assertTrue(events and 'Eser: Eşik (talimatta adı geçiyor)' in events[0])
        self.assertEqual(_drive('s25-wait')['kind'], 'awaiting_owner_approval')
        listed = self.fx.api(f'/api/hiyerarsi?work={self.esik}')
        chain = next(c for c in listed['chains'] if c['id'] == launched['run'])
        self.assertIn('Görsel ve Kurgu, Müzik Atölyesi teslimini bekler', chain['room_plan']['line'])
        self.assertEqual(chain['meczup_read']['state'], 'pending')
        self.assertEqual(chain['meczup_read']['line'], 'Meczup paketi okuyor (Pro)…')

    def test_final_package_read_with_pro_or_rules(self):
        launched = self.launch(goal='Eşik için klip hazırla')
        self.assertEqual(_drive('s25-read')['kind'], 'awaiting_owner_approval')
        # Model yoksa kural denetimi kalır ve tek satırla söylenir.
        done = meczup_final_read.process(atolye.database, atolye.asset_root(), model_call=None, model='')
        self.assertEqual(done[0]['state'], 'rules')
        with atolye.database() as db:
            self.assertEqual(meczup_final_read.latest(db, launched['run'])['line'], meczup_final_read.RULES_ONLY)
        # Düzeltme turu yeni okuma açar; bu kez Pro okur.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'decide', 'run': launched['run'], 'decision': 'revise',
                                            'note': 'Kurgu temposunu yavaşlat.'})
        self.assertEqual(_drive('s25-read2')['kind'], 'awaiting_owner_approval')
        seen = {}

        def pro(prompt, work, subject):
            seen.update(prompt=prompt, work=work, subject=subject)
            return 'KARAR: DÜZELT\n- Görsel ve Kurgu teslimi müzik temposuna kilitli değil.'
        done = meczup_final_read.process(atolye.database, atolye.asset_root(), model_call=pro,
                                         model='gemini-3.1-pro-preview')
        self.assertEqual((done[0]['state'], done[0]['verdict']), ('done', 'DUZELT'))
        self.assertEqual(seen['work'], self.esik)
        self.assertIn('teslimler_salt_veri', seen['prompt'])
        self.assertIn('Görsel ve Kurgu, Müzik Atölyesi teslimini bekler', seen['prompt'])
        listed = self.fx.api(f'/api/hiyerarsi?work={self.esik}')
        chain = next(c for c in listed['chains'] if c['id'] == launched['run'])
        self.assertEqual(chain['meczup_read']['line'], 'Meczup okudu (Pro): Düzeltme öneriyor')
        self.assertIn('müzik temposuna', chain['meczup_read']['text'])
        # Model hatası (ör. bütçe) kural denetimine düşer, işi durdurmaz.
        self.fx.api('/api/hiyerarsi-islem', {'action': 'decide', 'run': launched['run'], 'decision': 'revise',
                                            'note': 'Biraz daha karanlık.'})
        _drive('s25-read3')

        def broke(prompt, work, subject):
            raise ValueError('Aylık tavana ulaşıldı')
        done = meczup_final_read.process(atolye.database, atolye.asset_root(), model_call=broke, model='pro')
        self.assertEqual(done[0]['state'], 'rules')
        with atolye.database() as db:
            self.assertIn('Aylık tavana ulaşıldı', meczup_final_read.latest(db, launched['run'])['line'])

    def test_chain_card_undo_stops_chain(self):
        launched = self.launch(goal='Eşik için klip hazırla, açıklamasını da yaz')
        undone = self.fx.api('/api/hiyerarsi-islem', {'action': 'chain_undo', 'run': launched['run']})
        self.assertEqual(undone['state'], 'cancelled')
        with atolye.database() as db:
            state = db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (launched['run'],)).fetchone()[0]
        self.assertEqual(state, 'cancelled')
        with self.assertRaises(HTTPError):
            self.fx.api('/api/hiyerarsi-islem', {'action': 'chain_undo', 'run': launched['run']})

    def test_chat_offer_carries_one_line_choice_and_last_choice_starts(self):
        # Soru kipindeki rica sorulur; eser satırı elle seçenek olarak kalır.
        reply = self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': 'kapak hazırlar mısın',
                                                   'include_shared': False, 'include_plan_status': False,
                                                   'auto_intent': True, 'request_id': studio.identifier()})
        self.assertEqual(reply['launch']['state'], 'offered')
        self.assertEqual(reply['launch']['choice']['last']['id'], self.tecrit)
        started = self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_launch', 'turn': reply['id'],
                                                      'work_choice': 'last'})
        self.assertEqual((started['state'], started['work']), ('launched', self.tecrit))
        self.assertIn('Seçilen odalar: Görsel ve Kurgu (kapak)', started['summary'])

    def test_phone_instruction_never_binds_latest_silently(self):
        fresh = self.fx.api('/api/telefon-talimat', {'goal': 'kapak hazırla', 'route': 'meczup'})
        self.assertNotIn(fresh['work'], {self.esik, self.tecrit})  # yol haritası 8: kendi adıyla yeni eser
        named = self.fx.api('/api/telefon-talimat', {'goal': 'Eşik için kapak hazırla', 'route': 'meczup'})
        self.assertEqual(named['work'], self.esik)


class ContextChipTests(unittest.TestCase):
    """"Kaldığımız yer" çipi, serbest sohbet ve günlük not konusu."""

    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.esik = self.fx.work

    def say(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False,
                                                  'include_plan_status': False, 'auto_intent': True,
                                                  'request_id': studio.identifier()})

    def context(self, mode, work=''):
        return self.fx.api('/api/hiyerarsi-islem', {'action': 'chat_context', 'mode': mode, 'work': work})

    def test_free_chat_binds_nothing_even_with_single_work(self):
        state = self.context('free')
        self.assertEqual((state['mode'], state['chip']), ('free', 'Serbest sohbet'))
        self.say('Eşik üzerine bir beyin fırtınası yapalım mı, ne dersin?')
        offered = self.say('kapak hazırla')  # tek eser var ama serbest sohbette sorulur
        self.assertEqual(offered['launch']['state'], 'offered')
        self.assertIn('adını ben veririm', offered['reply'])
        named = self.say('Eşik için kapak hazırla')  # adı geçen eser yine başlar
        self.assertEqual((named['launch']['state'], named['launch']['work']), ('launched', self.esik))
        with atolye.database() as db:
            free = {r[0] for r in db.execute('SELECT turn FROM meczup_free_turns')}
        self.assertIn(offered['id'], free)
        # Serbest sohbetten çıkınca o turlar "az önce konuşulan eser" sayılmaz.
        state = self.context('auto')
        with atolye.database() as db:
            db.execute('DELETE FROM hierarchy_chains')
            db.execute('DELETE FROM meczup_chat_launches')
            self.assertIsNone(meczup_routing.conversation_work(db))

    def test_chosen_work_wins_until_changed_or_idle(self):
        tecrit = self.fx.api('/api/eser', {'title': 'Tecrit', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        state = self.context('work', self.esik)
        self.assertEqual(state['line'], 'Kaldığımız yer: Eşik')
        reply = self.say('kapak hazırla')
        self.assertEqual((reply['launch']['state'], reply['launch']['work']), ('launched', self.esik))
        self.assertIn('Eser: Eşik (kaldığımız yer)', reply['reply'])
        # 6 saat konuşulmazsa elle seçim düşer, Meczup yine kendisi seçer (burada soru).
        old = (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()
        with atolye.database() as db:
            db.execute('UPDATE meczup_chat_context SET set_at=?', (old,))
            db.execute('UPDATE meczup_conversation SET created=?', (old,))
            db.execute('UPDATE hierarchy_chains SET updated=?', (old,))
            state = meczup_routing.context_state(db)
        self.assertEqual((state['mode'], state['manual'], state['work']), ('auto', False, ''))
        self.assertTrue(state['line'].startswith('Eser seçilmedi'))
        self.assertEqual({w['id'] for w in state['choice']['works']}, {self.esik, tecrit})

    def test_new_work_choice_opens_with_first_instruction_then_sticks(self):
        self.context('new')
        reply = self.say('Yarışma için kaynak araştır')
        work = reply['launch']['work']
        self.assertNotEqual(work, self.esik)
        with atolye.database() as db:
            kind = db.execute('SELECT kind FROM works WHERE id=?', (work,)).fetchone()[0]
            state = meczup_routing.context_state(db)
        self.assertEqual(kind, 'Araştırma')
        self.assertEqual((state['mode'], state['work']), ('work', work))

    def test_daily_note_topic_is_last_talked_or_worked_not_last_created(self):
        self.fx.api('/api/hiyerarsi-islem', {'action': 'launch', 'route': 'meczup', 'work': self.esik,
                                            'goal': 'Eşik için kapak hazırla'})
        self.fx.api('/api/eser', {'title': 'Boş deneme', 'kind': 'Diğer', 'rooms': ['Tasarı']})
        with atolye.database() as db:
            self.assertEqual(meczup_routing.daily_topic_work(db)['id'], self.esik)
        self.context('free')
        self.say('Boş deneme hakkında serbestçe konuşalım.')  # serbest sohbet sayılmaz
        with atolye.database() as db:
            self.assertEqual(meczup_routing.daily_topic_work(db)['id'], self.esik)
            old = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat()
            db.execute('UPDATE hierarchy_chains SET updated=?', (old,))
            db.execute('UPDATE meczup_conversation SET created=?', (old,))
            db.execute('DELETE FROM meczup_chat_context')
            # Son 3 günde iz yoksa en son açılan esere düşer; içi boş olan sayılmaz (Tur 2, 9. madde).
            self.assertEqual(meczup_routing.daily_topic_work(db)['id'], self.esik)

    def test_chat_listing_carries_chip_state(self):
        listed = self.fx.api('/api/meczup-sohbet?focus=' + self.esik)
        self.assertEqual(listed['chat_context']['chip'], 'Eşik')
        with self.assertRaises(HTTPError):
            self.context('work', 'yok')


if __name__ == '__main__':
    unittest.main()
