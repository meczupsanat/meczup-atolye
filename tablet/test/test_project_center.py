import io
import json
import hashlib
import unittest
import uuid
from urllib.parse import urlencode
from zipfile import ZipFile

import test_phone_deliveries as phone_fixtures
import atolye
import project_center as center


class ProjectCenterTest(unittest.TestCase):
    def setUp(self):
        self.phone=phone_fixtures.PhoneDeliveriesTest();self.phone.setUp();self.addCleanup(self.phone.doCleanups)
        self.fx=self.phone.fx;self.work=self.fx.work
        self.fx.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen','Kurgu','social','Redaktör']})

    def action(self,action,**data):return self.fx.api('/api/proje-islem',{'work':self.work,'action':action,'request_id':uuid.uuid4().hex,**data})

    def test_multi_file_bundle_changes_invalidate_old_phone_review(self):
        job,main=self.phone.pending(review=False);extra=self.fx.asset('altyazi.srt',b'1\n00:00:00,000 --> 00:00:01,000\nTest\n')
        old=self.phone.detail(job)
        files=[{'asset':main,'role':'Ana çıktı','rights':'İzinli örnek'},{'asset':extra,'role':'Altyazı','rights':'İzinli örnek'}]
        self.action('bundle',job=job,version=1,files=files)
        self.phone.rejected('/api/telefon-teslim-karar',self.phone.body(old))
        self.phone.review(job,1)
        current=self.phone.detail(job);self.assertEqual({f['asset'] for f in current['files']},{main,extra})
        self.assertEqual(self.phone.download(current,extra)[0],(atolye.asset_root()/extra).read_bytes())
        self.phone.phone('/api/telefon-teslim-karar',self.phone.body(current))
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'bundle','request_id':uuid.uuid4().hex,'job':job,'version':1,'files':files})

    def test_changed_attachment_and_foreign_file_are_rejected(self):
        job,main=self.phone.pending(review=False);extra=self.fx.asset('extra.txt',b'abc')
        self.action('bundle',job=job,version=1,files=[{'asset':main,'role':'Ana çıktı','rights':'Kendi eserim'},{'asset':extra,'role':'Ek','rights':'Kontrol gerekiyor'}])
        (atolye.asset_root()/extra).write_bytes(b'def')
        self.phone.rejected('/api/telefon-teslim?'+urlencode({'job':job}))

    def test_reviewed_delivery_cannot_acquire_unreviewed_attachments(self):
        job,main=self.phone.pending();extra=self.fx.asset('unreviewed.txt',b'fixture')
        message=self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'bundle','request_id':uuid.uuid4().hex,'job':job,'version':1,
            'files':[{'asset':main,'role':'Ana çıktı','rights':'Kendi eserim'},{'asset':extra,'role':'Ek','rights':'Kontrol gerekiyor'}]})
        self.assertIn('bağımsız denetimi tamamlandı',message)

    def test_document_versions_diff_review_and_docx_import(self):
        first=self.action('document',version=0,title='Deneme şiiri',body='Eşik sessiz.\nIşık bekler.',author='Yazar')
        second=self.action('document',version=1,title='Deneme şiiri',body='Eşik sessiz.\nIşık döner.',author='Editör')
        self.assertIn('-Işık bekler.',second['diff']);self.assertIn('+Işık döner.',second['diff'])
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'document','request_id':uuid.uuid4().hex,'version':2,'approve':True,'reviewer':'Editör','note':'Kendi işim','rights':'Kendi eserim'})
        self.action('document',version=2,approve=True,reviewer='Kullanıcı',note='Üslup ve hakları kontrol ettim.',rights='Kendi eserim')
        imported=self.action('import_document',version=2,title='Belgeden devam',asset=first['files'][0]['asset'],author='Yazar')
        self.assertEqual(imported['source']['asset'],first['files'][0]['asset']);self.assertFalse(imported['source']['ocr'])
        with ZipFile(io.BytesIO((atolye.asset_root()/second['files'][0]['asset']).read_bytes())) as z:self.assertIn('Işık döner.',z.read('word/document.xml').decode())
        hub=self.fx.api('/api/proje-merkez?'+urlencode({'work':self.work}));self.assertEqual(len(hub['documents']),3)
        self.assertEqual(hub['documents'][1]['state'],'Redaksiyon onaylı')

    def test_same_request_and_portable_package_keep_files_without_grants(self):
        data={'work':self.work,'action':'document','request_id':'a'*32,'version':0,'title':'Metin','body':'Saklanan metin.','author':'Yazar'}
        first=self.fx.api('/api/proje-islem',data);self.assertEqual(first,self.fx.api('/api/proje-islem',data))
        identity=first['files'][0]['asset'];package=self.action('package',assets=[identity],title='Meczup paketi',rights='Yazar incelemesi gerekiyor')
        self.action('import_package',asset=package['asset'])
        self.action('import_package',asset=package['asset'])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assets WHERE name=?',('metin-v1.docx',)).fetchone()[0],1)

    def test_scoped_share_expires_revokes_and_cannot_be_voice_cloning_permission(self):
        identity=self.fx.asset('speech.wav',b'fixture')
        grant=self.action('share',assets=[identity],purpose='Döküm',hours=1,confirmed=True)
        with atolye.database() as db:
            record=center.asset(db,atolye.asset_root(),self.work,identity);center.require_share(db,self.work,grant['id'],'Döküm',[record])
        self.action('share',revoke=grant['id'])
        with atolye.database() as db:
            with self.assertRaises(ValueError):center.require_share(db,self.work,grant['id'],'Döküm',[record])
        self.fx.rejected('/api/proje-islem',{'work':self.work,'action':'share','request_id':uuid.uuid4().hex,'assets':[identity],'purpose':'Ses klonlama','confirmed':True})

    def test_series_cycle_comment_task_and_same_source_snapshot(self):
        second=self.fx.api('/api/eser',{'title':'Bekleyiş','kind':'Şarkı','rooms':['Kurgu']})['id']
        self.action('profile',parent=second,series='Bekleyiş / altı eser',kind='Ses ve Yankı',preferences='Sade dil.')
        self.fx.rejected('/api/proje-islem',{'work':second,'action':'profile','request_id':uuid.uuid4().hex,'parent':self.work,'series':'Döngü','kind':'seri'})
        identity=self.fx.asset('brief.txt',b'approved context')
        comment=self.action('comment',asset=identity,at_ms=3000,note='Açılış düzelsin.',make_task=True,room='Kurgu')
        self.assertTrue(comment['job']);self.assertIn(comment['source_sha256'],self.fx.details(comment['job'])['brief'])

    def test_encrypted_backup_download_is_not_added_to_project_assets(self):
        response=self.fx.api('/api/arsiv-islem',{'action':'export','password':'yalnız-deneme-parolası'})
        with atolye.database() as db:self.assertIsNone(db.execute('SELECT id FROM assets WHERE id=?',(response['asset'],)).fetchone())
        request=phone_fixtures.fixtures.Request(self.fx.address+'/api/eser-indir?'+urlencode({'id':response['asset']}),headers={'Authorization':'Bearer '+atolye.TOKEN})
        with phone_fixtures.fixtures.urlopen(request) as r:raw=r.read()
        self.assertTrue(raw.startswith(b'MECZUP-AESGCM-1'))

    def test_same_upload_request_replays_and_changed_body_is_rejected(self):
        path='/api/eser-dosya?'+urlencode({'work':self.work,'name':'kayip-yanit.txt','request_id':'b'*32})
        first=self.fx.api(path,binary=b'fixture');self.assertEqual(first['id'],self.fx.api(path,binary=b'fixture')['id'])
        with self.assertRaises(phone_fixtures.fixtures.HTTPError):self.fx.api(path,binary=b'changed')
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assets WHERE name=?',('kayip-yanit.txt',)).fetchone()[0],1)

    def test_measurement_is_evidence_for_one_next_trial_not_fake_platform_signal(self):
        self.fx.api('/api/eser',{'id':self.work,'title':'Eşik','kind':'Video','rooms':['analysis','Kurgu']})
        import work_reporting
        with atolye.database() as db:work_reporting.save_measurement(db,self.work,'fixture-video',{'account':{'id':'fixture-account'},'start':'2026-11-01','end':'2026-11-15','title':'Örnek video','metrics':{'views':123,'averageViewDuration':4.5}})
        fields={'account':'fixture-account','video':'fixture-video','start':'2026-11-01','end':'2026-11-15','reason':'Yalnız kendi kanal ölçümü; genel trend değil.','proposed':'İlk geçişi daha erken sınayalım.'}
        first=self.action('measurement_opportunity',**fields);self.assertEqual(first,self.action('measurement_opportunity',**fields))
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM opportunities').fetchone()[0],1)
