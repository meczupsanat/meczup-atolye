"""GEL-017: owner-authorised WebM work asset archive, sources and SHA-256.

The Python mock WebM tests the server's bounded header policy only, NOT a
real codec validation. The separate Chromium+FFmpeg suite uses real WebM.
"""
import hashlib
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

import atolye
import backup_archive
import test_workflow_operations as fixtures
from kurgu23_samples import roughcut_input


def header_fixture():
    # A deliberately synthetic header marker fixture; no real video/audio here!
    return (bytes.fromhex('1a45dfa3')+b'\x82webm\x00'+
            b'\x00'*80+b'V_VP8\x00A_OPUS'+b'\x00'*1300)


class WebmWorkArchiveTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.work=self.fx.work
        self.source=self.api('/api/ajan-kurgu03',roughcut_input(self.fx))
        self.run=self.source['id']
        self.video=header_fixture()
        self.asset=self.api('/api/eser-dosya?'+urlencode({
            'work':self.work,'name':'kayit-kaynak-test.webm',
            'request_id':f'{42:032x}'}),binary=self.video)['id']

    def payload(self,index=1):
        return {'request_id':f'{index:032x}','work':self.work,
                'source_run':self.run,'asset':self.asset}

    def preview(self,payload):
        return self.api('/api/kurgu-webm-onizle',payload)

    def bind(self,payload,approval=None):
        if approval is None:approval=self.preview(payload)['approval']
        return self.api('/api/kurgu-webm-bagla',{
          **payload,'approval':approval,'confirmed':True})

    def test_explicit_signature_and_durable_source_evidence(self):
        payload=self.payload()
        before=self.preview(payload)
        self.assertTrue(before['video']['header_checks']['ebml_webm'])
        self.assertFalse(before['video']['header_checks']['frames_decoded'])
        self.assertFalse(before['video']['header_checks']['audio_samples_decoded'])
        self.assertEqual(before['video']['sha256'],hashlib.sha256(self.video).hexdigest())
        self.assertEqual(set(before['source']['speakers']),set('ABC'))
        self.assertEqual(before['source']['wav']['asset'],
            next(x['asset'] for x in self.source['report']['outputs'] if x['name'].endswith('.wav')))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],0)
        error=self.fx.rejected('/api/kurgu-webm-bagla',
             {**payload,'approval':before['approval'],'confirmed':False})
        self.assertIn('onay',error)
        saved=self.bind(payload,before['approval'])
        self.assertFalse(saved['replayed'])
        self.assertEqual(saved['asset'],self.asset)
        self.assertFalse(saved['manifest']['approved'])
        self.assertFalse(saved['manifest']['published'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT room,agent,kind FROM room_files WHERE asset=?',
                                        (self.asset,)).fetchone()['kind'],'Taslaklar')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_deliveries WHERE asset=?',
                                         (self.asset,)).fetchone()[0],0)
        history=self.api('/api/kurgu-webm-arsiv?'+urlencode({'work':self.work}))
        self.assertEqual(len(history['items']),1)
        self.assertEqual(history['items'][0]['asset'],self.asset)
        self.assertFalse(history['download_is_approval'])
        with urlopen(Request(self.fx.address+'/api/eser-indir?'+urlencode({'id':self.asset}),
                  headers={'Authorization':'Bearer '+atolye.TOKEN}),timeout=5) as response:
            self.assertEqual(response.read(),self.video)

    def test_duplicate_and_concurrent_lost_response_do_not_create_more_records(self):
        payload=self.payload(2);approval=self.preview(payload)['approval']
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda _:self.bind(payload,approval),range(2)))
        self.assertEqual(result[0]['asset'],result[1]['asset'])
        self.assertEqual({x['replayed'] for x in result},{False,True})
        self.assertTrue(self.bind(payload,approval)['replayed'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)
        self.fx.rejected('/api/kurgu-webm-bagla',
            {**payload,'asset':'0'*32,'approval':approval,'confirmed':True})
        self.fx.rejected('/api/kurgu-webm-bagla',
            {**self.payload(3),'approval':self.preview(self.payload(3))['approval'],
              'confirmed':True})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)

    def test_wrong_work_fake_run_bad_webm_and_missing_source_are_blocked(self):
        other=self.api('/api/eser',{'title':'Başka video','kind':'Video',
                       'rooms':['Müzisyen','Kurgu']})['id']
        self.fx.rejected('/api/kurgu-webm-onizle',{**self.payload(4),'work':other})
        self.fx.rejected('/api/kurgu-webm-onizle',{**self.payload(4),'source_run':'1'*32})
        invalid=self.api('/api/eser-dosya?'+urlencode({
            'work':self.work,'name':'sahte.webm'}),binary=b'Not an actual WebM'*80)['id']
        self.fx.rejected('/api/kurgu-webm-onizle',{**self.payload(4),'asset':invalid})
        foreign=self.api('/api/eser-dosya?'+urlencode({
            'work':other,'name':'foreign.webm'}),binary=self.video)['id']
        self.fx.rejected('/api/kurgu-webm-onizle',{**self.payload(4),'asset':foreign})
        self.fx.rejected('/api/kurgu-webm-onizle',{
            **self.payload(4),'asset':'0'*32})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],0)

    def test_stale_hmac_tampered_video_and_changed_wav_fail_closed(self):
        payload=self.payload(5)
        approval=self.preview(payload)['approval']
        (atolye.asset_root()/self.asset).write_bytes(self.video+b'X')
        self.fx.rejected('/api/kurgu-webm-bagla',
            {**payload,'approval':approval,'confirmed':True})
        (atolye.asset_root()/self.asset).write_bytes(self.video)
        wav=next(x['asset'] for x in self.source['report']['outputs'] if x['name'].endswith('.wav'))
        original=(atolye.asset_root()/wav).read_bytes()
        (atolye.asset_root()/wav).write_bytes(original+b'X')
        self.fx.rejected('/api/kurgu-webm-bagla',
            {**payload,'approval':approval,'confirmed':True})
        (atolye.asset_root()/wav).write_bytes(original)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],0)
        self.assertEqual(self.bind(payload,approval)['asset'],self.asset)

    def test_backup_and_restart_preserve_real_asset_and_receipt(self):
        saved=self.bind(self.payload(6))
        atolye.initialize()
        history=self.api('/api/kurgu-webm-arsiv?'+urlencode({'work':self.work}))
        self.assertEqual(history['items'][0]['manifest']['video']['sha256'],
                         saved['manifest']['video']['sha256'])
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/'private.zip'
            dest=Path(root)/'restore'
            backup_archive.export_archive(atolye.DB.parent,out)
            backup_archive.import_archive(out,dest)
            with sqlite3.connect(dest/'atolye.sqlite3') as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM kurgu_webm_archive').fetchone()[0],1)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM room_files WHERE asset=?',
                                            (self.asset,)).fetchone()[0],1)
            self.assertEqual((dest/'eser-dosyalari'/self.asset).read_bytes(),self.video)

    def test_read_only_requires_owner_token_and_wrong_work_exposes_no_receipt(self):
        self.bind(self.payload(7))
        with self.assertRaises(HTTPError) as error:
            urlopen(self.fx.address+'/api/kurgu-webm-arsiv?'+urlencode({'work':self.work}),timeout=5)
        self.assertEqual(error.exception.code,401)
        other=self.api('/api/eser',{'title':'Yabancı','kind':'Video','rooms':['Kurgu']})['id']
        self.assertEqual(self.api('/api/kurgu-webm-arsiv?'+urlencode({'work':other}))['items'],[])

    def test_javascript_local_upload_separate_confirmation_and_no_publishing(self):
        with urlopen(Request(self.fx.address+'/kurgu.js'),timeout=5) as response:
            js=response.read().decode()
        self.assertIn('Bu gerçek WebM videoyu eserin taslaklarına kaydet',js)
        self.assertIn('uploadWorkAsset(workId,namedWebm)',js)
        self.assertIn("'/api/kurgu-webm-onizle'",js)
        self.assertIn("'/api/kurgu-webm-bagla'",js)
        self.assertIn('confirmed:true',js)
        self.assertIn("checked:false",js)
        self.assertIn('sourceRun,workId',js)
        self.assertNotIn("api('/api/yayin",js)
        self.assertNotIn('innerHTML',js)


if __name__=='__main__':
    unittest.main()
