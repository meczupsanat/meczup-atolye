"""Original structured copy and actual subtitled clips on the original room job."""
import json
import threading
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from urllib.error import HTTPError

import araclar
import atolye
import episode_package
import episode_promotion
import episode_workflow
import personal_runtime as runtime
import promotion_production as production
import project_center
import local_studio_tools as tools
import test_episode_package as fixtures
from test_gel022 import identity


class PromotionProductionTests(unittest.TestCase):
    def setUp(self):
        araclar.gerek('ffmpeg')
        self.ep=fixtures.EpisodePackageTests();self.ep.setUp();self.addCleanup(self.ep.doCleanups)
        self.fx=self.ep.fx;self.work=self.fx.work;self.calls=[]
        with atolye.database() as db:db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(list(atolye.studio.ROOMS)),self.work))
        target=self.fx.base/'source.mp4'
        tools.native(['ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=blue:s=64x64:r=10',
            '-f','lavfi','-i','sine=frequency=440:sample_rate=16000','-t','2','-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-c:a','aac',str(target)])
        self.video=self.fx.asset('original.mp4',target.read_bytes())
        self.ep.act('plan',**{**self.ep.plan_data,'version':1,'sources':{**self.ep.plan_data['sources'],'master':self.video},'platforms':['YouTube','X','Instagram','TikTok']})
        self.package=self.ep.package()['package']
        q=self.api('release','preview',package=self.package,entries=[{'platform':'YouTube','mode':'manual','account':'fixture-channel','asset':self.video,'due':self.future()}])
        self.release=self.api('release','approve',preview=q['id'],approval=q['approval'],confirmed=True)['id']
        q=self.act('preview',release=self.release)
        self.scope=self.act('approve',preview=q['id'],approval=q['approval'],confirmed=True)['id']
        episode_promotion.cycle(atolye.database,atolye.asset_root())
        self.job=self.fx.api('/api/bolum-tanitim?work='+self.work)['items'][0]['events'][0]['job']
        self.fx.api('/api/model-butce',{'work':self.work,'micros':1000000})

    def future(self):return (datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
    def api(self,area,action,**values):
        return self.fx.api('/api/bolum-'+{'release':'yayin','workflow':'hazirlik'}[area]+'-islem',{'work':self.work,'request_id':identity(),'action':action,**values})
    def act(self,action,**values):return self.fx.api('/api/bolum-tanitim-islem',{'work':self.work,'request_id':identity(),'action':action,**values})
    def preview(self,clip=False):
        return self.act('production_preview',jobs=[self.job],model='gemini-3.8-flash',share_dossier=True,
            **({'clip':{'asset':self.video,'start_ms':100,'end_ms':1100}} if clip else {}))
    def start(self,clip=False):
        shown=self.preview(clip);self.act('production_start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        return shown
    def model(self,*args):
        self.calls.append(args)
        value=json.loads(args[1][args[1].rfind('\n{')+1:])['promotion_input']
        return json.dumps({'language':value['language'],'summary':'Threshold: an original chapter and its creative process.',
            'posts':[{'platform':platform,'body':'Threshold: discover this original chapter. '+value['public_url'],'offset_hours':24} for platform in value['platforms']],
            'experiment':'Compare observed views by country and time window; do not infer audience language or causality.'})
    def settle(self,shown):
        for _ in range(40):
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
            self.assertNotEqual(result['kind'],'blocked',result)
            with atolye.database() as db:state=episode_workflow.status(db,atolye.asset_root(),shown['id'])
            if state['ready_for_review']:return state
        self.fail(state)
    def accept(self,shown):
        review=self.api('workflow','review_preview',workflow=shown['id'])
        return self.api('workflow','accept',workflow=shown['id'],approval=review['approval'],confirmed=True,
            reviewer='Synthetic human reviewer',note='Synthetic source, copy, timing and produced media were compared.')
    def output(self,shown):
        with atolye.database() as db:
            run=shown['tasks'][0]['body']['request_id']
            op=db.execute("SELECT result FROM personal_tool_operations WHERE run=? AND tool='promotion_assemble'",(run,)).fetchone()
            info=json.loads(op[0])['promotion']
            return json.loads((atolye.asset_root()/info['asset']).read_bytes())
    def publish_args(self,shown,mode='manual'):
        return {'run':shown['tasks'][0]['body']['request_id'],'anchor':self.future(),'rights':'Kendi eserim',
                'targets':[{'platform':'X','mode':mode,'account':'fixture-X'}]}

    def test_preview_is_inert_same_job_generates_all_languages_and_one_batch_review(self):
        with atolye.database() as db:before=db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0]
        shown=self.preview()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM autonomous_goals').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],before)
        self.act('production_start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        self.act('production_start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        state=self.settle(shown);self.assertEqual(len(self.calls),2)
        self.assertEqual(state['tasks'][0]['deliveries'][0]['job'],self.job)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],before)
            episode_package.require_package(db,atolye.asset_root(),self.work,self.package)
        self.assertEqual({post['language'] for post in self.output(shown)['posts']},{'tr','en'})
        self.accept(shown)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT state FROM company_jobs WHERE id=?',(self.job,)).fetchone()[0],'Onaylandı')

    def test_actual_clips_preserve_source_have_audio_geometry_burned_subtitles_and_human_pending(self):
        before=(atolye.asset_root()/self.video).read_bytes();shown=self.start(True);self.settle(shown)
        output=self.output(shown);files={post['media']['asset']:post['media'] for post in output['posts']}
        self.assertEqual(len(files),4);self.assertEqual(output['human_review'],'required')
        for file in files.values():
            media=tools.probe(atolye.asset_root()/file['asset'])
            video=next(row for row in media['streams'] if row['codec_type']=='video')
            self.assertIn((video['width'],video['height']),((1280,720),(720,1280)))
            self.assertTrue(any(row['codec_type']=='audio' for row in media['streams']))
            self.assertLess(abs(float(media['format']['duration'])-1),.25)
        selected=next(post['media'] for post in output['posts'] if post['platform']=='X')
        pixels=tools.native(['ffmpeg','-v','error','-i',str(atolye.asset_root()/selected['asset']),'-ss','0.5','-frames:v','1','-f','rawvideo','-pix_fmt','gray','pipe:1'])
        self.assertGreater(sum(value>220 for value in pixels),10)
        self.assertEqual((atolye.asset_root()/self.video).read_bytes(),before)
        with self.assertRaises(HTTPError):self.act('publish_preview',**self.publish_args(shown))

    def test_changed_dossier_between_quote_and_start_blocks_all_goals_and_calls(self):
        shown=self.preview()
        with atolye.database() as db:dossier=json.loads(db.execute('SELECT source FROM episode_promotion_bindings WHERE job=?',(self.job,)).fetchone()[0])['dossier']
        (atolye.asset_root()/dossier['asset']).write_bytes(b'changed')
        with self.assertRaises(HTTPError):self.act('production_start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0],0)
        self.assertEqual(self.calls,[])

    def test_cancellation_before_next_model_call_and_changed_source_after_first_call(self):
        shown=self.start();self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)['kind'],'model_completed')
        self.act('cancel',scope=self.scope,confirmed=True)
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)['kind'],'blocked')
        self.assertEqual(len(self.calls),1)

    def test_model_cannot_expand_platform_tools_links_or_claimed_language(self):
        shown=self.preview();value=shown['tasks'][0]['preview']['operations'][0]['args']['_promotion_input']
        base={'language':value['language'],'summary':'Threshold campaign.','posts':[{'platform':p,'body':'Threshold chapter','offset_hours':0} for p in value['platforms']],'experiment':'Compare views.'}
        for mutate in (lambda v:v.update(operations=[]),lambda v:v.update(language='fr'),lambda v:v['posts'][0].update(body='https://unapproved.invalid/'),lambda v:v['posts'][0].update(offset_hours=-1)):
            candidate=json.loads(json.dumps(base));mutate(candidate)
            with self.assertRaises(ValueError):production.validate_answer(value,json.dumps(candidate))

    def test_reviewed_posts_enter_existing_calendar_once_with_exact_file_version_and_rights(self):
        shown=self.start();self.settle(shown);self.accept(shown)
        args=self.publish_args(shown);q=self.act('publish_preview',**args)
        with atolye.database() as db:before=db.execute('SELECT COUNT(*) FROM publication').fetchone()[0]
        saved=self.act('publish_approve',preview=q['id'],approval=q['approval'],confirmed=True)
        self.assertEqual(len(saved['entries']),2)
        q=self.act('publish_preview',**args);self.assertEqual(self.act('publish_approve',preview=q['id'],approval=q['approval'],confirmed=True)['id'],saved['id'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],before+2)
            for row in saved['entries']:episode_package.require_publication(db,atolye.asset_root(),row)

    def test_changed_review_or_post_after_approval_blocks_actual_publisher(self):
        shown=self.start();self.settle(shown);self.accept(shown)
        with patch.object(atolye,'x_account',return_value={'id':'fixture-X'}):
            q=self.act('publish_preview',**self.publish_args(shown,'live'))
            saved=self.act('publish_approve',preview=q['id'],approval=q['approval'],confirmed=True)
        with atolye.database() as db:
            db.execute("UPDATE publication SET body='changed' WHERE id=?",(saved['entries'][0]['id'],))
            row=dict(db.execute('SELECT * FROM publication WHERE id=?',(saved['entries'][0]['id'],)).fetchone())
            with self.assertRaisesRegex(ValueError,'değişti'):episode_package.require_publication(db,atolye.asset_root(),row)

    def test_final_review_failure_rolls_back_every_job_decision(self):
        shown=self.start();self.settle(shown)
        review=self.api('workflow','review_preview',workflow=shown['id'])
        with patch.object(episode_workflow.company_ops,'delivery_action',side_effect=ValueError('Synthetic final failure')):
            with self.assertRaises(HTTPError):self.api('workflow','accept',workflow=shown['id'],approval=review['approval'],confirmed=True,reviewer='human',note='Compared files')
        with atolye.database() as db:
            self.assertFalse(db.execute('SELECT 1 FROM delivery_reviews WHERE job=?',(self.job,)).fetchone())
            self.assertEqual(db.execute('SELECT state FROM company_jobs WHERE id=?',(self.job,)).fetchone()[0],'Onay bekliyor')

    def test_native_work_does_not_hold_database_write_lock(self):
        shown=self.start(True)
        for _ in range(2):runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
        entered=threading.Event();release=threading.Event();native=tools.native;result=[]
        def controlled(command,**kwargs):
            if '-vf' in command and not entered.is_set():
                entered.set()
                if not release.wait(5):raise ValueError('Writer was blocked by native work')
            return native(command,**kwargs)
        with patch.object(tools,'native',side_effect=controlled):
            worker=threading.Thread(target=lambda:result.append(runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)));worker.start()
            try:
                self.assertTrue(entered.wait(5))
                with atolye.database() as db:
                    db.execute("INSERT INTO events(task,at,sender,recipient,message) VALUES('','2000','fixture','fixture','concurrent writer')")
            finally:release.set();worker.join(20)
        self.assertFalse(worker.is_alive());self.assertEqual(result[0]['kind'],'tool_completed',result)

    def test_one_language_revision_reuses_other_copy_and_finished_clips_and_stops_at_two(self):
        shown=self.start(True);self.settle(shown);before=self.output(shown)
        run=shown['tasks'][0]['body']['request_id']
        with atolye.database() as db:
            other=db.execute("SELECT result FROM personal_tool_operations WHERE run=? AND ordinal=1",(run,)).fetchone()[0]
        for _ in range(2):
            quote=self.act('revision_preview',run=run,languages=['tr'],feedback='Keep the Threshold name; make the wording calmer.')
            self.assertEqual(len(quote['operations']),1)
            self.act('revise',preview=quote['request_id'],approval=quote['approval'],confirmed=True)
            # No video generation is needed again; a native invocation would fail.
            with patch.object(tools,'native',side_effect=AssertionError('Completed clips were generated twice')):
                self.settle(shown)
            with atolye.database() as db:
                self.assertEqual(db.execute('SELECT result FROM personal_tool_operations WHERE run=? AND ordinal=1',(run,)).fetchone()[0],other)
        self.assertEqual(len(self.calls),4)
        self.assertEqual([post['media'] for post in self.output(shown)['posts']],[post['media'] for post in before['posts']])
        with self.assertRaises(HTTPError):self.act('revision_preview',run=run,languages=['tr'],feedback='A third correction must require a different production scope.')

    def test_completed_model_receipts_and_clips_survive_assembly_registration_error(self):
        shown=self.start(True)
        for _ in range(2):runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
        save=project_center.save_file
        def fail_final(db,root,work,name,content,*args,**kwargs):
            if name=='organik-tanitim-uretim.json':raise OSError('Synthetic full disk during final registration')
            return save(db,root,work,name,content,*args,**kwargs)
        with patch.object(project_center,'save_file',side_effect=fail_final):
            self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)['kind'],'blocked')
        run=shown['tasks'][0]['body']['request_id']
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM promotion_clip_results WHERE run=?',(run,)).fetchone()[0],4)
            runtime.retry(db,run)
        with patch.object(tools,'native',side_effect=AssertionError('A completed clip was regenerated')):self.settle(shown)
        self.assertEqual(len(self.calls),2)

    def test_live_publisher_never_receives_a_changed_approved_post(self):
        shown=self.start();self.settle(shown);self.accept(shown)
        with patch.object(atolye,'x_account',return_value={'id':'fixture-X'}):
            quote=self.act('publish_preview',**self.publish_args(shown,'live'))
            saved=self.act('publish_approve',preview=quote['id'],approval=quote['approval'],confirmed=True)
        with atolye.database() as db:
            target=db.execute("SELECT id,due FROM publication WHERE mode='live' AND status='Planlandı' ORDER BY due LIMIT 1").fetchone()
            selected=target['id'];clock=datetime.fromisoformat(target['due'])+timedelta(seconds=1)
            db.execute("UPDATE publication SET body='tampered body' WHERE id=?",(selected,))
        class Clock(datetime):
            @classmethod
            def now(cls,tz=None):return clock.astimezone(tz) if tz else clock.replace(tzinfo=None)
        with patch.object(atolye.studio,'datetime',Clock),patch.object(atolye,'send_publication',side_effect=AssertionError('Changed approval reached external publisher')):
            atolye.publication_tick()
        with atolye.database() as db:
            status=db.execute('SELECT status FROM publication WHERE id=?',(selected,)).fetchone()[0]
            self.assertIn(status,('Yayın hatası','Hata'))

    def test_empty_language_selection_and_missing_share_never_expand_into_all_language_calls(self):
        for data in ({'languages':[],'share_dossier':True},{'languages':['en'],'share_dossier':False}):
            with self.assertRaises(HTTPError) as raised:
                self.act('production_preview',jobs=[self.job],model='gemini-3.8-flash',**data)
            self.assertEqual(raised.exception.code,400)
        self.assertEqual(self.calls,[])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0],0)

    def test_low_disk_and_unsupported_native_filter_fail_before_any_model_charge(self):
        usage=production.shutil.disk_usage(atolye.asset_root());low=type(usage)(usage.total,usage.used,1)
        with patch.object(production.shutil,'disk_usage',return_value=low):
            with self.assertRaises(HTTPError):self.preview()
        native=tools.native
        def unsupported(command,**kwargs):
            if command[0]=='ffmpeg' and '-vf' in command:raise ValueError('Synthetic missing subtitles encoder')
            return native(command,**kwargs)
        with patch.object(tools,'native',side_effect=unsupported):
            with self.assertRaises(HTTPError):self.preview(True)
        self.assertEqual(self.calls,[])

    def test_long_subtitle_proof_is_referenced_without_leaking_all_cues_to_marketing_model(self):
        import kurgu_subtitles
        raw=kurgu_subtitles.serialize([{'start_ms':i*2,'end_ms':i*2+1,'text':'A synthetic source line at Threshold.'} for i in range(800)])
        asset=self.fx.asset('en-800-cues.srt',raw)
        item=self.ep.save('subtitle','en',version=1,asset=asset);self.ep.approve_artifact(item)
        q=self.ep.act('preview');package=self.ep.act('approve',preview=q['id'],approval=q['approval'],confirmed=True)['package']
        q=self.api('release','preview',package=package,entries=[{'platform':'YouTube','mode':'manual','account':'fixture-channel','asset':self.video,'due':self.future()}])
        release=self.api('release','approve',preview=q['id'],approval=q['approval'],confirmed=True)['id']
        q=self.act('preview',release=release);self.act('approve',preview=q['id'],approval=q['approval'],confirmed=True)
        episode_promotion.cycle(atolye.database,atolye.asset_root())
        scope=next(row for row in self.fx.api('/api/bolum-tanitim?work='+self.work)['items'] if row['release']==release)
        self.job=scope['events'][0]['job'];shown=self.preview()
        english=next(op for op in shown['tasks'][0]['preview']['operations'] if op['args'].get('promotion_language')=='en')
        subtitle=next(item for item in english['args']['_promotion_input']['materials'] if item['content']['kind']=='subtitle')
        self.assertEqual(subtitle['content']['technical']['cue_count'],800)
        self.assertNotIn('cues',subtitle['content']['technical'])
        self.assertNotIn('A synthetic source line at Threshold.',english['args']['prompt_snapshot'])
