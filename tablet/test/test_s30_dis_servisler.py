"""S30 — dış servis bağlantıları (ağ çağrıları sahte)."""
import base64
import email
import email.policy
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import autonomy_policy
import dis_servisler as ds
import meczup_dialogue
import social_accounts
import workspace_tools as studio
from oauth_refresh import ConnectionRequired

GMAIL_SCOPE = 'https://www.googleapis.com/auth/gmail.compose'


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / 'atolye.sqlite3'

        @contextmanager
        def database():
            db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            db.row_factory = sqlite3.Row
            try:
                yield db
            finally:
                db.close()
        self.database = database
        with database() as db:
            studio.init(db)
            social_accounts.initialize(db)
            meczup_dialogue.initialize(db)
            autonomy_policy.initialize(db)
            ds.initialize(db)
        self.calls = []

    def google(self, scopes=''):
        with self.database() as db:
            social_accounts.save_account(db, self.folder, provider='youtube', account_id='UC1', label='Meczup',
                                         access_token='tok', refresh_token='ref', client_id='cid.apps',
                                         client_secret='sec', expires_in=3600, scopes=scopes)

    def fake(self, responses):
        def call(method, url, token='', body=None, **kw):
            self.calls.append((method, url, token, body))
            for key, value in responses.items():
                if url.endswith(key):
                    return value
            return {}
        return call


class ScopeTests(Base):
    def test_status_and_extension_for_legacy_connection(self):
        with self.database() as db:
            self.assertEqual(ds.status(db)['services'][0]['state'], 'bagli_degil')
        self.google()  # eski bağlantı: izin izi yok
        with self.database() as db:
            st = ds.status(db)
            self.assertEqual(st['services'][0]['state'], 'izin')
            self.assertTrue(st['google_extend'])
            with self.assertRaisesRegex(ConnectionRequired, 'genişlet'):
                ds.google_token(db, self.folder, 'gmail')
            started = ds.extend_start(db, self.folder, 'youtube', 'http://127.0.0.1:8765/oauth/callback')
        query = parse_qs(urlsplit(started['authorize_url']).query)
        self.assertEqual(query['client_id'], ['cid.apps'])
        self.assertEqual(query['include_granted_scopes'], ['true'])
        for scope in ('gmail.compose', 'drive.readonly', 'calendar.app.created', 'calendar.events.readonly', 'drive.file'):
            self.assertIn('https://www.googleapis.com/auth/' + scope, query['scope'][0])

    def test_oauth_finish_records_granted_scopes(self):
        started = social_accounts.oauth_start_platform({'provider': 'youtube', 'client_id': 'cid.apps'})
        with self.database() as db:
            social_accounts.oauth_finish_platform(
                db, self.folder, {'state': started['state'], 'code': 'c'},
                exchanger=lambda *a: {'access_token': 'new', 'refresh_token': 'r', 'expires_in': 3600,
                                      'scope': 'openid ' + GMAIL_SCOPE},
                profile_reader=lambda *a: {'account_id': 'UC1', 'label': 'Meczup'})
            self.assertIn(GMAIL_SCOPE, social_accounts.granted_scopes(db, 'youtube'))
            self.assertEqual(ds.status(db)['services'][0]['state'], 'hazir')
            self.assertEqual(ds.google_token(db, self.folder, 'gmail'), 'new')

    def test_threads_token_refreshes_itself_before_expiry(self):
        with self.database() as db:
            social_accounts.save_account(db, self.folder, provider='threads', account_id='17', label='@meczup',
                                         access_token='old', expires_in=86400)  # 1 gün kaldı (< 10 gün)
            seen = []

            def requester(url, form, headers):
                seen.append((url, form))
                return {'access_token': 'fresh', 'expires_in': 5184000}
            token, _ = social_accounts.get_valid_token(db, self.folder, 'threads', requester=requester)
        self.assertEqual(token, 'fresh')
        self.assertEqual(seen[0][0], 'https://graph.threads.net/refresh_access_token')
        self.assertEqual(seen[0][1]['grant_type'], 'th_refresh_token')


