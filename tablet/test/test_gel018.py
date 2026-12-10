"""GEL-018: existing SHA-bound project comments on real archived WebM.

Small EBML marker fixture is ONLY for HTTP validation; the real Chromium suite
checks playable VP8/Opus, actual video time and audio. No provider access.
"""
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor

import atolye
import project_center
import test_workflow_operations as fixtures
from kurgu23_samples import roughcut_input
from test_gel017 import header_fixture


class KurguWebmHumanReviewTest(unittest.TestCase):
    def setUp(self):
        fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp();self.addCleanup(fx.doCleanups);self.fx=fx
        self.work=fx.work
        prepared=fx.api('/api/ajan-kurgu03',roughcut_input(fx))
        self.source=prepared['id']
        self.duration=prepared['report']['timeline']['duration_ms']
        self.video=header_fixture()
        self.asset=fx.asset('KURGU-04-review-fixture.webm',self.video)
        self.proof={'work':self.work,'source_run':self.source,
                    'asset':self.asset,'request_id':'6'*32}
        approval=fx.api('/api/kurgu-webm-onizle',self.proof)['approval']
        fx.api('/api/kurgu-webm-bagla',{**self.proof,'approval':approval,'confirmed':True})

    def comment(self,**changes):
        return self.fx.api('/api/proje-islem',{
            'work':self.work,'action':'comment',
            'request_id':'7'*32,'asset':self.asset,
            'at_ms':100,'note':'00:00,100 — konuşmacı kartını ve sesi ayrı ayrı kontrol et.',
            'make_task':False,'room':'Kurgu',**changes})

    def test_full_source_sha_check_before_playback_and_no_approval(self):
        gate=self.fx.api('/api/kurgu-webm-kontrol?'+urlencode({
            'work':self.work,'asset':self.asset}))
        self.assertTrue(gate['can_review'])
        self.assertEqual(gate['video']['sha256'],self.fx.api('/api/kurgu-webm-arsiv?'+
          urlencode({'work':self.work}))['items'][0]['digest'])
        self.assertFalse(gate['video']['header_checks']['frames_decoded'])
        self.assertFalse(gate['video']['header_checks']['audio_samples_decoded'])
        self.assertEqual(gate['source']['duration_ms'],self.duration)
        saved=self.comment()
        self.assertIsNone(saved['job'])
        self.assertEqual(saved['review_type'],'WebM zaman kodlu insan gözlemi')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs WHERE title=?',
                              ('Sürüme bağlı yorum',)).fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_deliveries WHERE asset=?',
                              (self.asset,)).fetchone()[0],0)
        history=self.fx.api('/api/proje-merkez?'+urlencode({'work':self.work}))
        item=next(x for x in history['comments'] if x['asset']==self.asset)
        self.assertEqual(item['at_ms'],100)
        self.assertEqual(item['digest'],gate['video']['sha256'])

    def test_comment_request_is_idempotent_even_if_network_response_was_lost(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda _:self.comment(),range(2)))
        self.assertEqual(results[0]['id'],results[1]['id'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM asset_comments WHERE asset=?',
                               (self.asset,)).fetchone()[0],1)
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'7'*32,
            'at_ms':200,'note':'Changed note','make_task':False,'room':'Kurgu'})

    def test_explicit_correction_creates_one_room_job_and_routes_no_auto_agent(self):
        payload={'request_id':'8'*32,'note':'Düzeltme gerekli · B konuşmacı geçişini denetle.',
                 'at_ms':150,'make_task':True,'room':'Kurgu'}
        result=self.comment(**payload)
        self.assertIsNotNone(result['job'])
        self.assertEqual(self.comment(**payload)['job'],result['job'])
        with atolye.database() as db:
            row=db.execute('SELECT work,room,agent,title,state FROM company_jobs WHERE id=?',
                           (result['job'],)).fetchone()
            self.assertEqual(row['work'],self.work)
            self.assertEqual(row['room'],'Kurgu')
            self.assertIn(row['state'],('Açık','Düzeltme istendi'))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM asset_comments WHERE job=?',
                          (result['job'],)).fetchone()[0],1)
            for table in ('publication','production_quotes','model_usage'):
                self.assertEqual(db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],0)

    def test_boundaries_wrong_work_and_non_bool_task_are_rejected(self):
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'a'*32,
            'at_ms':int(self.duration)+1,'note':'Wrong segment','make_task':False,'room':'Kurgu'})
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'b'*32,
            'at_ms':100,'note':'Bad permission','make_task':'false','room':'Kurgu'})
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'c'*32,
            'at_ms':100,'note':'Wrong room','make_task':True,'room':'social'})
        other=self.fx.api('/api/eser',{'title':'Other work','kind':'Video','rooms':['Kurgu']})['id']
        self.fx.rejected('/api/kurgu-webm-kontrol?'+urlencode({'work':other,'asset':self.asset}),None)
        self.fx.rejected('/api/proje-islem',{
            'work':other,'action':'comment','asset':self.asset,'request_id':'d'*32,
            'at_ms':100,'note':'Cross-work','make_task':False,'room':'Kurgu'})

    def test_modified_video_or_approved_source_blocks_new_review(self):
        (atolye.asset_root()/self.asset).write_bytes(self.video+b'x')
        self.fx.rejected('/api/kurgu-webm-kontrol?'+urlencode({
            'work':self.work,'asset':self.asset}),None)
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'a'*32,
            'at_ms':100,'note':'Stale','make_task':False,'room':'Kurgu'})
        (atolye.asset_root()/self.asset).write_bytes(self.video)
        with atolye.database() as db:
            report=json.loads(db.execute('SELECT report FROM agent_media_evidence WHERE run_id=?',
                            (self.source,)).fetchone()[0])
        wav=next(x for x in report['outputs'] if x['name'].endswith('.wav'))
        path=atolye.asset_root()/wav['asset']
        raw=path.read_bytes();path.write_bytes(raw+b'x')
        self.fx.rejected('/api/kurgu-webm-kontrol?'+urlencode({
            'work':self.work,'asset':self.asset}),None)
        self.fx.rejected('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':self.asset,'request_id':'e'*32,
            'at_ms':100,'note':'Stale source','make_task':False,'room':'Kurgu'})

    def test_existing_legacy_comment_and_real_review_player_are_preserved(self):
        other=self.fx.asset('legacy.txt',b'ordinary comment')
        c=self.fx.api('/api/proje-islem',{
            'work':self.work,'action':'comment','asset':other,
            'request_id':'f'*32,'at_ms':0,'note':'Existing text note',
            'make_task':False,'room':'Kurgu'})
        self.assertEqual(c['review_type'],'Dosya yorumu')
        with urlopen(Request(self.fx.address+'/kurgu-review.js'),timeout=5) as response:
            js=response.read().decode()
        self.assertIn("kurguArchiveReview",js)
        self.assertIn("'/api/kurgu-webm-kontrol'",js)
        self.assertIn("video.addEventListener('playing'",js)
        self.assertIn("action:'comment'",js)
        self.assertIn("openRoom.checked",js)
        self.assertIn("checked:false",js)
        self.assertIn("room:'Kurgu'",js)
        self.assertIn("URL.revokeObjectURL(url)",js)
        self.assertNotIn("api('/api/yayin",js)
        self.assertNotIn('getUserMedia',js)


if __name__=='__main__':
    unittest.main()
