"""Actual read-only report requests, bounded scheduling and normal human delivery."""
import io
import json
import os
import subprocess
import sys
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import araclar
import atolye
import backup_archive
import company_ops
import episode_feedback as feedback
import episode_release
import personal_runtime
import work_context
import youtube_analytics as analytics
import youtube_test
import test_youtube_languages as fixtures
from test_gel022 import identity

NOW = datetime(2026, 11, 22, 12, tzinfo=timezone.utc)
OBSERVED = '2026-11-01T09:30:00+00:00'


def provider_report(dimension, values):
    return {'columnHeaders': [{'name': dimension, 'columnType': 'DIMENSION', 'dataType': 'STRING'},
        {'name': 'views', 'columnType': 'METRIC', 'dataType': 'INTEGER'},
        {'name': 'estimatedMinutesWatched', 'columnType': 'METRIC', 'dataType': 'FLOAT'}], 'rows': values}


class AnalyticsTransportTests(unittest.TestCase):
    def setUp(self):
        self.session = youtube_test.PrivateTest()
        self.metadata = {'id': fixtures.VIDEO, 'snippet': {'channelId': fixtures.CHANNEL}, 'status': {'privacyStatus': 'public'}}
        self.calls = []
        self.daily = [['2026-11-01', 0, 0.0], ['2026-11-02', 4, 1.25], ['2026-11-03', 6, 2.5]]
        self.countries = [['TR', 4, 1.25], ['US', 5, 2.0], ['ZZ', 1, 0.5]]

    def transport(self, url, token, method='GET', body=None, headers=None, timeout=25):
        self.assertEqual((token, method, body), ('test-token', 'GET', None))
        target = urlsplit(url)
        self.assertEqual(target.scheme + '://' + target.netloc + target.path, analytics.ENDPOINT)
        query = parse_qs(target.query)
        self.assertEqual(query['ids'], ['channel==' + fixtures.CHANNEL])
        self.assertEqual(query['filters'], ['video==' + fixtures.VIDEO])
        self.assertEqual(query['startDate'], ['2026-11-01'])
        self.assertEqual(query['endDate'], ['2026-11-03'])
        self.assertEqual(query['metrics'], ['views,estimatedMinutesWatched'])
        self.calls.append(query)
        dimension = query['dimensions'][0]
        return io.BytesIO(json.dumps(provider_report(dimension, self.daily if dimension == 'day' else self.countries)).encode())

    def collect(self):
        with patch.object(self.session, '_access', return_value=('test-token', {'id': fixtures.CHANNEL})), patch.object(self.session, 'episode_metadata', return_value=self.metadata):
            return analytics.collect(self.session, self.transport, fixtures.CHANNEL, fixtures.VIDEO, '2026-11-01', '2026-11-03', NOW)

    def test_exact_queries_actual_zero_fractional_minutes_and_no_language_inference(self):
        result = self.collect()
        self.assertTrue(result['complete'])
        self.assertEqual(result['reported_totals'], {'views': 10, 'estimatedMinutesWatched': 3.75})
        self.assertEqual(result['daily'][0]['views'], 0)
        self.assertIsNone(result['audience_languages_observed'])
        self.assertEqual(len(result['queries']), 2)
        self.assertEqual(len(result['queries'][0]['response_sha256']), 64)
        self.assertEqual(result['countries'][-1]['country'], 'ZZ')

    def test_missing_day_is_partial_not_zero(self):
        self.daily.pop(1)
        result = self.collect()
        self.assertFalse(result['complete'])
        self.assertEqual(result['missing_days'], ['2026-11-02'])
        self.assertEqual(result['reported_totals']['views'], 6)

    def test_malformed_duplicate_and_out_of_window_values_rejected(self):
        for values in ([['2026-11-01', True, 0]], [['2026-11-01', -1, 0]], [['2026-11-01', 1, float('nan')]],
                       [['2026-10-31', 1, 0]], [['2026-11-01', 1, 0], ['2026-11-01', 2, 0]]):
            with self.subTest(values=values):
                self.daily = values
                with self.assertRaises(ValueError): self.collect()
        self.daily = []
        for values in ([['tr', 1, 0]], [['TR', 1, 0], ['TR', 2, 0]]):
            self.countries = values
            with self.assertRaises(ValueError): self.collect()

    def test_country_pagination_bounded_and_preserves_all_rows(self):
        import string
        codes = [a+b for a in string.ascii_uppercase for b in string.ascii_uppercase][:230]
        original = self.transport
        def pages(url, *args, **kwargs):
            query = parse_qs(urlsplit(url).query)
            if query['dimensions'] == ['day']: return original(url, *args, **kwargs)
            self.calls.append(query)
            offset = int(query['startIndex'][0]) - 1
            return io.BytesIO(json.dumps(provider_report('country', [[code, 1, 0.5] for code in codes[offset:offset+200]])).encode())
        self.transport = pages
        result = self.collect()
        self.assertEqual(len(result['countries']), 230)
        self.assertEqual(len(result['queries']), 3)

    def test_private_video_and_unfinished_day_never_query_analytics(self):
        self.metadata['status']['privacyStatus'] = 'private'
        with self.assertRaises(ValueError): self.collect()
        self.assertEqual(self.calls, [])
        with patch.object(self.session, 'episode_metadata', side_effect=AssertionError('Early request')):
            with self.assertRaises(ValueError):
                analytics.collect(self.session, self.transport, fixtures.CHANNEL, fixtures.VIDEO, '2026-11-22', '2026-11-22', NOW)

    def test_timezone_fallback_without_system_database_and_dst_window(self):
        araclar.gerek('modul:tzdata')
        env = {**os.environ, 'PYTHONTZPATH': ''}
        check = subprocess.run([sys.executable, '-c', "from zoneinfo import ZoneInfo; from datetime import datetime; assert datetime(2026,1,1,tzinfo=ZoneInfo('Europe/Istanbul')).utcoffset().total_seconds()==10800; assert datetime(2026,7,1,tzinfo=ZoneInfo('America/Los_Angeles')).utcoffset().total_seconds()==-25200"], env=env, capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        # Clock fall-back produces a 25-hour calendar day. The day must close,
        # even though 24 hours from the observed 00:00 have already passed.
        start, end, due = analytics.window('2026-11-01T07:00:00+00:00', 1)
        self.assertEqual((start, end, due), ('2026-11-01', '2026-11-01', '2026-11-02T08:00:00+00:00'))


class EpisodeFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.YouTubeLanguagesTests(); self.fx.setUp(); self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work
        self.calls = []
        with atolye.database() as db:
            rooms = json.loads(db.execute('SELECT rooms FROM works WHERE id=?', (self.work,)).fetchone()[0])
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps([*rooms, 'analysis']), self.work))

    def approve(self, periods=(1,3,7)):
        data = {'work': self.work, 'action': 'preview', 'request_id': identity(), 'package': self.fx.package,
                'entries': [{'platform': 'YouTube', 'mode': 'youtube_private', 'account': fixtures.CHANNEL,
                    'asset': self.fx.video, 'due': (datetime.now(timezone.utc)+timedelta(hours=2)).isoformat(),
                    'for_children': False, 'synthetic': True, 'youtube_visibility': 'public', 'analysis_periods': list(periods)}]}
        self.preview = self.fx.fx.api('/api/bolum-yayin-islem', data)
        saved = self.fx.fx.api('/api/bolum-yayin-islem', {'work': self.work, 'action': 'approve', 'request_id': identity(),
            'preview': self.preview['id'], 'approval': self.preview['approval'], 'confirmed': True})
        self.publication = saved['entries'][0]['publication']
        self.release = saved['id']
        return saved

    def public(self):
        with atolye.database() as db:
            observed={'id':fixtures.VIDEO,'snippet':{'channelId':fixtures.CHANNEL},'status':{'privacyStatus':'public'}}
            db.execute("INSERT OR REPLACE INTO episode_youtube_visibility(publication,state,video,error,next_check,lease,expires,observed) VALUES(?,'public',?,'',?,'','',?)",(self.publication,fixtures.VIDEO,OBSERVED,json.dumps(observed)))
            db.execute("UPDATE publication SET status='Yayımlandı',result=? WHERE id=?", ('https://www.youtube.com/watch?v='+fixtures.VIDEO, self.publication))
            db.execute("UPDATE publication_history SET created=? WHERE publication=? AND status='Yayımlandı'", (OBSERVED, self.publication))

    def episode_analytics(self, account, video, start, end):
        self.assertEqual((account,video), (fixtures.CHANNEL,fixtures.VIDEO))
        self.calls.append((start,end))
        session = youtube_test.PrivateTest()
        metadata = {'id': video, 'snippet': {'channelId': account}, 'status': {'privacyStatus': 'public'}}
        def transport(url,*args,**kwargs):
            params = parse_qs(urlsplit(url).query)
            dim = params['dimensions'][0]
            if dim == 'country': values = [['TR', 10, 2.5], ['ZZ', 1, 0.1]]
            else:
                first,last = datetime.fromisoformat(start),datetime.fromisoformat(end)
                values = [[(first+timedelta(days=n)).date().isoformat(), 11, 2.6] for n in range((last-first).days+1)]
            return io.BytesIO(json.dumps(provider_report(dim,values)).encode())
        with patch.object(session,'episode_metadata',return_value=metadata), patch.object(session,'_access',return_value=('fixture-token',{'id':account})):
            return analytics.collect(session,transport,account,video,start,end,NOW)

    def tick(self,now=NOW): return feedback.cycle(atolye.database,atolye.asset_root(),self,now=now)

    def status(self):
        with atolye.database() as db: return feedback.listing(db,self.publication)

    def test_old_decision_never_inherits_measurement_authority_and_private_waits(self):
        self.assertEqual(self.tick()['kind'],'idle'); self.assertEqual(self.calls,[])
        saved = self.approve()
        self.assertEqual(saved['entries'][0]['analysis']['state'],'waiting_public')
        self.assertEqual(self.tick()['kind'],'idle'); self.assertEqual(self.status()['periods'],[])
        self.assertEqual(self.calls,[])
        self.assertEqual(self.preview['entries'][0]['analysis']['periods'],[1,3,7])

    def test_manual_public_label_without_same_video_provider_observation_never_reads(self):
        self.approve((1,))
        with atolye.database() as db:
            db.execute("UPDATE publication SET status='Yayımlandı',result=? WHERE id=?",('https://www.youtube.com/watch?v='+fixtures.VIDEO,self.publication))
        self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(self.calls,[])
        self.assertEqual(self.status()['state'],'waiting_public')

    def test_actual_periods_one_human_delivery_provenance_and_idempotency(self):
        self.approve(); self.public()
        self.assertEqual([self.tick()['kind'] for _ in range(3)],['ready']*3)
        self.assertEqual(self.tick()['kind'],'idle'); self.assertEqual(len(self.calls),3)
        state = self.status(); self.assertEqual(state['state'],'delivered')
        with atolye.database() as db:
            job = db.execute('SELECT * FROM company_jobs WHERE id=?',(state['job'],)).fetchone()
            self.assertEqual((job['room'],job['agent'],job['state']),('analysis','Performans Analisti','Onay bekliyor'))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_deliveries WHERE job=?',(state['job'],)).fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM delivery_reviews WHERE job=?',(state['job'],)).fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM work_lessons WHERE subject LIKE 'episode-metrics:%'").fetchone()[0],3)
            bundle = atolye.project_center.verify_bundle(db,atolye.asset_root(),state['job'],1)
            self.assertEqual(len(bundle['files']),4)
            data = json.loads((atolye.asset_root()/state['report']).read_bytes())
            self.assertEqual((data['package'],data['video']), (self.fx.package,fixtures.VIDEO))
            self.assertEqual(data['human_review'],'pending')
        replay = self.fx.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':'approve','request_id':identity(),
            'preview':self.preview['id'],'approval':self.preview['approval'],'confirmed':True})
        self.assertEqual(replay['id'],self.release)
        self.assertEqual(replay['entries'][0]['analysis']['job'],state['job'])

    def test_missing_data_retries_only_three_times_and_never_becomes_zero_or_verified(self):
        self.approve((1,));self.public();original = self.episode_analytics
        def missing(*args):
            result=original(*args);result.update(complete=False,missing_days=['2026-11-01'],daily=[],reported_totals={'views':0,'estimatedMinutesWatched':0});return result
        self.episode_analytics=missing
        self.assertEqual(self.tick()['kind'],'retry');self.assertEqual(self.tick()['kind'],'idle')
        self.assertEqual(self.tick(NOW+timedelta(days=1))['kind'],'retry')
        self.assertEqual(self.tick(NOW+timedelta(days=2))['kind'],'partial')
        self.assertEqual(self.tick(NOW+timedelta(days=3))['kind'],'idle')
        self.assertEqual(len(self.calls),3);state=self.status();self.assertEqual(state['state'],'delivered')
        self.assertIn('Eksik günler',state['periods'][0]['error'])
        with atolye.database() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM work_lessons WHERE subject LIKE 'episode-metrics:%'").fetchone()[0],0)

    def test_lost_last_read_after_restart_finishes_without_a_fourth_attempt(self):
        self.approve((1,));self.public()
        with atolye.database() as db:
            feedback.queue(db)
            db.execute("UPDATE episode_feedback_checks SET state='reading',attempts=3,lease='old',expires='2000-01-01'")
        self.assertEqual(self.tick()['kind'],'idle')
        state=self.status();self.assertEqual(state['state'],'delivered')
        self.assertEqual(state['periods'][0]['state'],'failed');self.assertEqual(self.calls,[])

    def test_errors_are_bounded_and_provider_secrets_are_not_recorded(self):
        self.approve((1,));self.public()
        def denied(*args):self.calls.append(1);raise RuntimeError('secret-token fixture-value')
        self.episode_analytics=denied
        for n in range(3):self.tick(NOW+timedelta(days=n))
        state=self.status();self.assertEqual(state['periods'][0]['state'],'failed')
        self.assertNotIn('secret-token',json.dumps(state));self.assertEqual(len(self.calls),3)
        self.assertEqual(self.tick(NOW+timedelta(days=4))['kind'],'idle')

    def test_cancellation_during_read_discards_result_and_stops_future_reads(self):
        self.approve((1,));self.public();original=self.episode_analytics
        def cancelled(*args):
            result=original(*args)
            self.fx.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':'cancel_postprocess','request_id':identity(),'release':self.release,'confirmed':True})
            return result
        self.episode_analytics=cancelled
        self.assertEqual(self.tick()['kind'],'discarded');self.assertEqual(self.tick()['kind'],'idle')
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.status()['periods'][0]['state'],'cancelled')

    def test_lease_prevents_concurrent_duplicate_reads(self):
        self.approve((1,));self.public();entered=threading.Event();proceed=threading.Event();original=self.episode_analytics
        def blocked(*args):entered.set();self.assertTrue(proceed.wait(10));return original(*args)
        self.episode_analytics=blocked;results=[]
        thread=threading.Thread(target=lambda:results.append(self.tick()));thread.start()
        try:
            self.assertTrue(entered.wait(10));self.assertEqual(self.tick()['kind'],'idle')
        finally:proceed.set();thread.join(10)
        self.assertFalse(thread.is_alive());self.assertEqual(results[0]['kind'],'ready');self.assertEqual(len(self.calls),1)

    def test_restore_pauses_measurements_and_new_source_does_not_relabel_old_video(self):
        self.approve((1,));self.public()
        self.fx.episode.save('metadata','en',version=1,title='Next version',description='New creative source scope.')
        self.assertEqual(self.tick()['kind'],'ready')
        self.assertEqual(self.status()['state'],'delivered')
        with atolye.database() as db:
            # A restore must pause the active read scopes, never restart them.
            db.execute("UPDATE episode_feedback SET state='collecting'")
            db.execute("UPDATE episode_feedback_checks SET state='retry'")
        backup_archive.pause_external(atolye.DB)
        self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(len(self.calls),1)
        self.assertEqual(self.status()['state'],'paused')

    def test_mutated_video_account_or_package_binding_cannot_read(self):
        self.approve((1,));self.public()
        with atolye.database() as db:
            feedback.queue(db)
            db.execute('UPDATE publication SET result=? WHERE id=?',('https://www.youtube.com/watch?v=xxcdEFgh123',self.publication))
        self.assertEqual(self.tick()['kind'],'retry');self.assertEqual(self.calls,[])

    def test_invalid_periods_private_and_disabled_analysis_rejected(self):
        with atolye.database() as db:
            package={'plan':{'languages':['tr','en']}}
            entry={'work':self.work,'mode':'youtube_private','youtube_visibility':'public'}
            for periods in ([True],[2],[1,1],list(range(4))):
                with self.assertRaises(ValueError):feedback.grant(db,{**entry,'analysis_periods':periods},package)
            with self.assertRaises(ValueError):feedback.grant(db,{**entry,'youtube_visibility':'private','analysis_periods':[1]},package)
            db.execute("UPDATE works SET rooms='[]' WHERE id=?",(self.work,))
            with self.assertRaises(ValueError):feedback.grant(db,{**entry,'analysis_periods':[1]},package)

    def test_prior_facts_enter_only_analysis_preview_and_tampered_evidence_is_excluded(self):
        self.approve((1,));self.public();self.tick()
        self.fx.fx.api('/api/model-butce',{'work':self.work,'micros':100000000})
        with atolye.database() as db:
            facts=feedback.context(db,atolye.asset_root(),self.work)
            self.assertEqual(len(facts),1)
            args={'provider':'gemini','model':'gemini-3.8-flash'}
            analyzed=personal_runtime.model_context(db,self.work,'analysis','Performans Analisti','Sonraki bölümün ölçüm planı','model_draft',args,atolye.asset_root())
            self.assertIn('prior_episode_observations',analyzed['prompt_snapshot'])
            other=personal_runtime.model_context(db,self.work,'Kurgu','Video Kurgucusu','Kurgu planı','model_draft',args,atolye.asset_root())
            self.assertNotIn('prior_episode_observations',other['prompt_snapshot'])
            evidence=facts[0]['evidence'];path=atolye.asset_root()/evidence
            raw=path.read_bytes();path.write_bytes(raw.replace(b'"views":11',b'"views":99'))
            self.assertEqual(feedback.context(db,atolye.asset_root(),self.work),[])
            cached=work_context.memories(db,'izlenme',work=self.work,room='analysis',agent='Performans Analisti')
            self.assertFalse(any(row['source'].startswith('lesson:') for row in cached))

    def test_changed_analysis_evidence_blocks_paid_run_after_preview(self):
        self.approve((1,));self.public();self.tick()
        self.fx.fx.api('/api/model-butce',{'work':self.work,'micros':100000000})
        body={'work':self.work,'room':'analysis','agent':'Performans Analisti','request_id':identity(),
              'goal':'Sonraki bölümün ölçüm planı','operations':[{'tool':'model_draft','args':{'provider':'gemini','model':'gemini-3.8-flash'}}]}
        with atolye.database() as db:
            shown=personal_runtime.preview(db,body,atolye.asset_root(),atolye.TOKEN)
            evidence=shown['operations'][0]['args']['_analysis_evidence'][0]['asset']
            path=atolye.asset_root()/evidence;raw=path.read_bytes();path.write_bytes(raw.replace(b'"views":11',b'"views":99'))
            with self.assertRaisesRegex(ValueError,'analiz kanıtı'):
                personal_runtime.start(db,{**body,'approval':shown['approval'],'confirmed':True},atolye.asset_root(),atolye.TOKEN)
            self.assertFalse(db.execute('SELECT 1 FROM personal_runs WHERE id=?',(body['request_id'],)).fetchone())

    def test_comparison_pins_previous_proof_and_excludes_partial_or_tampered_evidence(self):
        self.approve((1,));self.public();self.tick()
        state=self.status();evidence=state['periods'][0]
        with atolye.database() as db:
            item={'work':self.work,'publication':'new-fixture-publication','observed_public':'2026-11-10T00:00:00+00:00'}
            measured={'complete':True,'reported_totals':{'views':22}}
            result=feedback.comparison(db,atolye.asset_root(),item,1,measured)
            self.assertEqual(result['view_ratio'],2)
            self.assertEqual(result['evidence_sha256'],evidence['report_sha256'])
            self.assertIsNone(feedback.comparison(db,atolye.asset_root(),item,1,{'complete':False}))
            path=atolye.asset_root()/evidence['report'];raw=path.read_bytes();path.write_bytes(raw.replace(b'"views":11',b'"views":99'))
            self.assertIsNone(feedback.comparison(db,atolye.asset_root(),item,1,measured))

    def test_early_due_is_postponed_without_consuming_a_read_attempt(self):
        self.approve((1,));self.public()
        early=datetime(2026,11,1,12,tzinfo=timezone.utc)
        with atolye.database() as db:
            feedback.queue(db)
            db.execute("UPDATE episode_feedback_checks SET next_check='2000-01-01'")
        self.assertEqual(self.tick(early)['kind'],'waiting_window')
        self.assertEqual(self.status()['periods'][0]['attempts'],0)
        self.assertEqual(self.calls,[])

    def test_disabled_room_or_changed_evidence_blocks_local_delivery_without_starving_worker(self):
        self.approve((1,3));self.public();self.tick()
        evidence=self.status()['periods'][0]['report']
        path=atolye.asset_root()/evidence;raw=path.read_bytes();path.write_bytes(raw.replace(b'"views":11',b'"views":99'))
        self.assertEqual(self.tick()['kind'],'ready')
        self.assertEqual(self.status()['state'],'blocked')
        with atolye.database() as db:
            self.assertIsNone(company_ops.latest_delivery(db,self.status()['job']))
        self.assertEqual(self.tick()['kind'],'idle')