class GmailTests(Base):
    def test_draft_then_owner_send_and_discard(self):
        self.google('openid ' + GMAIL_SCOPE)
        with self.database() as db:
            identity = ds.gmail_prepare(db, {'to': 'Sponsor <is@ornek.com>', 'subject': 'İş birliği',
                                             'body': 'Merhaba,\nteşekkürler — Meczup', 'thread': 't1'})
        call = self.fake({'/drafts': {'id': 'r-1'}, '/drafts/send': {'id': 'm-1'}})
        self.assertEqual(ds.gmail_push(self.database, self.folder, identity, call=call)['state'], 'taslak')
        method, url, token, body = self.calls[0]
        self.assertEqual((method, url.split('/me/')[1], token, body['message']['threadId']), ('POST', 'drafts', 'tok', 't1'))
        raw = base64.urlsafe_b64decode(body['message']['raw'] + '==')
        parsed = email.message_from_bytes(raw, policy=email.policy.default)
        self.assertEqual((parsed['To'], parsed['Subject']), ('Sponsor <is@ornek.com>', 'İş birliği'))
        with self.database() as db:
            note = db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim'").fetchone()[0]
            self.assertIn('İş Birlikleri bildirdi', note)
            self.assertEqual(len(ds.status(db)['gmail_drafts']), 1)
        with self.assertRaisesRegex(ValueError, 'açık onay'):
            ds.gmail_send(self.database, self.folder, identity, call=call)
        self.assertEqual(len(self.calls), 1)  # onaysız hiçbir şey gönderilmedi
        ds.gmail_send(self.database, self.folder, identity, confirmed=True, call=call)
        self.assertEqual(self.calls[1][1].split('/me/')[1], 'drafts/send')
        self.assertEqual(self.calls[1][3], {'id': 'r-1'})
        with self.database() as db:
            self.assertEqual(db.execute('SELECT state FROM gmail_drafts').fetchone()[0], 'gonderildi')
            audit = db.execute("SELECT tier,decision FROM autonomy_audit_log WHERE action_kind='gmail_send'").fetchone()
            self.assertEqual(tuple(audit), (3, 'owner_approved'))
        with self.assertRaisesRegex(ValueError, 'bulunamadı'):
            ds.gmail_send(self.database, self.folder, identity, confirmed=True, call=call)

    def test_bad_address_and_missing_permission(self):
        self.google()
        with self.database() as db:
            with self.assertRaisesRegex(ValueError, 'alıcı'):
                ds.gmail_prepare(db, {'to': 'yanlis', 'subject': 'x', 'body': 'y'})
            identity = ds.gmail_prepare(db, {'to': 'a@b.co', 'subject': 'x', 'body': 'y'})
        with self.assertRaisesRegex(ConnectionRequired, 'genişlet'):
            ds.gmail_push(self.database, self.folder, identity, call=self.fake({}))
        ds.gmail_discard(self.database, self.folder, identity, call=self.fake({}))
        with self.database() as db:
            self.assertEqual(db.execute('SELECT state FROM gmail_drafts').fetchone()[0], 'silindi')


if __name__ == '__main__':
    unittest.main()


