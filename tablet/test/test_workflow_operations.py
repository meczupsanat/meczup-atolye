"""Eşik operation recovery through the real HTTP handlers, using local fixtures only."""
import json
import os
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import backup_archive
import production
import workflow_operations as operations


class WorkflowOperationsTest(unittest.TestCase):
    # MECZUP_ESIK_BAGLI=1: bütün takım, sahibindeki gibi seriye bağlı Eşik'le ve ücretli anahtar varken koşar (elle yoklama).
    seri_bagi = bool(os.environ.get('MECZUP_ESIK_BAGLI'))

    def setUp(self):
        # Tam koşuda önceki testin arka plan iş parçacığı (Suno, müzik odası, Flow sesi/istemi; sonlarında
        # ``voice_sync``) bu testin veritabanına yazmasın: önce bitmelerini bekle. Yalnız test yalıtımı.
        import threading
        for stray in [t for t in threading.enumerate() if t.name in ('suno', 'muzik-odasi', 'flow-ses', 'flow-istem')]:
            try:
                stray.join(15)
            except RuntimeError:  # henüz başlamamış
                pass
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        database = patch.object(atolye, 'DB', self.base / 'data' / 'atolye.sqlite3')
        database.start()
        self.addCleanup(database.stop)
        # A fixture must never reach a real model, credit provider or publisher.
        for target in ('ask_gemini', 'send_publication'):
            guard = patch.object(atolye, target, side_effect=AssertionError('Gerçek sağlayıcı çağrıldı'))
            guard.start()
            self.addCleanup(guard.stop)
        network = patch('urllib.request.urlopen', side_effect=AssertionError('Dış ağ çağrıldı'))
        network.start()
        self.addCleanup(network.stop)
        if os.environ.get('MECZUP_ESIK_BAGLI'):
            paid = patch('autonomy_policy.paid_gemini_ready', return_value=True)
            paid.start()
            self.addCleanup(paid.stop)
        atolye.initialize()
        server = atolye.ThreadingHTTPServer(('127.0.0.1', 0), atolye.Handler)
        thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.01), daemon=True)
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close(), thread.join(2)))
        self.address = f'http://127.0.0.1:{server.server_port}'
        self.work = self.api('/api/eser', {'title': 'Eşik', 'kind': 'Video',
                                         'rooms': ['Müzisyen', 'Kurgu', 'social']})['id']
        if not self.seri_bagi:  # B6: başlangıç kararları "Eşik"i seriye bağlar; bu takım seriye bağlı olmayan bir eserle dener
            self.api('/api/hafiza-katmanlari', {'action': 'series_unlink', 'work': self.work})

    def api(self, path, data=None, binary=None):
        headers = {'Authorization': f'Bearer {atolye.TOKEN}'}
        payload = binary
        if data is not None:
            payload = json.dumps(data).encode()
            headers['Content-Type'] = 'application/json'
        if binary is not None:
            headers['Content-Type'] = 'application/octet-stream'
        with urlopen(Request(self.address + path, payload, headers), timeout=5) as response:
            return json.load(response)

    def rejected(self, path, data):
        with self.assertRaises(HTTPError) as raised:
            self.api(path, data)
        self.assertEqual(raised.exception.code, 400)
        return json.load(raised.exception)['error']

    def asset(self, name, content):
        return self.api('/api/eser-dosya?' + urlencode({'work': self.work, 'name': name}), binary=content)['id']

    def job(self):
        return self.api('/api/ekip', {'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
                                      'title': 'Eşik kurgusu', 'brief': 'Deneme'})['id']

    def operation(self, job, name='Altyazı', mode='demo', paid=False, estimate='12.5'):
        return self.api('/api/ekip-islem', {
            'job': job, 'name': name, 'mode': mode, 'tool': 'Altyazı aracı · deneme modeli',
            'paid': paid, 'estimate': estimate, 'currency': 'Deneme kredisi',
            'demo_name': 'esik.srt' if name == 'Altyazı' else 'esik.mp4',
            'demo_content': '1\n00:00:00,000 --> 00:00:02,000\nEşik deneme altyazısı\n'
                            if name == 'Altyazı' else 'Yerel kurgu deneme dosyası',
        })['id']

    def start(self, identity, attempt=0, approve=False):
        data = {'id': identity, 'attempt': attempt}
        if approve:
            data.update(approval=self.api('/api/ekip-islem-onizle', data)['approval'], confirmed=True)
        return self.api('/api/ekip-islem-calistir', data)

    def details(self, job):
        return self.api('/api/ekip?' + urlencode({'work': self.work, 'job': job}))['jobs'][0]

    def approve_delivery(self, job, version):
        self.api('/api/ekip-denetim', {'job': job, 'version': version, 'reviewer': 'Deneme denetçisi',
                                      'verdict': 'Geçti', 'note': 'Yalnız deneme dosyaları kontrol edildi.'})
        self.api('/api/ekip-teslim', {'job': job, 'version': version, 'action': 'approve'})

    def preserved_rows(self):
        with atolye.database() as db:
            return {table: [tuple(row) for row in db.execute('SELECT * FROM ' + table + ' ORDER BY rowid')]
                    for table in ('company_jobs', 'company_deliveries', 'delivery_reviews',
                                  'company_job_steps', 'company_events', 'production_quotes', 'publication')}

    def test_esik_retries_only_failed_subtitles_and_keeps_approved_audio_and_edit(self):
        stages = [
            {'room': 'Müzisyen', 'agent': 'Müzisyen', 'title': 'Ses seçkisi', 'brief': 'Sesi seç.',
             'review_criteria': 'Sürüm ve zaman kodu belli.'},
            {'room': 'Kurgu', 'agent': 'Video Kurgucusu', 'title': 'Kısa video', 'brief': 'Kurgu ve altyazı.',
             'review_criteria': 'Ses, kurgu ve altyazı eşleşiyor.'},
            {'room': 'social', 'agent': '', 'title': 'Yayın hazırlığı', 'brief': 'Onaya sun.'},
        ]
        audio_job = self.api('/api/ekip-akisi', {'work': self.work, 'title': 'Eşik kısa video', 'stages': stages})['id']
        first_audio = self.asset('esik-v1.wav', b'deneme-ses-v1')
        audio = self.asset('esik-v2.wav', b'deneme-onayli-ses-v2')
        self.api('/api/ekip-teslim', {'job': audio_job, 'version': 0, 'action': 'deliver',
                                     'note': 'İlk ses seçkisi', 'asset': first_audio})
        self.api('/api/ekip-teslim', {'job': audio_job, 'version': 1, 'action': 'revise', 'note': 'İkinci kaydı seç.'})
        self.api('/api/ekip-teslim', {'job': audio_job, 'version': 1, 'action': 'deliver',
                                     'note': 'Onaylı ses · 00:00–00:02', 'asset': audio})
        self.approve_delivery(audio_job, 2)
        jobs = self.api('/api/ekip?' + urlencode({'work': self.work}))['jobs']
        edit_job = next(job['id'] for job in jobs if job['parent'] == audio_job)
        self.assertEqual(self.details(edit_job)['source']['asset'], audio)
        self.assertEqual(self.details(edit_job)['parent_version'], 2)
        edit = self.operation(edit_job, 'Kurgu')
        subtitle = self.operation(edit_job, paid=True)
        calls = []
        execute = operations.execute_demo

        def controlled(operation):
            calls.append(operation['name'])
            if operation['name'] == 'Altyazı' and operation['attempt'] == 1:
                raise RuntimeError('Altyazı zaman kodu okunamadı.')
            return execute(operation)

        with patch.object(operations, 'execute_demo', side_effect=controlled):
            edit_asset = self.start(edit)['asset']
            # The completed video may also have an already approved production
            # quote. Its chosen option, approval and actual cost must survive.
            quote = self.api('/api/uretim', {
                'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu', 'kind': 'Video',
                'title': 'Eşik deneme üretimi', 'brief': 'Yerel test verisi',
                'options': [{'provider': 'Google Flow', 'model': 'Veo 3.1 Lite', 'resolution': '720p',
                             'settings': '9:16', 'rationale': 'Deneme', 'count': 1, 'seconds': 8,
                             'certainty': 'Flow tarifesi'}],
            })['id']
            self.api('/api/uretim-karar', {'id': quote, 'action': 'approve', 'option': 0, 'confirmed': True})
            with atolye.database() as db:
                production.complete(db, quote, edit_asset, 10000)
            self.assertEqual(self.start(subtitle, approve=True)['state'], 'Hata')
            card = self.details(edit_job)
            failed = card['operations'][1]
            self.assertEqual((failed['name'], failed['error']), ('Altyazı', 'Altyazı zaman kodu okunamadı.'))
            self.assertEqual(failed['last_success']['name'], 'Kurgu')
            self.assertEqual(failed['last_success']['asset'], edit_asset)
            blocked = next(item for item in self.api('/api/bugun')['items'] if item['id'] == edit_job)
            self.assertEqual(blocked['lane'], 'blocked')
            self.assertIn('Altyazı zaman kodu okunamadı.', blocked['detail'])
            before = self.preserved_rows()
            self.assertEqual(len(before['production_quotes']), 1)
            saved_edit = card['operations'][0]
            files = {asset: (atolye.asset_root() / asset).read_bytes() for asset in (first_audio, audio, edit_asset)}
            self.rejected('/api/ekip-teslim', {'job': edit_job, 'version': 0, 'action': 'deliver', 'note': 'Erken teslim'})
            preview = self.api('/api/ekip-islem-onizle', {'id': subtitle, 'attempt': 1})
            self.assertEqual((preview['tool'], preview['estimate'], preview['currency']),
                             ('Yerel deneme', 12500, 'Deneme kredisi'))
            self.rejected('/api/ekip-islem-calistir', {'id': subtitle, 'attempt': 1, 'paid': False})
            self.rejected('/api/ekip-islem-calistir', {'id': subtitle, 'attempt': 1, 'confirmed': True})
            self.rejected('/api/ekip-islem-calistir', {'id': subtitle, 'attempt': 1, 'approval': preview['approval']})
            self.assertEqual(calls, ['Kurgu', 'Altyazı'])
            self.assertEqual(self.preserved_rows(), before)
            result = self.api('/api/ekip-islem-calistir', {
                'id': subtitle, 'attempt': 1, 'approval': preview['approval'], 'confirmed': True})
            self.assertEqual(result['state'], 'Tamamlandı')
            self.assertEqual(calls, ['Kurgu', 'Altyazı', 'Altyazı'])
            self.assertIn('Eşik deneme altyazısı', (atolye.asset_root() / result['asset']).read_text())
            self.assertEqual(self.preserved_rows(), before)
            self.assertEqual(self.details(edit_job)['operations'][0], saved_edit)
            for asset, content in files.items():
                self.assertEqual((atolye.asset_root() / asset).read_bytes(), content)
            self.rejected('/api/ekip-islem-calistir', {'id': edit, 'attempt': 1})
            self.rejected('/api/ekip-islem-calistir', {
                'id': subtitle, 'attempt': 1, 'approval': preview['approval'], 'confirmed': True})
        self.api('/api/ekip-teslim', {'job': edit_job, 'version': 0, 'action': 'deliver',
                                     'note': 'Kurgu ve altyazı tamamlandı.', 'asset': edit_asset})
        self.approve_delivery(edit_job, 1)
        jobs = self.api('/api/ekip?' + urlencode({'work': self.work}))['jobs']
        publication = next(job for job in jobs if job['parent'] == edit_job)
        self.assertEqual((publication['room'], publication['parent_version'], publication['source']['asset']),
                         ('social', 1, edit_asset))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], 0)

    def test_manual_tool_unknown_cost_requires_fresh_approval_for_each_attempt(self):
        job = self.job()
        identity = self.operation(job, mode='manual', paid=True, estimate='')
        request = {'id': identity, 'attempt': 0}
        preview = self.api('/api/ekip-islem-onizle', request)
        self.assertTrue(preview['paid'])
        self.assertIsNone(preview['estimate'])
        self.assertEqual(preview['tool'], 'Altyazı aracı · deneme modeli')
        with patch.object(operations, 'execute_demo') as execute:
            self.rejected('/api/ekip-islem-calistir', request)
            self.rejected('/api/ekip-islem-calistir', {**request, 'approval': '0' * 64, 'confirmed': True})
            self.assertEqual(self.start(identity, approve=True)['state'], 'Sonuç bekleniyor')
            execute.assert_not_called()
            self.api('/api/ekip-islem-sonuc', {'id': identity, 'attempt': 1, 'action': 'fail', 'error': 'Araç hata verdi.'})
            self.rejected('/api/ekip-islem-calistir', {
                'id': identity, 'attempt': 1, 'approval': preview['approval'], 'confirmed': True})
            self.start(identity, 1, approve=True)
            execute.assert_not_called()
        self.rejected('/api/ekip-islem-sonuc', {'id': identity, 'attempt': 1, 'action': 'complete', 'output': 'Eski sonuç'})
        asset = self.asset('esik.srt', b'local test subtitles')
        self.api('/api/ekip-islem-sonuc', {'id': identity, 'attempt': 2, 'action': 'complete',
                                         'output': 'Deneme altyazısı', 'asset': asset})
        attempts = self.details(job)['operations'][0]['attempts']
        self.assertEqual([attempt['state'] for attempt in attempts], ['Hata', 'Tamamlandı'])
        self.assertTrue(all(attempt['approved'] for attempt in attempts))
        self.assertTrue(all(attempt['estimate'] is None for attempt in attempts))

    def test_cost_changes_invalidate_approval_and_zero_is_not_unknown(self):
        identity = self.operation(self.job(), mode='manual', paid=True, estimate='0')
        request = {'id': identity, 'attempt': 0}
        preview = self.api('/api/ekip-islem-onizle', request)
        self.assertEqual(preview['estimate'], 0)
        with atolye.database() as db:
            db.execute('UPDATE workflow_operations SET estimate=3000 WHERE id=?', (identity,))
        self.rejected('/api/ekip-islem-calistir', {**request, 'approval': preview['approval'], 'confirmed': True})
        self.start(identity, approve=True)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT estimate FROM workflow_operation_attempts').fetchone()[0], 3000)

    def test_concurrent_retries_claim_only_one_execution(self):
        job = self.job()
        identity = self.operation(job)
        with patch.object(operations, 'execute_demo', side_effect=RuntimeError('Deneme hatası')):
            self.start(identity)
        running = threading.Event()
        finish = threading.Event()
        self.addCleanup(finish.set)
        execute = operations.execute_demo

        def blocked(operation):
            running.set()
            self.assertTrue(finish.wait(3))
            return execute(operation)

        with patch.object(operations, 'execute_demo', side_effect=blocked) as runner, ThreadPoolExecutor() as pool:
            first = pool.submit(self.start, identity, 1)
            try:
                self.assertTrue(running.wait(2))
                self.rejected('/api/ekip-islem-calistir', {'id': identity, 'attempt': 1})
                runner.assert_called_once()
            finally:
                finish.set()
            self.assertEqual(first.result(3)['state'], 'Tamamlandı')
        self.assertEqual(len(self.details(job)['operations'][0]['attempts']), 2)

    def test_order_completion_and_result_scope_are_enforced_by_server(self):
        job = self.job()
        first = self.operation(job, name='Kurgu', mode='manual')
        second = self.operation(job)
        self.rejected('/api/ekip-islem-calistir', {'id': second, 'attempt': 0})
        self.start(first)
        other = self.api('/api/eser', {'title': 'Başka eser', 'kind': 'Video', 'rooms': ['Kurgu']})['id']
        foreign = self.api('/api/eser-dosya?' + urlencode({'work': other, 'name': 'baska.mp4'}), binary=b'foreign')['id']
        self.rejected('/api/ekip-islem-sonuc', {'id': first, 'attempt': 1, 'action': 'complete',
                                               'output': 'Başka eserin dosyası', 'asset': foreign})
        self.api('/api/ekip-islem-sonuc', {'id': first, 'attempt': 1, 'action': 'complete', 'output': 'Kurgu tamam.'})
        self.start(second)
        self.api('/api/ekip-teslim', {'job': job, 'version': 0, 'action': 'deliver', 'note': 'Teslim'})
        self.rejected('/api/ekip-islem', {'job': job, 'name': 'Yeni işlem', 'mode': 'manual', 'tool': 'Araç', 'paid': False})

    def test_restart_and_backup_keep_completed_outputs_and_manual_waiting(self):
        job = self.job()
        edit = self.operation(job, name='Kurgu')
        asset = self.start(edit)['asset']
        subtitle = self.operation(job)
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            operations.claim(db, {'id': subtitle, 'attempt': 0}, atolye.TOKEN)
        manual_job = self.job()
        manual = self.operation(manual_job, mode='manual', paid=True)
        self.start(manual, approve=True)
        atolye.initialize()
        failed = self.details(job)['operations'][1]
        self.assertEqual((failed['state'], failed['error']), ('Hata', operations.INTERRUPTED))
        self.assertEqual(failed['last_success']['asset'], asset)
        self.assertEqual(self.details(manual_job)['operations'][0]['state'], 'Sonuç bekleniyor')
        before = self.details(job)['operations']
        content = (atolye.asset_root() / asset).read_bytes()
        backup_archive.export_archive(atolye.DB.parent, self.base / 'snapshot.zip')
        backup_archive.import_archive(self.base / 'snapshot.zip', self.base / 'restored')
        with patch.object(atolye, 'DB', self.base / 'restored' / 'atolye.sqlite3'):
            atolye.initialize()
            self.assertEqual(self.details(job)['operations'], before)
            self.assertEqual((atolye.asset_root() / asset).read_bytes(), content)
