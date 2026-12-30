"""Exact source-bound batch approval through the existing publication scheduler."""
import json
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch

import araclar
import atolye
import episode_release
import test_episode_package as fixtures
from test_gel022 import identity


class EpisodeReleaseTests(unittest.TestCase):
    def setUp(self):
        self.episode=fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work
        self.episode.act('plan',**{**self.episode.plan_data,'version':1,'platforms':['YouTube','X','TikTok','Instagram']})
        self.package=self.episode.package()['package']

    def entries(self):
        due=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
        return [{'platform':platform,'mode':'manual','account':'sentetik-'+platform,'asset':self.episode.master,'due':due} for platform in ('YouTube','X')]

    def act(self,action,**values):return self.fx.api('/api/bolum-yayin-islem',{'work':self.work,'action':action,'request_id':identity(),**values})

    def approve(self,preview):return self.act('approve',preview=preview['id'],approval=preview['approval'],confirmed=True)

    def test_one_exact_decision_creates_normal_scheduled_records_with_two_languages(self):
        shown=self.act('preview',package=self.package,entries=self.entries())
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
        self.assertTrue(all('[tr]' in item['entry']['body'] and '[en]' in item['entry']['body'] for item in shown['entries']))
        saved=self.approve(shown);self.assertEqual(len(saved['entries']),2)
        self.assertTrue(all(item['status']=='Planlandı' for item in saved['entries']))
        # Even a newly opened identical preview does not create duplicate submissions.
        repeat=self.approve(self.act('preview',package=self.package,entries=[{key:value for key,value in item['entry'].items() if key in ('platform','mode','account','asset','due')} for item in shown['entries']]))
        self.assertEqual(saved['id'],repeat['id'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],2)
            self.assertEqual({row[0] for row in db.execute('SELECT package FROM episode_publication_bindings')},{self.package})
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)

    def test_changed_package_rejects_entire_batch_and_old_scope(self):
        shown=self.act('preview',package=self.package,entries=self.entries())
        self.episode.save('metadata','en',version=1,title='Changed title',description='Changed approved scope.')
        self.fx.rejected('/api/bolum-yayin-islem',{'work':self.work,'action':'approve','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True})
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_live_status_poll_does_not_rehash_media_or_claim_source_verification(self):
        shown=self.act('preview',package=self.package,entries=self.entries());saved=self.approve(shown)
        with patch.object(episode_release.episodes,'require_package',side_effect=AssertionError('Durum sorgusunda büyük dosya okundu')):
            light=self.fx.api('/api/bolum-yayin?work='+self.work+'&state_only=1')
        self.assertEqual(light['items'][0]['id'],saved['id'])
        self.assertIs(light['items'][0]['source_checked'],False)
        self.assertIsNone(light['items'][0]['source_error'])
        self.assertEqual(light['items'][0]['entries'][0]['status'],'Planlandı')
        full=self.fx.api('/api/bolum-yayin?work='+self.work)
        self.assertIs(full['items'][0]['source_checked'],True)

    def test_mismatched_account_invalid_mode_and_duplicate_target_do_not_leave_drafts(self):
        one=self.entries()[0]
        for entries in ([{**one,'mode':'youtube_private'}],[one,one],[{**one,'mode':'live'}]):
            self.fx.rejected('/api/bolum-yayin-islem',{'work':self.work,'action':'preview','request_id':identity(),'package':self.package,'entries':entries})
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_foreign_or_unreviewed_file_cannot_be_smuggled_into_batch(self):
        unreviewed=self.fx.asset('new-unreviewed.wav',b'unreviewed')
        one=self.entries()[0]
        self.fx.rejected('/api/bolum-yayin-islem',{'work':self.work,'action':'preview','request_id':identity(),'package':self.package,'entries':[{**one,'asset':unreviewed}]})
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_one_platform_failure_never_hides_other_platform_or_repeats_it(self):
        araclar.gerek('ffmpeg')
        import local_studio_tools
        video=self.fx.base/'fixture.mp4'
        local_studio_tools.native(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=c=black:s=64x64:r=10',
            '-f','lavfi','-i','anullsrc=r=16000:cl=mono','-t','2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',str(video)])
        media=self.fx.asset('master.mp4',video.read_bytes())
        plan=self.episode.state()['plan']
        self.episode.act('plan',**{**plan,'sources':{key:(media if key=='master' else value['asset']) for key,value in plan['sources'].items()}})
        for tag in ('tr','en'):
            for kind in ('metadata','subtitle'):
                item=self.episode.save(kind,tag,version=1,**({'title':'Eşik','description':'Açıklama.'} if kind=='metadata' else {'asset':self.episode.caption}))
                self.episode.approve_artifact(item)
        package=self.episode.act('preview');self.package=self.episode.act('approve',preview=package['id'],approval=package['approval'],confirmed=True)['package']
        entries=[{**entry,'asset':media,'mode':'live' if entry['platform']=='X' else 'youtube_private',
            **({'for_children':False,'synthetic':True} if entry['platform']=='YouTube' else {})} for entry in self.entries()]
        accounts=patch.object(atolye,'x_account',return_value={'id':'sentetik-X'});accounts.start();self.addCleanup(accounts.stop)
        youtube=patch.object(atolye.YOUTUBE,'account',return_value={'id':'sentetik-YouTube'});youtube.start();self.addCleanup(youtube.stop)
        shown=self.act('preview',package=self.package,entries=entries);saved=self.approve(shown);calls=[]
        with atolye.database() as db:
            db.execute('UPDATE publication SET due=?',((datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(),))
        def send(entry):
            calls.append(entry['platform'])
            return ('Yayın hatası','Sentetik sağlayıcı hatası') if entry['platform']=='YouTube' else ('Yayımlandı','https://x.com/i/web/status/123')
        with patch.object(atolye,'send_publication',side_effect=send):
            atolye.publication_tick();atolye.publication_tick();atolye.publication_tick()
        with atolye.database() as db:result=episode_release.status(db,atolye.asset_root(),saved['id'])
        self.assertEqual({row['platform']:row['status'] for row in result['entries']},{'YouTube':'Yayın hatası','X':'Yayımlandı'})
        self.assertEqual(sorted(calls),['X','YouTube'])
        repeat=self.approve(shown);self.assertEqual(repeat['id'],saved['id'])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],2)
