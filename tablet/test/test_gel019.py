"""GEL-019: human-approved final-mix SRT is really source-SHA bound.

The mock EBML fixture tests only archive HTTP policy, NOT actual codecs.
Actual VP8/Opus+visible caption pixels are tested in real Chromium/FFmpeg.
"""
import hashlib
import json
import unittest
from urllib.parse import urlencode
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor

import atolye
import kurgu_captions
from kurgu23_samples import roughcut_input
from test_workflow_operations import WorkflowOperationsTest
from test_gel017 import header_fixture


VALID_SRT=('1\n00:00:00,000 --> 00:00:00,180\n'
           'A konuşmacısı.\n\n'
           '2\n00:00:00,200 --> 00:00:00,300\n'
           'B konuşmacısı.\n').encode('utf-8')


class KurguSubtitleBurnInTest(unittest.TestCase):
    def setUp(self):
        fx=WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        self.fx=fx
        self.work=fx.work
        run=fx.api('/api/ajan-kurgu03',roughcut_input(fx))
        self.assertEqual(run['report']['status'],'Hazır')
        self.run=run['id']
        self.duration=run['report']['timeline']['duration_ms']
        self.assertGreaterEqual(self.duration,301)
        self.asset=fx.asset('KURGU-07-reel-test.webm',header_fixture())
        self.srt=fx.asset('KURGU-07-final-insan.srt',VALID_SRT)
        self.digest=hashlib.sha256(VALID_SRT).hexdigest()

    def payload(self,request='a'*32,**overrides):
        return {'work':self.work,'source_run':self.run,'asset':self.asset,
                'request_id':request,'caption_asset':self.srt,
                'caption_sha256':self.digest,'caption_confirmed':True,**overrides}

    def test_valid_final_mix_srt_sha_bound_and_explicit_archive(self):
        expected=kurgu_captions.parse_srt(VALID_SRT,self.duration)
        self.assertEqual(expected['count'],2)
        self.assertEqual(expected['sha256'],self.digest)
        payload=self.payload()
        preview=self.fx.api('/api/kurgu-webm-onizle',payload)
        self.assertEqual(preview['caption']['cue_count'],2)
        self.assertEqual(preview['caption']['sha256'],self.digest)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],0)
        saved=self.fx.api('/api/kurgu-webm-bagla',{
            **payload,'approval':preview['approval'],'confirmed':True})
        self.assertEqual(saved['manifest']['caption']['sha256'],self.digest)
        self.assertFalse(saved['manifest']['caption']['alignment_verified_by_machine'])
        self.assertFalse(saved['manifest']['approved'])
        self.assertFalse(saved['manifest']['published'])
        integrity=self.fx.api('/api/kurgu-webm-kontrol?'+urlencode({
            'work':self.work,'asset':self.asset}))
        self.assertEqual(integrity['caption']['sha256'],self.digest)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_deliveries WHERE asset=?',(self.asset,)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
        archive=self.fx.api('/api/kurgu-webm-arsiv?'+urlencode({'work':self.work}))
        self.assertEqual(archive['items'][0]['manifest']['caption']['asset'],self.srt)

    def test_no_caption_legacy_flow_still_supported(self):
        data={'work':self.work,'source_run':self.run,'asset':self.asset,
              'request_id':'b'*32}
        prev=self.fx.api('/api/kurgu-webm-onizle',data)
        self.assertIsNone(prev['caption'])
        result=self.fx.api('/api/kurgu-webm-bagla',{
            **data,'approval':prev['approval'],'confirmed':True})
        self.assertIsNone(result['manifest']['caption'])
        review=self.fx.api('/api/kurgu-webm-kontrol?'+urlencode({'work':self.work,'asset':self.asset}))
        self.assertIsNone(review['caption'])

    def test_two_independent_explicit_consents_required(self):
        p=self.payload()
        self.fx.rejected('/api/kurgu-webm-onizle',{**p,'caption_confirmed':False})
        self.fx.rejected('/api/kurgu-webm-onizle',{**p,'caption_confirmed':'true'})
        self.fx.rejected('/api/kurgu-webm-onizle',{**p,'caption_asset':''})
        pre=self.fx.api('/api/kurgu-webm-onizle',p)
        self.fx.rejected('/api/kurgu-webm-bagla',{**p,'approval':pre['approval'],'confirmed':False})
        self.fx.rejected('/api/kurgu-webm-bagla',{**p,'approval':'0'*64,'confirmed':True})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],0)

    def test_stale_sha_bad_file_or_other_work_rejected(self):
        p=self.payload()
        self.fx.rejected('/api/kurgu-webm-onizle',{**p,'caption_sha256':'b'*64})
        other=self.fx.api('/api/eser',{'title':'Başka','kind':'Video','rooms':['Kurgu']})['id']
        foreign=self.fx.api('/api/eser-dosya?'+urlencode({'work':other,'name':'foreign.srt'}),binary=VALID_SRT)['id']
        self.fx.rejected('/api/kurgu-webm-onizle',{**p,'caption_asset':foreign})
        previous=self.fx.api('/api/kurgu-webm-onizle',p)
        (atolye.asset_root()/self.srt).write_bytes(VALID_SRT+b'X')
        self.fx.rejected('/api/kurgu-webm-bagla',{
            **p,'approval':previous['approval'],'confirmed':True})
        (atolye.asset_root()/self.srt).write_bytes(VALID_SRT)
        self.fx.api('/api/kurgu-webm-bagla',{
            **p,'approval':previous['approval'],'confirmed':True})
        (atolye.asset_root()/self.srt).write_bytes(VALID_SRT+b'X')
        with self.assertRaises(HTTPError) as raised:
            self.fx.api('/api/kurgu-webm-kontrol?'+urlencode({
                'work':self.work,'asset':self.asset}))
        self.assertEqual(raised.exception.code,400)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)

    def test_retries_cannot_rebind_different_caption_and_are_idempotent(self):
        p=self.payload('c'*32)
        approval=self.fx.api('/api/kurgu-webm-onizle',p)['approval']
        def run(_):
            return self.fx.api('/api/kurgu-webm-bagla',{
                **p,'approval':approval,'confirmed':True})
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(run,range(2)))
        self.assertEqual({x['replayed'] for x in results},{False,True})
        self.assertEqual(results[0]['asset'],results[1]['asset'])
        self.fx.rejected('/api/kurgu-webm-bagla',{
            **p,'caption_asset':'d'*32,'approval':approval,'confirmed':True})
        self.fx.rejected('/api/kurgu-webm-bagla',{
            **p,'caption_sha256':'d'*64,'approval':approval,'confirmed':True})
        self.fx.rejected('/api/kurgu-webm-bagla',{
            **p,'caption_confirmed':False,'approval':approval,'confirmed':True})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)

    def test_parser_rejects_overlap_html_invalid_utf8_limits_and_bad_timeline(self):
        samples=[
            b'1\n00:00:00,000 --> 00:00:00,180\nhello\n\n2\n00:00:00,150 --> 00:00:00,240\ncollision',
            b'1\n00:00:00,000 --> 00:00:00,150\n<iframe>',
            b'1\n00:00:00,000 --> 00:00:00,150\nword\x00word',
            b'1\n00:00:00,000 --> 00:00:00,150\n'+b'a'*43,
            b'2\n00:00:00,000 --> 00:00:00,150\nwrong number',
            b'1\n00:00:00,000 --> 00:00:00,150\n'+b'\xff',
            b'1\n00:00:00,000 --> 00:00:00,150\n'+b'a'*17000,
            b'1\n00:00:00,000 --> 00:00:00,150\n\n',
            ('1\n00:00:00,000 --> 00:02:00,000\nlate').encode(),
        ]
        for candidate in samples:
            with self.subTest(sample=candidate[:20]),self.assertRaises(ValueError):
                kurgu_captions.parse_srt(candidate,self.duration)
        self.assertEqual(kurgu_captions.parse_srt(
            b'\xef\xbb\xbf1\r\n00:00:00,000 --> 00:00:00,100\r\nHELLO\r\n',
            self.duration)['count'],1)

    def test_client_uses_real_canvas_frames_and_sha_server_archive(self):
        with open(atolye.WEB/'kurgu-captions.js','r',encoding='utf-8') as f:
            captions=f.read()
        with open(atolye.WEB/'kurgu.js','r',encoding='utf-8') as f:
            ui=f.read()
        self.assertIn('ctx.fillText(line,center',captions)
        self.assertIn("crypto.subtle.digest('SHA-256'",captions)
        self.assertIn('kurguCaptionFrame(ctx,canvas,position,captionOverlay)',ui)
        self.assertIn('caption_asset:captionUploaded.id',ui)
        self.assertIn('caption_confirmed:true',ui)
        self.assertNotIn("api('/api/yayin",ui)
        self.assertNotIn('getUserMedia',captions)


if __name__=='__main__':
    unittest.main()
