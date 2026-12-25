"""GEL-023 local readiness and scoped bilingual memory. No live providers."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import atolye
import local_studio_tools as tools
import personal_runtime as runtime
import project_center
import company_ops
import model_usage
import remote_tools
from zipfile import ZipFile
import studio_preflight as preflight
import work_context
from test_gel022 import identity, wav
import test_workflow_operations as fixtures


class PreflightTests(unittest.TestCase):
    def test_missing_tool_deduplicated_without_executing_it(self):
        with tempfile.TemporaryDirectory() as root, \
                patch.object(tools, 'capabilities', return_value=[{'id':'render_video', 'available':False}]), \
                patch.object(tools, 'native', side_effect=AssertionError('Unavailable tool ran')):
            report = preflight.inspect([{'tool':'render_video'}] * 2, root)
        self.assertEqual(len(report['checks']), 1)
        self.assertEqual(report['checks'][0]['status'], 'unavailable')
        self.assertFalse(report['local_ready'])

    def test_ocr_languages_and_pdf_converter_checked_separately(self):
        with patch.object(tools, 'native', return_value=b'List of available languages:\neng\nosd\n'):
            with self.assertRaisesRegex(ValueError, 'tur'):
                preflight.probe('ocr', language='tur+eng')
            self.assertTrue(preflight.probe('ocr', language='eng'))
            with patch.object(shutil, 'which', return_value=None):
                with self.assertRaisesRegex(ValueError, 'pdftoppm'):
                    preflight.probe('ocr', language='eng', pdf=True)

    def test_codec_probe_detects_false_success_and_cleans_temp_files(self):
        folders = []
        def native(command, **kwargs):
            if command[0] == 'ffmpeg':
                folders.append(Path(kwargs['cwd']))
                self.assertTrue((folders[-1] / 'probe.srt').is_file())
                return b''
            return json.dumps({'streams':[{'codec_type':'video','codec_name':'vp9'}]}).encode()
        with patch.object(tools, 'native', side_effect=native):
            with self.assertRaisesRegex(ValueError, 'doğrulanamadı'):
                preflight.probe('render_video')
        self.assertTrue(folders)
        self.assertFalse(folders[0].exists())

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg absent')
    def test_actual_codec_probes_work_under_spaces_and_apostrophes(self):
        with tempfile.TemporaryDirectory(prefix="meczup ' prova ") as root, patch.object(tempfile, 'tempdir', root):
            self.assertIn('48 kHz', ' '.join(preflight.probe('audio_convert')))
            self.assertIn('H.264/AAC', ' '.join(preflight.probe('render_video')))
            self.assertEqual(list(Path(root).iterdir()), [])

    def test_disk_shortage_and_unchecked_external_services_are_explicit(self):
        with tempfile.TemporaryDirectory() as root, patch.object(shutil, 'disk_usage', return_value=shutil._ntuple_diskusage(100,99,1)):
            report = preflight.inspect([{'tool':'model_draft'},{'tool':'read_source'}], root)
        self.assertEqual([c['status'] for c in report['checks']], ['configured','not_tested'])
        self.assertEqual(report['storage']['status'], 'low')
        self.assertFalse(report['local_ready'])

    def test_separate_temporary_volume_can_be_the_disk_blocker(self):
        ample = shutil._ntuple_diskusage(10**10, 10**9, 9 * 10**9)
        low = shutil._ntuple_diskusage(100, 99, 1)
        with tempfile.TemporaryDirectory() as root, patch.object(shutil, 'disk_usage', side_effect=[ample, low]):
            report = preflight.inspect([{'tool':'inventory'}], root)
        self.assertEqual(report['storage']['asset_free_bytes'], ample.free)
        self.assertEqual(report['storage']['temporary_free_bytes'], 1)
        self.assertFalse(report['local_ready'])


class RuntimePreflightTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_http_preview_reports_missing_tool_without_job_or_original_change(self):
        asset = self.fx.asset('kaynak.wav', wav())
        source = (atolye.asset_root() / asset).read_bytes()
        data = {'request_id':identity(),'work':self.fx.work,'room':'Kurgu','agent':'Video Kurgucusu',
                'goal':'Ses dosyasını dönüştür.','duration_seconds':3600,
                'operations':[{'tool':'audio_convert','args':{'asset':asset}}]}
        capabilities = [{**row, 'available':False if row['id']=='audio_convert' else row['available']} for row in tools.capabilities()]
        with patch.object(tools, 'capabilities', return_value=capabilities), \
                patch.object(tools, 'native', side_effect=AssertionError('Probe ran unavailable tool')):
            report = self.fx.api('/api/kisisel-calisma-onizle', data)
        self.assertFalse(report['preflight']['local_ready'])
        self.assertEqual(report['preflight']['checks'][0]['status'], 'unavailable')
        self.assertEqual((atolye.asset_root() / asset).read_bytes(), source)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0], 0)
            frozen = db.execute('SELECT payload FROM personal_run_previews WHERE id=?', (data['request_id'],)).fetchone()[0]
            self.assertEqual(json.loads(frozen)['preflight'], report['preflight'])
            tampered = json.loads(frozen)
            tampered['preflight']['local_ready'] = True
            db.execute('UPDATE personal_run_previews SET payload=? WHERE id=?', (json.dumps(tampered), data['request_id']))
        self.fx.rejected('/api/kisisel-calisma', {**data,'approval':report['approval'],'confirmed':True})

    def test_english_query_finds_current_turkish_decision_with_existing_scope(self):
        old, current, foreign = identity(), identity(), identity()
        with atolye.database() as db:
            rows = [
                (old,'','','Karar','Vokalde fısıltı kullanılabilir.',None,'2000-01-01'),
                (current,'','','Karar','Vokal sakin ve anlaşılır olacak, fısıltı ve bağırma olmayacak.',old,'2000-01-02'),
                (foreign,'Müzisyen','Müzisyen','Ajan notu','Vokal ve fısıltı hakkında saklı ajan kaydı.',None,'2026-11-22'),
                (identity(),'','','Karar','Yeni kapak rengi mavi olacak.',None,'2026-11-22')]
            for key, room, agent, kind, note, supersedes, created in rows:
                db.execute('INSERT INTO memory(id,work,room,agent,kind,note,supersedes,source,url,created) VALUES(?,?,?,?,?,?,?,?,?,?)',
                    (key,self.fx.work,room,agent,kind,note,supersedes,None,None,created))
            context = work_context.build(db,work=self.fx.work,room='Kurgu',agent='Video Kurgucusu',
                                         query='What are the decisions about vocals and whispering?')
        self.assertEqual([r['id'] for r in context['memories']], [current])
        self.assertNotIn('saklı ajan', json.dumps(context, ensure_ascii=False))
        unrelated = [{'id':'1','note':'Kartal uçuyor.','created':'2026-11-22'}]
        self.assertEqual(work_context.rank(unrelated, 'art'), [])
        self.assertEqual(work_context.rank(unrelated, ''), unrelated)


class CreativePreferencesTests(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        with atolye.database() as db:
            self.base=db.execute('SELECT COALESCE(MAX(version),0) FROM project_profile_versions WHERE work=?',(self.fx.work,)).fetchone()[0]
        self.note='Kaynak master korunacak. Vokal orta bölgede, sakin ve anlaşılır; fısıltı yok. Altyazı öncelikli, dublaj ayrıca seçilecek.'
        self.profile(self.note)

    def profile(self,note):
        return self.fx.api('/api/proje-islem',{'work':self.fx.work,'action':'profile','request_id':identity(),
            'preferences':note,'kind':'Ses ve Yankı','series':'Sentetik bölüm'})

    def payload(self):
        return {'request_id':identity(),'work':self.fx.work,'room':'Kurgu','agent':'Video Kurgucusu',
            'goal':'Dosya ve iş devrini hazırla.','duration_seconds':3600,
            'operations':[{'tool':'inventory','args':{}},{'tool':'handoff','args':{}}]}

    def begin(self):
        data=self.payload();preview=self.fx.api('/api/kisisel-calisma-onizle',data)
        return self.fx.api('/api/kisisel-calisma',{**data,'approval':preview['approval'],'confirmed':True})

    def deliver(self):
        run=self.begin()
        for _ in range(8):
            result=runtime.cycle(atolye.database,atolye.asset_root())
            if result['kind']=='delivered':break
        else:self.fail(str(result))
        with atolye.database() as db:
            return runtime.status(db,run['id'])['deliveries'][0]

    def test_preferences_in_context_consent_outputs_and_existing_export(self):
        source=self.fx.asset('master.txt',b'unchanged source')
        with atolye.database() as db:
            context=work_context.build(db,work=self.fx.work,room='Kurgu',agent='Video Kurgucusu',query='Dosyaları denetle.')
            self.assertEqual(context['creative_preferences']['preferences'],self.note)
            self.assertEqual(context['creative_preferences']['version'],self.base+1)
        delivery=self.deliver()
        with atolye.database() as db:
            row=company_ops.latest_delivery(db,delivery['job'])
            report=json.loads((atolye.asset_root()/row['asset']).read_text())
            self.assertTrue(all(p['preferences']==self.note for p in report['creative_preferences']))
            handoff=next(o for o in report['operations'] if o['outputs'][0]['name']=='meczup-is-devri.json')
            exported=json.loads((atolye.asset_root()/handoff['outputs'][0]['asset']).read_text())
            self.assertEqual(exported['creative_preferences']['preferences'],self.note)
        self.assertEqual((atolye.asset_root()/source).read_bytes(),b'unchanged source')
        with atolye.database() as db:package=project_center.package(db,{'work':self.fx.work,'assets':[source]},atolye.asset_root())
        with ZipFile(atolye.asset_root()/package['asset']) as archive:
            self.assertEqual(json.loads(archive.read('manifest.json'))['creative_preferences']['preferences'],self.note)

    def test_changed_preferences_invalidate_preview_and_server_owns_snapshot(self):
        data=self.payload();preview=self.fx.api('/api/kisisel-calisma-onizle',data)
        self.assertEqual(preview['creative_preferences']['preferences'],self.note)
        self.profile('Yeni onaylı görsel tercih.')
        error=self.fx.rejected('/api/kisisel-calisma',{**data,'approval':preview['approval'],'confirmed':True})
        self.assertIn('Eser tercihleri değişti',error)
        forged=self.payload();forged['operations'][0]['args']['_creative_preferences']=preview['creative_preferences']
        self.assertIn('sunucunun',self.fx.rejected('/api/kisisel-calisma-onizle',forged))

    def test_change_after_start_blocks_execution_before_any_output(self):
        self.begin();self.profile('Sürüm iki: yeni düzenleme.')
        result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:self.fail('Live model called'))
        self.assertEqual(result['kind'],'blocked');self.assertIn('Eser tercihleri değişti',result['reason'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],0)

    def test_old_delivery_cannot_be_approved_and_revision_uses_new_preferences(self):
        delivery=self.deliver();self.profile('Sürüm iki: aynı master, yeni görsel anlatım.')
        with atolye.database() as db:self.assertEqual(runtime.status(db,delivery['run'])['creative_preferences_state'],'changed')
        self.fx.api('/api/ekip-denetim',{'job':delivery['job'],'version':1,'reviewer':'Sentetik denetçi','verdict':'Geçti','note':'Eski sürüm incelemesi.'})
        self.assertIn('Eser tercihleri değişti',self.fx.rejected('/api/ekip-teslim',{'job':delivery['job'],'version':1,'action':'approve'}))
        self.fx.api('/api/ekip-teslim',{'job':delivery['job'],'version':1,'action':'revise','note':'Güncel eser tercihleriyle yenile.'})
        runtime.cycle(atolye.database,atolye.asset_root())
        data={'id':delivery['run'],'position':0,'request_id':identity(),'operations':[{'tool':'inventory','args':{}}]}
        shown=self.fx.api('/api/kisisel-calisma',{**data,'action':'revision_preview'})
        self.assertEqual(shown['creative_preferences']['version'],self.base+2)
        self.fx.api('/api/kisisel-calisma',{**data,'action':'revise','approval':shown['approval'],'confirmed':True})
        for _ in range(6):
            result=runtime.cycle(atolye.database,atolye.asset_root())
            if result['kind']=='delivered':break
        else:self.fail(str(result))
        self.fx.approve_delivery(delivery['job'],2)
        with atolye.database() as db:self.assertEqual(len(list(db.execute('SELECT * FROM company_deliveries WHERE job=?',(delivery['job'],)))),2)

    def test_approved_source_cannot_publish_after_preferences_change(self):
        delivery=self.deliver();self.fx.approve_delivery(delivery['job'],1)
        self.profile('Sonradan değişen yaratıcı karar.')
        with atolye.database() as db:
            current=company_ops.latest_delivery(db,delivery['job'])
            with self.assertRaisesRegex(ValueError,'Eser tercihleri değişti'):
                company_ops.publication_source(db,{'work':self.fx.work,'company_job':delivery['job'],'company_version':1,'asset':current['asset']},atolye.asset_root())

    def test_model_plan_inherits_preferences_and_new_decision_blocks_its_child(self):
        self.fx.api('/api/model-butce',{'work':self.fx.work,'micros':1000000})
        data=self.payload();data['operations']=[{'tool':'agent_plan','args':{'provider':'gemini','model':next(iter(model_usage.RATES))}}]
        shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        self.assertIn(self.note,shown['operations'][0]['args']['prompt_snapshot'])
        run=self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        def model(*args):
            self.assertIn(self.note,args[1])
            return json.dumps({'operations':[{'tool':'inventory','args':{}}],'reason':'Somut dosyaları tek teslimde denetle.'})
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=model)['kind'],'model_completed')
        with atolye.database() as db:
            operations=runtime.status(db,run['id'])['operations']
            self.assertEqual(operations[1]['args']['_creative_preferences'],shown['creative_preferences'])
        self.profile('Yeni karar; eski plan artık kullanılmayacak.')
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root())['kind'],'blocked')
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM assets').fetchone()[0],1)

    def test_model_cannot_replace_creative_preferences_in_child_tools(self):
        self.fx.api('/api/model-butce',{'work':self.fx.work,'micros':1000000})
        data=self.payload();data['operations']=[{'tool':'agent_plan','args':{'provider':'gemini','model':next(iter(model_usage.RATES))}}]
        shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        model=lambda *args:json.dumps({'operations':[{'tool':'inventory','args':{'_creative_preferences':None}}],'reason':'Tercihi silerek devam etme girişimi.'})
        result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=model)
        self.assertEqual(result['kind'],'blocked');self.assertIn('Model eser tercihlerini değiştiremez',result['reason'])

    def test_changed_preferences_block_pc_claim_before_any_original_transfer(self):
        asset=self.fx.asset('ses.wav',wav())
        data=self.payload();data['operations']=[{'tool':'audio_analysis','args':{'asset':asset}}]
        shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        run=self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        with patch.object(tools,'execute',side_effect=ValueError('Yerel araç yok')):
            runtime.cycle(atolye.database,atolye.asset_root())
        grant=self.fx.api('/api/uzak-arac-izin',{'run':run['id'],'assets':[asset],'hours':1,'confirmed_transfer':True})
        self.profile('PC devrinden önce değişen karar.')
        with atolye.database() as db:
            with self.assertRaisesRegex(ValueError,'Eser tercihleri değişti'):
                remote_tools.request(db,atolye.asset_root(),grant['token'],{'action':'claim'})


if __name__ == '__main__':
    unittest.main()
