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


if __name__ == '__main__':
    unittest.main()
