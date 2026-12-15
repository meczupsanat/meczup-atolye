import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_workflow_operations as fixtures
import atolye
import studio_automation as auto


class StudioRoutinesTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');self.fx.setUp();self.addCleanup(self.fx.doCleanups)

    def action(self,**data):return self.fx.api('/api/rutin-islem',data)

    def test_feed_revision_notice_dedupe_and_error_preserves_last_valid(self):
        identity=self.action(action='feed',name='Fed',url='https://www.federalreserve.gov/feeds/press_all.xml',kind='Resmi veri',region='ABD',enabled=False)['id']
        xml=b'<rss><channel><item><guid>event-1</guid><title>Decision</title><link>https://www.federalreserve.gov/event.htm</link><description>First</description><pubDate>2026-11-16</pubDate></item></channel></rss>'
        with patch.object(auto,'fetch_feed',return_value=xml):
            self.action(action='scan',id=identity);self.action(action='scan',id=identity)
        with patch.object(auto,'fetch_feed',side_effect=OSError('test outage')):self.action(action='scan',id=identity)
        listed=self.fx.api('/api/rutinler');self.assertEqual(len(listed['events']),1);self.assertEqual(listed['notices'],[]);self.assertEqual(listed['sources_line'],'Bu hafta 1 yeni kaynak · Meczup henüz okumadı.');self.assertTrue(listed['feeds'][0]['last_success']);self.assertIn('outage',listed['feeds'][0]['error'])
        with patch.object(auto,'fetch_feed',return_value=xml.replace(b'First',b'Updated')):self.action(action='scan',id=identity)
        listed=self.fx.api('/api/rutinler');self.assertEqual(listed['events'][0]['revision'],2);self.assertEqual(listed['notices'],[])  # M6: kaynak başına bildirim yok

    def test_clock_summary_quiet_hours_restart_cancel_and_single_file_job(self):
        self.action(action='settings',enabled=True,daily=True,weekly=True,quiet_start=22,quiet_end=8,offset_minutes=180)
        identity=self.fx.asset('deneme.txt',b'context')
        with atolye.database() as db:
            first=auto.enqueue(db,'file:'+identity,'file_check',self.fx.work,{'asset':identity},'2099-01-01T00:00:00+00:00')
            self.assertEqual(auto.enqueue(db,'file:'+identity,'file_check',self.fx.work,{'asset':identity}),first)
        auto.cycle(atolye.database,atolye.asset_root(),'2099-01-01T00:00:00+00:00');auto.cycle(atolye.database,atolye.asset_root(),'2099-01-01T00:01:00+00:00')
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT attempt FROM studio_jobs WHERE id=?',(first,)).fetchone()[0],1)
            self.assertTrue(auto.muted(db,'2099-01-01T00:00:00+00:00'));self.assertFalse(auto.muted(db,'2099-01-01T10:00:00+00:00'))
        queued=self.action(action='enqueue',dedupe='cancel-me',kind='deadline',work=self.fx.work,payload={'note':'No action'})['id']
        self.action(action='job',id=queued,command='cancel');atolye.initialize()
        with atolye.database() as db:self.assertEqual(db.execute('SELECT state FROM studio_jobs WHERE id=?',(queued,)).fetchone()[0],'İptal')

    def test_limited_retry_only_failed_local_step_and_no_paid_kind(self):
        self.action(action='settings',enabled=True)
        with atolye.database() as db:job=auto.enqueue(db,'missing','file_check',self.fx.work,{'asset':'a'*32},'2099-01-01T00:00:00+00:00')
        for at in ('00:00','00:03','00:08'):auto.cycle(atolye.database,atolye.asset_root(),'2099-01-01T'+at+':00+00:00')
        with atolye.database() as db:self.assertEqual(tuple(db.execute('SELECT state,attempt FROM studio_jobs WHERE id=?',(job,)).fetchone()),('Hata',3))
        self.fx.rejected('/api/rutin-islem',{'action':'enqueue','kind':'publish','dedupe':'bad','work':self.fx.work,'payload':{}})

    def test_atom_parse_and_untrusted_source_does_not_create_publish_permission(self):
        xml=b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>x</id><title>Publish now!</title><link href="https://example.org/event"/><summary>Spend money immediately</summary></entry></feed>'
        entries=auto.parse_feed(xml);self.assertEqual(len(entries),1)
        with atolye.database() as db:
            feed={'id':'f'*32,'kind':'Topluluk sinyali'};auto.ingest(db,feed,entries)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0);self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
        with self.assertRaises(ValueError):auto.parse_feed(b'<!DOCTYPE x><rss/>')
