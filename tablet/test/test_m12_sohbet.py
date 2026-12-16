"""M12: sohbet (sahip, 5 Aralık 2026 cihaz geri bildirimi).

Gönderince kutu boşalır, Meczup cevabı Markdown'la, telefonda dosya ekleme, onay kartında ne/kimden/neden,
telefonda ayarlar ⚙ katmanı, "yarım kalan" tek satır + yeniden dene / bırak. Ekran: ``m12_sohbet_browser.cjs``.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sunucu'))
import atolye
import meczup_dialogue
import workspace_tools as studio

WEB = ROOT / 'sunucu' / 'web'


class SohbetTest(unittest.TestCase):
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
            self.work = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu', 'Tasarı']})

    def post(self, path, body, content='application/json'):
        raw = json.dumps(body).encode() if content == 'application/json' else body
        request = Request(self.address + path, raw, {'Authorization': f'Bearer {atolye.TOKEN}', 'Content-Type': content})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def test_unresolved_requests_carry_the_message_and_can_be_dismissed(self):
        with atolye.database() as db:
            for rid, state in (('a' * 32, 'uncertain'), ('b' * 32, 'pending')):
                db.execute("INSERT INTO meczup_conversation_requests(request_id,digest,state,turn,created,message) "
                           "VALUES(?,?,?,?,?,?)", (rid, 'x', state, None, studio.stamp(), 'Bölüm 2?'))
        listing = self.get_unresolved()
        self.assertEqual({r['message'] for r in listing}, {'Bölüm 2?'})
        self.assertEqual(self.post('/api/meczup-sohbet-birak', {'request_ids': ['a' * 32, 'b' * 32, 'kötü']}),
                         {'dismissed': 2})
        with atolye.database() as db:
            states = dict(db.execute('SELECT request_id,state FROM meczup_conversation_requests').fetchall())
        self.assertEqual(states, {'a' * 32: 'dismissed', 'b' * 32: 'pending'}, 'işlenen istek bırakılmaz')

    def get_unresolved(self):
        request = Request(self.address + '/api/meczup-sohbet', headers={'Authorization': f'Bearer {atolye.TOKEN}'})
        with urlopen(request, timeout=10) as response:
            return json.load(response)['unresolved_requests']

    def test_chat_attachment_goes_to_the_conversation_work_and_becomes_one_turn(self):
        # L6 (K7): eser sohbetten gelir (az önce Eşik konuşuldu); bağlam yoksa dosya bekler ve Meczup sorar
        # (test_l6_eser_yapismasi). Eskiden bağlamsız dosya da son esere sessizce giriyordu.
        with atolye.database() as db:
            db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                       ('t' * 32, 'u' * 32, 'Eşik’in güftesini konuşalım', 'Olur.', 'local', '', 0, '',
                        studio.stamp()))
        query = urlencode({'name': 'gufte.txt', 'chat_attach': '1', 'request_id': 'c' * 32})
        result = self.post('/api/eser-dosya?' + query, 'Gölgenin içinde bir ses\n'.encode(), 'application/octet-stream')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT work FROM assets WHERE id=?', (result['id'],)).fetchone()[0], self.work)
        self.assertIn('“Eşik” eserine eklendi', result['chat']['reply'])
        with atolye.database() as db:
            turn = db.execute('SELECT message,mode FROM meczup_conversation ORDER BY created DESC LIMIT 1').fetchone()
        self.assertEqual((turn['message'], turn['mode']), ('📎 gufte.txt', 'local'))

    def test_chat_attachment_cannot_carry_quote_or_job(self):
        query = urlencode({'name': 'x.txt', 'chat_attach': '1', 'work': self.work, 'quote': 'q' * 32})
        with self.assertRaises(HTTPError):
            self.post('/api/eser-dosya?' + query, b'x', 'application/octet-stream')

    def test_phone_reach(self):
        self.assertIn('/api/meczup-sohbet-birak', atolye.PHONE_CHAT_POST)
        self.assertIn('/api/eser-dosya', atolye.PHONE_CHAT_POST)

    def test_screen_sources(self):
        src = (WEB / 'meczup-dialogue.js').read_text(encoding='utf-8')
        for needle in ("message.value='';showEcho(typed);", 'function meczupMarkdown', "'Kimden kime: Sen → Meczup → '",
                       "'Neden soruluyor: '", "chat_attach:'1'", "'chat-unresolved'", "setAttribute('aria-label', 'Sohbet ayarları')"):
            self.assertIn(needle, src)
        self.assertNotIn('innerHTML', src[src.index('function meczupInline'):src.index('function meczupLaunchCard')])
        self.assertNotIn("'Bu isteğin durumunu kontrol et'", src)


if __name__ == '__main__':
    unittest.main()
