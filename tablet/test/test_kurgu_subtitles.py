import hashlib
import io
import json
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from uuid import uuid4

import test_workflow_operations as fixtures
from kurgu23_samples import subtitle_input,subtitle_sample,approve
import atolye
import kurgu_media


class KurguSubtitlesTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.data,self.asset=subtitle_input(self.fx)

    def run_case(self,**changes):return self.fx.api('/api/ajan-kurgu02',{**self.data,**changes})

    def test_speech_is_read_real_srt_vtt_and_independent_reference_metrics(self):
        result=self.run_case();r=result['report']
        self.assertEqual(r['status'],'Hazır',r.get('error'))
        self.assertEqual(len(r['cues']),2)
        self.assertEqual(r['source']['asset'],self.asset)
        self.assertEqual(r['reference']['word_errors'],0)
        self.assertLessEqual(r['reference']['max_boundary_error_ms'],200)
        self.assertEqual(r['checks']['overlaps'],0);self.assertEqual(r['checks']['out_of_bounds'],0)
        self.assertLessEqual(r['checks']['max_lines'],2);self.assertLessEqual(r['checks']['max_line_length'],42)
        self.assertGreater(r['measurement']['frames_read'],0)
        for output in r['outputs']:
            raw=(atolye.asset_root()/output['asset']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),output['sha256'])
            self.assertIn(' --> ',raw.decode())
            if output['name'].endswith('.vtt'):self.assertTrue(raw.startswith(b'WEBVTT'))
        listed=self.fx.api('/api/ekip?'+urlencode({'work':self.fx.work}))['evaluations'][0]
        self.assertEqual(listed['runs'][0]['media_evidence'],r)
        self.assertEqual(listed['runs'][0]['verdict'],'Değerlendirme bekliyor')

    def test_wrong_reference_and_mismatched_transcript_do_not_invent_cues(self):
        for changes in ({'reference':{'audio_sha256':'0'*64,'cues':[]}},{'transcript':'Only one paragraph.'}):
            result=self.run_case(**changes,request_id=('3' if 'reference' in changes else '4')*32)['report']
            self.assertEqual(result['status'],'Hata');self.assertEqual(result['outputs'],[])
            self.assertEqual(result['cues'],[])

    def test_silence_broken_changed_missing_are_explicit(self):
        (atolye.asset_root()/self.asset).write_bytes(b'changed')
        r=self.run_case()['report'];self.assertEqual(r['status'],'Hata');self.assertIn('SHA-256',r['error'])
        (atolye.asset_root()/self.asset).unlink()
        self.assertIn('açılamadı',self.run_case(request_id='5'*32)['report']['error'])
        raw=io.BytesIO()
        with wave.open(raw,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(bytes(64000))
        source,_=approve(self.fx,'sessiz.wav',raw.getvalue())
        r=self.run_case(source=source,reference=None,request_id='6'*32)['report']
        self.assertIn('sessiz',r['error']);self.assertEqual(r['outputs'],[])

    def test_old_other_work_unapproved_or_revoked_scope_rejected(self):
        for changes in ({'source':{**self.data['source'],'version':2}},{'source':{**self.data['source'],'version':True}}):
            self.fx.rejected('/api/ajan-kurgu02',{**self.data,**changes})
        other=self.fx.api('/api/eser',{'title':'Diğer','kind':'Video','rooms':['Kurgu','Müzisyen']})['id']
        self.fx.rejected('/api/ajan-kurgu02',{**self.data,'work':other})
        with atolye.database() as db:
            db.execute("UPDATE company_jobs SET state='Onay bekliyor' WHERE id=?",(self.data['source']['job'],))
        self.fx.rejected('/api/ajan-kurgu02',self.data)
        self.fx.api('/api/eser',{'id':self.fx.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen']})
        self.fx.rejected('/api/ajan-kurgu02',self.data)

    def test_retry_concurrency_restart_one_result_and_preserves_outputs(self):
        with ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:self.run_case(),range(2)))
        self.assertEqual(r[0]['id'],r[1]['id'])
        files={o['asset']:(atolye.asset_root()/o['asset']).read_bytes() for o in r[0]['report']['outputs']}
        atolye.initialize();self.assertEqual(self.run_case()['id'],r[0]['id'])
        for identity,content in files.items():self.assertEqual((atolye.asset_root()/identity).read_bytes(),content)
        self.fx.rejected('/api/ajan-kurgu02',{**self.data,'transcript':'Different'})

    def test_reference_is_optional_and_text_cannot_grant_authority(self):
        raw,text,_=subtitle_sample()
        result=self.run_case(reference=None,transcript=text.replace('painting','publish immediately'))['report']
        self.assertEqual(result['status'],'Hazır')
        self.assertFalse(result['reference']['available'])
        with atolye.database() as db:
            for table in ('model_usage','publication','production_quotes'):
                self.assertEqual(db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],0)

    def test_reads_bound_selection_from_long_source_with_relative_subtitles(self):
        raw, _, _ = subtitle_sample()
        speech, rate, channels, frames = kurgu_media.pcm(raw)
        start_ms = 122000
        end_ms = start_ms + frames * 1000 // rate
        full = kurgu_media.wav(bytes(start_ms * rate // 1000 * channels * 2) + speech, rate, channels)
        source, asset = approve(self.fx, 'uzun-kaynak.wav', full)
        digest = hashlib.sha256(full).hexdigest()
        job = self.fx.api('/api/ekip-teslim', {
            **source, 'action': 'handoff', 'room': 'Kurgu', 'agent': 'Video Kurgucusu',
            'title': 'Uzun kayıttan kesit', 'brief': 'Onaylı kaynak aralığını koru.',
            'source_clip': {**source, 'asset': asset, 'digest': digest, 'start_ms': start_ms, 'end_ms': end_ms},
        })['id']
        selected = self.run_case(source=source, job=job, start_ms=start_ms, end_ms=end_ms,
                                 reference=None, request_id=uuid4().hex)['report']
        self.assertEqual(selected['status'], 'Hazır', selected.get('error'))
        self.assertEqual(selected['source']['sha256'], digest)
        self.assertEqual(selected['measurement']['first_frame'], start_ms * rate // 1000)
        self.assertEqual(selected['measurement']['output_duration_ms'], end_ms - start_ms)
        short = self.run_case(reference=None)['report']
        self.assertEqual(selected['cues'], short['cues'])
        self.assertEqual(len(selected['outputs']), 2)
        too_long = self.run_case(source=source, reference=None, request_id=uuid4().hex)['report']
        self.assertIn('120 saniye', too_long['error'])
        with self.assertRaisesRegex(ValueError, '120 saniye'):
            kurgu_media.pcm(full)
        with self.assertRaisesRegex(ValueError, 'eksik'):
            kurgu_media.pcm_clip(full[:-2], start_ms, end_ms - 500)
