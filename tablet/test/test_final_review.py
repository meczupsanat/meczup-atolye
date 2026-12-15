"""PR #1 regression checks: one paid request, durable output, exact delivery version."""
import json
import sqlite3
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import test_generation_safety as safety
import atolye
import durable_files
import music_generation
import paid_requests
import production_results


class FinalReviewTest(unittest.TestCase):
    def setUp(self):
        self.safety = safety.GenerationSafetyTest('test_music_preview_consent_fingerprint_and_replay')
        self.safety.setUp()
        self.addCleanup(self.safety.doCleanups)
        self.api, self.rejected = self.safety.api, self.safety.rejected
        self.fx = self.safety.fixture

    def chat(self):
        payload = {'work':self.fx.work,'room':'Müzisyen','agent':'Müzisyen',
                   'message':'Yerel deneme.','mode':'gemini','model':'hafif','include_history':True}
        preview = self.api('/api/sohbet-onizle', payload)
        return {**payload,'approval':preview['approval'],'request_id':preview['request_id']}

    def test_chat_replay_survives_changed_history_and_restart_without_second_charge(self):
        data = self.chat()
        with patch.object(atolye, 'ask_gemini', return_value='[{"agent":"Müzisyen","text":"Deneme yanıtı."}]') as model:
            first = self.api('/api/sohbet', data)
            self.assertEqual(self.api('/api/sohbet', data), first)
            self.rejected('/api/sohbet', {**data,'message':'Farklı içerik'})
            atolye.initialize()
            self.assertEqual(self.api('/api/sohbet', data), first)
            model.assert_called_once()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM conversation').fetchone()[0], 1)

    def test_concurrent_chat_calls_dispatch_one_model_request(self):
        data = self.chat()
        started, release = threading.Event(), threading.Event()
        def reply(*args, **kwargs):
            started.set()
            self.assertTrue(release.wait(4))
            return '[{"agent":"Müzisyen","text":"Deneme yanıtı."}]'
        with patch.object(atolye, 'ask_gemini', side_effect=reply) as model, ThreadPoolExecutor() as pool:
            first = pool.submit(self.api, '/api/sohbet', data)
            try:
                self.assertTrue(started.wait(3))
                self.rejected('/api/sohbet', data)
            finally:
                release.set()
            answer = first.result(4)
            self.assertEqual(self.api('/api/sohbet', data), answer)
            model.assert_called_once()

    def test_proposal_replay_and_ambiguous_failure_never_dispatch_twice(self):
        data = {'work':self.fx.work,'room':'Kurgu','agent':'Video Kurgucusu','kind':'Video',
                'brief':'Deneme','consent':True,'request_id':uuid.uuid4().hex}
        option = {'provider':'Google Flow','model':'Veo 3.1 Lite','resolution':'720p',
                  'settings':'9:16','rationale':'Deneme','count':1,'seconds':8}
        with patch.object(atolye, 'ask_gemini', return_value=json.dumps([option])) as model:
            first = self.api('/api/uretim-oneri', data)
            self.assertEqual(self.api('/api/uretim-oneri', data), first)
            self.rejected('/api/uretim-oneri', {**data,'brief':'Değişmiş içerik'})
            model.assert_called_once()
        uncertain = {**data,'request_id':uuid.uuid4().hex}
        with patch.object(atolye, 'ask_gemini', side_effect=RuntimeError('Sonuç belirsiz.')) as model:
            self.rejected('/api/uretim-oneri', uncertain)
            self.rejected('/api/uretim-oneri', uncertain)
            model.assert_called_once()

    def test_paid_task_transport_retry_creates_only_one_queued_task(self):
        data = {'title':'Yerel görev','brief':'Deneme','mode':'gemini','consent':True,
                'work':self.fx.work,'assigned_role':'Müzisyen','request_id':uuid.uuid4().hex}
        with ThreadPoolExecutor() as pool:
            results = list(pool.map(lambda _:self.api('/api/gorev', data), range(2)))
        self.assertEqual(results[0], results[1])
        self.rejected('/api/gorev', {**data,'brief':'Farklı iş'})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0], 1)

    def test_two_workers_do_not_claim_one_task_twice(self):
        with atolye.database() as db:
            task = atolye.new_task(db, 'Yerel görev', 'Deneme', 'demo')
        started, release, stop = threading.Event(), threading.Event(), threading.Event()
        wake = threading.Event()
        wake.set()
        calls = []
        process = atolye.process
        def blocked(row):
            calls.append(row['id'])
            started.set()
            self.assertTrue(release.wait(4))
            process(row)
        with patch.object(atolye, 'WAKE', wake), patch.object(atolye, 'process', side_effect=blocked), ThreadPoolExecutor() as pool:
            workers = [pool.submit(atolye.worker, stop) for _ in range(2)]
            try:
                self.assertTrue(started.wait(3))
            finally:
                stop.set()
                wake.set()
                release.set()
            for worker in workers:
                worker.result(4)
        self.assertEqual(calls, [task])

    def test_stale_delivery_version_cannot_be_approved_or_replaced_by_recovery(self):
        job = self.fx.job()
        quote = self.safety.quote()
        with patch.object(production_results, 'attach', side_effect=ValueError('Sonradan bağla.')):
            original = self.safety.upload(quote, job=job, job_version=0)
        newer = self.fx.asset('yeni.mp4', b'onaylanacak-yeni-surum')
        self.api('/api/ekip-teslim', {'job':job,'version':0,'action':'deliver','note':'Yeni dosya','asset':newer})
        self.api('/api/uretim-sonuc-bagla', {'id':quote})
        self.rejected('/api/ekip-teslim', {'job':job,'version':0,'action':'approve'})
        versions = self.fx.details(job)['versions']
        self.assertEqual([(item['version'],item['asset']) for item in versions], [(1,newer)])
        self.assertEqual((atolye.asset_root() / original['id']).read_bytes(), b'yerel-deneme-video')
        self.fx.approve_delivery(job, 1)
        self.assertEqual(self.fx.details(job)['versions'][0]['asset'], newer)

    def test_directory_sync_failure_keeps_both_paid_outputs_for_local_recovery(self):
        data, _ = self.safety.preview()
        with patch.object(music_generation, 'render', return_value=b'ID3-local-durable') as model:
            with patch.object(durable_files, 'sync_parent', side_effect=OSError('Deneme dizin eşitleme hatası.')):
                music = self.api('/api/muzik-uret', data)
            self.assertEqual(music['state'], 'Kayıt bekliyor')
            recovered = self.api('/api/muzik-kurtar', {'id':data['request_id']})
            self.assertEqual(recovered['state'], 'Tamamlandı')
            self.api('/api/muzik-uret', data)
            model.assert_called_once()
        quote = self.safety.quote()
        with patch.object(durable_files, 'sync_parent', side_effect=OSError('Deneme dizin eşitleme hatası.')):
            video = self.safety.upload(quote)
        self.assertEqual(video['state'], 'Kayıt bekliyor')
        self.assertEqual(self.api('/api/uretim-sonuc-bagla', {'id':quote})['state'], 'Tamamlandı')
        self.assertEqual((atolye.asset_root() / video['id']).read_bytes(), b'yerel-deneme-video')

    def test_reply_record_failure_does_not_repeat_completed_model_call(self):
        data = self.chat()
        with patch.object(atolye, 'ask_gemini', return_value='[{"agent":"Müzisyen","text":"Saklanan yanıt."}]') as model:
            with patch.object(paid_requests, 'finish', side_effect=sqlite3.OperationalError('Deneme kayıt hatası.')):
                self.rejected('/api/sohbet', data)
            self.rejected('/api/sohbet', data)
            model.assert_called_once()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM conversation').fetchone()[0], 1)



