"""Yol haritası 26 · Dİ-9: Android "Paylaş → Meczup Atölye" — dosya Meczup sohbetine düşer, eser belirsizse sorar."""
import json
import os
import sys
import tempfile
import time
import unittest
import uuid
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))

import atolye
import paylasim
import sohbet_eylem
import workspace_tools as studio

ANDROID = ROOT


class PaylasimTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='', API_KEY_PAID=''))
        atolye.initialize()
        server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.address = f'http://127.0.0.1:{server.server_port}'
        with atolye.database() as db:
            self.esik = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu']})
            self.kuyu = studio.project(db, {'title': 'Kuyu', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})

    def call(self, path, body=None, content='application/json'):
        raw = None if body is None else json.dumps(body).encode() if content == 'application/json' else body
        headers = {'Authorization': f'Bearer {atolye.TOKEN}'}
        if raw is not None:
            headers['Content-Type'] = content
        with urlopen(Request(self.address + path, raw, headers), timeout=10) as response:
            return json.load(response)

    def share(self, name, body=b'veri'):
        query = urlencode({'name': name, 'chat_attach': '1', 'share': '1', 'request_id': uuid.uuid4().hex})
        return self.call('/api/eser-dosya?' + query, body, 'application/octet-stream')

    def say(self, text):
        return self.call('/api/meczup-sohbet', {'mode': 'local', 'message': text, 'request_id': uuid.uuid4().hex})

    def assets(self):
        with atolye.database() as db:
            return [(r['work'], r['name']) for r in db.execute('SELECT work,name FROM assets ORDER BY created')]

    def held(self):
        folder = atolye.asset_root() / paylasim.FOLDER
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def last_turn(self):
        with atolye.database() as db:
            return dict(db.execute('SELECT message,answer FROM meczup_conversation '
                                   'ORDER BY created DESC, rowid DESC LIMIT 1').fetchone())

    def test_unclear_share_waits_and_asks_one_line_instead_of_last_work(self):
        result = self.share('IMG-20261213-WA0004.jpg')
        self.assertTrue(result['held'])
        self.assertEqual(result['chat']['reply'], 'Paylaştığın dosyayı hangi esere ekleyeyim? Adını söylemen yeter; hiçbirine ait değilse “yeni eser” de.')
        self.assertEqual(self.assets(), [], 'son çalışılan esere sessizce bağlanmaz')
        self.assertEqual(len(self.held()), 1)
        self.assertEqual(self.last_turn()['message'], '📎 IMG-20261213-WA0004.jpg')
        self.say('Kuyu')
        self.assertEqual(self.assets(), [(self.kuyu, 'IMG-20261213-WA0004.jpg')])
        self.assertIn('“Kuyu” eserine eklendi', self.last_turn()['answer'])
        self.assertEqual(self.held(), [])

    def test_name_in_file_picks_the_work_directly(self):
        result = self.share('esik-afis.png')
        self.assertNotIn('held', result)
        self.assertEqual(self.assets(), [(self.esik, 'esik-afis.png')])
        self.assertIn('“Eşik” eserine eklendi', result['chat']['reply'])

    def test_several_shares_share_one_question(self):
        self.share('a.jpg')
        second = self.share('b.jpg')
        self.assertEqual(second['chat']['reply'], 'Paylaştığın 2 dosyayı hangi esere ekleyeyim? Adını söylemen yeter; hiçbirine ait değilse “yeni eser” de.')
        self.assertEqual(self.last_turn()['message'], '📎 a.jpg, b.jpg')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_conversation').fetchone()[0], 1)
        self.say('Eşik')
        self.assertEqual(sorted(self.assets()), [(self.esik, 'a.jpg'), (self.esik, 'b.jpg')])

    def test_no_keeps_nothing_and_old_holds_are_purged(self):
        self.share('c.jpg')
        self.say('hayır')
        self.assertEqual(self.assets(), [])
        with atolye.database() as db:
            self.assertEqual(paylasim.purge(db, atolye.asset_root()), 1)
        self.assertEqual(self.held(), [])
        self.share('d.jpg')
        [name] = self.held()
        old = time.time() - paylasim.KEEP_SECONDS - 60
        os.utime(atolye.asset_root() / paylasim.FOLDER / name, (old, old))
        with atolye.database() as db:
            self.assertEqual(paylasim.purge(db, atolye.asset_root()), 1)

    def test_share_ignores_work_sent_by_the_client(self):
        query = urlencode({'name': 'e.jpg', 'chat_attach': '1', 'share': '1', 'work': self.kuyu})
        self.assertTrue(self.call('/api/eser-dosya?' + query, b'x', 'application/octet-stream')['held'])

    def test_waiting_need_takes_the_share(self):
        with patch.object(paylasim.meczup_ihtiyac, 'waiting', return_value=[{'kind': 'need', 'work': self.kuyu}]):
            with atolye.database() as db:
                self.assertEqual(paylasim.choose_work(db, 'x.jpg'), self.kuyu)

    def test_held_file_rejects_unknown_ids(self):
        with self.assertRaises(ValueError):
            paylasim.held_file(atolye.asset_root(), json.dumps({'held': '../x', 'name': 'x'}))
        self.assertIn('paylasim', sohbet_eylem.EXTERNAL)

    def test_android_receives_shares(self):
        manifest = (ANDROID / 'app/src/main/AndroidManifest.xml').read_text(encoding='utf-8')
        for action in ('android.intent.action.SEND', 'android.intent.action.SEND_MULTIPLE'):
            self.assertIn(action, manifest)
        activity = (ANDROID / 'app/src/main/java/sanat/meczup/tablet/TabletActivity.java').read_text(encoding='utf-8')
        for piece in ('Intent.EXTRA_STREAM', 'share=1', 'chat_attach=1', 'takeShare('):
            self.assertIn(piece, activity)


if __name__ == '__main__':
    unittest.main()
