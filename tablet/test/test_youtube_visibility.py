"""Explicit public grant, all language gates, preservation and uncertain results."""
import io
import json
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch

import atolye
import youtube_test
import youtube_visibility as visibility
import test_youtube_languages as fixtures
from test_gel022 import identity


class YouTubeVisibilityTests(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.YouTubeLanguagesTests();self.fx.visibility='public';self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.public_calls=[];self.remote_privacy='private'

    def episode_metadata(self,account,video):
        value=self.fx.episode_metadata(account,video)
        value['etag']='etag-fixture'
        value['status'].update(privacyStatus=self.remote_privacy,license='creativeCommon',embeddable=False,
            publicStatsViewable=False,selfDeclaredMadeForKids=False,containsSyntheticMedia=True)
        return value

    def language_tracks(self,*args):return self.fx.language_tracks(*args)

    def publish_public(self,account,video,expected_etag):
        self.assertEqual(expected_etag,'etag-fixture');self.public_calls.append(video)
        self.remote_privacy='public';return self.episode_metadata(account,video)

    def prepare(self):
        self.fx.tick();self.fx.tick();self.fx.due();self.fx.tick();self.fx.tick()

    def tick(self):return visibility.cycle(atolye.database,atolye.asset_root(),self)

    def due(self):
        with atolye.database() as db:db.execute("UPDATE episode_youtube_visibility SET next_check='2000-01-01'")

    def test_explicit_grant_waits_for_all_tracks_then_verifies_public_once(self):
        self.assertEqual(self.fx.grant['visibility'],'public')
        self.assertEqual(self.tick()['kind'],'idle')
        self.prepare();self.assertEqual(self.tick()['kind'],'public')
        self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(self.public_calls,[fixtures.VIDEO])
        with atolye.database() as db:
            row=db.execute('SELECT status,result FROM publication WHERE id=?',(self.fx.publication,)).fetchone()
            self.assertEqual(row['status'],'Yayımlandı');self.assertEqual(row['result'],'https://www.youtube.com/watch?v='+fixtures.VIDEO)
        self.assertEqual(len(self.fx.uploads),1)

    def test_approved_public_video_still_first_uploads_private_with_languages(self):
        self.fx.test_actual_video_upload_request_contains_language_metadata_and_stays_private()
        self.assertEqual(self.fx.grant['visibility'],'public');self.assertEqual(self.public_calls,[])

    def test_unknown_update_reads_actual_public_without_another_put(self):
        self.prepare();original=self.publish_public
        def lost(*args):original(*args);raise TimeoutError('Sentetik yanıt kaybı')
        self.publish_public=lost
        self.assertEqual(self.tick()['kind'],'uncertain')
        self.due();self.assertEqual(self.tick()['kind'],'public')
        self.assertEqual(len(self.public_calls),1);self.assertEqual(len(self.fx.uploads),1)

    def test_unknown_update_still_private_never_repeats_put(self):
        self.prepare()
        def lost(*args):self.public_calls.append(fixtures.VIDEO);raise TimeoutError('Yanıt alınamadı')
        self.publish_public=lost
        self.assertEqual(self.tick()['kind'],'uncertain')
        self.due();self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(len(self.public_calls),1)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?',(self.fx.publication,)).fetchone()[0],'Özel video yüklendi')

    def test_removed_remote_track_blocks_publication(self):
        self.prepare();self.fx.tracks.pop()
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(self.public_calls,[])

    def test_changed_package_blocks_publication(self):
        self.prepare();self.fx.episode.save('metadata','en',version=1,title='Changed title',description='Changed source scope.')
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(self.public_calls,[])

    def test_owner_can_stop_future_caption_and_visibility_effects(self):
        with atolye.database() as db:
            release=db.execute('SELECT release FROM episode_release_entries WHERE publication=?',(self.fx.publication,)).fetchone()[0]
        self.fx.fx.api('/api/bolum-yayin-islem',{'work':self.fx.work,'request_id':identity(),'action':'cancel_postprocess','release':release,'confirmed':True})
        self.assertEqual(self.fx.tick()['kind'],'idle');self.assertEqual(self.tick()['kind'],'idle')
        self.assertEqual(self.fx.inserts,[]);self.assertEqual(self.public_calls,[])

    def test_actual_status_put_preserves_mutable_fields_and_rejects_changed_etag(self):
        session=youtube_test.PrivateTest();calls=[]
        before=self.episode_metadata(fixtures.CHANNEL,fixtures.VIDEO)
        after=json.loads(json.dumps(before));after['status']['privacyStatus']='public'
        def request(url,token,method='GET',body=None,headers=None,timeout=25):
            self.assertEqual(method,'PUT');self.assertIn('part=status',url);self.assertEqual(headers['If-Match'],'etag-fixture')
            payload=json.loads(body);self.assertEqual(set(payload),{'id','status'})
            for field in ('license','embeddable','publicStatsViewable','selfDeclaredMadeForKids','containsSyntheticMedia'):
                self.assertEqual(payload['status'][field],before['status'][field])
            self.assertEqual(payload['status']['privacyStatus'],'public');calls.append(payload)
            return io.BytesIO(json.dumps({'id':fixtures.VIDEO,'status':payload['status']}).encode())
        with patch.object(session,'_access',return_value=('fixture-token',{'id':fixtures.CHANNEL})),patch.object(session,'episode_metadata',side_effect=[before,after]),patch.object(youtube_test,'request',side_effect=request):
            self.assertEqual(session.publish_public(fixtures.CHANNEL,fixtures.VIDEO,'etag-fixture')['status']['privacyStatus'],'public')
        with patch.object(session,'episode_metadata',return_value=before),patch.object(youtube_test,'request',side_effect=AssertionError('Changed video was updated')):
            with self.assertRaises(ValueError):session.publish_public(fixtures.CHANNEL,fixtures.VIDEO,'old-etag')
        self.assertEqual(len(calls),1)

    def test_future_release_never_opens_video_early(self):
        self.prepare()
        with atolye.database() as db:
            db.execute('UPDATE publication SET due=? WHERE id=?',((datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),self.fx.publication))
        self.assertEqual(self.tick()['kind'],'idle');self.assertEqual(self.public_calls,[])
