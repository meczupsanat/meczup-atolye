"""Real local MP4 -> recorded Meta container -> bounded status -> approved publish."""
import io
import json
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from urllib.parse import parse_qs

import araclar
import atolye
import local_studio_tools as tools
import social_posts
import test_episode_package as fixtures
from test_gel022 import identity


class InstagramLocalTests(unittest.TestCase):
    def setUp(self):
        araclar.gerek('ffmpeg')
        self.episode=fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work;self.created=[];self.uploads=[];self.published=[]
        self.lost=False;self.reject=False;self.change_on_check=False;self.cancel_on_check=False
        path=self.fx.base/'fixture.mp4'
        tools.native(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=black:s=64x64:r=25',
            '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','3','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-c:a','aac',str(path)])
        self.video=self.fx.asset('fixture.mp4',path.read_bytes())
        self.episode.act('plan',**{**self.episode.plan_data,'version':1,'platforms':['Instagram'],
            'sources':{**self.episode.plan_data['sources'],'master':self.video}})
        self.package=self.episode.package()['package']
        account=patch.object(atolye.SOCIAL,'accounts',return_value={social_posts.INSTAGRAM:{'id':'12345','label':'@fixture'}})
        account.start();self.addCleanup(account.stop)
        def verified(mode,account):self.assertEqual((mode,account),(social_posts.INSTAGRAM,'12345'));return 'fixture-token'
        token=patch.object(atolye.SOCIAL,'verified_token',side_effect=verified);token.start();self.addCleanup(token.stop)
        shown=self.fx.api('/api/bolum-yayin-islem',{'work':self.work,'request_id':identity(),'action':'preview','package':self.package,
            'entries':[{'platform':'Instagram','mode':'instagram_reel','account':'12345','asset':self.video,
                'due':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()}]})
        saved=self.fx.api('/api/bolum-yayin-islem',{'work':self.work,'request_id':identity(),'action':'approve',
            'preview':shown['id'],'approval':shown['approval'],'confirmed':True})
        self.publication=saved['entries'][0]['publication']
        with atolye.database() as db:db.execute('UPDATE publication SET due=? WHERE id=?',((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),self.publication))

    def provider(self,url,token='',method='GET',data=None,headers=None,timeout=25):
        if url==social_posts.META+'12345/media':
            self.assertEqual((method,token),('POST','fixture-token'))
            form=parse_qs(data.decode());self.assertEqual(form['upload_type'],['resumable']);self.assertNotIn('video_url',form)
            self.assertTrue('[tr]' in form['caption'][0] and '[en]' in form['caption'][0]);self.created.append('98765')
            return io.BytesIO(b'{"id":"98765","upload_uri":"https://example.invalid/do-not-follow"}')
        if url=='https://rupload.facebook.com/ig-api-upload/v24.0/98765':
            self.assertEqual((method,token),('POST',''));self.assertEqual(headers['Authorization'],'OAuth fixture-token')
            self.assertEqual(headers['offset'],'0')
            with atolye.database() as db:
                row=db.execute('SELECT remote_id FROM publication_social WHERE publication=?',(self.publication,)).fetchone()
                self.assertEqual(row[0],'98765')
            raw=data.read();self.assertEqual(raw,(atolye.asset_root()/self.video).read_bytes())
            self.assertEqual(int(headers['file_size']),len(raw));self.assertEqual(int(headers['Content-Length']),len(raw));self.uploads.append(raw)
            if self.lost:raise TimeoutError('Sentetik aktarım yanıtı kaybı')
            return io.BytesIO(json.dumps({'success':not self.reject}).encode())
        if url==social_posts.META+'98765?fields=status_code':
            if self.cancel_on_check:self.fx.api('/api/yayin-karar',{'id':self.publication,'action':'cancel'})
            if self.change_on_check:self.episode.save('metadata','en',version=1,title='Changed title',description='New publication scope.')
            return io.BytesIO(b'{"status_code":"FINISHED"}')
        if url==social_posts.META+'12345/media_publish':
            self.assertEqual(parse_qs(data.decode())['creation_id'],['98765']);self.published.append('24680')
            return io.BytesIO(b'{"id":"24680"}')
        self.fail('Unexpected provider URL: '+url)

    def tick(self):
        with patch.object(social_posts,'request',side_effect=self.provider):atolye.publication_tick()

    def due(self):
        with atolye.database() as db:db.execute("UPDATE publication_social SET next_check='2000-01-01' WHERE publication=?",(self.publication,))

    def state(self):
        with atolye.database() as db:return dict(db.execute('SELECT * FROM publication WHERE id=?',(self.publication,)).fetchone())

    def test_local_bytes_go_to_fixed_meta_host_after_container_receipt_and_publish_once(self):
        self.tick();self.assertEqual(self.state()['status'],'Platform işliyor');self.assertEqual(self.published,[])
        self.due();self.tick();self.tick()
        self.assertEqual(self.state()['status'],'Reels yayımlandı');self.assertIn('24680',self.state()['result'])
        self.assertEqual(len(self.created),1);self.assertEqual(len(self.uploads),1);self.assertEqual(len(self.published),1)

    def test_lost_upload_response_checks_only_the_recorded_container(self):
        self.lost=True;self.tick()
        self.assertEqual(self.state()['status'],'Platform işliyor');self.assertIn('yanıt',self.state()['result'])
        self.due();self.tick();self.assertEqual(self.state()['status'],'Reels yayımlandı')
        self.assertEqual(len(self.created),1);self.assertEqual(len(self.uploads),1)

    def test_source_changed_during_remote_check_blocks_final_publish(self):
        self.tick();self.change_on_check=True;self.due();self.tick()
        self.assertEqual(self.published,[]);self.assertEqual(self.state()['status'],'Teslim durumu belirsiz')

    def test_explicit_transfer_rejection_never_claims_publication(self):
        self.reject=True;self.tick();self.due();self.tick()
        self.assertEqual(self.published,[]);self.assertEqual(len(self.created),1)
        self.assertEqual(self.state()['status'],'Yayın hatası')

    def test_owner_cancel_of_processing_container_stops_future_publish(self):
        self.tick()
        self.fx.api('/api/yayin-karar',{'id':self.publication,'action':'cancel'})
        self.due();self.tick();self.assertEqual(self.published,[]);self.assertEqual(self.state()['status'],'İptal edildi')

    def test_invalid_local_file_is_rejected_before_container_creation(self):
        path=self.fx.base/'invalid.mp4';path.write_bytes(b'not-an-mp4')
        with patch.object(social_posts,'request',side_effect=AssertionError('Invalid file reached provider')):
            with self.assertRaises(ValueError):social_posts.instagram_start_local('fixture-token','12345',path,path.stat().st_size,'fixture',on_created=lambda *args:self.fail('Container created'))

    def test_owner_cancel_during_status_read_prevents_final_post(self):
        self.tick();self.cancel_on_check=True;self.due();self.tick()
        self.assertEqual(self.published,[]);self.assertEqual(self.state()['status'],'İptal edildi')
