"""A new exact decision rechecks the same tracks; never repeats caption POSTs."""
import json
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import episode_package
import youtube_languages
import youtube_recovery
import youtube_visibility
import test_youtube_visibility as fixtures
from test_gel022 import identity


class YouTubeRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.vis=fixtures.YouTubeVisibilityTests();self.vis.setUp();self.addCleanup(self.vis.doCleanups)
        self.fx=self.vis.fx;self.work=self.fx.work;self.publication=self.fx.publication
        self.vis.prepare()
        with atolye.database() as db:
            youtube_visibility.queue(db)
            db.execute("UPDATE episode_youtube_visibility SET state='blocked',error='Sentetik izin kesintisi'")

    def preview(self,public=False):
        return self.fx.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':'recovery_preview','request_id':identity(),
            'publication':self.publication,'resume_public':public})

    def approval(self,shown):
        return {'work':self.work,'action':'recovery_approve','request_id':identity(),
            'preview':shown['id'],'approval':shown['approval'],'confirmed':True}

    def approve(self,shown):return self.fx.fx.api('/api/bolum-yayin-islem',self.approval(shown))

    def test_default_read_scope_does_not_reactivate_prior_public_grant(self):
        shown=self.preview();self.assertFalse(shown['resume_public'])
        self.approve(shown)
        self.assertEqual(self.vis.tick()['kind'],'idle')
        self.assertEqual(self.vis.public_calls,[]);self.assertEqual(len(self.fx.uploads),1)
        with atolye.database() as db:self.assertFalse(youtube_recovery.allows_public(db,self.publication))

    def test_processing_limit_recovers_same_remote_ids_without_caption_or_video_post(self):
        inserts=list(self.fx.inserts)
        with atolye.database() as db:db.execute("UPDATE episode_youtube_tracks SET state='blocked',checks=13")
        self.approve(self.preview())
        self.assertEqual(self.fx.tick()['kind'],'ready');self.assertEqual(self.fx.tick()['kind'],'ready')
        with atolye.database() as db:
            rows=youtube_languages.listing(db,self.publication)
            self.assertTrue(all(row['checks']==1 and row['state']=='ready' for row in rows))
        self.assertEqual(self.fx.inserts,inserts);self.assertEqual(len(self.fx.uploads),1)

    def test_unknown_missing_caption_never_resets_to_pending_or_posts_again(self):
        inserts=list(self.fx.inserts);self.fx.tracks=[]
        with atolye.database() as db:db.execute("UPDATE episode_youtube_tracks SET state='blocked',checks=13,remote_id=''")
        self.approve(self.preview())
        self.assertEqual(self.fx.tick()['kind'],'uncertain')
        self.assertEqual(self.fx.inserts,inserts);self.assertEqual(len(self.fx.uploads),1)
        with atolye.database() as db:self.assertFalse(db.execute("SELECT 1 FROM episode_youtube_tracks WHERE state='pending'").fetchone())

    def test_public_retry_requires_fresh_checked_scope_and_replay_does_not_reset_it(self):
        shown=self.preview(True)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT state FROM episode_youtube_visibility').fetchone()[0],'blocked')
        self.approve(shown);self.assertEqual(self.vis.tick()['kind'],'public')
        self.assertEqual(len(self.vis.public_calls),1);self.assertEqual(len(self.fx.uploads),1)
        self.assertTrue(self.approve(shown)['replayed'])
        self.assertEqual(self.vis.tick()['kind'],'idle');self.assertEqual(len(self.vis.public_calls),1)

    def test_active_lease_or_changed_preview_cannot_be_overridden(self):
        with atolye.database() as db:
            db.execute('UPDATE episode_youtube_tracks SET lease=?,expires=?',('active',(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat()))
        error=self.fx.fx.rejected('/api/bolum-yayin-islem',{'work':self.work,'action':'recovery_preview','request_id':identity(),'publication':self.publication})
        self.assertIn('bitmesini',error)
        with atolye.database() as db:db.execute("UPDATE episode_youtube_tracks SET lease='',expires=''")
        shown=self.preview()
        with atolye.database() as db:db.execute('UPDATE episode_youtube_tracks SET checks=checks+1')
        self.assertIn('değişti',self.fx.fx.rejected('/api/bolum-yayin-islem',self.approval(shown)))

    def test_private_original_cannot_gain_public_authority_and_expired_ticket_rejected(self):
        with atolye.database() as db:
            row=db.execute('SELECT snapshot FROM episode_release_entries WHERE publication=?',(self.publication,)).fetchone()
            snapshot=json.loads(row[0]);package=episode_package.require_package(db,atolye.asset_root(),self.work,self.fx.package)
            snapshot['youtube_languages']=youtube_languages.grant(package,self.fx.package,'private')
            db.execute('UPDATE episode_release_entries SET snapshot=? WHERE publication=?',(json.dumps(snapshot),self.publication))
        self.assertIn('eklenemez',self.fx.fx.rejected('/api/bolum-yayin-islem',{'work':self.work,'action':'recovery_preview',
            'request_id':identity(),'publication':self.publication,'resume_public':True}))
        shown=self.preview()
        with atolye.database() as db:db.execute("UPDATE episode_youtube_recovery_previews SET created='2000-01-01T00:00:00+00:00'")
        self.assertIn('yeniden',self.fx.fx.rejected('/api/bolum-yayin-islem',self.approval(shown)))

    def test_revoked_reads_resume_only_under_fresh_scope(self):
        with atolye.database() as db:
            release=db.execute('SELECT release FROM episode_release_entries WHERE publication=?',(self.publication,)).fetchone()[0]
            youtube_visibility.cancel(db,self.work,release)
        self.assertEqual(self.vis.tick()['kind'],'idle')
        shown=self.preview();self.assertTrue(shown['revoked']);self.approve(shown)
        self.assertEqual(self.vis.tick()['kind'],'idle')
        with atolye.database() as db:self.assertFalse(youtube_visibility.cancelled(db,self.publication))



class AutomaticRecoveryTests(YouTubeRecoveryTests):
    """M17-c3: takılan gizli video/dil işlemi bir kez kendiliğinden kurtarılır; kasıtlı duruşa dokunulmaz."""

    def automatic(self):
        with atolye.database() as db:
            return youtube_recovery.automatic(db, atolye.asset_root())

    def manual(self):
        with atolye.database() as db:
            return youtube_recovery.manual_needed(db, self.publication)

    def test_blocked_recovers_once_then_manual_option_appears(self):
        self.assertFalse(self.manual())
        done = self.automatic()
        self.assertEqual([row['publication'] for row in done], [self.publication])
        with atolye.database() as db:
            grant = youtube_languages.publication_grant(db, self.publication)
            state = db.execute('SELECT state FROM episode_youtube_visibility WHERE publication=?', (self.publication,)).fetchone()[0]
            uploads = db.execute("SELECT COUNT(*) FROM publication WHERE work=?", (self.work,)).fetchone()[0]
        self.assertEqual(done[0]['resume_public'], grant.get('visibility') == 'public')
        self.assertEqual(state, 'pending' if done[0]['resume_public'] else 'paused')
        self.assertEqual(self.automatic(), [])
        with atolye.database() as db:
            db.execute("UPDATE episode_youtube_visibility SET state='blocked'")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM publication WHERE work=?", (self.work,)).fetchone()[0], uploads)
        self.assertEqual(self.automatic(), [])
        self.assertTrue(self.manual())

    def test_deliberate_stop_is_not_resumed_by_itself(self):
        for state in ('paused', 'cancelled', 'cancelled_uncertain'):
            with atolye.database() as db:
                db.execute('UPDATE episode_youtube_visibility SET state=?', (state,))
            self.assertEqual(self.automatic(), [], state)
            self.assertTrue(self.manual(), state)

    def test_revoked_publication_is_left_alone(self):
        with atolye.database() as db:
            db.execute('INSERT OR IGNORE INTO episode_youtube_revocations VALUES(?,?)', (self.publication, '2026-12-08T00:00:00+00:00'))
        self.assertEqual(self.automatic(), [])
