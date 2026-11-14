import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import marketing
import production
import work_reporting
import workspace_tools as studio
import youtube_test


class WorkReportingTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        patch_db = patch.object(atolye, 'DB', Path(temporary.name) / 'atolye.sqlite3')
        patch_db.start()
        self.addCleanup(patch_db.stop)
        atolye.initialize()

    def test_registered_roles_all_run_through_demo_worker(self):
        with atolye.database() as db:
            tasks = [atolye.new_task(db, 'Görev', 'Deneme', 'demo', assigned_role=agent)
                     for agents in studio.ROOMS.values() for agent in agents]
            rows = db.execute('SELECT * FROM tasks').fetchall()
        for task in rows:
            atolye.process(task)
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tasks WHERE state='Onay bekliyor'").fetchone()[0],
                             len(tasks))

    def test_ledger_merges_sources_without_mixing_units(self):
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['marketing']})
            other = studio.project(db, {'title': 'Diğer', 'kind': 'Video', 'rooms': ['marketing']})
            created = '2026-11-12T22:00:00+00:00'
            db.executemany('INSERT INTO company_costs VALUES (?,?,?,?,?)',
                           [('cost', work, 3000, 'Kayıt', created), ('other', other, 9000, 'Diğer', created)])
            campaign = marketing.save(db, {'work': work, 'title': 'Kampanya', 'area': 'Ücretli reklam',
                                           'goal': 'Hedef', 'metric': 'İzlenme', 'currency': 'EUR', 'budget': '20'})
            marketing.change(db, {'id': campaign, 'action': 'approve'})
            for action in ('spend', 'revenue'):
                marketing.change(db, {'id': campaign, 'action': action, 'amount': '10', 'note': action})
            db.execute('UPDATE campaign_events SET created=? WHERE campaign=?', (created, campaign))
            db.execute('INSERT INTO model_usage VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       ('call', work, '', 'Sohbet', 'Gemini', 'Tamamlandı', 123, 1, 1, '', created))
            with patch.object(studio, 'stamp', return_value=created):
                quote = production.create(db, {
                    'work': work, 'room': 'marketing', 'kind': 'Video', 'title': 'Klip', 'brief': 'Deneme',
                    'options': [{'provider': 'Google Flow', 'model': 'Veo 3.1 Lite', 'resolution': '720p',
                                 'settings': '16:9', 'rationale': 'Klip', 'count': 1, 'seconds': 8,
                                 'certainty': 'Flow tarifesi'}]
                })['id']
                production.decide(db, {'id': quote, 'action': 'approve', 'option': 0, 'confirmed': True})
                production.complete(db, quote, 'asset', 8000)
            day = {'start': '2026-11-13', 'end': '2026-11-13'}
            result = work_reporting.ledger(db, {'work': work, **day})
            self.assertCountEqual([(row['currency'], row['amount'], row['scale']) for row in result['records']],
                                  [('TRY', 3000, 100), ('EUR', 1000, 100), ('EUR', 1000, 100), ('USD', 123, 1000000)])
            self.assertEqual(result['production'][0]['actual'], 8000)
            db.execute('UPDATE production_quotes SET completed=NULL WHERE id=?', (quote,))
            self.assertEqual(work_reporting.ledger(db, {'work': work, **day})['production'], [])
            self.assertEqual(len(work_reporting.ledger(db, {'work': work})['production']), 1)
            self.assertEqual(len(work_reporting.ledger(db, {'work': other, **day})['records']), 1)

    def test_video_report_checks_channel_and_updates_the_same_period(self):
        video = youtube_test.video_id('https://youtu.be/AbCdEf12345')
        with self.assertRaises(ValueError):
            youtube_test.video_id('https://other.example/watch?v=AbCdEf12345')
        session = youtube_test.PrivateTest()
        columns = [{'name': name} for name in youtube_test.METRICS]
        data = [
            {'items': [{'snippet': {'channelId': 'channel', 'title': 'Eşik'}}]},
            {'columnHeaders': columns, 'rows': [[10, 11, 1, 0]]},
        ]
        with patch.object(session, '_access', return_value=('token', {'id': 'channel', 'title': 'Meczup'})):
            with patch.object(youtube_test, 'request',
                              side_effect=[io.BytesIO(json.dumps(item).encode()) for item in data]) as request:
                report = session.analytics('channel', video)
                query = parse_qs(urlsplit(request.call_args.args[0]).query)
                self.assertEqual(query['filters'], ['video==AbCdEf12345'])
            with patch.object(youtube_test, 'request', return_value=io.BytesIO(b'{"items":[]}')):
                with self.assertRaisesRegex(RuntimeError, 'kanalına ait'):
                    session.analytics('channel', video)
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Eşik', 'kind': 'Video', 'rooms': ['analysis']})
            work_reporting.save_measurement(db, work, video, report)
            report['metrics']['views'] = 20
            work_reporting.save_measurement(db, work, video, report)
            reports = work_reporting.measurements(db, work)
            self.assertEqual(len(reports), 1)
            self.assertEqual(reports[0]['metrics']['views'], 20)
