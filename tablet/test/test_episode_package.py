"""Real local bytes, multilingual dependency invalidation and bounded decisions."""
import json
import unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from urllib.parse import urlencode
from zipfile import ZipFile

import atolye
import episode_package as episodes
import personal_runtime
import model_usage
import work_context
from test_gel022 import identity, wav
import test_workflow_operations as fixtures


class EpisodePackageTests(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest();self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.work=self.fx.work
        self.master=self.fx.asset('master.wav',wav(2))
        self.transcript=self.fx.asset('sozler.txt','Özgün metin değişmeyecek.'.encode())
        self.caption=self.fx.asset('tr.srt','1\n00:00:00,000 --> 00:00:01,800\nEşikte bir ses.\n'.encode())
        self.plan_data={'version':0,'title':'Eşik · sentetik bölüm','languages':['tr','en'],'source_language':'tr',
            'sources':{'master':self.master,'transcript':self.transcript,'timing':self.caption},
            'glossary':[{'source':'Eşik','target':'Threshold','language':'en'}]}
        self.act('plan',**self.plan_data)

    def act(self,action,**kwargs):
        return self.fx.api('/api/bolum-islem',{'work':self.work,'action':action,'request_id':identity(),**kwargs})

    def state(self):return self.fx.api('/api/bolum-paketi?'+urlencode({'work':self.work}))

    def save(self,kind,tag='tr',**kwargs):
        return self.act('artifact',kind=kind,language=tag,version=kwargs.pop('version',0),**kwargs)

    def approve_artifact(self,item):
        return self.act('review',artifact=item['id'],verdict='approved',reviewer='Sentetik insan incelemesi',note='Yalnız örnek metin ve zamanlar karşılaştırıldı.')

    def ready(self):
        items=[]
        for tag in ('tr','en'):
            text=self.save('metadata',tag,title='Eşik' if tag=='tr' else 'Threshold',description='Sentetik bölüm açıklaması.' if tag=='tr' else 'Synthetic episode description.')
            subtitle=self.save('subtitle',tag,asset=self.caption)
            self.approve_artifact(text);self.approve_artifact(subtitle);items += [text,subtitle]
        return items

    def package(self):
        self.ready();shown=self.act('preview')
        approved=self.act('approve',preview=shown['id'],approval=shown['approval'],confirmed=True)
        return approved

    def test_two_languages_actual_source_and_reviewed_zip_no_publication(self):
        approved=self.package();saved=self.act('export',package=approved['package'])
        with ZipFile(atolye.asset_root()/saved['asset']) as zipped:
            manifest=json.loads(zipped.read('manifest.json'))
            self.assertEqual(manifest['plan']['languages'],['tr','en'])
            self.assertEqual(zipped.read('files/'+self.master),wav(2))
            self.assertIn('metadata/tr.json',zipped.namelist());self.assertIn('metadata/en.json',zipped.namelist())
            self.assertEqual(manifest['platform_state']['YouTube']['en'],'prepared_only')
            self.assertFalse(manifest['external_effect'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
        self.assertEqual((atolye.asset_root()/self.master).read_bytes(),wav(2))

    def test_missing_language_or_review_never_gets_package_approval(self):
        item=self.save('metadata',title='Eşik',description='Kaynak dil açıklaması.')
        self.approve_artifact(item)
        preview=self.act('preview');self.assertFalse(preview['ready']);self.assertIsNone(preview['approval'])
        self.assertTrue(any('en' in text for text in preview['blockers']))
        self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'approve','request_id':identity(),'preview':'f'*32,'confirmed':True,'approval':'fake'})

    def test_source_edit_invalidates_only_dependencies_and_old_package(self):
        approved=self.package()
        cover=self.fx.asset('cover.png',b'fixture image bytes; technical image review remains human')
        changed={**self.plan_data,'version':1,'sources':{**self.plan_data['sources'],'cover':cover}}
        self.act('plan',**changed)
        thumbnail=self.save('thumbnail',asset=cover);self.approve_artifact(thumbnail)
        new_text=self.fx.asset('sozler-v2.txt','Yalnız güfte satırı değişti.'.encode())
        self.act('plan',**{**changed,'version':2,'sources':{**changed['sources'],'transcript':new_text}})
        rows=self.state()['artifacts']
        self.assertTrue(all(item['stale'] for item in rows if item['content']['kind'] in ('metadata','subtitle')))
        self.assertFalse(next(item for item in rows if item['id']==thumbnail['id'])['stale'])
        self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'export','request_id':identity(),'package':approved['package']})

    def test_in_place_output_and_source_tampering_are_detected(self):
        self.ready();(atolye.asset_root()/self.caption).write_bytes(b'changed')
        state=self.state();self.assertFalse(state['ready']);self.assertTrue(any(item['stale'] for item in state['artifacts']))
        self.assertTrue(any('Kaynak' in reason for reason in state['blockers']))

    def test_preview_freezes_review_source_and_scope_and_retry_is_idempotent(self):
        self.ready();shown=self.act('preview')
        body={'work':self.work,'action':'approve','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True}
        one=self.fx.api('/api/bolum-islem',body);two=self.fx.api('/api/bolum-islem',body);self.assertEqual(one,two)
        latest=self.state()['artifacts'][0]
        self.act('review',artifact=latest['id'],verdict='changes_requested',reviewer='Denetçi',note='Çeviri tekrar incelenecek.')
        self.fx.rejected('/api/bolum-islem',{**body,'request_id':identity()})
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_packages').fetchone()[0],1)

    def test_other_work_and_stale_input_cannot_be_linked(self):
        other=self.fx.api('/api/eser',{'title':'Başka eser','kind':'Video','rooms':['Kurgu']})['id']
        foreign=self.fx.api('/api/eser-dosya?'+urlencode({'work':other,'name':'private.srt'}),binary=b'private')['id']
        self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'artifact','request_id':identity(),'kind':'subtitle','language':'tr','asset':foreign})
        item=self.save('metadata',title='Eşik',description='Kaynak açıklama.')
        self.act('plan',**{**self.plan_data,'version':1,'glossary':[]})
        # The Turkish artifact never depended on the English glossary.
        self.assertFalse(self.state()['artifacts'][0]['stale'])
        self.fx.api('/api/proje-islem',{'work':self.work,'action':'profile','request_id':identity(),'preferences':'Yeni yaratıcı karar.'})
        self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'artifact','request_id':identity(),'kind':'social','language':'tr','body':'Duyuru','input_artifacts':[item['id']]})

    def test_glossary_change_only_invalidates_its_language(self):
        self.ready()
        self.act('plan',**{**self.plan_data,'version':1,'glossary':[{'source':'Eşik','target':'The Threshold','language':'en'}]})
        rows=self.state()['artifacts']
        self.assertTrue(all(row['stale'] for row in rows if row['content']['language']=='en'))
        self.assertFalse(any(row['stale'] for row in rows if row['content']['language']=='tr'))

    def test_dubbing_is_explicit_separate_from_song_and_preserves_source(self):
        # S11: fikstür eseri "Eşik" — dublaj varsayılan kapalı; sahip bu eserde açınca plan dublaj dili alır.
        self.assertIn('dublaj kapalı',self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'plan','request_id':identity(),**{**self.plan_data,'version':1,'dubbing_languages':['en']}}))
        self.fx.api('/api/dublaj',{'action':'setting','work':self.work,'enabled':True})
        self.act('plan',**{**self.plan_data,'version':1,'dubbing_languages':['en']})
        self.ready();self.assertFalse(self.state()['ready'])
        dub=self.fx.asset('en-spoken.wav',wav(1.8))
        data={'kind':'dub','language':'en','asset':dub,'voice_source':'Sentetik örnek ses, kişi taklidi yok.','performance':'spoken'}
        self.fx.rejected('/api/bolum-islem',{'work':self.work,'action':'artifact','request_id':identity(),**data})
        item=self.save('dub','en',asset=dub,voice_source=data['voice_source'],voice_permission='Örnek dosyanın kullanımı izinli.',performance='spoken')
        self.approve_artifact(item);self.assertTrue(self.state()['ready'])
        self.assertEqual(item['content']['technical']['difference_ms'],-200)
        self.assertEqual((atolye.asset_root()/self.master).read_bytes(),wav(2))

    def test_changed_parent_review_invalidates_dependent_social_only(self):
        parent=self.save('metadata',title='Eşik',description='Bölüm açıklaması.');self.approve_artifact(parent)
        social=self.save('social',body='Örnek duyuru.',input_artifacts=[parent['id']]);self.approve_artifact(social)
        independent=self.save('translation','en',body='Independent draft.');self.approve_artifact(independent)
        self.act('review',artifact=parent['id'],reviewer='İnsan',verdict='changes_requested',note='Başlık anlamı yeniden incelenecek.')
        rows=self.state()['artifacts']
        self.assertTrue(next(row for row in rows if row['id']==social['id'])['stale'])
        self.assertFalse(next(row for row in rows if row['id']==independent['id'])['stale'])

    def test_user_glossary_finds_turkish_work_name_without_foreign_room_notes(self):
        with atolye.database() as db:
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',(identity(),self.work,'','','Karar','Eşik için sakin vokal kararı.',None,None,None,'2000-01-01'))
            db.execute('INSERT INTO memory VALUES(?,?,?,?,?,?,?,?,?,?)',(identity(),self.work,'Müzisyen','Müzisyen','Ajan notu','Eşik hakkında saklı kayıt.',None,None,None,'2026-11-22'))
            context=work_context.build(db,work=self.work,room='Kurgu',agent='Video Kurgucusu',query='What was decided for Threshold?')
        self.assertEqual(len(context['memories']),1);self.assertIn('sakin vokal',context['memories'][0]['note'])

    def model_data(self,include_text):
        self.fx.api('/api/model-butce',{'work':self.work,'micros':1000000})
        return {'work':self.work,'request_id':identity(),'room':'Kurgu','agent':'Video Kurgucusu',
            'goal':'Bölümün iki dilde metin ve altyazı taslağını hazırla.','duration_seconds':3600,
            'operations':[{'tool':'agent_plan','args':{'provider':'gemini','model':next(iter(model_usage.RATES)),'include_episode_text':include_text}}]}

    def test_source_text_only_in_opted_in_frozen_model_prompt(self):
        one=self.fx.api('/api/kisisel-calisma-onizle',self.model_data(False))
        self.assertNotIn('Özgün metin değişmeyecek.',one['operations'][0]['args']['prompt_snapshot'])
        two=self.fx.api('/api/kisisel-calisma-onizle',self.model_data(True))
        self.assertIn('Özgün metin değişmeyecek.',two['operations'][0]['args']['prompt_snapshot'])
        self.assertIn('Eşikte bir ses.',two['operations'][0]['args']['prompt_snapshot'])
        self.assertEqual(two['operations'][0]['args']['_episode_plan_sha256'],episodes.digest(self.state()['plan']))

    def test_one_mock_model_plan_creates_real_draft_files_without_quality_or_publish_claim(self):
        data=self.model_data(True);shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        run=self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True});calls=[]
        def model(*args):
            calls.append(args)
            return json.dumps({'operations':[
                {'tool':'episode_draft','args':{'kind':'metadata','language':'en','title':'Threshold','description':'An English episode description.'}},
                {'tool':'episode_draft','args':{'kind':'subtitle','language':'en','srt_text':'1\n00:00:00,000 --> 00:00:01,800\nA voice at the threshold.\n'}}],
                'reason':'Bölümün hedef dil metinlerini insan incelemesine hazırlıyorum.'})
        self.assertEqual(personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=model)['kind'],'model_completed')
        self.assertEqual(personal_runtime.cycle(atolye.database,atolye.asset_root())['kind'],'tool_completed')
        self.assertEqual(personal_runtime.cycle(atolye.database,atolye.asset_root())['kind'],'tool_completed')
        rows=self.state()['artifacts'];self.assertEqual(len(rows),2)
        self.assertTrue(all(row['state']=='review_required' for row in rows))
        self.assertEqual(len(calls),1);self.assertFalse(self.state()['ready'])
        subtitle=next(row for row in rows if row['content']['kind']=='subtitle')
        self.assertIn(b'A voice at the threshold.',(atolye.asset_root()/subtitle['content']['file']['asset']).read_bytes())
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_changed_plan_rejects_preview_and_blocks_model_before_call(self):
        data=self.model_data(True);shown=self.fx.api('/api/kisisel-calisma-onizle',data)
        run=self.fx.api('/api/kisisel-calisma',{**data,'approval':shown['approval'],'confirmed':True})
        self.act('plan',**{**self.plan_data,'version':1,'languages':['tr','de'],'glossary':[]})
        self.fx.rejected('/api/kisisel-calisma',{**data,'request_id':identity(),'approval':shown['approval'],'confirmed':True})
        result=personal_runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:self.fail('A changed plan called a model'))
        self.assertEqual(result['kind'],'blocked');self.assertIn('kaynak/dil planı değişti',result['reason'])

    def test_direct_publication_is_bound_to_exact_package_and_not_rebound_silently(self):
        first=self.package()
        body={'work':self.work,'asset':self.master,'platform':'YouTube','account':'sentetik-hesap','mode':'manual',
            'title':'Eşik','body':'tr ve en açıklamaları.','due':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()}
        publication=self.fx.api('/api/yayin',body)['id']
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT package FROM episode_publication_bindings WHERE publication=?',(publication,)).fetchone()[0],first['package'])
            episodes.require_publication(db,atolye.asset_root(),db.execute('SELECT * FROM publication WHERE id=?',(publication,)).fetchone())
        self.save('metadata','en',version=1,title='A New Threshold',description='Revised English description.')
        latest=next(row for row in self.state()['artifacts'] if row['slot']=='metadata:en:');self.approve_artifact(latest)
        shown=self.act('preview');self.act('approve',preview=shown['id'],approval=shown['approval'],confirmed=True)
        with atolye.database() as db:
            with self.assertRaisesRegex(ValueError,'güncelliğini kaybetti'):
                episodes.require_publication(db,atolye.asset_root(),db.execute('SELECT * FROM publication WHERE id=?',(publication,)).fetchone())

    def test_in_flight_platform_check_is_stopped_on_changed_package_without_publish_call(self):
        self.package()
        publication=self.fx.api('/api/yayin',{'work':self.work,'asset':self.master,'platform':'YouTube','account':'sentetik',
            'mode':'manual','title':'Eşik','body':'İki dilde açıklama.','due':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()})['id']
        with atolye.database() as db:
            db.execute("UPDATE publication SET mode='instagram_reel',platform='Instagram',status='Platform işliyor' WHERE id=?",(publication,))
            db.execute('INSERT INTO publication_social(publication,remote_id,next_check,checks,check_failures) VALUES(?,?,?,?,?)',(publication,'fixture-container','2000-01-01',0,0))
        self.act('plan',**{**self.plan_data,'version':1,'audience':'Değişmiş yayın kapsamı.'})
        with patch.object(atolye,'check_social_publication',side_effect=AssertionError('Stale package published')):
            atolye.publication_tick()
        with atolye.database() as db:
            row=db.execute('SELECT status,result FROM publication WHERE id=?',(publication,)).fetchone()
            self.assertEqual(row['status'],'Teslim durumu belirsiz')
            self.assertIn('Platformda başlamış',row['result'])


if __name__=='__main__':unittest.main()
