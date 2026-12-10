"""Exact episode events create existing local jobs, never provider authority."""
import io
import threading
import json
import unittest
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import atolye
import backup_archive
import episode_feedback
import episode_promotion as promotion
import project_center
import test_episode_feedback as fixtures
from test_gel022 import identity


class EpisodePromotionTests(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.EpisodeFeedbackTests();self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.work;self.api = self.fx.fx.fx.api
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps(list(atolye.studio.ROOMS)), self.work))
        self.fx.approve((1,))

    def act(self, action, **data):
        return self.api('/api/bolum-tanitim-islem', {'work': self.work, 'request_id': identity(), 'action': action, **data})

    def enable(self):
        shown = self.act('preview', release=self.fx.release, days=30)
        return self.act('approve', preview=shown['id'], approval=shown['approval'], confirmed=True)

    def state(self):
        return self.api('/api/bolum-tanitim?work='+self.work)['items'][0]

    def tick(self):
        return promotion.cycle(atolye.database, atolye.asset_root())

    def test_preview_is_inert_and_one_scope_drives_existing_plan_social_and_measurement_jobs(self):
        self.assertEqual(self.api('/api/bolum-tanitim?work='+self.work)['items'], [])
        shown=self.act('preview', release=self.fx.release, days=30)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM campaigns').fetchone()[0],0)
        self.act('approve',preview=shown['id'],approval=shown['approval'],confirmed=True)
        self.assertEqual(self.tick()['kind'],'checked')
        state=self.state();self.assertEqual([row['event'] for row in state['events']],['package'])
        self.assertNotIn('entries',state['contract']);self.assertLess(len(json.dumps(state)),12000)
        self.fx.public();self.tick();state=self.state()
        self.assertEqual(len(state['events']),2)
        episode_feedback.cycle(atolye.database,atolye.asset_root(),self.fx,now=fixtures.NOW)
        self.tick();state=self.state();self.assertEqual(len(state['events']),3)
        with atolye.database() as db:
            campaign=db.execute('SELECT * FROM campaigns WHERE id=?',(state['campaign'],)).fetchone()
            self.assertEqual(campaign['budget'],0);self.assertEqual(campaign['status'],'Plan onaylandı')
            for event in state['events']:
                self.assertEqual(event['state'],'Açık')
                dossier=json.loads(event['source'])['dossier']
                record=project_center.asset(db,atolye.asset_root(),self.work,dossier['asset'])
                self.assertEqual(record['sha256'],dossier['sha256'])
                self.assertEqual(db.execute('SELECT COUNT(*) FROM company_deliveries WHERE job=?',(event['job'],)).fetchone()[0],0)
                body=json.loads((atolye.asset_root()/dossier['asset']).read_bytes())
                self.assertEqual(body['release'],self.fx.release);self.assertEqual(body['languages'],['tr','en'])
                self.assertEqual(body['human_review'],'not_a_delivery');self.assertEqual(body['expert_output'],'pending');self.assertFalse(body['external_actions'])
                self.assertTrue(body['source_artifacts']);self.assertEqual(len(body['calendar_proposals']),3)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],2)
        self.assertEqual(len(self.fx.calls),1)
        for _ in range(3):self.tick()
        self.assertEqual(len(self.state()['events']),3)

    def test_private_manual_status_and_wrong_channel_cannot_trigger_public_followup(self):
        self.enable();self.tick()
        with atolye.database() as db:db.execute("UPDATE publication SET status='Yayımlandı',result='https://www.youtube.com/watch?v=abcdEFgh123' WHERE id=?",(self.fx.publication,))
        self.tick();self.assertEqual(len(self.state()['events']),1)
        self.fx.public()
        with atolye.database() as db:
            row=db.execute('SELECT observed FROM episode_youtube_visibility WHERE publication=?',(self.fx.publication,)).fetchone()
            value=json.loads(row[0]);value['snippet']['channelId']='different-channel'
            db.execute('UPDATE episode_youtube_visibility SET observed=? WHERE publication=?',(json.dumps(value),self.fx.publication))
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(len(self.state()['events']),1)

    def test_preview_expiry_wrong_hmac_and_changed_publication_reject_before_campaign(self):
        shown=self.act('preview',release=self.fx.release)
        with self.assertRaises(HTTPError):self.act('approve',preview=shown['id'],approval='wrong',confirmed=True)
        with atolye.database() as db:db.execute("UPDATE episode_promotion_previews SET created='2000-01-01T00:00:00+00:00'")
        with self.assertRaises(HTTPError):self.act('approve',preview=shown['id'],approval=shown['approval'],confirmed=True)
        shown=self.act('preview',release=self.fx.release)
        with atolye.database() as db:db.execute("UPDATE publication SET account='changed' WHERE id=?",(self.fx.publication,))
        with self.assertRaises(HTTPError):self.act('approve',preview=shown['id'],approval=shown['approval'],confirmed=True)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM campaigns').fetchone()[0],0)

    def test_concurrent_workers_and_duplicate_approval_never_duplicate_campaign_or_job(self):
        first=self.enable();self.assertEqual(self.enable()['id'],first['id'])
        with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(lambda _:self.tick(),range(2)))
        self.assertEqual(len(self.state()['events']),1)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM campaigns').fetchone()[0],1)

    def test_cancel_expiry_and_backup_stop_future_local_handoffs(self):
        scope=self.enable();self.tick();self.act('cancel',scope=scope['id'],confirmed=True)
        self.fx.public();self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(len(self.state()['events']),1)
        scope=self.enable()
        with atolye.database() as db:
            value=json.loads(db.execute('SELECT contract FROM episode_promotion_scopes WHERE id=?',(scope['id'],)).fetchone()[0]);value['expires']='2000-01-01'
            db.execute('UPDATE episode_promotion_scopes SET contract=? WHERE id=?',(json.dumps(value),scope['id']))
        self.assertEqual(self.tick()['kind'],'expired')
        self.enable();backup_archive.pause_external(atolye.DB)
        self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(self.state()['state'],'paused')

    def test_source_or_room_change_blocks_without_new_job(self):
        self.enable()
        self.fx.fx.episode.save('metadata','en',version=1,title='Changed title',description='Changed scope')
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(self.state()['events'],[])

    def test_room_revocation_and_cross_work_scope_are_rejected(self):
        self.enable()
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(['Kurgu','social']),self.work))
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(self.state()['events'],[])
        other=self.api('/api/eser',{'title':'Other','kind':'Video','rooms':list(atolye.studio.ROOMS)})['id']
        with self.assertRaises(HTTPError):self.api('/api/bolum-tanitim-islem',{'work':other,'request_id':identity(),'action':'preview','release':self.fx.release})

    def test_event_binding_failure_rolls_back_jobs_and_removes_only_created_file(self):
        self.enable();before=set(atolye.asset_root().iterdir())
        with patch.object(promotion.marketing,'event',side_effect=ValueError('Synthetic event receipt failure')):
            self.assertEqual(self.tick()['kind'],'blocked')
        self.assertEqual(self.state()['events'],[]);self.assertEqual(set(atolye.asset_root().iterdir()),before)
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM company_jobs WHERE title='Bölümün organik tanıtım hazırlığı'").fetchone()[0],0)

    def test_tampered_measurement_cannot_feed_next_marketing_task(self):
        self.enable();self.fx.public();self.tick()
        episode_feedback.cycle(atolye.database,atolye.asset_root(),self.fx,now=fixtures.NOW)
        with atolye.database() as db:
            asset=db.execute("SELECT report FROM episode_feedback_checks WHERE state='ready'").fetchone()[0]
        (atolye.asset_root()/asset).write_bytes(b'changed')
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(len(self.state()['events']),2)

    def test_external_report_outage_does_not_prevent_local_package_handoff(self):
        self.enable();stop=threading.Event()
        with patch.object(atolye.work_reporting,'tracking_cycle',side_effect=OSError('Synthetic offline')),\
             patch.object(stop,'wait',side_effect=lambda _:stop.set()),\
             patch('sys.stderr',new=io.StringIO()):
            atolye.reporting_worker(stop)
        self.assertEqual(len(self.state()['events']),1)
        self.assertEqual(self.state()['events'][0]['event'],'package')
