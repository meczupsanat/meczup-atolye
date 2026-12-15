"""M7 (6 Aralık 2026): kabul sihirbazı yeni sürümün ilk açılışında kendisi başlar; deneme verisinden yargı istemez.

Önce: ``acceptance_wizard.start`` yalnız elle çağrılıyordu (Bugün'de "Başla" / "Şimdilik değil"); olay
dedektörleri tabloların tamamını sayıyordu: eski sürümden kalan bir telefon dokunuşu ("merhada"), eski zincir
olayları ve eski hata kayıtları yeni sürümün kabulünde "Gerçek işte oldu: … İyi miydi?" diye yargı istiyordu.
"""
import inspect
import unittest

import acceptance_wizard as wizard
import android_atolye
import atolye
import build_info
import error_log
import kabul_kendisi
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

OLD = '2026-11-23T10:00:00.000000+00:00'  # 0.83 günlerinden deneme verisi


class AutoStartTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def sessions(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT * FROM acceptance_sessions ORDER BY started')]

    def test_first_launch_of_a_version_opens_the_session_by_itself_once(self):
        self.assertEqual(self.sessions(), [])
        opened = atolye.on_launch()
        self.assertTrue(opened)
        rows = self.sessions()
        self.assertEqual([(r['id'], r['version'], r['state']) for r in rows], [(opened, build_info.VERSION, 'open')])
        # İkinci açılış (aynı sürüm) yeni oturum açmaz; panelin istediği durum hazır.
        self.assertIsNone(atolye.on_launch())
        self.assertEqual(len(self.sessions()), 1)
        state = self.fx.api('/api/kabul')
        self.assertEqual(state['session']['id'], opened)
        self.assertTrue(state['current'])
        # Cihaz ilk dokunuşta yazılır.
        self.fx.api('/api/kabul', {'action': 'answer', 'step': state['current']['id'], 'answer': 'later',
                                   'device': {'kind': 'Tablet', 'w': 1280, 'h': 800}})
        self.assertIn('1280×800', self.sessions()[0]['device'])

    def test_old_versions_half_session_is_closed_not_deleted_and_a_fresh_one_opens(self):
        with atolye.database() as db:
            db.execute("INSERT INTO acceptance_sessions(id,version,version_code,device,state,current,current_since,"
                       "started,updated) VALUES('eski','0.83-test.1',86,'Tablet','paused','',?,?,?)", (OLD, OLD, OLD))
            db.execute("INSERT INTO acceptance_answers(session,step,answer,version,answered) "
                       "VALUES('eski','s3-anahtar','yes','0.83-test.1',?)", (OLD,))
        opened = atolye.on_launch()
        rows = {r['id']: r for r in self.sessions()}
        self.assertEqual(rows['eski']['state'], 'closed')
        self.assertEqual((rows[opened]['state'], rows[opened]['version']), ('open', build_info.VERSION))
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM acceptance_answers WHERE session='eski'").fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM acceptance_answers WHERE session=? AND device!=?',
                                        (opened, wizard.ATOLYE)).fetchone()[0], 0)

    def test_paused_or_finished_session_of_this_version_is_left_alone(self):
        atolye.on_launch()
        self.fx.api('/api/kabul', {'action': 'pause'})
        self.assertIsNone(atolye.on_launch())  # duraklatmak sahibin kararı
        self.assertEqual([r['state'] for r in self.sessions()], ['paused'])
        with atolye.database() as db:
            db.execute("UPDATE acceptance_sessions SET state='done'")
        self.assertIsNone(atolye.on_launch())
        self.assertEqual(len(self.sessions()), 1)

    def test_today_card_only_for_a_paused_session_and_no_dismiss(self):
        with atolye.database() as db:
            self.assertIsNone(wizard.brief(db))  # "Başla" kartı yok
        atolye.on_launch()
        with atolye.database() as db:
            self.assertIsNone(wizard.brief(db))  # açık oturum: kayan panel ekranda
        self.fx.api('/api/kabul', {'action': 'pause'})
        with atolye.database() as db:
            self.assertEqual(wizard.brief(db)['state'], 'paused')
        self.assertIn('Geçerli bir kabul işlemi', self.fx.rejected('/api/kabul', {'action': 'dismiss'}))

    def test_both_device_entry_points_call_on_launch(self):
        self.assertIn('on_launch()', inspect.getsource(atolye.main))
        self.assertIn('atolye.on_launch()', inspect.getsource(android_atolye._start))

    def test_launch_never_breaks_the_boot(self):
        from unittest.mock import patch
        with patch.object(wizard, 'on_launch', side_effect=RuntimeError('x')):
            self.assertIsNone(atolye.on_launch())


class TrialDataTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            # Eski sürümde telefondan yazılan deneme ("merhada"), eski zincir olayları, eski hata ve karne kaydı.
            db.execute("INSERT INTO owner_touches(at,device,screen,card,category) VALUES(?,?,?,?,?)",
                       (OLD[:19] + '+00:00', 'phone', 'sohbet', 'gonder', 'talimat'))
            db.execute("INSERT INTO hierarchy_events VALUES('e0','run0','w','1','Meczup','Kurgu','meczup',"
                       "'room_selection','Kurgu',?)", (OLD,))
            db.execute("INSERT INTO meczup_free_turns VALUES('t0',?)", (OLD,))
            error_log.record(db, origin='web', message='TypeError: eski', stack='a.js:1', version='0.83-test.1')
            db.execute('UPDATE app_errors SET first_seen=?, last_seen=?', (OLD, OLD))
            db.execute("INSERT INTO outcome_ledger(id,domain,subject_kind,subject_id,room,outcome,created) "
                       "VALUES('o0','yayin','post','p0','Kurgu','approved',?)", (OLD,))
        self.fx.api('/api/kabul', {'action': 'start'})  # süzgeç elle açılan oturumda da geçerli

    def sweep(self):
        with atolye.database() as db:
            return wizard.sweep_open(db, atolye.acceptance_context())

    def test_trial_data_from_before_the_session_asks_no_judgment(self):
        sweep = self.sweep()
        self.assertEqual(sweep['occurred'], {})
        self.assertNotIn('s20-kayit', sweep['problems'])
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM meczup_conversation WHERE answer LIKE 'Kabul:%'")
                             .fetchone()[0], 0)
        steps = {s['id']: s['answer'] for s in self.fx.api('/api/kabul')['steps']}
        self.assertIsNone(steps['s18-karne'])  # eski karne kaydı Atölye'nin "Evet"ine kanıt olmaz
        watching = {w['id'] for w in self.fx.api('/api/kabul')['watching']}
        self.assertTrue({'s9-talimat', 's25-oda', 'ms-soru', 's18-karne'} <= watching)

    def test_real_work_after_the_session_is_caught(self):
        with atolye.database() as db:
            db.execute("INSERT INTO owner_touches(at,device,screen,card,category) VALUES(?,?,?,?,?)",
                       (studio.stamp()[:19] + '+00:00', 'phone', 'sohbet', 'gonder', 'talimat'))
            db.execute("INSERT INTO hierarchy_events VALUES('e1','run1','w','1','Meczup','Kurgu','meczup',"
                       "'room_selection','Kurgu + Müzisyen',?)", (studio.stamp(),))
            error_log.record(db, origin='web', message='TypeError: yeni', stack='b.js:2')
        sweep = self.sweep()
        self.assertEqual(sweep['occurred']['s9-talimat'], 'Telefondan talimat verildi (1 dokunuş).')
        self.assertEqual(sweep['occurred']['s25-oda'], 'Meczup odaları seçti (1 kez).')
        with atolye.database() as db:
            ctx = {'session_started': db.execute('SELECT started FROM acceptance_sessions').fetchone()[0]}
            self.assertEqual(kabul_kendisi.check(db, 's20-kayit', ctx),
                             (kabul_kendisi.PROBLEM, 'Hata kaydında 1 kayıt · 1 yeni'))
            # Eski hata bu sürümde yeniden görülürse o da sayılır (kayıt güncellenir).
            error_log.record(db, origin='web', message='TypeError: eski', stack='a.js:1')
            self.assertEqual(kabul_kendisi.check(db, 's20-kayit', ctx)[1], 'Hata kaydında 2 kayıt · 2 yeni')

    def test_detectors_without_a_session_still_count_everything(self):
        with atolye.database() as db:  # oturum dışı çağrı (ör. gece yedeği testi) süzgeçsiz
            self.assertEqual(kabul_kendisi.happened(db, 's9-talimat'), 'Telefondan talimat verildi (1 dokunuş).')
            self.assertEqual(kabul_kendisi.check(db, 's18-karne')[0], kabul_kendisi.OK)


if __name__ == '__main__':
    unittest.main()