class M17C4SelfRecoveryTest(FinalReviewTest):
    """M17-c4: diske inmiş müzik ve üretim sonucu işçi döngüsünde kendiliğinden kaydedilir; her kayıt bir kez denenir."""

    def test_worker_recovers_music_and_production_once_without_new_call(self):
        atolye.KENDILIGINDEN_DENENDI.clear()
        data, _ = self.safety.preview()
        with patch.object(music_generation, 'render', return_value=b'ID3-local-durable') as model:
            with patch.object(durable_files, 'sync_parent', side_effect=OSError('Deneme dizin eşitleme hatası.')):
                music = self.api('/api/muzik-uret', data)
            self.assertEqual(music['state'], 'Kayıt bekliyor')
            tried = atolye.kendiliginden_kurtar()
            self.assertIn('muzik:' + data['request_id'], tried)
            with atolye.database() as db:
                self.assertEqual(db.execute('SELECT state FROM music_requests WHERE id=?', (data['request_id'],)).fetchone()[0], 'Tamamlandı')
            self.assertEqual(atolye.kendiliginden_kurtar(), [])
            model.assert_called_once()
        quote = self.safety.quote()
        with patch.object(durable_files, 'sync_parent', side_effect=OSError('Deneme dizin eşitleme hatası.')):
            self.safety.upload(quote)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM production_results WHERE quote=?', (quote,)).fetchone()[0], 'Kayıt bekliyor')
        self.assertIn('uretim:' + quote, atolye.kendiliginden_kurtar())
        with atolye.database() as db:
            self.assertNotEqual(db.execute('SELECT state FROM production_results WHERE quote=?', (quote,)).fetchone()[0], 'Kayıt bekliyor')