class DriveTests(unittest.TestCase):
    """Gerçek sunucu kurulumu (fikstür) + sahte Google HTTP."""

    def setUp(self):
        import json as _json
        from unittest.mock import patch
        import atolye
        import test_workflow_operations as fixtures
        self.atolye = atolye
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (_json.dumps(list(studio.ROOMS)), self.fx.work))
            social_accounts.save_account(db, atolye.DB.parent, provider='youtube', account_id='UC1', label='Meczup',
                                         access_token='tok', refresh_token='r', client_id='cid', expires_in=3600,
                                         scopes='https://www.googleapis.com/auth/drive.readonly')
        self.calls = []
        self.docx = b'PK\x03\x04 docx yerine sahte bayt'

        def call(method, url, token='', body=None, *, raw=False, **kw):
            self.calls.append((method, url))
            if '?q=' in url:
                return {'files': [
                    {'id': 'doc_000000001', 'name': 'Öbür kitap — Bölüm 1', 'mimeType': ds.DOC_MIME},
                    {'id': 'bad id', 'name': 'x', 'mimeType': 'text/plain'},
                    {'id': 'img_00000001', 'name': 'kapak.png', 'mimeType': 'image/png'}]}
            if 'fields=' in url and '/files/doc_000000001' in url:
                return {'id': 'doc_000000001', 'name': 'Öbür kitap — Bölüm 1', 'mimeType': ds.DOC_MIME}
            if 'fields=' in url and '/files/txt_00000001' in url:
                return {'id': 'txt_00000001', 'name': 'notlar.txt', 'mimeType': 'text/plain', 'size': '40'}
            if 'fields=' in url and '/files/big_00000001' in url:
                return {'id': 'big_00000001', 'name': 'büyük.pdf', 'mimeType': 'application/pdf', 'size': str(17 * 2**20)}
            if '/export?' in url:
                return self.docx
            if url.endswith('?alt=media'):
                return 'Birinci not.\nİkinci not — ğüşıöç.'.encode()
            return {}
        patcher = patch.object(ds, 'http', call)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_search_filters_and_escapes(self):
        files = self.atolye.dis_servisler_action({'action': 'drive_search', 'text': "Öbür'kitap"})['files']
        self.assertEqual([f['id'] for f in files], ['doc_000000001'])
        self.assertEqual(files[0]['type'], '.docx')
        url = self.calls[0][1]
        self.assertIn("name+contains+%27%C3%96b%C3%BCr%5C%27kitap%27", url)
        self.assertIn('trashed%3Dfalse', url)

    def test_import_text_becomes_first_version_then_only_file(self):
        first = self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': 'txt_00000001'})
        self.assertTrue(first['auto_import'])
        self.assertTrue(first.get('imported'), first)
        with self.atolye.database() as db:
            body = db.execute('SELECT body FROM document_versions WHERE work=?', (self.fx.work,)).fetchone()[0]
            self.assertIn('İkinci not', body)
        second = self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': 'txt_00000001'})
        self.assertFalse(second['auto_import'])  # metin varken yalnız dosya olarak eklenir, sürüm ezilmez
        with self.atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM document_versions WHERE work=?', (self.fx.work,)).fetchone()[0], 1)
            names = [r[0] for r in db.execute('SELECT name FROM assets WHERE work=?', (self.fx.work,))]
        self.assertEqual(names.count('notlar.txt'), 2)

    def test_google_doc_is_exported_as_docx_and_limits(self):
        self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': 'txt_00000001'})
        saved = self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': 'doc_000000001'})
        self.assertEqual((saved['name'], saved['auto_import']), ('Öbür kitap — Bölüm 1.docx', False))
        self.assertTrue(any('/export?mimeType=application%2Fvnd.openxmlformats' in u for _, u in self.calls))
        with self.assertRaisesRegex(ValueError, '16 MB'):
            self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': 'big_00000001'})
        with self.assertRaisesRegex(ValueError, 'kimliği'):
            self.atolye.dis_servisler_action({'action': 'drive_import', 'work': self.fx.work, 'file': '../x'})


class CalendarTests(Base):
    def setUp(self):
        super().setUp()
        from datetime import datetime, timedelta, timezone
        import desk_overview
        self.desk = desk_overview
        self.now = datetime(2026, 12, 5, 9, 0, tzinfo=timezone.utc)
        self.due = (self.now + timedelta(days=2)).isoformat()
        with self.database() as db:
            db.execute("INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,created,mode) "
                       "VALUES('p1','YouTube','Meczup','Eşik · Bölüm 2','',NULL,NULL,?,'Planlandı',?,'youtube_private')",
                       (self.due, self.now.isoformat()))
        self.events = {}

    def calendar_call(self):
        def call(method, url, token='', body=None, **kw):
            self.calls.append((method, url, body))
            if url.endswith('/calendars') and method == 'POST':
                return {'id': 'meczup@group.calendar.google.com'}
            if method == 'POST' and url.endswith('/events'):
                return {'id': 'ev1'}
            if method == 'PATCH':
                return {'id': 'ev1'}
            if method == 'GET' and '/calendars/primary/events?' in url:
                return {'items': [{'id': 'g1', 'summary': 'Dünya Şiir Günü provası',
                                   'start': {'dateTime': '2026-12-06T18:00:00+03:00'}},
                                  {'id': 'g2', 'status': 'cancelled', 'summary': 'x', 'start': {'date': '2026-12-07'}}]}
            return {}
        return call

    def test_needs_both_scopes_then_creates_own_calendar_and_syncs(self):
        self.google('openid https://www.googleapis.com/auth/calendar.app.created')
        self.assertIsNone(ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now))
        self.assertEqual(self.calls, [])  # okuma izni de yokken hiç çağrı yok
        self.google('https://www.googleapis.com/auth/calendar.app.created '
                    'https://www.googleapis.com/auth/calendar.events.readonly')
        result = ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now)
        self.assertEqual((result['written'], result['removed'], result['calendar']),
                         (1, 0, 'meczup@group.calendar.google.com'))
        self.assertEqual(self.calls[0][2]['summary'], 'Meczup')
        self.assertIn('/calendars/meczup%40group.calendar.google.com/events', self.calls[1][1])
        self.assertEqual(self.calls[1][2]['summary'], 'Yayın · YouTube · Eşik · Bölüm 2')
        with self.database() as db:
            self.assertIn('Takvimde: Dünya Şiir Günü provası · 2026-12-06 18:00', ds.calendar_brief(db, self.now))
            self.assertIn('Dünya Şiir Günü provası', '\n'.join(self.desk.daily_brief(db, self.now)['lines']))
        # bir saat dolmadan yeniden çalışmaz; zorla çalışınca değişmeyen yayın yeniden yazılmaz
        self.calls.clear()
        self.assertIsNone(ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now))
        again = ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now, force=True)
        self.assertEqual((again['written'], again['removed']), (0, 0))
        # yayın saati değişir → PATCH; iptal edilir → DELETE
        with self.database() as db:
            db.execute("UPDATE publication SET title='Eşik · Bölüm 2 (yeni)' WHERE id='p1'")
        ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now, force=True)
        self.assertIn('PATCH', [c[0] for c in self.calls])
        with self.database() as db:
            db.execute("UPDATE publication SET status='İptal edildi' WHERE id='p1'")
        gone = ds.calendar_sync(self.database, self.folder, call=self.calendar_call(), now=self.now, force=True)
        self.assertEqual(gone['removed'], 1)
        self.assertEqual(self.calls[-2][0], 'DELETE')


