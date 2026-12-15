"""S16 — uygulama içi kabul sihirbazı: adım listesi, sürdürme, kanıt, hata bağlama, rapor ve taslaklar."""
import json
import unittest
from pathlib import Path
from unittest.mock import patch

import acceptance_wizard as wizard
import atolye
import build_info
import error_log
import kabul_adimlari
import kabul_kendisi
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

ROOT = Path(__file__).resolve().parents[2]


class CatalogTests(unittest.TestCase):
    def test_every_k_and_s_item_of_the_final_list_has_a_step(self):
        groups = {s['group'] for s in kabul_adimlari.STEPS}
        # K15 (ticari sınır) kod dışı, K16 bu oturumun kendisi; S22 GitHub düzeni cihazda denenmez.
        for code in ('K1', 'K4', 'K5', 'K6', 'K7', 'K9', 'K10', 'K11', 'K12', 'K13', 'K14', 'K17'):
            self.assertIn(code, groups)
        for n in range(1, 28):
            if n == 22:
                continue
            self.assertIn(f'S{n}', groups, f'S{n} için kabul adımı yok')

    def test_ids_are_stable_short_and_fields_complete(self):
        seen = set()
        for step in kabul_adimlari.STEPS:
            self.assertRegex(step['id'], r'^[a-z0-9]+(-[a-z0-9]+)*$')
            self.assertLessEqual(len(step['id']), 40)
            self.assertNotIn(step['id'], seen)
            seen.add(step['id'])
            self.assertIn(step['device'], wizard.DEVICES)
            self.assertTrue(step['do'].strip() and step['see'].strip())
            if step.get('evidence'):
                self.assertTrue(step['evidence'] in wizard.EVIDENCE or step['evidence'] in wizard.CLIENT_EVIDENCE)

    def test_son_hal_acceptance_notes_are_covered(self):
        # 6l'deki kullanıcı onaylı adım, 6u-b Hydrogen video girişi ve 6v ilk tools/list listede.
        text = ' '.join(s['do'] + ' ' + s['see'] for s in kabul_adimlari.STEPS)
        self.assertIn('neyi beklediği', text)
        self.assertIn('Hydrogen klibi video olarak', text)
        self.assertEqual(next(s for s in kabul_adimlari.STEPS if s['id'] == 'su-bagla')['evidence'], 'suno_tools')
        son_hal = (ROOT / 'docs' / 'SON_HAL.md').read_text(encoding='utf-8')
        self.assertIn('S16', son_hal)


class WizardTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def call(self, **data):
        return self.fx.api('/api/kabul', {'device': {'kind': 'Tablet', 'w': 1280, 'h': 800,
                                                     'ua': 'Mozilla/5.0 (Linux; Android 12; BAH4-W09 Build/HUAWEI)'},
                                          **data})

    def test_today_card_resumes_a_paused_session(self):
        # M7: oturum yeni sürümün açılışında kendisi açılır (test_m7); Bugün kartı yalnız duraklatılmışsa.
        self.call(action='start')
        with atolye.database() as db:
            self.assertIsNone(wizard.brief(db))  # açık oturum: kayan panel ekranda
        self.call(action='pause')
        with atolye.database() as db:
            card = wizard.brief(db)
            self.assertEqual((card['state'], card['total']), ('paused', len(kabul_adimlari.STEPS)))
            # S29: Atölye doğrulayabildiğini kendisi doğruladı; kalanları izliyor, sahibe yalnız yargı kalıyor.
            self.assertGreaterEqual(card['auto'], 5)
            self.assertEqual(card['done'], card['auto'])
            self.assertGreater(card['watching'], 0)
            self.assertGreater(card['ask'], 0)
        self.call(action='start')
        with atolye.database() as db:
            self.assertIsNone(wizard.brief(db))

    def test_walks_in_order_adds_version_device_time_and_resumes_where_left(self):
        state = self.call(action='start')
        first = state['current']['id']
        self.assertEqual(kabul_kendisi.mode_of(first), 'owner')  # S29: otomatik adımlar sahibe gelmez
        self.assertEqual(state['session']['version'], build_info.VERSION)
        self.assertIn('Android 12', state['session']['device'])
        self.assertIn('1280×800', state['session']['device'])
        auto_done = state['progress']['done']
        state = self.call(action='answer', step=first, answer='yes', note='Şerit tamam')
        second = state['current']['id']
        self.assertNotEqual(second, first)
        self.assertGreater(kabul_adimlari.STEPS.index(next(s for s in kabul_adimlari.STEPS if s['id'] == second)),
                           kabul_adimlari.STEPS.index(next(s for s in kabul_adimlari.STEPS if s['id'] == first)))
        # Yeniden açılış: aynı oturum, aynı adım (yarım oturum kaldığı yerden sürer).
        again = self.fx.api('/api/kabul')
        self.assertEqual(again['current']['id'], second)
        self.assertEqual(again['progress']['done'], auto_done + 1)
        resumed = self.call(action='start')
        self.assertEqual(resumed['session']['id'], state['session']['id'])
        with atolye.database() as db:
            row = db.execute('SELECT * FROM acceptance_answers WHERE step=?', (first,)).fetchone()
        self.assertEqual((row['version'], row['answer'], row['note']), (build_info.VERSION, 'yes', 'Şerit tamam'))
        self.assertTrue(row['answered'].startswith('20'))

    def test_back_returns_to_the_previous_step_that_was_asked(self):
        # Yol haritası 2: Geri, aradaki Atölye'nin kendi yaptığı adımları atlayıp sana sorulan bir önceki
        # adıma gider; eskiden aynı adıma geri dönüyordu.
        state = self.call(action='start')
        first = state['current']['id']
        self.assertTrue(self.call(action='back').get('at_start'))
        self.assertEqual(self.fx.api('/api/kabul')['current']['id'], first)
        visited = [first]
        for _ in range(4):
            state = self.call(action='answer', step=state['current']['id'], answer='skip')
            visited.append(state['current']['id'])
        order = [s['id'] for s in kabul_adimlari.STEPS]
        between = order[order.index(visited[-2]) + 1:order.index(visited[-1])]
        for back_to in reversed(visited[:-1]):
            state = self.call(action='back')
            self.assertEqual(state['current']['id'], back_to)
            self.assertFalse(state.get('at_start'))
        self.assertTrue(self.call(action='back').get('at_start'))
        self.assertTrue(all(kabul_kendisi.mode_of(sid) != 'owner' for sid in between))

    def test_later_steps_come_back_at_the_end_and_session_finishes(self):
        state = self.call(action='start')
        later = state['current']['id']
        state = self.call(action='answer', step=later, answer='later')
        seen = set()
        while state.get('current') and state['current']['id'] != later:
            sid = state['current']['id']
            self.assertNotIn(sid, seen)
            seen.add(sid)
            state = self.call(action='answer', step=sid, answer='skip')
        self.assertEqual(state['current']['id'], later)  # sonraya bırakılan sonda yeniden geldi
        state = self.call(action='answer', step=later, answer='yes')
        # S29: sahibe soracak adım kalmadı ama izlenenler var: oturum bitmez, Atölye izler.
        self.assertTrue(state.get('watching_only'))
        self.assertIsNone(state['current'])
        self.assertTrue(state['watching'])
        for w in list(state['watching']):
            self.call(action='goto', step=w['id'])
            done = self.call(action='answer', step=w['id'], answer='skip')
        self.assertTrue(done['finished'])
        self.assertIsNone(done['session'])
        with atolye.database() as db:
            self.assertIsNone(wizard.brief(db))  # bu sürüm kabul edildi: kart yok

    def test_s29_auto_screens_events_and_problems(self):
        state = self.call(action='start')
        report = self.call(action='report')['markdown']
        self.assertRegex(report, r'✓ \*\*hz-yedek\*\* \(Tablet · Atölye doğruladı\)')
        self.assertIn('Temiz kurulum', report)
        # tek ekran bakışı: cevabı bütün ekran adımlarına yazılır
        self.call(action='goto', step='ekran-bakis')
        view = self.fx.api('/api/kabul')['current']
        self.assertEqual(len(view['screens']), len(kabul_kendisi.SCREENS))
        self.call(action='answer', step='ekran-bakis', answer='yes')
        with atolye.database() as db:
            n = db.execute("SELECT COUNT(*) FROM acceptance_answers WHERE note LIKE 'Ekran bakışıyla%'").fetchone()[0]
            self.assertEqual(n, len(kabul_kendisi.SCREENS))
            # gerçek işte olay: Meczup odaları seçti → sahibe "iyi miydi?" + Meczup sohbetinde bir kez
            db.execute("INSERT INTO hierarchy_events VALUES('e1','run1','w','1','Meczup','Kurgu','meczup',"
                       "'room_selection','Kurgu + Müzisyen',?)", (studio.stamp(),))
            wizard.sweep_open(db, atolye.acceptance_context())
            wizard.sweep_open(db, atolye.acceptance_context())
            posts = db.execute("SELECT answer FROM meczup_conversation WHERE answer LIKE 'Kabul:%'").fetchall()
        self.assertEqual(len(posts), 1)
        self.assertIn('Meczup odaları seçti', posts[0][0])
        self.call(action='goto', step='s25-oda')
        view = self.fx.api('/api/kabul')['current']
        self.assertTrue(view['do'].startswith('Gerçek işte oldu: Meczup odaları seçti'))
        self.assertTrue(view['see'].startswith('İyi miydi?'))
        # yeni sürümün açılışında oturum kendisi açılır; ilk bakıştan önce bir hata düşerse s20 sahibe sorun olarak
        # gelir (geçen denetim sonradan yeniden açılmaz; M7: oturumdan önceki — eski sürümün — hatası sayılmaz)
        with atolye.database() as db:
            db.execute("UPDATE acceptance_sessions SET version='0.86-test.0'")  # önceki sürümün oturumu
        atolye.on_launch()
        with atolye.database() as db:
            error_log.record(db, origin='web', message='TypeError: y', stack='a.js:1')
        self.call(action='goto', step='s20-kayit')
        view = self.fx.api('/api/kabul')['current']
        self.assertEqual(view['id'], 's20-kayit')
        self.assertIn('1 yeni', view['evidence'])
        self.assertTrue(view['do'].startswith('Atölye kendi denetiminde bir sorun gördü'))
        # 3B kare hızı istemciden gelince s15-fps kendiliğinden geçer
        self.call(action='fps', fps=31.5)
        steps = {s['id']: s['answer'] for s in self.fx.api('/api/kabul')['steps']}
        self.assertEqual((steps['s15-fps'], steps['s15-yavas']), ('yes', 'yes'))

    def test_evidence_is_added_without_secrets_and_errors_during_a_step_are_linked(self):
        with patch.object(atolye, 'API_KEY', 'AIzaSyFREEKEY000000000000'), patch.object(atolye, 'API_KEY_PAID', ''):
            self.call(action='start')
            self.call(action='goto', step='s3-anahtar')
            state = self.fx.api('/api/kabul')
            self.assertIn('Birinci yuva (ücretsiz): bağlı', state['current']['evidence'])
            self.assertIn('ikinci yuva (ücretli): yok', state['current']['evidence'])
            with atolye.database() as db:
                error_log.record(db, origin='web', message='TypeError: x is undefined', stack='calisma.js:10 f')
            self.call(action='answer', step='s3-anahtar', answer='no', note='Anahtar AIzaSyFREEKEY000000000000 kayboldu')
        with atolye.database() as db:
            row = db.execute("SELECT * FROM acceptance_answers WHERE step='s3-anahtar'").fetchone()
        self.assertNotIn('AIza', row['note'] + row['evidence'])
        self.assertEqual(len(json.loads(row['errors'])), 1)
        drafts = self.call(action='drafts')['items']
        self.assertEqual(len(drafts), 1)
        body = drafts[0]['body']
        self.assertIn('**Sürüm:** ' + build_info.VERSION, body)
        self.assertIn('Birinci yuva', body)
        self.assertIn('TypeError', body)
        self.assertNotIn('AIza', body)
        approved = self.call(action='draft_approve', step='s3-anahtar')
        self.assertEqual(approved['state'], 'approved')
        self.assertEqual(self.call(action='drafts')['items'][0]['state'], 'approved')

    def test_client_measured_3d_fps_and_suno_tool_list_reach_the_report(self):
        self.call(action='start')
        self.call(action='goto', step='s15-fps')
        self.call(action='answer', step='s15-fps', answer='no', fps3d={'fps': 12.4, 'at': '2026-12-05T10:00:00Z'})
        report = self.call(action='report')['markdown']
        self.assertIn('ort. 12.4 kare/sn', report)
        self.assertIn('# Meczup Atölye kabul raporu · ' + build_info.VERSION, report)
        self.assertRegex(report, r'✗ \*\*s15-fps\*\*')
        with atolye.database() as db:
            text = wizard.evidence(db, 'suno_tools')
        self.assertIn('Suno', text)

    def test_unknown_step_or_answer_is_rejected_and_phone_cannot_reach_the_wizard(self):
        self.call(action='start')
        self.assertIn('Bilinmeyen', self.fx.rejected('/api/kabul', {'action': 'answer', 'step': 'yok', 'answer': 'yes'}))
        self.assertIn('Cevap', self.fx.rejected('/api/kabul', {'action': 'answer', 'step': 'hz-yedek', 'answer': 'belki'}))
        self.assertNotIn('/api/kabul', atolye.PHONE_CHAT_POST | atolye.PHONE_UNIFIED_POST | atolye.PHONE_CHAT_READ)

    def test_restart_keeps_the_old_session(self):
        opened = self.call(action='start')
        first = opened['session']['id']
        self.call(action='answer', step=opened['current']['id'], answer='yes')
        second = self.call(action='restart')['session']['id']
        self.assertNotEqual(first, second)
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT state FROM acceptance_sessions WHERE id=?", (first,)).fetchone()[0], 'closed')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM acceptance_answers WHERE session=? AND device!=?',
                                        (first, wizard.ATOLYE)).fetchone()[0], 1)


class AndroidCrashImportTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_java_crash_blocks_are_imported_once_scrubbed_and_file_removed(self):
        folder = atolye.DB.parent
        crash = folder / error_log.CRASH_FILE
        crash.write_text('2026-12-05T10:00:00Z\nmain\njava.lang.IllegalStateException: boom "Eşik" AIzaSyDUMMYKEY1234567890\n'
                         'TabletActivity.onCreate:140\n\n---\n2026-12-05T10:01:00Z\nmain\njava.lang.RuntimeException: iki\n'
                         'WorkshopService.onStartCommand:99\n', encoding='utf-8')
        with atolye.database() as db:
            self.assertEqual(error_log.import_android_crashes(db, folder), 2)
            rows = db.execute("SELECT * FROM app_errors WHERE origin='android' ORDER BY message").fetchall()
        self.assertFalse(crash.exists())
        self.assertEqual(len(rows), 2)
        self.assertNotIn('AIza', rows[0]['message'] + rows[1]['message'])
        self.assertNotIn('Eşik', rows[0]['message'] + rows[1]['message'])
        self.assertIn('TabletActivity.onCreate:140', rows[0]['stack'] + rows[1]['stack'])
        listed = self.fx.api('/api/hata-kaydi')
        self.assertTrue(any(i['origin_label'] == 'Android (yerel)' for i in listed['items']))


if __name__ == '__main__':
    unittest.main()
