"""Yol haritası 24: yeni sürüm Bugün'e tek satır gelir; "Güncelle" Termux'ta mevcut güncelleme betiğini başlatır."""
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import build_info
import guncelleme
import owner_actions

TABLET = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
SHA = 'a' * 40


def fresh_db():
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    owner_actions.initialize(db)
    guncelleme.initialize(db)
    return db


def fake_fetch(version, code, calls=None):
    def fetch(url, token='', raw=False):
        if calls is not None:
            calls.append((url, token, raw))
        if '/runs?' in url:
            return {'workflow_runs': [{'id': 777, 'head_sha': SHA, 'event': 'push', 'head_branch': 'main', 'conclusion': 'success',
                                       'path': '.github/workflows/verify-atolye.yml', 'head_repository': {'full_name': guncelleme.REPO}}]}
        if '/runs/777/artifacts' in url:
            return {'artifacts': [{'name': 'meczup-unsigned-build', 'expired': False, 'digest': 'sha256:' + 'd' * 64}]}
        assert raw and f'ref={SHA}' in url, url
        return f"# sürüm\nVERSION='{version}'\nVERSION_CODE={code}\n"
    return fetch


class UpdateCheckTests(unittest.TestCase):
    def test_latest_reads_main_success_run_and_its_build_info(self):
        calls = []
        result = guncelleme.latest(fetch=fake_fetch('0.99-test.1', 999, calls))
        self.assertEqual(result, {'version': '0.99-test.1', 'code': 999, 'run_id': 777, 'digest': 'd' * 64})
        self.assertIn('branch=main&event=push&status=success', calls[0][0])
        self.assertIn('verify-atolye.yml', calls[0][0])
        self.assertIn('tablet/sunucu/build_info.py', calls[1][0])

    def test_bad_build_info_or_version_is_refused(self):
        with self.assertRaises(ValueError):
            guncelleme.parse_build_info("VERSION='0.87; rm -rf ~'\nVERSION_CODE=91\n")
        with self.assertRaises(ValueError):
            guncelleme.parse_build_info('VERSION_CODE=91\n')
        with self.assertRaises(ValueError):
            guncelleme.latest(fetch=lambda url, token='', raw=False: {'workflow_runs': [{'id': 1, 'head_sha': 'x'}]})

    def test_newer_version_opens_one_today_row_with_update_bridge(self):
        db = fresh_db()
        key = guncelleme.record(db, {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}, NOW)
        self.assertTrue(key)
        item = next(i for i in owner_actions.pending(db, 'tablet') if i['remedy'] == 'guncelleme')
        self.assertEqual(item['title'], 'Yeni sürüm 0.87-test.1 hazır: güncellensin mi?')
        self.assertEqual(item['apply_label'], 'Güncelle')
        self.assertEqual((item['client_device'], item['subject']), ('update', '0.87-test.1'))
        # Telefonda görünmez: güncelleme tablette başlar.
        self.assertFalse([i for i in owner_actions.pending(db, 'phone') if i['remedy'] == 'guncelleme'])
        # Aynı sürüm ikinci denetimde yeni satır açmaz.
        self.assertIsNone(guncelleme.record(db, {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}, NOW))
        self.assertEqual(guncelleme.status(db)['line'], 'Yeni sürüm 0.87-test.1 hazır.')

    def test_same_or_older_version_and_errors_open_nothing(self):
        db = fresh_db()
        self.assertIsNone(guncelleme.record(db, {'version': build_info.VERSION, 'code': build_info.VERSION_CODE}, NOW))
        self.assertEqual(guncelleme.status(db)['line'], 'Atölye güncel.')
        self.assertIsNone(guncelleme.record(db, None, NOW, error='depo görünmüyor'))
        self.assertIn('depo görünmüyor', guncelleme.status(db)['line'])
        self.assertFalse(owner_actions.pending(db, 'tablet'))

    def test_newer_release_replaces_older_open_row_and_installed_one_disappears(self):
        db = fresh_db()
        code = build_info.VERSION_CODE
        guncelleme.record(db, {'version': '0.87-test.1', 'code': code + 1, 'run_id': 7, 'digest': 'd' * 64}, NOW)
        guncelleme.record(db, {'version': '0.87-test.2', 'code': code + 2, 'run_id': 7, 'digest': 'd' * 64}, NOW + timedelta(hours=7))
        titles = [i['title'] for i in owner_actions.pending(db, 'tablet')]
        self.assertEqual(titles, ['Yeni sürüm 0.87-test.2 hazır: güncellensin mi?'])
        guncelleme.record(db, {'version': build_info.VERSION, 'code': code}, NOW + timedelta(hours=14))
        self.assertFalse(owner_actions.pending(db, 'tablet'))

    def test_declined_version_waits_thirty_days(self):
        db = fresh_db()
        newer = {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}
        key = guncelleme.record(db, newer, NOW)
        owner_actions.decide(db, 'oto:' + key, 'decline')
        self.assertIsNone(guncelleme.record(db, newer, NOW))

    def test_apply_has_no_undo_and_says_termux_started(self):
        db = fresh_db()
        key = guncelleme.record(db, {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}, NOW)
        owner_actions.decide(db, 'oto:' + key, 'apply')
        notice = owner_actions.notices(db)[0]
        self.assertFalse(notice['undo'])
        self.assertIn('Termux', notice['text'])

    def test_checks_every_six_hours(self):
        db = fresh_db()
        self.assertTrue(guncelleme.due(db, NOW))
        guncelleme.record(db, None, NOW, error='x')
        self.assertFalse(guncelleme.due(db, NOW + timedelta(hours=5)))
        self.assertTrue(guncelleme.due(db, NOW + timedelta(hours=6)))

    def test_token_only_from_github_connection_for_this_repo(self):
        import tempfile
        import secret_store
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(guncelleme._token(temp), '')
            secret_store.put_secret(temp, 'github_issues', {'repo': 'baska/depo', 'token': 'github_pat_' + 'x' * 30})
            self.assertEqual(guncelleme._token(temp), '')
            secret_store.put_secret(temp, 'github_issues', {'repo': guncelleme.REPO, 'token': 'github_pat_' + 'y' * 30})
            self.assertEqual(guncelleme._token(temp), 'github_pat_' + 'y' * 30)


