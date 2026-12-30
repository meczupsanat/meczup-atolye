"""L21 (Ö43, Ö44): Threads yorumları okunur ve yanıtlanır; TikTok'un izin vermediği söylenir; yanıt yorumun geldiği
hesabın kimliğiyle yazılır (sanata ve tek kimliğe kodlu değil); yaygın Türkçe kalıplar kalıp sayılır."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atolye
import baglantilar
import community_sync
import hesap_kimligi
import social_accounts


class L21Comments(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()

    def test_turkish_routine_phrases(self):
        for text in ('Süper olmuş', 'Allah razı olsun', 'Çok güzel, Allah razı olsun', 'Maşallah 👌',
                     'Ellerine sağlık abi', 'Helal olsun'):
            self.assertEqual(community_sync.classify_comment(text)[0], 'routine', text)
        # Eleştiri, soru ve siyasi ad hâlâ onaya.
        self.assertEqual(community_sync.classify_comment('Süper ama ses kötü')[0], 'negative')
        self.assertEqual(community_sync.classify_comment('Süper, devamı ne zaman?')[0], 'question')
        self.assertEqual(community_sync.classify_comment('Süper, Erdoğan da böyle dedi')[0], 'sensitive')

    def test_reply_uses_the_identity_of_the_account(self):
        prompts = []
        with atolye.database() as db:
            social_accounts.save_account(db, self.data, provider='x', account_id='7', label='@kripto',
                                         room='finance', is_primary=False, access_token='t', remember=True)
            acc = db.execute("SELECT id FROM social_accounts WHERE account_id='7'").fetchone()['id']
            self.assertIn('Finans', community_sync.account_identity(db, 'X', '7'))
            hesap_kimligi.initialize(db)
            db.execute("INSERT INTO hesap_kimlikleri VALUES(?,?,?)", (acc, 'Kriptografi üzerine yazan sakin bir uzman', 'x'))
            community_sync.ingest_comments(db, self.data, platform='X', account_id='7',
                                           items=[{'remote_comment_id': 'c1', 'body': 'Süper anlatım', 'author': 'a'}],
                                           model_call=lambda p: prompts.append(p) or 'Teşekkürler.')
        self.assertIn('Kriptografi üzerine yazan sakin bir uzman', prompts[0])
        self.assertNotIn('Meczup Sanat', prompts[0])
        self.assertNotIn('dinleyici', prompts[0].lower())

    def test_threads_replies_are_read_and_answered(self):
        calls = []

        def http(url, token, method='GET', body=None, form=False):
            calls.append((method, url, body))
            if url.endswith('/threads?fields=id&limit=5'):
                return {'data': [{'id': 'p1'}]}
            if '/p1/replies' in url:
                return {'data': [{'id': 'r1', 'text': 'Çok güzel 🙏', 'username': 'okur'}]}
            if url.endswith('/threads') and method == 'POST':
                return {'id': 'creation1'}
            if url.endswith('/threads_publish'):
                return {'id': 'sent1'}
            raise AssertionError(url)
        items = community_sync.fetch_remote_comments('threads', '42', 't', http_call=http)
        self.assertEqual(items, [{'remote_comment_id': 'r1', 'parent_post_id': 'p1', 'author': 'okur',
                                  'body': 'Çok güzel 🙏'}])
        sent = community_sync.send_remote_reply('threads', '42', 't', 'r1', 'Teşekkürler', http_call=http)
        self.assertEqual(sent, 'sent1')
        self.assertEqual(calls[2][2], {'media_type': 'TEXT', 'text': 'Teşekkürler', 'reply_to_id': 'r1'})
        self.assertIn('threads_read_replies', social_accounts.OAUTH_PROVIDERS['threads']['scopes'])
        self.assertIn('threads_manage_replies', social_accounts.OAUTH_PROVIDERS['threads']['scopes'])

    def test_sync_cycle_includes_threads(self):
        with atolye.database() as db:
            social_accounts.save_account(db, self.data, provider='threads', account_id='42', label='@meczup',
                                         access_token='t', remember=True)
        seen = []

        def http(url, token, method='GET', body=None, form=False):
            seen.append(url)
            return {'data': []}
        community_sync.sync_cycle(atolye.database, self.data, http_call=http, send_live=False)
        self.assertTrue(any('graph.threads.net' in u for u in seen))

    def test_tiktok_says_it_cannot(self):
        with self.assertRaises(ValueError):
            community_sync.fetch_remote_comments('tiktok', '1', 't', http_call=lambda *a, **k: {})
        with atolye.database() as db:
            social_accounts.save_account(db, self.data, provider='tiktok', account_id='1', label='@meczup',
                                         access_token='t', remember=True)
            row = {r['key']: r for r in baglantilar.status(db, self.data)['items']}['tiktok']
        self.assertIn('TikTok yorumları okunamıyor', row['line'])


if __name__ == '__main__':
    unittest.main()
