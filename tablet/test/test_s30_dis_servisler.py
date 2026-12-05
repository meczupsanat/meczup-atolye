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