class PrivateRepoTests(unittest.TestCase):
    """L13 (Ö55): depo Private olunca sürüm denetimi susmaz; hatası Bugün'e tek satır düşer."""

    def test_private_repo_errors_say_what_the_token_needs(self):
        self.assertEqual(guncelleme.http_reason(404, False), guncelleme.NO_ACCESS)
        self.assertEqual(guncelleme.http_reason(404, True), guncelleme.NO_PERMISSION)
        self.assertEqual(guncelleme.http_reason(403, True), guncelleme.NO_PERMISSION)
        self.assertEqual(guncelleme.http_reason(401, True), guncelleme.BAD_TOKEN)
        limited = guncelleme.http_reason(403, False, {'x-ratelimit-remaining': '0'})
        self.assertIn('okuma sınırı', limited)
        self.assertFalse(guncelleme.needs_owner(limited))
        self.assertTrue(all(guncelleme.needs_owner(e) for e in guncelleme.OWNER_ERRORS))
        self.assertIn('Actions ve Contents', guncelleme.NO_ACCESS)

    def test_http_error_from_github_becomes_the_owner_sentence(self):
        import io
        import urllib.error
        from unittest import mock
        error = urllib.error.HTTPError('https://api.github.com/x', 404, 'Not Found', {}, io.BytesIO(b''))
        with mock.patch('urllib.request.urlopen', side_effect=error):
            with self.assertRaises(ValueError) as caught:
                guncelleme._get('https://api.github.com/x')
            self.assertEqual(str(caught.exception), guncelleme.NO_ACCESS)
            with self.assertRaises(ValueError) as caught:
                guncelleme._get('https://api.github.com/x', 'github_pat_' + 'x' * 30)
            self.assertEqual(str(caught.exception), guncelleme.NO_PERMISSION)

    def test_owner_error_reaches_today_at_once_and_clears_on_success(self):
        import desk_overview
        db = fresh_db()
        guncelleme.record(db, {'version': build_info.VERSION, 'code': build_info.VERSION_CODE}, NOW)
        guncelleme.record(db, None, NOW + timedelta(hours=6), error=guncelleme.NO_ACCESS)
        state = guncelleme.status(db, NOW + timedelta(hours=6))
        self.assertTrue(state['attention'])
        self.assertEqual(state['latest'], build_info.VERSION)  # son bilinen sürüm hatada silinmez
        brief = desk_overview.daily_brief(db, NOW + timedelta(hours=6))
        text = ' '.join(brief['lines']) if isinstance(brief, dict) else str(brief)
        self.assertEqual(text.count('Yeni sürüm denetimi yapılamadı'), 1)
        self.assertNotIn('Ayarlar →', text)
        guncelleme.record(db, {'version': build_info.VERSION, 'code': build_info.VERSION_CODE}, NOW + timedelta(hours=12))
        self.assertFalse(guncelleme.status(db, NOW + timedelta(hours=12))['attention'])

    def test_network_error_stays_quiet_for_a_day(self):
        db = fresh_db()
        guncelleme.record(db, None, NOW, error='<urlopen error [Errno -2] Name or service not known>')
        guncelleme.record(db, None, NOW + timedelta(hours=18), error='<urlopen error timed out>')
        self.assertFalse(guncelleme.status(db, NOW + timedelta(hours=18))['attention'])
        state = guncelleme.status(db, NOW + timedelta(hours=24))
        self.assertTrue(state['attention'])
        self.assertIn('bir gündür', state['line'])
        self.assertIn('kendisi yeniden deniyor', state['line'])

    def test_older_install_without_the_new_column_is_upgraded(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE update_checks(id INTEGER PRIMARY KEY CHECK(id=1), checked TEXT NOT NULL, "
                   "version TEXT NOT NULL DEFAULT '', code INTEGER NOT NULL DEFAULT 0, run_id INTEGER NOT NULL DEFAULT 0, "
                   "error TEXT NOT NULL DEFAULT '')")
        db.execute("INSERT INTO update_checks(id,checked,error) VALUES(1,?,?)", (NOW.isoformat(), 'eski'))
        guncelleme.initialize(db)
        self.assertIn('Yeni sürüm denetimi yapılamadı', guncelleme.status(db, NOW)['line'])


class RetryTests(unittest.TestCase):
    """L13: "Güncelle"den sonra sürüm kurulmadıysa satır bir süre sonra yeniden açılır (tek dokunuş tekrar denenir)."""

    def test_unfinished_update_reopens_after_a_while(self):
        db = fresh_db()
        newer = {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}
        key = guncelleme.record(db, newer, NOW)
        owner_actions.decide(db, 'oto:' + key, 'apply')
        decided = db.execute('SELECT decided FROM owner_actions WHERE id=?', (key,)).fetchone()[0]
        when = datetime.fromisoformat(decided)
        self.assertIsNone(guncelleme.record(db, newer, when + timedelta(hours=1)))
        again = guncelleme.record(db, newer, when + timedelta(hours=guncelleme.RETRY_HOURS, minutes=1))
        self.assertTrue(again)
        item = next(i for i in owner_actions.pending(db, 'tablet') if i['remedy'] == 'guncelleme')
        self.assertIn('Önceki “Güncelle” bu sürümü kurmadı', item['detail'])
        self.assertFalse(owner_actions.notices(db))  # "Termux'ta başladı" bildirimi de kalkar
        # Kurulunca hiçbir satır kalmaz.
        guncelleme.record(db, {'version': '0.87-test.1', 'code': build_info.VERSION_CODE}, when + timedelta(hours=9))
        self.assertFalse(owner_actions.pending(db, 'tablet'))


class UpdateWiringTests(unittest.TestCase):
    def test_tick_runs_only_on_android_and_records_result(self):
        import atolye
        self.assertIsNone(atolye.update_check_tick(NOW, android=False))
        source = (TABLET / 'sunucu' / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn('update_check_tick(now)', source)
        self.assertIn('guncelleme.initialize(db)', source)

    def test_android_bridge_validates_version_and_starts_existing_termux_script(self):
        # L13: Termux komutu TermuxUpdate.java'ya taşındı (hizmet başlatır); iki dosya birlikte denetlenir.
        base = TABLET / 'app/src/main/java/sanat/meczup/tablet'
        java = (base / 'TabletActivity.java').read_text(encoding='utf-8') + (base / 'TermuxUpdate.java').read_text(encoding='utf-8')
        self.assertIn('"AtolyeUpdate"', java)
        self.assertIn('com.termux.app.RunCommandService', java)
        self.assertIn('UPDATE_VERSION.matcher(version).matches()', java)
        self.assertIn('termux_guncelle.sh', java)
        self.assertIn('MECZUP_EXPECTED_VERSION=', java)
        manifest = (TABLET / 'app/src/main/AndroidManifest.xml').read_text(encoding='utf-8')
        self.assertIn('com.termux.permission.RUN_COMMAND', manifest)
        self.assertIn('<package android:name="com.termux" />', manifest)
        # Java'daki sürüm deseni sunucununkiyle aynı.
        self.assertIn('[0-9A-Za-z][0-9A-Za-z.\\\\-]{0,31}', java)
        self.assertEqual(guncelleme.VERSION_RE.pattern, r'^[0-9A-Za-z][0-9A-Za-z.\-]{0,31}$')

    def test_today_button_waits_for_termux_before_recording_the_decision(self):
        js = (TABLET / 'sunucu' / 'web' / 'calisma.js').read_text(encoding='utf-8')
        start = js.index("item.client_device === 'update'")
        self.assertLess(start, js.index("await api('/api/model-bildirim'", start))
        self.assertIn('window.AtolyeUpdate', js)
        self.assertIn('Güncelleme yalnız tabletteki Atölye uygulamasından başlar.', js)


class SigningPasswordTests(unittest.TestCase):
    """L13 (sahip kararı 2): imza parolası cihaz kasasında; "Güncelle" tek dokunuş."""

    def test_password_goes_to_the_vault_and_never_comes_back_over_http(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / 'Meczup'
            data.mkdir()
            self.assertEqual(guncelleme.signing_state(data), 'missing')
            self.assertEqual(guncelleme.signing_password(temp), '')
            with self.assertRaises(ValueError):
                guncelleme.signing_action(data, {'action': 'signing_password', 'password': 'abc', 'confirm': 'abd'})
            with self.assertRaises(ValueError):
                guncelleme.signing_action(data, {'action': 'signing_password', 'password': 'a\nb', 'confirm': 'a\nb'})
            result = guncelleme.signing_action(data, {'action': 'signing_password', 'password': "p a'r$", 'confirm': "p a'r$"})
            self.assertEqual(result, {'signing': 'saved'})  # parola cevapta yok
            self.assertEqual(guncelleme.signing_state(data), 'saved')
            self.assertEqual(guncelleme.signing_password(temp), "p a'r$")  # Java köprüsü: files_dir/Meczup
            self.assertNotIn(b"p a'r$", b''.join(f.read_bytes() for f in data.rglob('*') if f.is_file()))
            guncelleme.signing_action(data, {'action': 'signing_forget'})
            self.assertEqual(guncelleme.signing_state(data), 'missing')

    def test_endpoint_is_tablet_only_and_today_item_carries_what_the_button_needs(self):
        import atolye
        self.assertIn('/api/guncelleme-islem', atolye.STUDIO_POST)
        phone = set().union(*(v for k, v in vars(atolye).items() if k.startswith('PHONE_') and isinstance(v, (set, dict))))
        self.assertNotIn('/api/guncelleme-islem', phone)
        source = (TABLET / 'sunucu' / 'atolye.py').read_text(encoding='utf-8')
        start = source.index("actions=[{'kind':'owner_action'")
        block = source[start:source.index('for a in owner_actions.pending', start)]
        for needed in ("'client_device'", "'subject'", "'client_open'", 'signing_state', "'Yeni sürüm'"):
            self.assertIn(needed, block)
        self.assertNotIn('getModule("guncelleme")', (TABLET / 'app/src/main/java/sanat/meczup/tablet/TabletActivity.java').read_text())

    def test_service_reads_the_vault_and_the_page_asks_once(self):
        base = TABLET / 'app/src/main/java/sanat/meczup/tablet'
        service = (base / 'WorkshopService.java').read_text(encoding='utf-8')
        self.assertIn('callAttr("paket"', service)
        self.assertIn('TermuxUpdate.intent(version, password, run, digest)', service)
        termux = (base / 'TermuxUpdate.java').read_text(encoding='utf-8')
        self.assertIn('exec bash -c', termux)  # parola süreç argümanlarından silinir
        self.assertIn('&& exit 0', termux)  # başarıda pencere kapanır, "Enter" yalnız durunca
        js = (TABLET / 'sunucu' / 'web' / 'calisma.js').read_text(encoding='utf-8')
        start = js.index("item.client_device === 'update'")
        self.assertLess(js.index("'/api/guncelleme-islem'", start), js.index('atolyeUpdate(item.subject)', start))


class UpdateLabelTests(unittest.TestCase):
    """L13 (Tur 6 küçüğü): güncelleme kartı "Otomasyon önerisi" etiketiyle gelmez (Bugün, Android bildirimi)."""

    def test_update_is_not_labelled_as_automation_suggestion(self):
        import owner_waiting
        db = fresh_db()
        guncelleme.record(db, {'version': '0.87-test.1', 'code': build_info.VERSION_CODE + 1, 'run_id': 7, 'digest': 'd' * 64}, NOW)
        texts = [str(item) for item in owner_waiting.decisions(db)]
        joined = ' '.join(texts)
        self.assertIn('Yeni sürüm 0.87-test.1 hazır', joined)
        self.assertNotIn('Otomasyon önerisi: Yeni sürüm', joined)
        js = (TABLET / 'sunucu' / 'web' / 'calisma.js').read_text(encoding='utf-8')
        self.assertIn("item.client_device === 'update' ? 'Yeni sürüm'", js)


if __name__ == '__main__':
    unittest.main()
