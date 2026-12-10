"""GEL-016: WebM source flow never claims server-side video rendering.

Chromium/ffprobe integration is in kurgu_webm_browser.cjs, run separately on CI.
"""
import hashlib
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError

import atolye
import test_workflow_operations as fixtures
from kurgu23_samples import roughcut_input


class LocalWebmExportTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api

    def get_script(self,path):
        with urlopen(Request(self.fx.address+path),timeout=5) as response:
            self.assertEqual(response.status,200)
            return response.read().decode()

    def test_script_is_local_and_explicitly_supported_in_authenticated_app(self):
        html=self.get_script('/')
        self.assertIn('src="/kurgu-webm.js"',html)
        self.assertLess(html.index('src="/kurgu-webm.js"'),
                        html.index('src="/kurgu.js"'))
        helper=self.get_script('/kurgu-webm.js')
        self.assertIn('kurguRecordLocalWebm',helper)
        self.assertIn('canvas.captureStream(24)',helper)
        self.assertIn('createMediaElementSource',helper)
        self.assertIn('createMediaStreamDestination',helper)
        self.assertIn('MediaRecorder',helper)
        self.assertIn("getVideoTracks()",helper)
        self.assertIn("getAudioTracks()",helper)
        self.assertIn("mimeType:mime",helper)
        self.assertIn('visibilitychange',helper)
        self.assertIn('128*1024*1024',helper)
        self.assertNotIn('fetch(',helper)
        self.assertNotIn('sendBeacon',helper)
        self.assertNotIn('getUserMedia',helper)
        self.assertNotIn('api(',helper)
        self.assertNotIn('new XMLHttpRequest',helper)

    def test_no_webm_automatically_added_to_existing_deliveries_or_publications(self):
        data=roughcut_input(self.fx)
        before={name:None for name in ('company_deliveries','tasks','publication')}
        with atolye.database() as db:
            for name in before:
                before[name]=db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0]
        result=self.api('/api/ajan-kurgu03',data)
        report=result['report']
        self.assertEqual(report['status'],'Hazır')
        self.assertEqual(len(report['sources']),3)
        self.assertTrue(all(item['sha256'] for item in report['sources'].values()))
        self.assertEqual([x['name'].split('.')[-1] for x in report['outputs']],['wav','json','html'])
        self.assertEqual(report['checks']['video_frames_processed'],False)
        with atolye.database() as db:
            for name in before:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM '+name).fetchone()[0],before[name])
        # The browser recorder is deliberately not the server's pretend MP4 encoder.
        self.assertFalse(any(x['name'].endswith(('.mp4','.webm')) for x in report['outputs']))

    def test_recording_ui_requires_human_download_and_explicit_cancel(self):
        ui=self.get_script('/kurgu.js')
        self.assertIn('Yerelde gerçek WebM video kaydet · 320×180',ui)
        self.assertIn("new AbortController()",ui)
        self.assertIn("activeRecording.abort()",ui)
        # KURGU-07 adds explicit run identity and distinguishes optional
        # human-captioned files; real browser regression checks both filenames.
        self.assertIn("downloadBlob(encoded.blob,namedWebm.name)",ui)
        self.assertIn("'KURGU-04-'",ui)
        self.assertIn('source_approved_sha256',ui)
        self.assertIn('timeline_pcm_sha256',ui)
        self.assertIn("has_video:encoded.has_video,has_audio:encoded.has_audio",ui)
        self.assertIn("report.checks?.pcm_sha256",ui)
        self.assertIn('gerçek ses',ui)
        self.assertIn('Ses/görüntü senkronu',ui)
        self.assertIn('otomatik eser teslimi',ui) # explicit no automatic approval
        self.assertNotIn('api(\'/api/yayin',ui)
        self.assertNotIn('innerHTML',ui)

    def test_export_requires_synthetic_fixture_not_private_real_audio(self):
        data=roughcut_input(self.fx)
        report=self.api('/api/ajan-kurgu03',data)['report']
        file=next(item for item in report['outputs'] if item['name'].endswith('.wav'))
        raw=(atolye.asset_root()/file['asset']).read_bytes()
        self.assertEqual(file['sha256'],hashlib.sha256(raw).hexdigest())
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)


if __name__=='__main__':
    unittest.main()
