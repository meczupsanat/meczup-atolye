"""Paired-phone delivery decisions through actual handlers, fixture files only."""
import hashlib
import json
import sqlite3
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import paid_requests
import phone_deliveries


class PhoneDeliveriesTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.api,self.work=self.fx.api,self.fx.work
        self.server=atolye.ThreadingHTTPServer(('127.0.0.1',0),atolye.PhoneHandler)
        thread=threading.Thread(target=lambda:self.server.serve_forever(poll_interval=.01),daemon=True);thread.start()
        self.addCleanup(lambda:(self.server.shutdown(),self.server.server_close(),thread.join(2)))
        self.address='http://127.0.0.1:'+str(self.server.server_port)
        self.enterContext(patch.object(atolye,'PHONE_LAN_URL',self.address+'/telefon'))
        self.code=self.api('/api/telefon-eslestir',{'action':'pair'})['code']

    def phone(self,path,data=None,code=None,raw=False):
        headers={'Authorization':'Bearer '+(self.code if code is None else code)}
        if data is not None:headers['Content-Type']='application/json'
        request=fixtures.Request(self.address+path,json.dumps(data).encode() if data is not None else None,headers)
        with fixtures.urlopen(request,timeout=5) as response:
            return (response.read(),dict(response.headers)) if raw else json.load(response)

    def rejected(self,path,data=None,status=400,**kwargs):
        with self.assertRaises(fixtures.HTTPError) as raised:self.phone(path,data,**kwargs)
        self.assertEqual(raised.exception.code,status)
        return json.load(raised.exception)['error']

    def review(self,job,version):
        self.api('/api/ekip-denetim',{'job':job,'version':version,'reviewer':'Bağımsız örnek denetçi',
            'verdict':'Geçti','note':'Örnek dosya ve sürüm kontrol edildi.'})

    def pending(self,review=True,workflow=False):
        if workflow:
            first=self.api('/api/ekip-akisi',{'work':self.work,'title':'Telefon deneme akışı','stages':[
                {'room':'Kurgu','agent':'Video Kurgucusu','title':'Kısa video','brief':'Onaylı örnek teslim','review_criteria':'Sürüm belli.'},
                {'room':'social','agent':'Sosyal Medya Koordinatörü','title':'Yayın hazırlığı','brief':'Ayrı yayın onayına sun.'}]})['id']
        else:first=self.api('/api/ekip',{'work':self.work,'room':'Kurgu','agent':'Video Kurgucusu',
            'title':'Telefon teslimi','brief':'Örnek metni incele.','review_criteria':'Dosya ve sürümü kontrol et.'})['id']
        asset=self.fx.asset('esik-v1.txt',b'fixture delivery version one')
        self.api('/api/ekip-teslim',{'job':first,'version':0,'action':'deliver','asset':asset,'note':'İncelenecek örnek v1.'})
        if review:self.review(first,1)
        return first,asset

    def detail(self,job,version=None):
        return self.phone('/api/telefon-teslim?'+urlencode({'job':job,**({'version':version} if version is not None else {})}))

    def body(self,detail,action='approve',note='',**extra):
        return {'job':detail['job'],'version':detail['version'],'review':detail['review'],'action':action,
                'note':note,'confirmed':True,'request_id':uuid.uuid4().hex,**extra}

    def download(self,detail,asset):
        return self.phone('/api/telefon-teslim-dosya?'+urlencode({'job':detail['job'],'version':detail['version'],
             'review':detail['review'],'asset':asset}),raw=True)

    def newer(self,job):
        self.api('/api/ekip-teslim',{'job':job,'version':1,'action':'revise','note':'Yeni sürüm gerekli.'})
        asset=self.fx.asset('esik-v2.txt',b'fixture delivery version two')
        self.api('/api/ekip-teslim',{'job':job,'version':1,'action':'deliver','asset':asset,'note':'İncelenecek örnek v2.'})
        self.review(job,2)
        return asset

    def counts(self,job):
        with atolye.database() as db:
            return (db.execute('SELECT COUNT(*) FROM company_jobs WHERE parent=?',(job,)).fetchone()[0],
                    db.execute("SELECT COUNT(*) FROM company_events WHERE subject=? AND action='Telefondan ekip kararı'",(job,)).fetchone()[0])

    def test_paired_phone_reviews_exact_audio_version_delivery_and_subtitle_files_only(self):
        audio_job=self.api('/api/ekip',{'work':self.work,'room':'Müzisyen','agent':'Müzisyen','title':'Ses','brief':'Örnek ses seç.'})['id']
        old=self.fx.asset('ses-v1.wav',b'fixture old audio');audio=self.fx.asset('ses-v2.wav',b'fixture approved audio')
        self.api('/api/ekip-teslim',{'job':audio_job,'version':0,'action':'deliver','note':'İlk ses','asset':old})
        self.api('/api/ekip-teslim',{'job':audio_job,'version':1,'action':'revise','note':'v2 gerekli'})
        self.api('/api/ekip-teslim',{'job':audio_job,'version':1,'action':'deliver','note':'Ses v2 · 3–18 saniye','asset':audio})
        self.fx.approve_delivery(audio_job,2)
        job=self.api('/api/ekip-teslim',{'job':audio_job,'version':2,'action':'handoff','room':'Kurgu','agent':'Video Kurgucusu',
                                      'title':'Kısa video','brief':'Ses v2 kullan.'})['id']
        subtitle=self.fx.operation(job);subtitle_asset=self.fx.start(subtitle)['asset']
        video=self.fx.asset('kurgu.mp4',b'fixture video');unrelated=self.fx.asset('ilgisiz.txt',b'not part of this delivery')
        self.api('/api/ekip-teslim',{'job':job,'version':0,'action':'deliver','note':'Örnek kurgu','asset':video})
        self.review(job,1);detail=self.detail(job)
        self.assertEqual(detail['source']['version'],2)
        self.assertEqual({item['asset'] for item in detail['files']},{audio,video,subtitle_asset})
        self.assertEqual(self.download(detail,audio)[0],b'fixture approved audio')
        for asset in (old,unrelated):
            self.rejected('/api/telefon-teslim-dosya?'+urlencode({'job':job,'version':1,'review':detail['review'],'asset':asset}))
        self.rejected('/api/eser-indir?'+urlencode({'id':audio}),status=404)
        listed=self.phone('/api/telefon-teslimler')['items'];self.assertEqual(listed[0]['version'],1)
        self.assertEqual(self.phone('/api/atolye')['team_deliveries'][0]['id'],job)

    def test_unauthorized_admin_token_revocation_and_other_session_cannot_use_review(self):
        job,asset=self.pending();detail=self.detail(job)
        for code in ('','not-paired',atolye.TOKEN):
            self.rejected('/api/telefon-teslimler',code=code,status=401)
            self.rejected('/api/telefon-teslim-karar',self.body(detail),code=code,status=401)
        self.api('/api/telefon-eslestir',{'action':'revoke'})
        self.rejected('/api/telefon-teslim-karar',self.body(detail),status=401)
        self.rejected('/api/telefon-teslim-dosya?'+urlencode({'job':job,'review':detail['review'],'asset':asset}),status=401)
        self.code=self.api('/api/telefon-eslestir',{'action':'pair'})['code']
        self.rejected('/api/telefon-teslim-karar',self.body(detail))
        fresh=self.detail(job);self.phone('/api/telefon-teslim-karar',self.body(fresh))
        self.assertEqual(self.fx.details(job)['state'],'Onaylandı')

    def test_open_v1_screen_cannot_approve_or_relabel_new_v2(self):
        job,_=self.pending(workflow=True);old=self.detail(job);asset=self.newer(job)
        self.assertNotEqual(self.phone('/api/telefon-teslimler')['items'][0]['revision'],old['revision'])
        self.rejected('/api/telefon-teslim-karar',self.body(old))
        self.rejected('/api/telefon-teslim-karar',self.body(old,version=2))
        self.rejected('/api/telefon-teslim?'+urlencode({'job':job,'version':1}))
        self.assertEqual(self.counts(job),(0,0))
        current=self.detail(job);self.assertEqual(current['delivery']['asset'],asset)
        self.phone('/api/telefon-teslim-karar',self.body(current));self.assertEqual(self.counts(job),(1,1))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT parent_version FROM company_jobs WHERE parent=?',(job,)).fetchone()[0],2)

    def test_same_decision_concurrently_and_after_restart_creates_one_handoff(self):
        job,_=self.pending(workflow=True);data=self.body(self.detail(job))
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:self.phone('/api/telefon-teslim-karar',data),range(2)))
        self.assertEqual({result['version'] for result in results},{1})
        self.assertEqual({result['replayed'] for result in results},{True,False});self.assertEqual(self.counts(job),(1,1))
        atolye.initialize()
        with patch.object(atolye,'TOKEN','new-server-secret-after-restart'):
            self.assertTrue(self.phone('/api/telefon-teslim-karar',data)['replayed'])
        self.assertEqual(self.counts(job),(1,1))
        self.rejected('/api/telefon-teslim-karar',{**data,'note':'same ID different content'})

    def test_replayed_v1_revision_does_not_revise_new_v2(self):
        job,_=self.pending();data=self.body(self.detail(job),'revise','Zamanlamayı düzelt.')
        self.phone('/api/telefon-teslim-karar',data)
        asset=self.fx.asset('duzeltilmis.txt',b'fixture corrected v2')
        self.api('/api/ekip-teslim',{'job':job,'version':1,'action':'deliver','note':'Yeni v2','asset':asset})
        replay=self.phone('/api/telefon-teslim-karar',data)
        self.assertTrue(replay['replayed']);self.assertEqual(replay['version'],1)
        self.assertEqual(self.fx.details(job)['state'],'Onay bekliyor')
        self.assertEqual(self.fx.details(job)['versions'][0]['version'],2);self.assertEqual(self.counts(job),(0,1))

    def test_review_required_and_review_changed_requires_fresh_phone_snapshot(self):
        job,_=self.pending(review=False);before=self.detail(job);self.assertFalse(before['can_approve'])
        self.rejected('/api/telefon-teslim-karar',self.body(before))
        self.review(job,1)
        self.rejected('/api/telefon-teslim-karar',self.body(before))
        fresh=self.detail(job);self.assertTrue(fresh['can_approve'])
        self.phone('/api/telefon-teslim-karar',self.body(fresh))
        self.assertEqual(self.fx.details(job)['state'],'Onaylandı')

    def test_altered_files_or_removed_room_access_cannot_be_approved_or_downloaded(self):
        job,asset=self.pending();detail=self.detail(job)
        original=(atolye.asset_root()/asset).read_bytes();(atolye.asset_root()/asset).write_bytes(b'x'*len(original))
        self.rejected('/api/telefon-teslim-karar',self.body(detail))
        self.rejected('/api/telefon-teslim-dosya?'+urlencode({'job':job,'version':1,'review':detail['review'],'asset':asset}))
        (atolye.asset_root()/asset).write_bytes(original)
        self.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen']})
        self.assertEqual(self.phone('/api/telefon-teslimler')['items'],[])
        self.rejected('/api/telefon-teslim-karar',self.body(detail));self.assertEqual(self.counts(job),(0,0))

    def test_atomic_decision_rolls_back_handoff_when_receipt_save_fails(self):
        job,_=self.pending(workflow=True);data=self.body(self.detail(job))
        with patch.object(paid_requests,'finish',side_effect=sqlite3.OperationalError('fixture disk failure')):
            self.rejected('/api/telefon-teslim-karar',data)
        self.assertEqual(self.counts(job),(0,0));self.assertEqual(self.fx.details(job)['state'],'Onay bekliyor')
        self.phone('/api/telefon-teslim-karar',data);self.assertEqual(self.counts(job),(1,1))

    def test_files_are_verified_copies_with_safe_headers_and_no_version_substitution(self):
        job,asset=self.pending();detail=self.detail(job)
        content,headers=self.download(detail,asset)
        self.assertEqual(hashlib.sha256(content).hexdigest(),detail['files'][0]['digest'])
        self.assertEqual(headers['Cache-Control'],'no-store');self.assertEqual(headers['X-Content-Type-Options'],'nosniff')
        self.assertIn("filename*=UTF-8''",headers['Content-Disposition'])
        session=hashlib.sha256(self.code.encode()).hexdigest()
        with atolye.database() as db:
            _,copy=phone_deliveries.file_copy(db,{'job':job,'version':'1','review':detail['review'],'asset':asset},atolye.asset_root(),atolye.TOKEN,session)
        try:
            (atolye.asset_root()/asset).write_bytes(b'changed after validation')
            self.assertEqual(copy.read(),content)
        finally:copy.close()

    def test_phone_cannot_use_broad_team_writes_or_spending_publication_actions(self):
        job,_=self.pending();detail=self.detail(job)
        for action in ('deliver','handoff','publish','spend'):
            self.rejected('/api/telefon-teslim-karar',self.body(detail,action))
        self.rejected('/api/telefon-teslim-karar',self.body(detail,confirmed=False))
        self.rejected('/api/telefon-teslim-karar',self.body(detail,room='social'))
        self.rejected('/api/telefon-teslim-karar',self.body(detail,version=True))
        self.rejected('/api/telefon-teslim-karar',self.body(detail,'revise',''))
        for path in ('/api/ekip-teslim','/api/ekip-denetim','/api/uretim','/api/muzik-uret'):
            self.rejected(path,self.body(detail),status=403)
        self.rejected('/api/ekip?'+urlencode({'work':self.work,'job':job}),status=404)
        self.phone('/api/telefon-teslim-karar',self.body(detail,'revise','Örnek düzeltme gerekli.'))
        with atolye.database() as db:
            for table in ('publication','production_quotes','company_costs','music_requests','model_usage'):
                self.assertEqual(db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],0)

    def test_campaign_plan_approval_remains_separate_from_phone_team_approval(self):
        from test_opportunity_campaigns import OpportunityCampaignTest
        scenario=OpportunityCampaignTest()
        scenario.fx=self.fx;scenario.api=self.api;scenario.reject=self.fx.rejected;scenario.work=self.work
        self.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video',
            'rooms':['Müzisyen','Kurgu','social','analysis','marketing']})
        scenario.audio_job=self.api('/api/ekip',{'work':self.work,'room':'Müzisyen','agent':'Müzisyen','title':'Ses','brief':'Örnek ses.'})['id']
        scenario.audio=self.fx.asset('ses-v2.wav',b'fixture approved audio')
        for previous in (0,1):
            self.api('/api/ekip-teslim',{'job':scenario.audio_job,'version':previous,'action':'deliver',
                'note':'Örnek ses sürümü','asset':scenario.audio})
            if previous==0:self.api('/api/ekip-teslim',{'job':scenario.audio_job,'version':1,'action':'revise','note':'v2 seç.'})
        self.fx.approve_delivery(scenario.audio_job,2)
        scenario.card=scenario.opportunity();flow=scenario.create()
        marketing=scenario.prepare_marketing(flow);scenario.deliver(marketing);scenario.review(marketing)
        before=self.detail(marketing);self.assertFalse(before['can_approve'])
        self.rejected('/api/telefon-teslim-karar',self.body(before))
        self.rejected('/api/kampanya-karar',{'id':flow['campaign'],'action':'approve'},status=403)
        self.api('/api/kampanya-karar',{'id':flow['campaign'],'action':'approve'})
        self.rejected('/api/telefon-teslim-karar',self.body(before))
        fresh=self.detail(marketing);self.assertTrue(fresh['can_approve'])
        self.phone('/api/telefon-teslim-karar',self.body(fresh))
        self.assertEqual(self.counts(marketing),(1,1))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_costs').fetchone()[0],0)


if __name__=='__main__':unittest.main()
