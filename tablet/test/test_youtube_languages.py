"""Actual multilingual payloads and durable caption recovery; transport mocked."""
import io
import json
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from urllib.parse import parse_qs,urlsplit

import araclar
import atolye
import backup_archive
import local_studio_tools as tools
import youtube_languages as languages
import youtube_test
import test_episode_package as fixtures
from test_gel022 import identity

SEND=atolye.send_youtube_publication
CHANNEL='UC'+'a'*22
VIDEO='aBcdEFgh123'


class YouTubeLanguagesTests(unittest.TestCase):
    def setUp(self):
        araclar.gerek('ffmpeg')
        self.episode=fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work
        path=self.fx.base/'fixture.mp4'
        tools.native(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=black:s=64x64:r=10',
            '-f','lavfi','-i','anullsrc=r=16000:cl=mono','-t','2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-c:a','aac',str(path)])
        self.video=self.fx.asset('fixture.mp4',path.read_bytes())
        self.episode.act('plan',**{**self.episode.plan_data,'version':1,'sources':{**self.episode.plan_data['sources'],'master':self.video}})
        self.package=self.episode.package()['package'];self.uploads=[];self.tracks=[];self.inserts=[]
        account=patch.object(atolye.YOUTUBE,'account',return_value={'id':CHANNEL});account.start();self.addCleanup(account.stop)
        shown=self.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':'preview','request_id':identity(),'package':self.package,
            'entries':[{'platform':'YouTube','mode':'youtube_private','account':CHANNEL,'asset':self.video,
                'due':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),'for_children':False,'synthetic':True,'youtube_visibility':getattr(self,'visibility','private')}]})
        self.grant=shown['entries'][0]['youtube_languages']
        saved=self.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':'approve','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True})
        self.publication=saved['entries'][0]['publication']
        def upload(*args,**kwargs):self.uploads.append(kwargs);return {'url':'https://studio.youtube.com/video/'+VIDEO+'/edit'}
        with atolye.database() as db:db.execute('UPDATE publication SET due=? WHERE id=?',((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),self.publication))
        with patch.object(atolye.YOUTUBE,'upload',side_effect=upload),patch.object(atolye,'send_publication',side_effect=SEND):atolye.publication_tick()

    def episode_metadata(self,account,video):
        self.assertEqual((account,video),(CHANNEL,VIDEO))
        return {'id':video,'snippet':{'channelId':CHANNEL,'defaultLanguage':self.grant['default_language']},
            'status':{'privacyStatus':'private'},'localizations':self.grant['localizations']}

    def language_tracks(self,account,video):self.assertEqual((account,video),(CHANNEL,VIDEO));return self.tracks

    def caption_upload(self,account,video,tag,name,content):
        self.assertEqual(content,(atolye.asset_root()/self.episode.caption).read_bytes())
        self.assertEqual((account,video),(CHANNEL,VIDEO));self.inserts.append(tag)
        track={'id':'track-'+tag,'snippet':{'videoId':video,'language':tag,'name':name,'status':'serving'}}
        self.tracks.append(track);return track

    def tick(self):return languages.cycle(atolye.database,atolye.asset_root(),self)
    def due(self):
        with atolye.database() as db:db.execute("UPDATE episode_youtube_tracks SET next_check='2000-01-01'")

    def test_separate_actual_srt_tracks_and_no_second_video_or_public_claim(self):
        self.assertEqual(self.uploads[0]['episode_languages']['localizations']['en']['title'],'Threshold')
        self.assertEqual(self.uploads[0]['episode_languages']['default_language'],'tr')
        self.assertEqual(self.grant['caption_insert_quota_units'],800)
        self.tick();self.tick();self.due();self.tick();self.tick()
        self.assertEqual(atolye.youtube_visibility.cycle(atolye.database,atolye.asset_root(),self)['kind'],'idle')
        with atolye.database() as db:
            self.assertEqual({item['state'] for item in languages.listing(db,self.publication)},{'ready'})
            self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?',(self.publication,)).fetchone()[0],'Özel video yüklendi')
        self.assertEqual(sorted(self.inserts),['en','tr']);self.assertEqual(len(self.uploads),1)

    def test_uncertain_caption_insert_is_reconciled_by_read_without_second_post(self):
        original=self.caption_upload
        def uncertain(*args):original(*args);raise TimeoutError('Sentetik yanıt kaybı')
        self.caption_upload=uncertain
        first=self.tick();self.assertEqual(first['kind'],'uncertain');self.caption_upload=original
        self.due();self.tick();self.due();self.tick();self.tick()
        self.assertEqual(len(self.inserts),2);self.assertEqual(len(set(self.inserts)),2)

    def test_changed_package_never_uploads_caption_under_old_scope(self):
        self.episode.save('metadata','en',version=1,title='Changed',description='New scope.')
        self.assertEqual(self.tick()['kind'],'blocked');self.assertEqual(self.inserts,[])
        self.assertEqual(len(self.uploads),1)

    def test_remote_metadata_or_privacy_change_blocks_transfer(self):
        original=self.episode_metadata
        def changed(*args):value=original(*args);value['status']['privacyStatus']='public';return value
        self.episode_metadata=changed
        result=self.tick();self.assertEqual(result['kind'],'blocked');self.assertIn('gizli değil',result['error']);self.assertEqual(self.inserts,[])

    def test_interrupted_intent_and_restore_never_blindly_repeat_external_effect(self):
        with atolye.database() as db:
            languages.initialize_ready(db,atolye.asset_root())
            db.execute("UPDATE episode_youtube_tracks SET state='uploading',lease='old',expires='2000-01-01'")
            languages.initialize(db)
        self.assertEqual(self.tick()['kind'],'uncertain');self.assertEqual(self.inserts,[])
        backup_archive.pause_external(atolye.DB)
        self.due();self.assertEqual(self.tick()['kind'],'idle')
        with atolye.database() as db:self.assertEqual({row['state'] for row in languages.listing(db,self.publication)},{'paused'})

    def test_real_request_builder_contains_utf8_srt_and_never_uses_deprecated_sync(self):
        session=youtube_test.PrivateTest();posts=[]
        def request(url,token,method='GET',body=None,headers=None,timeout=25):
            self.assertEqual(token,'fixture-token');parts=urlsplit(url);query=parse_qs(parts.query)
            if parts.path.endswith('/videos'):result={'items':[{'id':VIDEO,'snippet':{'channelId':CHANNEL},'status':{'privacyStatus':'private'}}]}
            else:
                self.assertEqual(method,'POST');self.assertNotIn('sync',query);self.assertEqual(query['uploadType'],['multipart'])
                self.assertIn('application/octet-stream',body.decode());self.assertIn('Eşikte bir ses.'.encode(),body)
                self.assertIn(b'"videoId": "aBcdEFgh123"',body);self.assertIn('multipart/related',headers['Content-Type']);posts.append(1)
                result={'id':'real-shaped-id','snippet':{'videoId':VIDEO,'language':'tr','name':'Meczup-fixture'}}
            return io.BytesIO(json.dumps(result).encode())
        with patch.object(session,'_access',return_value=('fixture-token',{'id':CHANNEL})),patch.object(youtube_test,'request',side_effect=request):
            result=session.caption_upload(CHANNEL,VIDEO,'tr','Meczup-fixture',(atolye.asset_root()/self.episode.caption).read_bytes())
        self.assertEqual(result['id'],'real-shaped-id');self.assertEqual(posts,[1])

    def test_actual_video_upload_request_contains_language_metadata_and_stays_private(self):
        session=youtube_test.PrivateTest();calls=[];source=atolye.asset_root()/self.video
        class Response(io.BytesIO):
            headers={'Location':'https://www.googleapis.com/upload/youtube/v3/videos?upload_id=fixture-only'}
        def request(url,token,method='GET',body=None,headers=None,timeout=25):
            self.assertEqual(token,'fixture-token');calls.append(method)
            if method=='POST':
                metadata=json.loads(body);self.assertEqual(metadata['snippet']['defaultLanguage'],'tr')
                self.assertEqual(metadata['localizations']['en']['title'],'Threshold')
                self.assertEqual(metadata['status']['privacyStatus'],'private')
                self.assertIn('localizations',parse_qs(urlsplit(url).query)['part'][0])
                return Response(b'{}')
            self.assertEqual(method,'PUT');self.assertEqual(body.read(),source.read_bytes())
            return Response(json.dumps({'id':VIDEO,'status':{'privacyStatus':'private'},'snippet':{'channelId':CHANNEL}}).encode())
        with patch.object(session,'_access',return_value=('fixture-token',{'id':CHANNEL})),patch.object(youtube_test,'request',side_effect=request):
            result=session.upload(CHANNEL,source,source.stat().st_size,'Eşik',False,True,description='[tr] Eşik [en] Threshold',episode_languages=self.grant)
        self.assertIn(VIDEO,result['url']);self.assertEqual(calls,['POST','PUT'])
