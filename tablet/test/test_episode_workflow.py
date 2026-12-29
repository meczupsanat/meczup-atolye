"""One authority decision -> existing real workers -> explicit batch human review."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import araclar
import atolye
import episode_workflow as workflow
import personal_runtime as runtime
import test_episode_package as fixtures
from test_gel022 import identity


class EpisodeWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.episode=fixtures.EpisodePackageTests();self.episode.setUp();self.addCleanup(self.episode.doCleanups)
        self.fx=self.episode.fx;self.work=self.episode.work;self.calls=[]
        with atolye.database() as db:
            db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(list(atolye.studio.ROOMS)),self.work))
        self.fx.api('/api/model-butce',{'work':self.work,'micros':100000000})

    def act(self,action,**values):
        return self.fx.api('/api/bolum-hazirlik-islem',{'work':self.work,'action':action,'request_id':identity(),**values})

    def start(self,roles=None):
        shown=self.act('preview',roles=roles or ['editorial','social','promotion','analysis','technical','audio'],
            model='gemini-3.8-flash',include_episode_text=True)
        body={'work':self.work,'action':'start','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True}
        started=self.fx.api('/api/bolum-hazirlik-islem',body)
        self.assertEqual(started,self.fx.api('/api/bolum-hazirlik-islem',body))
        return started,shown

    def model(self,*args):
        self.calls.append(args)
        prompt=args[1]
        if 'required_episode_outputs' not in prompt:return 'Ölçüm taslağı: gerçek sonuç yok. Gönderi kimliği doğrulanınca 1/3/7 gün verisini dil ve platforma göre topla; veri eksikse açıkça belirt. Öneri: erişim ile tamamlanma oranını birlikte değerlendir.'
        payload=json.loads(prompt[prompt.rfind('\n{')+1:]);ops=[]
        for slot,version in payload['required_episode_outputs']['slots'].items():
            kind,tag,platform=slot.split(':');values={'kind':kind,'language':tag,'platform':platform,'version':version}
            if kind=='metadata':values.update(title='Eşik' if tag=='tr' else 'Threshold',description='Sentetik bölüm açıklaması.')
            elif kind=='subtitle':values['srt_text']='1\n00:00:00,000 --> 00:00:01,800\nEşikte bir ses.\n' if tag=='tr' else '1\n00:00:00,000 --> 00:00:01,800\nA voice at the threshold.\n'
            else:values['body']='Yalnız sentetik hazırlık taslağı; platform yayını veya reklam yetkisi değildir.'
            ops.append({'tool':'episode_draft','args':values})
        return json.dumps({'operations':ops,'reason':'Seçilen slotların dosyalı taslaklarını insan incelemesine hazırlıyorum.'})

    def settle(self,key):
        for _ in range(70):
            with atolye.database() as db:state=workflow.status(db,atolye.asset_root(),key)
            if state['ready_for_review']:return state
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
            if result['kind']=='blocked':self.fail(result)
        self.fail('Preparation did not settle: '+str(state))

    def test_parallel_room_jobs_real_language_files_and_one_batch_review(self):
        araclar.gerek('ffmpeg')
        run,shown=self.start();self.assertEqual(len(run['tasks']),9)
        self.assertGreater(shown['maximum_micros'],0)
        before=self.episode.state();self.assertEqual(before['artifacts'],[])
        result=self.settle(run['id']);self.assertEqual(len(self.calls),7)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],9)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM delivery_reviews').fetchone()[0],0)
        self.assertFalse(self.episode.state()['ready'])
        review=self.act('review_preview',workflow=run['id'])
        self.assertEqual(len(review['artifacts']),8)
        accepted=self.act('accept',workflow=run['id'],approval=review['approval'],confirmed=True,
            reviewer='Sentetik insan kabulü',note='Listelenen sentetik dosya, metin ve zamanlamalar birlikte incelendi.')
        self.assertFalse(accepted['ready_for_review']);self.assertTrue(self.episode.state()['ready'])
        # Existing worker verifies actual accepted deliveries, and records normal chain receipts.
        for _ in range(30):runtime.cycle(atolye.database,atolye.asset_root())
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM personal_runs WHERE state='completed'").fetchone()[0],9)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            # M17-c3: toplu kabulde yerel dil paketi bir kez kendiliğinden sabitlenir (yayın yok).
            self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_packages').fetchone()[0],1)
        self.assertEqual(len(self.calls),7)

    def test_source_change_before_queued_call_and_duplicate_scope_blocked(self):
        run,shown=self.start(['editorial'])
        self.fx.rejected('/api/bolum-hazirlik-islem',{'work':self.work,'action':'start','request_id':identity(),
            'preview':self.act('preview',roles=['editorial'],model='gemini-3.8-flash',include_episode_text=True)['id'],
            'approval':'fake','confirmed':True})
        (atolye.asset_root()/self.episode.transcript).write_text('changed')
        result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:self.fail('Stale source called model'))
        self.assertEqual(result['kind'],'blocked')
        self.assertIn('gerçek dosyası değişti',result['reason'])

    def test_scope_rejects_missing_extra_or_duplicate_model_operations(self):
        run,_=self.start(['social'])
        result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:json.dumps({'operations':[{'tool':'inventory','args':{}}],'reason':'Yetki dışı öneri.'}))
        self.assertEqual(result['kind'],'blocked')
        self.assertIn('kapsamının dışında',result['reason'])
        self.assertEqual(self.episode.state()['artifacts'],[])

    def test_changed_output_rejects_old_batch_and_never_partly_accepts(self):
        run,_=self.start(['editorial']);self.settle(run['id'])
        preview=self.act('review_preview',workflow=run['id'])
        item=self.episode.state()['artifacts'][0]
        self.episode.save(item['content']['kind'],item['content']['language'],version=item['version'],
            **({'title':'Değişen başlık','description':'Yeni sürüm.'} if item['content']['kind']=='metadata' else {'asset':self.episode.caption}))
        self.fx.rejected('/api/bolum-hazirlik-islem',{'work':self.work,'action':'accept','request_id':identity(),'workflow':run['id'],
            'approval':preview['approval'],'confirmed':True,'reviewer':'İnsan','note':'Eski önizleme kabul edilmemeli.'})
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM delivery_reviews').fetchone()[0],0)

    def test_preview_does_not_run_and_requires_explicit_original_text_authority(self):
        self.fx.rejected('/api/bolum-hazirlik-islem',{'work':self.work,'action':'preview','request_id':identity(),
            'roles':['editorial'],'model':'gemini-3.8-flash','include_episode_text':False})
        shown=self.act('preview',roles=['social','technical'],model='gemini-3.8-flash',include_episode_text=False)
        self.assertNotIn('Özgün metin değişmeyecek.',json.dumps(shown,ensure_ascii=False))
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM personal_runs').fetchone()[0],0)

    def test_cancelled_room_work_cannot_be_accepted_and_no_new_model_call(self):
        run,_=self.start(['social']);self.act('cancel',workflow=run['id'])
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:self.fail('Cancelled call'))['kind'],'idle')
        self.fx.rejected('/api/bolum-hazirlik-islem',{'work':self.work,'action':'review_preview','request_id':identity(),'workflow':run['id']})

    def test_expired_production_and_later_tariff_do_not_invalidate_already_delivered_human_review(self):
        run,_=self.start(['editorial']);self.settle(run['id']);calls=len(self.calls)
        with atolye.database() as db:
            db.execute("UPDATE autonomous_goals SET state='expired',deadline='2000-01-01' WHERE id IN (SELECT run FROM episode_workflow_runs WHERE workflow=?)",(run['id'],))
            db.execute("UPDATE personal_runs SET state='expired' WHERE id IN (SELECT run FROM episode_workflow_runs WHERE workflow=?)",(run['id'],))
        # Historical spend is already recorded. No new model permission is acquired.
        with patch('model_usage.rate_fingerprint',return_value='new-rate-after-production'):
            shown=self.act('review_preview',workflow=run['id'])
            accepted=self.act('accept',workflow=run['id'],approval=shown['approval'],confirmed=True,
                reviewer='Sentetik insan kabulü',note='Süresi bitmiş üretimin değişmeyen dosyaları sonradan incelendi.')
        self.assertFalse(accepted['ready_for_review']);self.assertTrue(self.episode.state()['ready'])
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=lambda *args:self.fail('Review renewed model authority'))['kind'],'idle')
        self.assertEqual(len(self.calls),calls)
        with atolye.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM company_jobs WHERE state='Onaylandı'").fetchone()[0],2)

    def test_batch_acceptance_is_one_atomic_readable_decision(self):
        import episode_package
        run,_=self.start(['editorial','social']);self.settle(run['id'])
        shown=self.act('review_preview',workflow=run['id']);middle=threading.Event();release=threading.Event();calls=[]
        original=episode_package.review
        def pause(db,data,root):
            result=original(db,data,root);calls.append(data['artifact'])
            if len(calls)==4:
                middle.set()
                if not release.wait(4):raise ValueError('Sentetik eşzamanlı okuma süresi aşıldı.')
            return result
        with patch.object(episode_package,'review',side_effect=pause),ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(self.act,'accept',workflow=run['id'],approval=shown['approval'],confirmed=True,
                reviewer='Sentetik insan',note='Bütün örnekler birlikte incelendi.')
            try:
                self.assertTrue(middle.wait(3))
                state=self.episode.state()
                self.assertFalse(state['ready'])
                self.assertTrue(all(row['state']=='review_required' for row in state['artifacts']),[(row['slot'],row['state']) for row in state['artifacts']])
            finally:release.set()
            accepted=future.result(4)
        self.assertEqual(len(accepted['artifacts']),6)
        self.assertTrue(all(row['state']=='approved' for row in self.episode.state()['artifacts']))

    def test_failure_at_last_artifact_rolls_back_all_delivery_and_language_reviews(self):
        import episode_package
        run,_=self.start(['editorial','social']);self.settle(run['id']);shown=self.act('review_preview',workflow=run['id'])
        original=episode_package.review;calls=[]
        def fail_last(db,data,root):
            calls.append(data['artifact'])
            if len(calls)==6:raise ValueError('Sentetik son inceleme hatası.')
            return original(db,data,root)
        with patch.object(episode_package,'review',side_effect=fail_last):
            self.fx.rejected('/api/bolum-hazirlik-islem',{'work':self.work,'action':'accept','request_id':identity(),'workflow':run['id'],
                'approval':shown['approval'],'confirmed':True,'reviewer':'Sentetik insan','note':'Son karar hata verirse bütün karar geri alınmalı.'})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM delivery_reviews').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_artifact_reviews').fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM company_jobs WHERE state!='Onay bekliyor'").fetchone()[0],0)
