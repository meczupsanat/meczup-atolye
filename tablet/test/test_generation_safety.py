"""Paid-output lifecycle regression tests. All provider results are local fixtures."""
import json
import sqlite3
import sys
import threading
from io import BytesIO
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import backup_archive
import model_usage
import music_generation
import production_results
import workflow_operations
import test_workflow_operations as fixtures


class GenerationSafetyTest(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.enterContext(patch.object(atolye, 'API_KEY', 'local-test-key'))
        self.provider = self.enterContext(patch.object(music_generation, 'render',
            side_effect=AssertionError('Gerçek müzik sağlayıcısı çağrıldı.')))
        self.work = self.fixture.work
        self.api = self.fixture.api
        self.rejected = self.fixture.rejected

    def preview(self):
        payload = {'work': self.work, 'name': 'Eşik deneme', 'prompt': 'Yalnız yerel deneme verisi.'}
        preview = self.api('/api/muzik-onizle', payload)
        return {**payload, 'request_id': preview['request_id'], 'approval': preview['approval'], 'consent': True}, preview

    def status(self, data):
        return self.api('/api/muzik-istek?' + urlencode({'id': data['request_id']}))

    def quote(self):
        identity = self.api('/api/uretim', {'work': self.work, 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
            'title': 'Eşik deneme videosu', 'brief': 'Yerel deneme', 'kind': 'Video',
            'options': [{'provider': 'Google Flow', 'model': 'Veo 3.1 Lite', 'resolution': '720p',
                         'settings': '9:16', 'rationale': 'Deneme', 'count': 1, 'seconds': 8,
                         'certainty': 'Flow tarifesi'}]})['id']
        self.api('/api/uretim-karar', {'id': identity, 'action': 'approve', 'option': 0, 'confirmed': True})
        return identity

    def upload(self, quote, **target):
        return self.api('/api/eser-dosya?' + urlencode({'work': self.work, 'quote': quote,
                        'name': 'esik.mp4', 'actual': '10', **target}), binary=b'yerel-deneme-video')

    def quote_row(self, identity):
        return next(item for item in self.api('/api/uretim?' + urlencode({'work': self.work}))['quotes'] if item['id'] == identity)

    def test_gelmeyen_muzigi_meczup_soyler(self):  # ADR-063: Yönetim ekranındaki uyarının yeri sohbet
        data, _ = self.preview()
        with patch.object(music_generation, 'render', side_effect=RuntimeError('Sağlayıcı cevap vermedi.')):
            self.assertEqual(self.api('/api/muzik-uret', data)['state'], 'Belirsiz')
        with atolye.database() as db:
            music_generation.bildir(db, atolye.asset_root())  # ikinci bakışta yeniden söylenmez
            said = [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE '%müziği%'")]
        self.assertEqual(len(said), 1, said)
        self.assertIn('“Eşik deneme” müziği gelmedi: Sağlayıcı cevap vermedi.', said[0])
        self.assertIn('Kendim yeniden istemedim', said[0])

    def test_music_preview_consent_fingerprint_and_replay(self):
        data, preview = self.preview()
        self.assertEqual((preview['tool'], preview['model'], preview['estimate']),
                         ('Google Lyria', music_generation.MODEL, 40000))
        self.provider.assert_not_called()
        self.rejected('/api/muzik-uret', {**data, 'consent': False})
        self.rejected('/api/muzik-uret', {**data, 'prompt': 'Değişmiş metin'})
        self.rejected('/api/muzik-uret', {**data, 'approval': '0' * 64})
        with patch.object(music_generation, 'render', return_value=b'ID3-local-fixture') as provider:
            first = self.api('/api/muzik-uret', data)
            second = self.api('/api/muzik-uret', data)
            provider.assert_called_once()
        self.assertEqual(first, second)
        self.assertEqual(first['state'], 'Tamamlandı')
        self.assertEqual((atolye.asset_root() / first['asset']).read_bytes(), b'ID3-local-fixture')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_events WHERE action=?', ('Lyria taslağı kaydedildi',)).fetchone()[0], 1)

    def test_concurrent_music_replay_does_not_generate_twice(self):
        data, _ = self.preview()
        entered, release = threading.Event(), threading.Event()
        def render(*args):
            entered.set()
            self.assertTrue(release.wait(4))
            return b'ID3-concurrent'
        with patch.object(music_generation, 'render', side_effect=render) as provider, ThreadPoolExecutor() as pool:
            first = pool.submit(self.api, '/api/muzik-uret', data)
            try:
                self.assertTrue(entered.wait(3))
                second = self.api('/api/muzik-uret', data)
                self.assertEqual(second['state'], 'Çalışıyor')
                provider.assert_called_once()
            finally:
                release.set()
            self.assertEqual(first.result(4)['state'], 'Tamamlandı')

    def test_music_budget_blocks_provider_and_unknown_cost_requires_consent(self):
        data, _ = self.preview()
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': self.work, 'micros': 0})
        result = self.api('/api/muzik-uret', data)
        self.assertEqual(result['state'], 'Başlatılamadı')
        self.provider.assert_not_called()
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': self.work, 'remove': True})
        with patch.object(model_usage, 'LYRIA_CLIP', None):
            unknown, preview = self.preview()
            self.assertIsNone(preview['estimate'])
            self.rejected('/api/muzik-uret', {**unknown, 'consent': False})
            with patch.object(music_generation, 'render', return_value=b'ID3-unknown-cost') as provider:
                self.assertEqual(self.api('/api/muzik-uret', unknown)['state'], 'Tamamlandı')
                provider.assert_called_once()

    def test_music_room_closed_during_generation_keeps_result_and_charge(self):
        data, _ = self.preview()
        def render(*args):
            with atolye.database() as db:
                db.execute('UPDATE works SET rooms=? WHERE id=?', ('["Kurgu"]', self.work))
            return b'ID3-saved-even-with-room-closed'
        with patch.object(music_generation, 'render', side_effect=render) as provider:
            result = self.api('/api/muzik-uret', data)
            self.api('/api/muzik-uret', data)
            provider.assert_called_once()
        self.assertEqual(result['state'], 'Tamamlandı')
        self.assertIn('dosyalaması bekliyor', result['error'])
        self.assertTrue((atolye.asset_root() / result['asset']).is_file())
        self.assertEqual(self.api('/api/eser?' + urlencode({'work': self.work}))['assets'][0]['id'], result['asset'])
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', ('["Müzisyen","Kurgu"]', self.work))
        recovered = self.api('/api/muzik-kurtar', {'id': data['request_id']})
        self.assertEqual(recovered['error'], '')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], 1)

    def test_music_local_failure_recovery_backup_and_restart_never_reproduce(self):
        data, _ = self.preview()
        with patch.object(music_generation, 'render', return_value=b'ID3-recoverable') as provider:
            with patch.object(music_generation, 'recover', side_effect=sqlite3.OperationalError('Deneme kayıt hatası')):
                result = self.api('/api/muzik-uret', data)
            self.assertEqual(result['state'], 'Kayıt bekliyor')
            self.assertTrue(result['recoverable'])
            with self.assertRaisesRegex(ValueError, 'yerel kayıt kurtarmayı'):
                backup_archive.export_archive(atolye.DB.parent, self.fixture.base / 'incomplete.zip')
            self.assertFalse((self.fixture.base / 'incomplete.zip').exists())
            atolye.initialize()
            recovered = self.status(data)
            self.assertEqual(recovered['state'], 'Tamamlandı')
            self.assertEqual(self.api('/api/muzik-uret', data), recovered)
            provider.assert_called_once()
        backup_archive.export_archive(atolye.DB.parent, self.fixture.base / 'complete.zip')
        backup_archive.import_archive(self.fixture.base / 'complete.zip', self.fixture.base / 'restored')
        with patch.object(atolye, 'DB', self.fixture.base / 'restored' / 'atolye.sqlite3'):
            atolye.initialize()
            self.assertEqual(self.status(data)['asset'], recovered['asset'])
            self.assertEqual((atolye.asset_root() / recovered['asset']).read_bytes(), b'ID3-recoverable')

    def test_ambiguous_music_outcome_is_not_automatically_retried(self):
        data, _ = self.preview()
        with patch.object(music_generation, 'render', side_effect=RuntimeError('Sağlayıcı yanıtı belirsiz.')) as provider:
            result = self.api('/api/muzik-uret', data)
            self.assertEqual(result['state'], 'Belirsiz')
            atolye.initialize()
            self.api('/api/muzik-uret', data)
            provider.assert_called_once()
        new, _ = self.preview()
        self.assertNotEqual(new['request_id'], data['request_id'])
        self.rejected('/api/muzik-uret', {**new, 'consent': False})

    def test_music_tariff_change_requires_new_preview(self):
        data, _ = self.preview()
        with patch.object(model_usage, 'LYRIA_CLIP', 90000):
            self.rejected('/api/muzik-uret', data)
        self.provider.assert_not_called()

    def test_esik_uploaded_edit_completes_only_selected_operation_then_retries_subtitles(self):
        stages = [
            {'room':'Müzisyen','agent':'Müzisyen','title':'Ses seçkisi','brief':'Onaylı sesi seç.','review_criteria':'Sürüm belli.'},
            {'room':'Kurgu','agent':'Video Kurgucusu','title':'Kurgu ve altyazı','brief':'Sesi işle.','review_criteria':'Kurgu ve altyazı uyumlu.'},
            {'room':'social','agent':'','title':'Yayın hazırlığı','brief':'Onaya sun.'}]
        audio_job = self.api('/api/ekip-akisi', {'work':self.work,'title':'Eşik','stages':stages})['id']
        audio = self.fixture.asset('esik.wav', b'onayli-ses-deneme')
        self.api('/api/ekip-teslim', {'job':audio_job,'version':0,'action':'deliver','note':'00:00–00:02','asset':audio})
        self.fixture.approve_delivery(audio_job, 1)
        jobs = self.api('/api/ekip?' + urlencode({'work': self.work}))['jobs']
        job = next(item['id'] for item in jobs if item['parent'] == audio_job)
        edit = self.fixture.operation(job, name='Kurgu', mode='manual')
        subtitle = self.fixture.operation(job, paid=True)
        self.fixture.start(edit)
        quote = self.quote()
        video = self.upload(quote, job=job, operation=edit, operation_attempt=1)['id']
        details = self.fixture.details(job)
        self.assertEqual([item['state'] for item in details['operations']], ['Tamamlandı', 'Bekliyor'])
        self.assertEqual(details['versions'], [])
        self.assertEqual(details['source']['asset'], audio)
        saved_quote = self.quote_row(quote)
        with patch.object(workflow_operations, 'execute_demo', side_effect=RuntimeError('Altyazı zaman kodu hatası.')):
            self.assertEqual(self.fixture.start(subtitle, approve=True)['state'], 'Hata')
        before = self.fixture.preserved_rows()
        self.rejected('/api/ekip-islem-calistir', {'id':subtitle,'attempt':1})
        execute = workflow_operations.execute_demo
        with patch.object(workflow_operations, 'execute_demo', wraps=execute) as provider:
            self.fixture.start(subtitle, 1, approve=True)
            provider.assert_called_once()
            self.assertEqual(provider.call_args.args[0]['id'], subtitle)
        self.assertEqual(self.fixture.preserved_rows(), before)
        self.assertEqual(self.quote_row(quote), saved_quote)
        self.assertEqual((atolye.asset_root() / audio).read_bytes(), b'onayli-ses-deneme')
        self.assertEqual((atolye.asset_root() / video).read_bytes(), b'yerel-deneme-video')
        self.api('/api/ekip-teslim', {'job':job,'version':0,'action':'deliver','note':'Kurgu ve altyazı.','asset':video})
        self.fixture.approve_delivery(job, 1)
        jobs = self.api('/api/ekip?' + urlencode({'work': self.work}))['jobs']
        publication = next(item for item in jobs if item['parent'] == job)
        self.assertEqual((publication['room'], publication['source']['asset']), ('social', video))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0], 0)

    def test_uploaded_result_survives_attachment_failure_and_recovers_locally(self):
        job = self.fixture.job()
        operation = self.fixture.operation(job, mode='manual')
        self.fixture.start(operation)
        quote = self.quote()
        with patch.object(production_results, 'attach', side_effect=ValueError('Hedefin durumu değişti.')):
            result = self.upload(quote, job=job, operation=operation, operation_attempt=1)
        self.assertEqual(result['state'], 'Bağlantı bekliyor')
        self.assertTrue((atolye.asset_root() / result['id']).is_file())
        self.assertEqual(self.quote_row(quote)['state'], 'Tamamlandı')
        self.assertEqual(self.fixture.details(job)['operations'][0]['state'], 'Sonuç bekleniyor')
        self.api('/api/uretim-sonuc-bagla', {'id':quote})
        self.api('/api/uretim-sonuc-bagla', {'id':quote})
        self.assertEqual(self.fixture.details(job)['operations'][0]['state'], 'Tamamlandı')
        self.assertEqual(self.fixture.details(job)['versions'], [])
        self.assertEqual(self.upload(quote, job=job, operation=operation, operation_attempt=1)['id'], result['id'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0], 1)

    def test_upload_database_failure_keeps_file_and_blocks_incomplete_backup(self):
        quote = self.quote()
        with patch.object(production_results.production, 'complete', side_effect=sqlite3.OperationalError('Deneme DB hatası')):
            saved = self.upload(quote)
        self.assertEqual(saved['state'], 'Kayıt bekliyor')
        self.assertTrue((atolye.asset_root() / saved['id']).is_file())
        with self.assertRaisesRegex(ValueError, 'yerel kayıt kurtarmayı'):
            backup_archive.export_archive(atolye.DB.parent, self.fixture.base / 'incomplete.zip')
        atolye.initialize()
        self.assertEqual(self.quote_row(quote)['asset'], saved['id'])
        backup_archive.export_archive(atolye.DB.parent, self.fixture.base / 'complete.zip')

    def test_legacy_upload_still_opens_one_delivery_and_replays_safely(self):
        job = self.fixture.job()
        quote = self.quote()
        first = self.upload(quote, job=job, job_version=0)
        self.assertEqual(first['state'], 'Tamamlandı')
        second = self.upload(quote, job=job, job_version=0)
        self.assertEqual(second['id'], first['id'])
        versions = self.fixture.details(job)['versions']
        self.assertEqual([(item['version'], item['asset']) for item in versions], [(1, first['id'])])
        self.rejected('/api/uretim-sonuc-bagla', {'id':quote,'job':''})
        self.assertEqual(self.quote_row(quote)['result']['state'], 'Tamamlandı')

    def test_wrong_operation_target_is_rejected_before_accepting_result(self):
        job = self.fixture.job()
        operation = self.fixture.operation(job, mode='manual')
        quote = self.quote()
        from urllib.error import HTTPError
        with self.assertRaises(HTTPError):
            self.upload(quote, job=job, operation=operation, operation_attempt=0)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0], 0)

    def test_recovery_and_duplicate_cannot_interrupt_active_upload(self):
        quote = self.quote()
        entered, release = threading.Event(), threading.Event()
        content = b'yerel-deneme-video'
        stream = BytesIO(content)
        class BlockingStream:
            def read(inner, size):
                entered.set()
                if not release.wait(4):
                    raise TimeoutError('Yerel test beklemesi doldu.')
                return stream.read(size)
        atolye.asset_root().mkdir(exist_ok=True)
        query = {'work':self.work,'quote':quote,'name':'esik.mp4','actual':'10'}
        with ThreadPoolExecutor() as pool:
            first = pool.submit(production_results.receive, atolye.database, atolye.asset_root(),
                                query, BlockingStream(), len(content))
            try:
                self.assertTrue(entered.wait(3))
                self.rejected('/api/uretim-sonuc-bagla', {'id':quote})
                self.assertEqual(self.quote_row(quote)['result']['state'], 'Alınıyor')
                from urllib.error import HTTPError
                with self.assertRaises(HTTPError):
                    self.upload(quote)
            finally:
                release.set()
            self.assertEqual(first.result(4)['state'], 'Tamamlandı')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0], 1)