class MirrorTests(Base):
    def setUp(self):
        super().setUp()
        self.root = self.folder / 'eserler'
        self.root.mkdir()
        with self.database() as db:
            db.execute("INSERT INTO works(id,title,kind,rooms,created) VALUES('w1','Eşik','Video','[]',?)", (studio.stamp(),))
            db.execute("INSERT INTO assets VALUES('a1','w1','eşik-reels.mp4',4,NULL,?)", (studio.stamp(),))
            for pid, plat in (('p1', 'Instagram'), ('p2', 'YouTube')):
                db.execute("INSERT INTO publication(id,platform,account,title,body,work,asset,due,status,created,mode) "
                           "VALUES(?,?,'Meczup','Eşik','Bir eşikte durdum.','w1','a1','2026-12-05T10:00:00+00:00',"
                           "'Gönderiliyor',?,'instagram_reel')", (pid, plat, studio.stamp()))
        (self.root / 'a1').write_bytes(b'MP4!')

    def meta(self, scopes):
        with self.database() as db:
            social_accounts.save_account(db, self.folder, provider='instagram', account_id='ig1', label='meczup',
                                         page_id='pg1', access_token='user', client_id='app', client_secret='s',
                                         expires_in=60 * 86400, scopes=scopes)

    def finish(self, pid, status='Reels yayımlandı'):
        with self.database() as db:
            db.execute("UPDATE publication SET status=? WHERE id=?", (status, pid))
            return ds.on_published(db, pid)

    def test_instagram_reel_goes_to_page_with_same_decision(self):
        self.meta('instagram_basic,pages_show_list')  # izin yok → kuyruk yok
        self.assertIsNone(self.finish('p1'))
        with self.database() as db:
            self.assertTrue(ds.status(db)['meta_extend'])
            db.execute("UPDATE publication SET status='Gönderiliyor' WHERE id='p1'")
        self.meta('instagram_basic,pages_show_list,pages_manage_posts')
        self.assertEqual(self.finish('p1'), 'facebook')
        self.assertIsNone(self.finish('p2', 'Yayımlandı'))  # YouTube'un ikinci yeri yok
        with self.database() as db:
            self.assertIsNone(ds.on_published(db, 'p1'))  # aynı yayın iki kez kuyruğa girmez
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meta_mirror').fetchone()[0], 1)

        def call(method, url, token='', body=None, headers=None, **kw):
            self.calls.append((method, url, token, body, headers))
            if url.startswith(ds.GRAPH + 'pg1?'):
                return {'access_token': 'page-token'}
            return {'id': 'vid9'}
        done = ds.run_mirrors(self.database, self.folder, self.root, call=call)
        self.assertEqual(done[0]['state'], 'tamam', done)
        method, url, token, body, headers = self.calls[1]
        self.assertEqual((method, url, token), ('POST', ds.GRAPH_VIDEO + 'pg1/videos', 'page-token'))
        self.assertIn(b'name="description"\r\n\r\nBir e\xc5\x9fikte durdum.', body)
        self.assertIn(b'MP4!', body)
        self.assertTrue(headers['Content-Type'].startswith('multipart/form-data; boundary='))
        self.assertEqual(ds.run_mirrors(self.database, self.folder, self.root, call=call), [])

    def test_toggle_off_and_failure_is_told_once(self):
        self.meta('pages_manage_posts')
        with self.database() as db:
            ds.set_mirror(db, 'facebook', False)
        self.assertIsNone(self.finish('p1'))
        with self.database() as db:
            ds.set_mirror(db, 'facebook', True)
            db.execute("UPDATE publication SET status='Gönderiliyor' WHERE id='p1'")
        self.finish('p1')

        def broken(method, url, token='', body=None, **kw):
            raise ds.ServiceError('Servis HTTP 500 döndü.')
        done = ds.run_mirrors(self.database, self.folder, self.root, call=broken)
        self.assertEqual(done[0]['state'], 'hata')
        with self.database() as db:
            notes = [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim'")]
            self.assertEqual(len(notes), 1)
            self.assertIn('Facebook Sayfası paylaşımı gitmedi', notes[0])
            self.assertEqual(ds.status(db)['mirror_recent'][0]['state'], 'hata')


class ThreadsTests(MirrorTests):
    def test_instagram_reel_goes_to_page_with_same_decision(self):
        pass  # MirrorTests'te sınandı

    def test_toggle_off_and_failure_is_told_once(self):
        pass

    def test_x_text_goes_to_threads_and_long_text_is_not_cut(self):
        with self.database() as db:
            social_accounts.save_account(db, self.folder, provider='threads', account_id='1789', label='@meczup',
                                         access_token='th', expires_in=60 * 86400)
            db.execute("UPDATE publication SET platform='X', asset=NULL, body='Kısa bir dize.' WHERE id='p1'")
            db.execute("UPDATE publication SET platform='X', asset=NULL, body=? WHERE id='p2'", ('ş' * 501,))
            self.assertTrue(ds.status(db)['mirrors']['threads']['ready'])
        self.assertEqual(self.finish('p1', 'Yayımlandı'), 'threads')
        self.assertEqual(self.finish('p2', 'Yayımlandı'), 'threads')

        def call(method, url, token='', body=None, **kw):
            self.calls.append((method, url, token, body))
            return {'id': '555'} if url.endswith('/threads') else {'id': '777'}
        done = {d['state'] for d in ds.run_mirrors(self.database, self.folder, self.root, call=call)}
        self.assertEqual(done, {'tamam', 'hata'})
        self.assertEqual([c[1] for c in self.calls], [ds.THREADS + '1789/threads', ds.THREADS + '1789/threads_publish'])
        self.assertEqual(self.calls[0][3], {'media_type': 'TEXT', 'text': 'Kısa bir dize.'})
        self.assertEqual(self.calls[1][3], {'creation_id': '555'})
        with self.database() as db:
            failed = db.execute("SELECT result FROM meta_mirror WHERE state='hata'").fetchone()[0]
        self.assertIn('Kesmedim', failed)


class EvdsTests(Base):
    RAW = (b'{"totalCount":3,"items":[{"Tarih":"03-12-2026","TP_MK_F_BILESIK":"10210.5","UNIXTIME":{"$numberLong":"1"}},'
           b'{"Tarih":"04-12-2026","TP_MK_F_BILESIK":"10302.25"},{"Tarih":"05-12-2026","TP_MK_F_BILESIK":null}]}')

    def test_series_is_fetched_only_with_key_and_key_goes_in_header(self):
        import finance_desk as fd
        seen = []

        def fetch(url, headers=None):
            seen.append((url, headers))
            if 'evds' in url:
                return self.RAW
            raise OSError('ağ yok')
        data, errors = fd.fetch_all(fetch)
        self.assertNotIn('BIST100', data)
        self.assertNotIn('BIST100', errors)  # anahtar yokken hata da sayılmaz
        self.assertFalse(any('evds' in u for u, _ in seen))
        seen.clear()
        data, errors = fd.fetch_all(fetch, evds={'key': 'AbC123xyz', 'series': 'TP.MK.F.BILESIK'})
        self.assertEqual(data['BIST100'], {'2026-12-03': 10210.5, '2026-12-04': 10302.25})
        url, headers = next((u, h) for u, h in seen if 'evds' in u)
        self.assertEqual(headers, {'key': 'AbC123xyz'})
        self.assertNotIn('AbC123xyz', url)
        self.assertIn('series=TP.MK.F.BILESIK&startDate=', url)
        self.assertEqual(fd.resolve_instrument('BIST 100'), 'BIST100')

    def test_save_tries_once_and_keeps_only_working_key(self):
        import secret_store
        with self.assertRaisesRegex(ValueError, 'Profilim'):
            ds.evds_save(self.folder, {'key': 'kötü anahtar!'})
        with self.assertRaisesRegex(ds.ServiceError, 'boş'):
            ds.evds_save(self.folder, {'key': 'AbC123xyz', 'series': 'TP.YOK.SERI'},
                         fetch=lambda url, headers=None: self.RAW)
        self.assertIsNone(secret_store.get_secret(self.folder, 'evds'))
        res = ds.evds_save(self.folder, {'key': 'AbC123xyz'}, fetch=lambda url, headers=None: self.RAW)
        self.assertEqual((res['last_day'], res['last'], res['series']), ('2026-12-04', 10302.25, 'TP.MK.F.BILESIK'))
        with self.database() as db:
            self.assertEqual(ds.status(db, self.folder)['evds']['series'], 'TP.MK.F.BILESIK')
        ds.evds_forget(self.folder)
        self.assertIsNone(ds.evds_config(self.folder))


class DistributionTests(unittest.TestCase):
    def setUp(self):
        import io
        import json as _json
        import atolye
        import project_center
        import test_workflow_operations as fixtures
        from PIL import Image
        self.atolye, self.pc = atolye, project_center
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        img = io.BytesIO()
        Image.new('RGB', (1000, 1000), (20, 30, 40)).save(img, 'PNG')
        self.png = img.getvalue()
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (_json.dumps(list(studio.ROOMS)), self.fx.work))

    def save(self, name, data):
        with self.atolye.database() as db:
            return self.pc.save_file(db, self.atolye.asset_root(), self.fx.work, name, data, room='Müzisyen', agent='Müzisyen')

    def package(self):
        import io
        import zipfile
        res = self.atolye.dis_servisler_action({'action': 'dist_package', 'work': self.fx.work})
        with self.atolye.database() as db:
            data = self.pc.asset(db, self.atolye.asset_root(), self.fx.work, res['asset'])
        with zipfile.ZipFile(io.BytesIO((self.atolye.asset_root() / data['id']).read_bytes())) as zf:
            return res, {n: zf.read(n) for n in zf.namelist()}

    def test_lossless_audio_cover_check_and_card(self):
        import json as _json
        with self.assertRaisesRegex(ValueError, 'ses dosyası yok'):
            self.atolye.dis_servisler_action({'action': 'dist_package', 'work': self.fx.work})
        self.save('eşik-final.wav', b'RIFF....WAVEfmt ')
        self.save('kapak.png', self.png)
        self.save('eşik-söz.txt', 'Zamanın sonsuzluğunu ararken\nbir eşikte durdum.'.encode())
        res, files = self.package()
        self.assertEqual(sorted(files), ['00-kunye.json', '00-kunye.txt', '01-ses.wav', '02-kapak.png', '03-soz.txt'])
        self.assertEqual(files['01-ses.wav'], b'RIFF....WAVEfmt ')
        meta = _json.loads(files['00-kunye.json'])
        self.assertEqual((meta['sanatci'], meta['yapay_zeka'], meta['isrc']), ('Meczup', False, ''))
        self.assertIn('Kapak 1000×1000', ' '.join(res['missing']))
        self.assertIn('bir eşikte durdum', files['03-soz.txt'].decode())
        with self.atolye.database() as db:
            note = db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY rowid DESC").fetchone()[0]
            room = db.execute('SELECT room FROM room_files WHERE asset=?', (res['asset'],)).fetchone()[0]
        self.assertIn('Müzik Atölyesi bildirdi', note)
        self.assertIn('Yükleme sende', note)
        self.assertEqual(room, 'Müzisyen')
        _, again = self.package()  # paket kendini yeniden pakete koymaz
        self.assertNotIn('dağıtım paketi', ' '.join(again))

    def test_lossy_audio_without_ffmpeg_is_flagged(self):
        from unittest.mock import patch
        self.save('suno.mp3', b'ID3 sahte mp3')
        with patch.object(ds, '_to_wav', lambda path: None):
            res, files = self.package()
        self.assertIn('01-ses.mp3', files)
        self.assertTrue(any('WAV yok' in n for n in res['missing']))
        self.assertTrue(any('Kapak yok' in n for n in res['missing']))
