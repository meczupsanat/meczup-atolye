"""Approved audio excerpt -> versioned phone review -> separate publication draft."""
import base64
import copy
import hashlib
import json
import sqlite3
import tempfile
import unittest
import uuid
import zlib
from pathlib import Path
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor

import atolye
import backup_archive
import test_phone_deliveries as phone_fixtures
from kurgu01_sample import sample_wave

FIXTURE=json.loads((Path(__file__).parent/'fixtures/esik_acceptance.json').read_text())


def video(index):
    raw=zlib.decompress(base64.b64decode(FIXTURE['videos'][index]['zlib_b64']))
    assert hashlib.sha256(raw).hexdigest()==FIXTURE['videos'][index]['sha256']
    return raw


class EsikAcceptanceTest(unittest.TestCase):
    def setUp(self):
        self.phone=phone_fixtures.PhoneDeliveriesTest();self.phone.setUp();self.addCleanup(self.phone.doCleanups)
        self.fx=self.phone.fx;self.api=self.fx.api;self.work=self.fx.work

    def prepare(self,bind=True):
        source=self.api('/api/ekip-akisi',{'work':self.work,'title':'Eşik kabul', 'stages':[
            {'room':'Müzisyen','agent':'Müzisyen','title':'Ses seçkisi','brief':'Onaylı sürüm ve kesit.'},
            {'room':'Kurgu','agent':'Video Kurgucusu','title':'Eşik kısa video','brief':'Sabit ses girdisini kullan.','review_criteria':'Ses sürümü/aralık, video ve dosya aynı.'},
            {'room':'social','agent':'Sosyal Medya Koordinatörü','title':'Yayın hazırlığı','brief':'Yayın onayı ayrı.'}]})['id']
        self.old=self.fx.asset('esik-ses-v1.wav',sample_wave(1));self.audio=self.fx.asset('esik-ses-v2.wav',sample_wave(2))
        self.api('/api/ekip-teslim',{'job':source,'version':0,'action':'deliver','asset':self.old,'note':'İlk ses.'})
        self.api('/api/ekip-teslim',{'job':source,'version':1,'action':'revise','note':'v2 kullanılacak.'})
        self.api('/api/ekip-teslim',{'job':source,'version':1,'action':'deliver','asset':self.audio,'note':'Onaylı ses.'})
        self.phone.review(source,2)
        self.spec={'job':source,'version':2,'asset':self.audio,'digest':hashlib.sha256(sample_wave(2)).hexdigest(),'start_ms':3000,'end_ms':15000}
        self.api('/api/ekip-teslim',{'job':source,'version':2,'action':'approve',**({'source_clip':self.spec} if bind else {})})
        self.job=next(j['id'] for j in self.api('/api/ekip?'+urlencode({'work':self.work}))['jobs'] if j['parent']==source)
        self.clip=self.fx.details(self.job)['source_clip']
        self.video1=self.fx.asset('esik-kurgu-v1.mp4',video(0));self.video2=self.fx.asset('esik-kurgu-v2.mp4',video(1))
        return self.job

    def deliver(self,version=0,asset=None):
        return self.api('/api/ekip-teslim',{'job':self.job,'version':version,'action':'deliver','asset':asset or self.video1,
            'note':'Ses v2 / 03–15 sn ile yerel örnek kurgu.','source_clip':self.clip,'confirmed_source_clip':True})

    def draft(self,**changes):
        return {'work':self.work,'asset':self.video2,'company_job':self.job,'company_version':2,'platform':'YouTube',
                'mode':'test','title':'Eşik yayın hazırlığı','body':'Deneme; gerçek yayın yok.','account':'Yerel deneme',
                'due':'2099-01-01T12:00:00+00:00','cadence':0,**changes}

    def approve_current(self):
        self.deliver();self.phone.review(self.job,1)
        self.api('/api/ekip-teslim',{'job':self.job,'version':1,'action':'revise','note':'İkinci kurgu sürümü.'})
        self.deliver(1,self.video2);self.phone.review(self.job,2)
        detail=self.phone.detail(self.job);body=self.phone.body(detail)
        self.phone.phone('/api/telefon-teslim-karar',body)
        return detail,body

    def test_complete_source_phone_v1_v2_single_approval_and_separate_draft(self):
        self.prepare();self.assertEqual(self.clip['asset'],self.audio)
        self.assertEqual(self.clip['pcm_read']['frames_read'],192000)
        self.deliver();self.phone.review(self.job,1);old=self.phone.detail(self.job)
        self.assertEqual(self.phone.download(old,self.video1)[0],video(0))
        self.assertEqual(old['source_lineage']['source_clip'],self.clip)
        self.api('/api/ekip-teslim',{'job':self.job,'version':1,'action':'revise','note':'Yeni kurgu.'})
        self.deliver(1,self.video2);self.phone.review(self.job,2)
        self.phone.rejected('/api/telefon-teslim-karar',self.phone.body(old))
        self.phone.rejected('/api/telefon-teslim-karar',self.phone.body(old,version=2))
        current=self.phone.detail(self.job)
        self.assertEqual(self.phone.download(current,self.video2)[0],video(1))
        self.phone.rejected('/api/telefon-teslim-dosya?'+urlencode({'job':self.job,'version':2,'review':current['review'],'asset':self.video1}))
        decision=self.phone.body(current)
        with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(lambda _:self.phone.phone('/api/telefon-teslim-karar',decision),range(2)))
        self.assertEqual({r['replayed'] for r in responses},{True,False})
        children=[j for j in self.api('/api/ekip?'+urlencode({'work':self.work}))['jobs'] if j['parent']==self.job]
        self.assertEqual(len(children),1);self.assertEqual(children[0]['parent_version'],2)
        self.assertEqual(children[0]['source_clip'],self.clip)
        payload=self.draft(request_id='e'*32)
        draft=self.api('/api/yayin',payload);self.assertEqual(self.api('/api/yayin',payload)['id'],draft['id'])
        entry=self.api('/api/yayin')['entries'][0]
        self.assertEqual(entry['status'],'Onay bekliyor');self.assertEqual(entry['asset'],self.video2)
        self.assertEqual(entry['company_version'],2);self.assertEqual(entry['source_lineage']['source_clip'],self.clip)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM production_quotes').fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM publication WHERE status!='Onay bekliyor'").fetchone()[0],0)

    def test_wrong_input_file_version_range_and_output_source_rejected(self):
        self.prepare();self.fx.rejected('/api/ekip-teslim',{'job':self.job,'version':0,'action':'deliver','asset':self.video1,'note':'Yanlış','source_clip':{**self.clip,'version':1},'confirmed_source_clip':True})
        self.fx.rejected('/api/ekip-teslim',{'job':self.job,'version':0,'action':'deliver','asset':self.audio,'note':'Ses video olamaz','source_clip':self.clip,'confirmed_source_clip':True})
        self.fx.rejected('/api/ekip-teslim',{'job':self.job,'version':0,'action':'deliver','asset':self.video1,'note':'Onaysız kaynak beyanı','source_clip':self.clip})
        self.deliver()
        other=self.api('/api/ekip',{'work':self.work,'room':'Kurgu','agent':'Video Kurgucusu','title':'Başka kurgu','brief':'Başka aralık.'})['id']
        # Simulate a second valid binding; the already attributed video cannot be relabelled.
        with atolye.database() as db:db.execute('INSERT INTO job_source_clips VALUES (?,?)',(other,json.dumps({**self.clip,'start_ms':4000})))
        self.fx.rejected('/api/ekip-teslim',{'job':other,'version':0,'action':'deliver','asset':self.video1,'note':'Farklı aralık','source_clip':{**self.clip,'start_ms':4000},'confirmed_source_clip':True})

    def test_legacy_unbound_job_can_pin_once_before_first_delivery(self):
        self.prepare(False)
        for change in ({'asset':self.old},{'version':1},{'end_ms':19000},{'start_ms':True}):
            self.fx.rejected('/api/ekip-ses-araligi',{'job':self.job,'source_clip':{**self.spec,**change}})
        result=self.api('/api/ekip-ses-araligi',{'job':self.job,'source_clip':self.spec})
        self.assertEqual(result['source_clip']['end_ms'],15000)
        self.fx.rejected('/api/ekip-ses-araligi',{'job':self.job,'source_clip':self.spec})

    def test_wrong_publication_version_file_and_social_replacement_rejected(self):
        self.prepare();self.approve_current()
        for change in ({'asset':self.video1},{'company_version':1},{'asset':self.audio}):self.fx.rejected('/api/yayin',self.draft(**change))
        child=next(j for j in self.api('/api/ekip?'+urlencode({'work':self.work}))['jobs'] if j['parent']==self.job)
        self.fx.rejected('/api/ekip-teslim',{'job':child['id'],'version':0,'action':'deliver','asset':self.video1,'note':'Yanlış video'})
        self.api('/api/ekip-teslim',{'job':child['id'],'version':0,'action':'deliver','asset':self.video2,'note':'Doğru video'})

    def test_changed_audio_blocks_phone_decision_and_publication(self):
        self.prepare();self.deliver();self.phone.review(self.job,1);detail=self.phone.detail(self.job)
        (atolye.asset_root()/self.audio).write_bytes(b'changed')
        self.phone.rejected('/api/telefon-teslim-karar',self.phone.body(detail))
        self.assertEqual(self.phone.counts(self.job),(0,0))

    def test_draft_edit_and_zip_preserve_source_and_do_not_approve_publication(self):
        self.prepare();self.approve_current();created=self.api('/api/yayin',self.draft())['id']
        edited=self.api('/api/yayin',self.draft(id=created,body='Düzeltilmiş yerel taslak.'))['id']
        self.assertNotEqual(edited,created)
        with tempfile.TemporaryDirectory() as temp:
            archive=Path(temp)/'demo.zip';target=Path(temp)/'restored'
            backup_archive.export_archive(atolye.DB.parent,archive);backup_archive.import_archive(archive,target)
            with sqlite3.connect(target/'atolye.sqlite3') as db:
                self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?',(created,)).fetchone()[0],'Düzenlendi')
                self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?',(edited,)).fetchone()[0],'Onay bekliyor')
                evidence=json.loads(db.execute('SELECT content FROM delivery_source_clips WHERE job=? AND version=2',(self.job,)).fetchone()[0])
                self.assertEqual(evidence['source_clip'],self.clip)

    def test_manual_handoff_keeps_approved_source_identity_and_range(self):
        from kurgu23_samples import approve
        source,asset=approve(self.fx,'elle-devredilecek.wav',sample_wave(2))
        spec={'job':source['job'],'version':1,'asset':asset,'digest':hashlib.sha256(sample_wave(2)).hexdigest(),'start_ms':3000,'end_ms':15000}
        data={'job':source['job'],'version':1,'action':'handoff','room':'Kurgu','agent':'Video Kurgucusu','title':'Kurguya devir','brief':'Sabit kaynak.','source_clip':spec,'request_id':'b'*32}
        self.fx.rejected('/api/ekip-teslim',{**data,'asset':'0'*32})
        child=self.api('/api/ekip-teslim',data)['id'];clip=self.fx.details(child)['source_clip']
        self.assertEqual(self.api('/api/ekip-teslim',data)['id'],child)
        self.assertEqual(clip['version'],1);self.assertEqual(clip['asset'],asset);self.assertEqual(clip['start_ms'],3000)
        with atolye.database() as db:
            import agent_specialization
            self.assertIn({'source_clip':clip},agent_specialization.resolve(db,self.work,'Video Kurgucusu',child)['inputs'])
        other=self.api('/api/ekip-teslim',{**data,'request_id':'c'*32,'title':'Aynı onaylı sesten ikinci çalışma'})['id']
        self.assertNotEqual(child,other)
