"""Real FFmpeg source -> JPEG/PCM -> actual Gemini request shape, mocked provider."""
import base64
import io
import json
import shutil
import unittest
from unittest.mock import patch
import wave
from datetime import datetime,timezone

import atolye
import media_review
import model_usage
import phone_deliveries
import local_studio_tools as tools
import test_episode_package as package_fixtures
from test_gel022 import identity

# Exercise the actual request builder only with its network primitive mocked.
GEMINI_CALL=atolye.ask_gemini


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'Local FFmpeg absent')
class MediaReviewTests(unittest.TestCase):
    def setUp(self):
        self.episode=package_fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work
        target=self.fx.base/'known-defect.mp4'
        tools.native(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=black:s=160x90:r=10:d=2',
            '-f','lavfi','-i','anullsrc=r=16000:cl=mono','-t','2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-c:a','aac',str(target)])
        self.video=self.fx.asset('known-defect.mp4',target.read_bytes())
        self.fx.api('/api/model-butce',{'work':self.work,'micros':1000000})
        self.data={'request_id':identity(),'work':self.work,'asset':self.video,'review_room':'Kurgu',
            'reviewer':'Görsel Yönetmen','start_ms':0,'end_ms':2000,'sample_interval_ms':1000}

    def preview(self,data=None):return media_review.preview(atolye.database,atolye.asset_root(),data or self.data,atolye.TOKEN,media_review.current_model())

    def body(self,shown):return {'work':self.work,'preview':shown['id'],'request_id':shown['id'],'approval':shown['approval'],'confirmed':True}

    def provider(self,calls):
        def request(model,method,payload,key):
            self.assertEqual(model,media_review.current_model());self.assertEqual(key,'fixture-media-key')
            parts=payload['contents'][0]['parts'];blobs=[part['inlineData'] for part in parts if 'inlineData' in part]
            self.assertEqual([row['mimeType'] for row in blobs],['image/jpeg','image/jpeg','audio/wav'])
            jpeg=base64.b64decode(blobs[0]['data']);self.assertTrue(jpeg.startswith(b'\xff\xd8'))
            image=self.fx.base/'actual-reviewed-frame.jpg';image.write_bytes(jpeg)
            gray=tools.native(['ffmpeg','-nostdin','-v','error','-i',str(image),'-frames:v','1','-vf','scale=4:4','-f','rawvideo','-pix_fmt','gray','pipe:1'])
            self.assertLess(max(gray),5)
            with wave.open(io.BytesIO(base64.b64decode(blobs[2]['data'])),'rb') as audio:
                self.assertEqual(audio.getframerate(),16000);self.assertEqual(audio.getnchannels(),1)
                self.assertEqual(set(audio.readframes(audio.getnframes())),{0})
            if method=='countTokens':return {'totalTokens':500}
            self.assertEqual(method,'generateContent');calls.append(1)
            answer=json.dumps({'summary':'Örnek kareler siyah, seçili ses dijital sessizlik içeriyor.','inconclusive':False,'findings':[
                {'at_ms':0,'evidence':'frame:0','severity':'warning','criterion':'Görsel örnek','observation':'İlk örnek kare siyah.','suggestion':'Anlatı amacıyla karşılaştır.'},
                {'at_ms':500,'evidence':'audio','severity':'warning','criterion':'Ses örneği','observation':'Seçili örnekte dijital sessizlik.','suggestion':'Kaynak ses bağlantısını kontrol et.'}]})
            return {'candidates':[{'content':{'parts':[{'text':answer}]}}],
                'usageMetadata':{'promptTokenCount':500,'candidatesTokenCount':200,'thoughtsTokenCount':0}}
        return request

    def test_actual_frames_and_audio_reach_budgeted_request_once_and_stay_suggestions(self):
        shown=self.preview();calls=[];self.assertEqual(len(shown['samples']),3)
        with patch.object(atolye,'API_KEY','fixture-media-key'),patch.object(atolye,'gemini_request',side_effect=self.provider(calls)):
            one=media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,GEMINI_CALL)
            two=media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,GEMINI_CALL)
        self.assertEqual(one,two);self.assertEqual(calls,[1]);self.assertFalse(one['current_source_stale'])
        report=one['report'];self.assertEqual(report['human_acceptance'],'pending');self.assertFalse(report['publication'])
        self.assertEqual(report['coverage']['method'],'sampled_frames_and_selected_audio')
        self.assertEqual(len(report['model_findings']['findings']),2)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM delivery_reviews').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM model_usage WHERE state='Tamamlandı'").fetchone()[0],1)

    def test_changed_media_is_rejected_before_model_call(self):
        shown=self.preview();path=atolye.asset_root()/self.video;raw=path.read_bytes();path.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        with self.assertRaisesRegex(ValueError,'kaynağı'):
            media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,lambda *a,**k:self.fail('Changed media left device'))

    def test_unseen_time_or_missing_frame_evidence_never_becomes_valid_review(self):
        shown=self.preview()
        answer=json.dumps({'summary':'Örnek dışında iddia.','inconclusive':False,'findings':[
            {'at_ms':9000,'evidence':'frame:99','severity':'error','criterion':'Uydurma','observation':'İncelenmeyen olay.','suggestion':'Örnek dışı öneri.'}]})
        result=media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,lambda *a,**k:answer)
        self.assertFalse(result['report']['model_findings']['structured']);self.assertTrue(result['report']['model_findings']['inconclusive'])
        self.assertEqual(result['report']['model_findings']['findings'],[])

    def test_producer_cannot_self_review_and_new_evidence_invalidates_phone_receipt(self):
        job=self.fx.job();self.fx.api('/api/ekip-teslim',{'job':job,'version':0,'action':'deliver','asset':self.video,'note':'Sentetik video.'})
        with self.assertRaisesRegex(ValueError,'farklı bir denetçi'):self.preview({**self.data,'job':job,'version':1,'reviewer':'Video Kurgucusu'})
        shown=self.preview({**self.data,'job':job,'version':1})
        with atolye.database() as db:before=phone_deliveries.revision(db,job,dict(db.execute('SELECT * FROM company_deliveries WHERE job=?',(job,)).fetchone()))
        media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,lambda *a,**k:'{"summary":"Örnek görüşü.","inconclusive":true,"findings":[]}')
        with atolye.database() as db:
            after=phone_deliveries.revision(db,job,dict(db.execute('SELECT * FROM company_deliveries WHERE job=?',(job,)).fetchone()))
            self.assertNotEqual(before,after)
            self.assertEqual(len(media_review.listing(db,atolye.asset_root(),self.work,job,1)['items']),1)

    def test_low_budget_probe_failure_cleans_sample_files_and_releases_lease(self):
        self.fx.api('/api/model-butce',{'work':self.work,'micros':1})
        with atolye.database() as db:before=db.execute('SELECT COUNT(*) FROM assets').fetchone()[0]
        with self.assertRaisesRegex(ValueError,'rezervasyonu'):self.preview()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0],before)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM local_resource_leases').fetchone()[0],0)
        self.assertEqual(len(list(atolye.asset_root().iterdir())),before)

    def test_live_token_reservation_cannot_exceed_frozen_preview(self):
        shown=self.preview();methods=[]
        def request(model,method,payload,key):
            methods.append(method);return {'totalTokens':10000000}
        # L5 (Ö46): ücretsiz anahtarla çağrı 0 $; rezervasyon kapısı ücretli (faturalı) anahtarda sınanır.
        with patch.object(atolye,'API_KEY','fixture-media-key'),patch.object(atolye,'API_KEY_PAID','fixture-media-key'),\
                patch.object(atolye,'gemini_request',side_effect=request):
            with self.assertRaisesRegex(ValueError,'önizlemedeki sınırı'):
                media_review.run(atolye.database,atolye.asset_root(),self.body(shown),atolye.TOKEN,GEMINI_CALL)
        self.assertEqual(methods,['countTokens'])

    def test_introductory_tariff_boundary_is_integer_and_date_pinned(self):
        class Intro(datetime):
            @classmethod
            def now(cls,tz=None):return datetime(2026,12,31,23,59,tzinfo=timezone.utc)
        class Standard(datetime):
            @classmethod
            def now(cls,tz=None):return datetime(2027,1,1,tzinfo=timezone.utc)
        with patch.object(model_usage,'datetime',Intro):
            self.assertEqual(model_usage.estimate(media_review.current_model(),1000000,1000000),4500000)
            before=model_usage.rate_fingerprint(media_review.current_model())
        with patch.object(model_usage,'datetime',Standard):
            self.assertEqual(model_usage.estimate(media_review.current_model(),1000000,1000000),9000000)
            self.assertNotEqual(before,model_usage.rate_fingerprint(media_review.current_model()))

    def test_queued_model_never_calls_after_approved_tariff_changes(self):
        import personal_runtime
        data=self.episode.model_data(False);data['operations'][0]['args']['model']=media_review.current_model()
        shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        with patch.object(model_usage,'rate_fingerprint',return_value='changed-tariff'):
            result=personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *a:self.fail('Changed tariff called model'))
        self.assertEqual(result['kind'],'blocked');self.assertIn('tarifesi değişti',result['reason'])


if __name__=='__main__':unittest.main()
