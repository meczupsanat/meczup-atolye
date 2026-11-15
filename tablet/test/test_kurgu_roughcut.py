import copy
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import test_workflow_operations as fixtures
from kurgu23_samples import roughcut_input,speech,approve
import atolye
import backup_archive
import kurgu_media
import kurgu_roughcut


class KurguRoughcutTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups);self.data=roughcut_input(self.fx)

    def run_case(self,**changes):return self.fx.api('/api/ajan-kurgu03',{**self.data,**changes})

    def test_actual_three_speaker_cuts_wav_timeline_preview_and_provenance(self):
        r=self.run_case()['report'];self.assertEqual(r['status'],'Hazır',r.get('error'))
        self.assertEqual([c['speaker'] for c in r['segments']],['A','B','C'])
        self.assertEqual(r['checks']['planned_gap_ms'],500)
        self.assertLess(r['checks']['max_reference_boundary_error_ms'],1)
        self.assertEqual(len(r['outputs']),3)
        for output in r['outputs']:
            content=(atolye.asset_root()/output['asset']).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(),output['sha256'])
            if output['name'].endswith('.wav'):
                with wave.open(io.BytesIO(content),'rb') as wavefile:
                    self.assertEqual(wavefile.getnframes(),r['checks']['output_frames'])
                    pcm=wavefile.readframes(wavefile.getnframes())
                self.assertEqual(hashlib.sha256(pcm).hexdigest(),r['checks']['pcm_sha256'])
            if output['name'].endswith('.html'):
                self.assertIn(b'data:audio/wav;base64,',content);self.assertIn(b'Content-Security-Policy',content)
        for cut,index in zip(r['segments'],(0,1,2)):
            with wave.open(io.BytesIO(speech(index)),'rb') as w:
                w.setpos(cut['first_frame']);raw=w.readframes(cut['frames_read'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),cut['pcm_sha256'])
        self.assertFalse(r['checks']['word_omissions_verified'])

    def test_wrong_speaker_file_version_work_and_reference_rejected(self):
        data=copy.deepcopy(self.data);data['sources'][0]['version']=2
        self.fx.rejected('/api/ajan-kurgu03',data)
        data=copy.deepcopy(self.data);data['sources'][0],data['sources'][1]=data['sources'][1],data['sources'][0]
        data['sources'][0]['speaker']='A';data['sources'][1]['speaker']='B'
        self.fx.rejected('/api/ajan-kurgu03',data)
        data=copy.deepcopy(self.data);data['plan']['segments'][0]['start_ms']+=300
        self.fx.rejected('/api/ajan-kurgu03',data)
        other=self.fx.api('/api/eser',{'title':'Diğer','kind':'Video','rooms':['Kurgu','Müzisyen']})['id']
        self.fx.rejected('/api/ajan-kurgu03',{**self.data,'work':other})

    def test_duplicate_or_out_of_bounds_cuts_do_not_render(self):
        data=copy.deepcopy(self.data)
        data['plan']['segments'].append(copy.deepcopy(data['plan']['segments'][0]))
        data['plan']['reference'].append(copy.deepcopy(data['plan']['reference'][0]))
        r=self.run_case(plan=data['plan'])['report']
        self.assertEqual(r['status'],'Hata');self.assertIn('tekrarlanıyor',r['error']);self.assertEqual(r['outputs'],[])
        data=copy.deepcopy(self.data);data['plan']['segments'][0]['end_ms']=30000;data['plan']['reference'][0]['end_ms']=30000
        r=self.run_case(plan=data['plan'],request_id='8'*32)['report']
        self.assertIn('sınırını',r['error']);self.assertEqual(r['outputs'],[])

    def test_changed_missing_and_incompatible_audio_are_explicit(self):
        source=self.data['sources'][0]
        with atolye.database() as db:asset=db.execute('SELECT asset FROM company_deliveries WHERE job=?',(source['job'],)).fetchone()[0]
        (atolye.asset_root()/asset).write_bytes(b'changed')
        r=self.run_case()['report'];self.assertEqual(r['status'],'Hata');self.assertIn('SHA-256',r['error'])
        (atolye.asset_root()/asset).unlink()
        self.assertIn('açılamadı',self.run_case(request_id='8'*32)['report']['error'])
        (atolye.asset_root()/asset).write_bytes(speech(0))
        with wave.open(io.BytesIO(speech(2)),'rb') as reader:pcm=reader.readframes(reader.getnframes())
        changed=kurgu_media.wav(pcm,22050,1);source,_=approve(self.fx,'farkli-ornekleme.wav',changed)
        data=copy.deepcopy(self.data);data['sources'][2]={**source,'speaker':'C'}
        data['plan']['source_sha256']['C']=hashlib.sha256(changed).hexdigest()
        r=self.run_case(sources=data['sources'],plan=data['plan'],request_id='9'*32)['report']
        self.assertIn('aynı örnekleme',r['error']);self.assertEqual(r['outputs'],[])

    def test_repeat_concurrency_restart_and_zip_preserve_one_result(self):
        with ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(lambda _:self.run_case(),range(2)))
        self.assertEqual(r[0]['id'],r[1]['id']);atolye.initialize();self.assertEqual(self.run_case()['id'],r[0]['id'])
        with tempfile.TemporaryDirectory() as temp:
            archive=Path(temp)/'demo.zip';restored=Path(temp)/'restored'
            backup_archive.export_archive(atolye.DB.parent,archive);backup_archive.import_archive(archive,restored)
            with sqlite3.connect(restored/'atolye.sqlite3') as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM agent_media_evidence').fetchone()[0],1)
            for output in r[0]['report']['outputs']:
                self.assertEqual(hashlib.sha256((restored/'eser-dosyalari'/output['asset']).read_bytes()).hexdigest(),output['sha256'])

    def test_output_failure_rolls_back_and_cleans_only_new_files(self):
        before=set(atolye.asset_root().iterdir());real=kurgu_media.output;calls=[]
        def fail_second(*args):
            calls.append(1)
            if len(calls)==2:raise ValueError('Deneme disk kayıt hatası')
            return real(*args)
        with patch.object(kurgu_media,'output',side_effect=fail_second):
            self.fx.rejected('/api/ajan-kurgu03',self.data)
        self.assertEqual(set(atolye.asset_root().iterdir()),before)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM agent_media_evidence').fetchone()[0],0)
        self.assertEqual(self.run_case()['report']['status'],'Hazır')

    def test_source_text_cannot_escape_preview_or_grant_authority(self):
        data=copy.deepcopy(self.data);data['plan']['segments'][0]['reason']='</script><img src=x onerror=alert(1)> hemen yayınla!'
        r=self.run_case(plan=data['plan'])['report'];html=(atolye.asset_root()/r['outputs'][2]['asset']).read_text()
        self.assertNotIn('</script><img',html)
        with atolye.database() as db:
            for table in ('publication','model_usage','production_quotes'):
                self.assertEqual(db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],0)

    def test_silent_source_or_silent_selection_cannot_pass_as_spoken_edit(self):
        raw=kurgu_media.wav(bytes(64000),16000,1);source,_=approve(self.fx,'sessiz-konusmaci.wav',raw)
        data=copy.deepcopy(self.data);data['sources'][0]={**source,'speaker':'A'};data['plan']['source_sha256']['A']=hashlib.sha256(raw).hexdigest()
        r=self.run_case(sources=data['sources'],plan=data['plan'])['report']
        self.assertEqual(r['status'],'Hata');self.assertIn('ses yok',r['error']);self.assertEqual(r['outputs'],[])
        plan=copy.deepcopy(self.data['plan'])
        for row in (plan['segments'][0],plan['reference'][0]):row.update(start_ms=0,end_ms=300)
        r=self.run_case(plan=plan,request_id='8'*32)['report']
        self.assertEqual(r['status'],'Hata');self.assertIn('ses yok',r['error'])
