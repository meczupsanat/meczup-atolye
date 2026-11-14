import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import backup_archive
import room_files
import workspace_tools as studio


class ProductionTest(unittest.TestCase):
    def test_approval_upload_and_portable_backup(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            with patch.object(atolye, 'DB', base / 'original' / 'atolye.sqlite3'):
                atolye.initialize()
                with atolye.database() as db:
                    work = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu']})
                server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
                worker = Thread(target=server.serve_forever, daemon=True)
                worker.start()
                address = f'http://127.0.0.1:{server.server_port}'

                def api(path, data=None, binary=None):
                    headers = {'Authorization': f'Bearer {atolye.TOKEN}'}
                    payload = binary
                    if data is not None:
                        payload = json.dumps(data).encode()
                        headers['Content-Type'] = 'application/json'
                    if binary is not None:
                        headers['Content-Type'] = 'application/octet-stream'
                    with urlopen(Request(address + path, payload, headers), timeout=5) as response:
                        return json.load(response)

                try:
                    scope = {'work': work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu'}
                    common = {'count': 2, 'seconds': 8, 'resolution': '720p',
                              'settings': '16:9', 'rationale': 'Kadraj denemesi'}
                    flow = {**common, 'provider': 'Google Flow', 'model': 'Omni Flash 1.2',
                            'certainty': 'Flow tarifesi'}
                    unknown = {**common, 'provider': 'Higgsfield', 'model': 'Seedance 2.5',
                               'certainty': 'Doğrulanamadı'}
                    with patch.object(atolye, 'ask_gemini', return_value=json.dumps([flow, unknown])) as ask:
                        with self.assertRaises(HTTPError):
                            api('/api/uretim-oneri', {**scope, 'kind': 'Video', 'brief': 'Deneme'})
                        ask.assert_not_called()
                        suggestion = api('/api/uretim-oneri', {**scope, 'kind': 'Video', 'brief': 'Deneme', 'consent': True, 'request_id':uuid.uuid4().hex})
                    self.assertEqual([item['certainty'] for item in suggestion['options']], ['Flow tarifesi'])
                    identity = api('/api/uretim', {**scope, 'title': 'Eşik klibi', 'brief': 'Deneme',
                                                  'kind': 'Video', 'options': [*suggestion['options'], unknown]})['id']
                    result_url = '/api/eser-dosya?' + urlencode({'work': work, 'quote': identity,
                                                                'name': 'esik.mp4', 'actual': '48'})
                    with self.assertRaises(HTTPError):
                        api(result_url, binary=b'deneme')
                    image = {**common, 'provider': 'Google Flow', 'model': 'Nano Banana 2 Lite',
                             'certainty': 'Flow görsel kotası'}
                    with patch.object(atolye, 'ask_gemini', return_value=json.dumps([image])):
                        suggestion = api('/api/uretim-oneri', {**scope, 'kind': 'Görsel', 'brief': 'Kapak', 'consent': True, 'request_id':uuid.uuid4().hex})
                    image_payload = {**scope, 'title': 'Eşik kapağı', 'brief': 'Kapak', 'kind': 'Görsel', **suggestion}
                    image_id = api('/api/uretim', image_payload)['id']
                    image_quote = next(item for item in api('/api/uretim?' + urlencode({'work': work}))['quotes'] if item['id'] == image_id)
                    self.assertEqual(image_quote['prepared_by'], suggestion['prepared_by'])
                    self.assertEqual(image_quote['options'][0]['total'], 0)
                    self.assertEqual(image_quote['options'][0]['quota']['count'], 2)
                    with self.assertRaises(HTTPError):
                        api('/api/uretim', {**image_payload, 'kind': 'Video'})
                    api('/api/uretim-karar', {'id': image_id, 'action': 'approve', 'option': 0, 'confirmed': True})
                    decision = {'id': identity, 'action': 'approve', 'confirmed': True}
                    with self.assertRaises(HTTPError):
                        api('/api/uretim-karar', {**decision, 'option': 1})
                    api('/api/uretim-karar', {**decision, 'option': 0})
                    asset = api(result_url, binary=b'deneme')['id']
                    repeated = api(result_url, binary=b'deneme')
                    self.assertEqual(repeated['id'], asset)
                    self.assertTrue(repeated['reused'])
                    with self.assertRaises(HTTPError):
                        api(result_url, binary=b'DENEME')
                    quote = next(item for item in api('/api/uretim?' + urlencode({'work': work}))['quotes'] if item['id'] == identity)
                    self.assertEqual((quote['state'], quote['actual'], quote['options'][0]['total']),
                                     ('Tamamlandı', 48000, 48000))
                    files = api('/api/oda-dosyalari?' + urlencode({'work': work}))['files']
                    self.assertEqual([(item['id'], item['kind']) for item in files], [(asset, 'Teslimler')])
                    path = room_files.filename(atolye.asset_root(), asset, 'esik.mp4', ('Kurgu', 'Video Kurgucusu', 'Teslimler'))
                    self.assertEqual(path.read_bytes(), b'deneme')
                    api('/api/oda-dosyalari', {**scope, 'asset': asset, 'category': 'Taslaklar'})
                    self.assertFalse(path.exists())
                    backup_archive.export_archive(atolye.DB.parent, base / 'test.zip')
                finally:
                    server.shutdown()
                    server.server_close()
                    worker.join(3)
            backup_archive.import_archive(base / 'test.zip', base / 'restored')
            with patch.object(atolye, 'DB', base / 'restored' / 'atolye.sqlite3'):
                atolye.initialize()
                restored = room_files.filename(atolye.asset_root(), asset, 'esik.mp4', ('Kurgu', 'Video Kurgucusu', 'Taslaklar'))
                self.assertEqual(restored.read_bytes(), b'deneme')
                with atolye.database() as db:
                    self.assertEqual(db.execute('SELECT state FROM production_quotes WHERE id=?', (identity,)).fetchone()[0], 'Tamamlandı')
