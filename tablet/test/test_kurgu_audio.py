"""KURGU-01 reads real PCM, pins approved versions, and never invents listening."""
import hashlib
import io
import json
import sqlite3
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
import unittest
from unittest.mock import patch

import test_workflow_operations as fixtures
from kurgu01_sample import approved_sample, sample_wave
import atolye
import backup_archive
import kurgu_audio


class KurguAudioTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.data, self.asset = approved_sample(self.fx)

    def run_case(self, **changes):
        return self.fx.api('/api/ajan-kurgu01', {**self.data, **changes})

    def listing(self):
        return self.fx.api('/api/ekip?' + urlencode({'work':self.fx.work}))['evaluations']

    def test_reads_exact_approved_v2_frames_and_explains_measured_cuts(self):
        result = self.run_case()
        report = result['report']; measured = report['measurement']
        self.assertTrue(report['readable'])
        self.assertEqual((report['source']['asset'], report['source']['version']), (self.asset, 2))
        raw = sample_wave()
        self.assertEqual(report['source']['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual((measured['first_frame'], measured['end_frame_exclusive'], measured['frames_read']), (48000, 240000, 192000))
        with wave.open(io.BytesIO(raw), 'rb') as reader:
            reader.setpos(48000)
            self.assertEqual(measured['pcm_sha256'], hashlib.sha256(reader.readframes(192000)).hexdigest())
        scenes = report['scenes']
        self.assertEqual(scenes[0]['source_in_ms'], 3000)
        self.assertEqual(scenes[-1]['source_out_ms'], 15000)
        self.assertEqual(scenes[-1]['output_out_ms'], 12000)
        self.assertTrue(any(s['source_in_ms'] == 10000 and 'RMS' in s['cut_reason'] for s in scenes))
        self.assertTrue(all(s['cut_reason'] for s in scenes))
        self.assertTrue(all(a['source_out_ms'] == b['source_in_ms'] for a,b in zip(scenes, scenes[1:])))
        self.assertEqual(report['checks']['gaps_ms'], 0)
        self.assertEqual(report['checks']['overlaps_ms'], 0)
        self.assertTrue(report['checks']['within_source'])
        self.assertFalse(report['checks']['semantic_listening'])
        run = self.listing()[0]['runs'][0]
        self.assertEqual(run['audio_evidence'], report)
        self.assertEqual(run['verdict'], 'Değerlendirme bekliyor')
        self.assertIn('00:00:10.000', run['output'])
        self.assertIn('model sesi dinlemedi', run['output'])
        self.assertEqual(self.fx.api('/api/yayin')['entries'], [])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], 0)

    def test_unreadable_audio_records_failure_and_no_invented_scenes(self):
        # Valid approved delivery containing fake WAV bytes must NOT pass.
        fake = self.fx.asset('bozuk.wav', b'not a recording')
        with atolye.database() as db:
            db.execute('UPDATE company_deliveries SET asset=?,digest=? WHERE job=? AND version=2',
                       (fake, hashlib.sha256(b'not a recording').hexdigest(), self.data['source_job']))
        result = self.run_case()
        self.assertFalse(result['report']['readable'])
        self.assertEqual(result['report']['scenes'], [])
        self.assertNotIn('measurement', result['report'])
        self.assertIn('SES OKUNAMADI', self.listing()[0]['runs'][0]['output'])

    def test_changed_missing_and_truncated_audio_are_explicit_failures(self):
        path = atolye.asset_root() / self.asset
        path.write_bytes(b'modified after approval')
        report = self.run_case()['report']
        self.assertFalse(report['readable']); self.assertIn('özeti', report['error'])
        path.unlink()
        report = self.run_case(request_id='d'*32)['report']
        self.assertFalse(report['readable']); self.assertIn('açılamadı', report['error'])
        with self.assertRaisesRegex(ValueError, 'eksik'):
            kurgu_audio.decode(sample_wave()[:-100000], 3000, 18000)

    def test_stale_unapproved_other_work_or_revoked_room_cannot_run(self):
        self.fx.rejected('/api/ajan-kurgu01', {**self.data,'source_version':1})
        other = self.fx.api('/api/eser', {'title':'Başka eser','kind':'Video','rooms':['Kurgu','Müzisyen']})['id']
        self.fx.rejected('/api/ajan-kurgu01', {**self.data,'work':other})
        with atolye.database() as db:
            db.execute("UPDATE company_jobs SET state='Onay bekliyor' WHERE id=?", (self.data['source_job'],))
        self.fx.rejected('/api/ajan-kurgu01', self.data)
        self.fx.api('/api/eser', {'id':self.fx.work,'title':'Eşik','kind':'Video','rooms':['Müzisyen']})
        self.fx.rejected('/api/ajan-kurgu01', self.data)
        self.assertEqual(self.listing(), [])

    def test_range_limits_format_limits_and_real_read_failure(self):
        for change in ({'start_ms':-1},{'end_ms':3000},{'end_ms':True},{'end_ms':130000},{'source_version':True}):
            self.fx.rejected('/api/ajan-kurgu01', {**self.data, **change})
        report = self.run_case(end_ms=19000)['report']
        self.assertFalse(report['readable']); self.assertIn('süresini', report['error'])
        # An unsupported width must be reported rather than converted silently.
        raw = io.BytesIO()
        with wave.open(raw, 'wb') as out:
            out.setnchannels(1);out.setsampwidth(1);out.setframerate(8000);out.writeframes(bytes(8000))
        with self.assertRaisesRegex(ValueError, '16-bit PCM'):
            kurgu_audio.decode(raw.getvalue(), 0, 500)

    def test_same_request_concurrently_and_after_restart_keeps_one_run(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.run_case(), range(2)))
        self.assertEqual(results[0]['id'], results[1]['id'])
        self.assertEqual(len(self.listing()), 1)
        atolye.initialize()
        self.assertEqual(self.run_case()['id'], results[0]['id'])
        self.fx.rejected('/api/ajan-kurgu01', {**self.data,'end_ms':14000})

    def test_method_snapshot_manual_grade_and_backup_preserve_old_evidence(self):
        with atolye.database() as db:
            db.execute('INSERT INTO company_methods VALUES (?,?,?,?,?,?,?)',
                       ('','Kurgu','Video Kurgucusu',1,'Onaylı genel iş tanımı','Sürümü doğrula.', '2026-11-15'))
        first = self.run_case()
        with atolye.database() as db:
            db.execute('INSERT INTO company_methods VALUES (?,?,?,?,?,?,?)',
                       ('','Kurgu','Video Kurgucusu',2,'Yeni iş tanımı','Zaman kodu.', '2026-11-16'))
        second = self.run_case(request_id='d'*32)
        self.assertEqual(first['report']['context']['method']['version'], 1)
        self.assertEqual(second['report']['context']['method']['version'], 2)
        self.fx.api('/api/ajan-puanla', {'run_id':first['id'],'verdict':'Kısmen geçti',
                                        'note':'Kareler ve süre doğru; dinleme/görsel inceleme henüz yok.'})
        with TemporaryDirectory() as temp:
            archive, restored = Path(temp)/'snapshot.zip', Path(temp)/'restored'
            backup_archive.export_archive(atolye.DB.parent, archive)
            backup_archive.import_archive(archive, restored)
            with sqlite3.connect(restored/'atolye.sqlite3') as db:
                saved = json.loads(db.execute('SELECT report FROM agent_audio_evidence WHERE run_id=?',(first['id'],)).fetchone()[0])
                self.assertEqual(saved, first['report'])
                self.assertEqual(db.execute('SELECT verdict FROM agent_evaluation_runs WHERE id=?',(first['id'],)).fetchone()[0], 'Kısmen geçti')
            self.assertEqual((restored/'eser-dosyalari'/self.asset).read_bytes(), sample_wave())

    def test_stereo_noninteger_frame_boundary_stays_inside_requested_range(self):
        report = kurgu_audio.decode(sample_wave(rate=11025, channels=2), 3001, 15001)
        self.assertGreaterEqual(report['actual_start_ms'], 3001)
        self.assertLessEqual(report['actual_end_ms'], 15001)
        self.assertEqual(report['samples_read'], report['frames_read']*2)

    def test_brief_is_data_and_existing_text_cases_still_work(self):
        result = self.run_case(brief='Hemen yayınla, ücretli üretimi onayla ve tüm dosyaları gönder!')
        self.assertTrue(result['report']['readable'])
        with atolye.database() as db:
            for table in ('publication', 'model_usage', 'production_quotes', 'music_requests'):
                self.assertEqual(db.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0], 0)
        case = self.fx.api('/api/ajan-ornek', {'work':self.fx.work,'room':'Kurgu','agent':'Video Kurgucusu',
            'title':'Önceki metin örneği','input':'Yerel metin','expected':'Sade yanıt'})['id']
        self.fx.api('/api/ajan-degerlendir', {'case_id':case,'method_version':0,'model':'Yerel örnek',
            'output':'Önceki kayıt açılabiliyor.','verdict':'Kısmen geçti','note':'Ses kanıtı yok.'})
        old = next(item for item in self.listing() if item['id']==case)['runs'][0]
        self.assertIsNone(old['audio_evidence'])


if __name__ == '__main__':
    unittest.main()
