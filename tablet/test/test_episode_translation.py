"""Real UTF-8/SRT files and existing workers; model transport only is synthetic."""
import json
import unittest
import threading
from unittest.mock import patch
from zipfile import ZipFile
from urllib.error import HTTPError

import atolye
import episode_package as episodes
import episode_translation as translation
import kurgu_subtitles
import personal_runtime as runtime
import project_center
import test_episode_package as fixtures
import test_workflow_operations as http_fixture
from test_gel022 import identity,wav


class EpisodeTranslationTests(unittest.TestCase):
    def setUp(self):
        self.ep=fixtures.EpisodePackageTests();self.ep.setUp();self.addCleanup(self.ep.doCleanups)
        self.fx=self.ep.fx;self.work=self.ep.work;self.calls=[]
        with atolye.database() as db:db.execute('UPDATE works SET rooms=? WHERE id=?',(json.dumps(list(atolye.studio.ROOMS)),self.work))
        self.fx.api('/api/model-butce',{'work':self.work,'micros':100000000})
        cues=[{'start_ms':i*10,'end_ms':i*10+9,'text':'Eşik için sentetik bir satır.\nKaynak anlamı korunacak.'} for i in range(800)]
        self.source=kurgu_subtitles.serialize(cues)
        self.assertGreater(len(self.source),64*1024)
        master=self.fx.asset('long.wav',wav(10));timing=self.fx.asset('long-source.srt',self.source)
        transcript=self.fx.asset('long-source.txt',('\n\n'.join(['Eşik üzerine özgün bir paragraf; anlamı ve şiirsel tonu korunmalı.']*1100)).encode())
        self.ep.act('plan',**{**self.ep.plan_data,'version':1,'sources':{'master':master,'timing':timing,'transcript':transcript}})

    def act(self,action,**values):return self.fx.api('/api/bolum-ceviri-islem',{'work':self.work,'action':action,'request_id':identity(),**values})

    def shown(self,role='timing'):
        return self.act('preview',role=role,language='en',share_source=True,model='gemini-3.8-flash')

    def start(self,role='timing'):
        shown=self.shown(role)
        run=self.act('start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        return run,shown

    def state(self,key):
        with atolye.database() as db:return translation.status(db,self.work,key)

    def model(self,*args):
        self.calls.append(args)
        payload=json.loads(args[1][args[1].rfind('\n{')+1:]);part=payload['translation_part']
        self.assertLessEqual(sum(len(row['text'].encode()) for row in part['units']),translation.MAX_TEXT_BYTES)
        self.assertNotIn('source_texts',payload)
        self.assertEqual(payload['source_language'],'tr');self.assertIn('brand_tone',payload);self.assertIn('methods',payload)
        timing='A quieter line at the Threshold.\nThe meaning will be preserved.' if part['feedback'] else 'A synthetic line at the Threshold.\nThe meaning will be preserved.'
        return json.dumps({'texts':[timing if part['role']=='timing' else 'An original paragraph about the Threshold; its meaning and poetic tone are preserved.' for _ in part['units']]})

    def settle(self,key,model=None):
        for _ in range(100):
            state=self.state(key)
            if state['state']=='awaiting_review':return state
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=model or self.model)
            if result['kind']=='blocked':self.fail(result)
        self.fail('Çeviri teslim edilmedi: '+str(state))

    def test_long_srt_one_existing_job_all_times_preserved_and_no_automatic_acceptance(self):
        shown=self.shown()
        self.assertEqual(self.fx.api('/api/bolum-ceviri?work='+self.work)['items'],[])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],0)
        run=self.act('start',preview=shown['id'],approval=shown['approval'],confirmed=True)
        result=self.settle(run['id'])
        listed=self.fx.api('/api/bolum-ceviri?work='+self.work)['items'];self.assertEqual(listed[0]['id'],run['id'])
        self.assertNotIn('prompt_snapshot',json.dumps(result));self.assertLess(len(json.dumps(result)),25000)
        self.assertEqual(len(self.calls),shown['parts']);self.assertGreater(shown['maximum_micros'],0)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],1)
            artifact=episodes.artifact(db,result['artifact'],self.work)
            file=json.loads(artifact['content'])['file']
            from production_quality import check_srt
            original=check_srt(self.source,10000)['cues'];actual=check_srt((atolye.asset_root()/file['asset']).read_bytes(),10000)['cues']
            self.assertEqual([(r['start_ms'],r['end_ms']) for r in actual],[(r['start_ms'],r['end_ms']) for r in original])
            self.assertEqual(len(actual),800);self.assertIn('Threshold',actual[-1]['text'])
            self.assertFalse(db.execute('SELECT 1 FROM episode_artifact_reviews').fetchone())
            self.assertFalse(db.execute('SELECT 1 FROM publication').fetchone())
            self.assertEqual(db.execute('SELECT state FROM company_jobs').fetchone()[0],'Onay bekliyor')
            delivery=db.execute('SELECT job,version FROM company_deliveries').fetchone()
            bundle=project_center.verify_bundle(db,atolye.asset_root(),*delivery)
            zip_file=next(item for item in bundle['files'] if item['name'].endswith('.zip'))
            with ZipFile(atolye.asset_root()/zip_file['asset']) as archive:
                manifest=json.loads(archive.read('manifest.json'));self.assertEqual(len(manifest['parts']),shown['parts'])
                self.assertEqual(manifest['output']['asset'],file['asset'])
        self.assertEqual(self.fx.api('/api/bolum-ceviri-islem',{'work':self.work,'action':'start','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True})['id'],run['id'])
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)['kind'],'awaiting_review')
        self.assertEqual(len(self.calls),shown['parts'])

    def test_long_text_is_real_file_with_all_units_and_review_required(self):
        run,shown=self.start('transcript');result=self.settle(run['id'])
        with atolye.database() as db:
            artifact=episodes.artifact(db,result['artifact'],self.work);content=json.loads(artifact['content'])
            self.assertEqual(content['kind'],'translation')
            raw=(atolye.asset_root()/content['file']['asset']).read_bytes()
            self.assertGreater(len(raw),12000)
            self.assertEqual(raw.decode().count('An original paragraph'),sum(len(json.loads(args[1][args[1].rfind('\n{')+1:])['translation_part']['units']) for args in self.calls))
            self.assertTrue(episodes.freshness(db,atolye.asset_root(),artifact)['stale'] is False)

    def test_missing_units_or_glossary_or_added_times_block_without_paid_loop(self):
        run,_=self.start()
        def bad(*args):self.calls.append(args);return '{"texts":["Wrong count"]}'
        for _ in range(5):
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=bad)
            if result['kind']=='blocked':break
        self.assertEqual(result['kind'],'blocked');self.assertEqual(len(self.calls),1)
        self.assertEqual(runtime.cycle(atolye.database,atolye.asset_root(),model_call=bad)['kind'],'idle')
        self.assertEqual(len(self.calls),1)
        with atolye.database() as db:
            part=translation.part_context(db,atolye.asset_root(),self.work,{'role':'timing','language':'en','index':0})
            for value in ({'texts':['Missing proper name.']*len(part['units'])}, {'texts':['Threshold']*len(part['units']),'times':[]}):
                with self.assertRaises(ValueError):translation.validate_answer(part,json.dumps(value))
            phrased={**part,'glossary':[{'source':'EŞİK','target':'Threshold Song','language':'en'}]}
            self.assertEqual(len(translation.validate_answer(phrased,json.dumps({'texts':['Threshold\nSong']*len(part['units'])}))['texts']),len(part['units']))

    def test_changed_source_blocks_before_next_call_and_tampered_part_cannot_assemble(self):
        run,_=self.start()
        for _ in range(5):
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
            if result['kind']=='model_completed':break
        self.assertEqual(len(self.calls),1)
        state=self.state(run['id']);part=state['parts'][0]['outputs'][0]
        path=atolye.asset_root()/part['asset'];raw=path.read_bytes();path.write_bytes(raw.replace(b'Threshold',b'Alteredxx'))
        # Remaining model parts keep working; final assembly rejects the changed proof.
        last=None
        for _ in range(80):
            last=runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
            if last['kind']=='blocked':break
        self.assertEqual(last['kind'],'blocked');self.assertIn('dosyası değişti',last['reason'])
        with atolye.database() as db:self.assertFalse(db.execute('SELECT 1 FROM episode_artifacts').fetchone())

    def test_explicit_share_source_and_total_budget_are_required(self):
        self.assertIn('aktarımını',self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'preview','request_id':identity(),'role':'timing','language':'en','share_source':False,'model':'gemini-3.8-flash'}))
        self.fx.api('/api/model-butce',{'work':self.work,'micros':10000})
        with self.assertRaises(HTTPError):self.shown()

    def test_selected_revision_calls_one_part_and_keeps_other_paid_outputs_and_timing(self):
        run,shown=self.start();first=self.settle(run['id']);before=self.state(run['id']);calls=len(self.calls)
        untouched={part['index']:part['outputs'][0] for part in before['parts'] if part['index']!=0}
        review=self.act('revision_preview',run=run['id'],parts=[0],feedback='İlk parçada şiirsel tonu daha sakin tut; özel adı koru.')
        self.assertEqual(len(review['operations']),1);self.assertGreater(review['maximum_micros'],0)
        self.assertEqual(len(self.calls),calls)
        updated=self.act('revise',preview=review['request_id'],approval=review['approval'],confirmed=True)
        self.assertEqual(updated['parts'][0]['corrections'],1)
        second=self.settle(run['id']);self.assertEqual(len(self.calls),calls+1)
        self.assertNotEqual(first['artifact'],second['artifact'])
        for part in second['parts']:
            if part['index'] in untouched:self.assertEqual(part['outputs'][0],untouched[part['index']])
        self.assertEqual(self.act('revise',preview=review['request_id'],approval=review['approval'],confirmed=True)['id'],run['id'])
        self.assertEqual(len(self.calls),calls+1)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT MAX(version) FROM company_deliveries').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],1)
            self.assertFalse(db.execute('SELECT 1 FROM episode_artifact_reviews').fetchone())

    def test_two_corrections_limit_and_changed_revision_scope_cannot_replay(self):
        run,_=self.start();self.settle(run['id'])
        for _ in range(2):
            shown=self.act('revision_preview',run=run['id'],parts=[0],feedback='Yalnız ilk parçada sözcük seçimini iyileştir.')
            self.act('revise',preview=shown['request_id'],approval=shown['approval'],confirmed=True);self.settle(run['id'])
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'revision_preview','request_id':identity(),'run':run['id'],'parts':[0],'feedback':'Bir kez daha.'})
        self.assertIn('iki ek düzeltme',error)
        self.assertEqual(len(self.calls),len(self.state(run['id'])['parts'])+2)

    def test_failed_part_gets_fresh_one_call_but_completed_parts_are_not_recharged(self):
        run,_=self.start();first=True
        def bad_once(*args):
            nonlocal first
            if first:first=False;self.calls.append(args);return '{"texts":[]}'
            return self.model(*args)
        for _ in range(4):
            result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=bad_once)
            if result['kind']=='blocked':break
        self.assertEqual(len(self.calls),1)
        shown=self.act('revision_preview',run=run['id'],parts=[0],feedback='Eksik metinleri tamamla; her kaynak aralığına bir metin ver.')
        self.act('revise',preview=shown['request_id'],approval=shown['approval'],confirmed=True)
        result=self.settle(run['id'])
        self.assertEqual(len(self.calls),len(result['parts'])+1)
        self.assertEqual(result['parts'][0]['corrections'],1)

    def test_stale_preview_and_changed_sources_block_before_any_model_call(self):
        shown=self.shown()
        plan=self.ep.state()['plan']
        source=atolye.asset_root()/plan['sources']['timing']['asset'];raw=source.read_bytes();source.write_bytes(raw.replace('Eşik'.encode(),'Başka'.encode()))
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'start','request_id':identity(),'preview':shown['id'],'approval':shown['approval'],'confirmed':True})
        self.assertTrue('değişti' in error or 'boyutu' in error)
        self.assertEqual(self.calls,[])

    def test_poem_line_stanza_and_indentation_are_kept_by_server(self):
        text='  Eşik üzerinde bir satır.\n\n\tİkinci şiir satırı.\nSon satır.\n\n'
        asset=self.fx.asset('poem.txt',text.encode())
        plan=self.ep.state()['plan']
        self.ep.act('plan',**{**{key:value for key,value in plan.items() if key not in ('sources','version','duration_ms')},'version':plan['version'],
            'sources':{**{role:source['asset'] for role,source in plan['sources'].items()},'transcript':asset}})
        with atolye.database() as db:
            common,parts=translation.material(db,atolye.asset_root(),self.work,'transcript','en')
            units=[unit for part in parts for unit in part['units']]
            self.assertEqual(''.join(unit['prefix']+unit['text']+unit['suffix'] for unit in units),text)
        run,_=self.start('transcript');state=self.settle(run['id'])
        with atolye.database() as db:
            content=json.loads(episodes.artifact(db,state['artifact'],self.work)['content'])
            actual=(atolye.asset_root()/content['file']['asset']).read_text()
            self.assertTrue(actual.startswith('  An original'))
            self.assertIn('\n\n\tAn original',actual);self.assertTrue(actual.endswith('\n\n'))
            self.assertEqual(actual.count('\n'),text.count('\n'))

    def test_receipt_survives_disk_error_without_another_paid_call(self):
        run,shown=self.start()
        original=translation.save_part
        with patch.object(translation,'save_part',side_effect=OSError('Sentetik disk kesintisi')):
            for _ in range(4):
                result=runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
                if result['kind']=='blocked':break
        self.assertEqual(len(self.calls),1)
        with atolye.database() as db:runtime.retry(db,run['id'])
        self.settle(run['id']);self.assertEqual(len(self.calls),shown['parts'])

    def test_cancelled_run_and_cross_work_or_generic_revision_cannot_expand_scope(self):
        run,_=self.start()
        for _ in range(4):
            if runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)['kind']=='model_completed':break
        self.assertEqual(len(self.calls),1)
        other=self.fx.api('/api/eser',{'title':'Başka eser','kind':'Video','rooms':['Redaktör']})['id']
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':other,'action':'cancel','run':run['id'],'confirmed':True,'request_id':identity()})
        self.assertIn('Bu eserin',error)
        self.act('cancel',run=run['id'],confirmed=True)
        runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
        self.assertEqual(len(self.calls),1)
        with atolye.database() as db:
            with self.assertRaisesRegex(ValueError,'Parçalı çeviride'):runtime.revision_preview(db,{'id':run['id']},atolye.asset_root(),atolye.TOKEN)

    def test_revision_hmac_and_source_changes_block_new_calls(self):
        run,_=self.start();self.settle(run['id']);count=len(self.calls)
        shown=self.act('revision_preview',run=run['id'],parts=[0],feedback='Sözcük seçimini gözden geçir.')
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'revise','request_id':identity(),'preview':shown['request_id'],'approval':'0'*64,'confirmed':True})
        self.assertIn('açık karar',error)
        with atolye.database() as db:
            db.execute("UPDATE personal_run_previews SET created='2000-01-01T00:00:00+00:00' WHERE id=?",(shown['request_id'],))
        self.assertIn('yeniden',self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'revise','request_id':identity(),'preview':shown['request_id'],'approval':shown['approval'],'confirmed':True}))
        with atolye.database() as db:
            db.execute('UPDATE personal_run_previews SET created=? WHERE id=?',(atolye.studio.stamp(),shown['request_id']))
            source=episodes.plan(db,self.work)['sources']['timing']['asset']
        path=atolye.asset_root()/source;raw=path.read_bytes();path.write_bytes(raw.replace(b'sentetik',b'degisikl'))
        self.assertIn('değişti',self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'revise','request_id':identity(),'preview':shown['request_id'],'approval':shown['approval'],'confirmed':True}))
        self.assertEqual(len(self.calls),count)

    def test_one_explicit_human_decision_accepts_delivery_and_same_language_artifact(self):
        run,_=self.start();state=self.settle(run['id']);count=len(self.calls)
        shown=self.act('review_preview',run=run['id'])
        decision={'preview':shown['id'],'approval':shown['approval'],'reviewer':'Örnek insan incelemesi',
                  'note':'Yalnız sentetik dosyaların anlam, terim ve zamanlama yapısı incelendi.','reviewed':True}
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'accept','request_id':identity(),**{**decision,'reviewed':False}})
        self.assertIn('insan inceleme',error)
        accepted=self.act('accept',**decision);self.assertTrue(accepted['accepted'])
        self.assertTrue(self.act('accept',**decision)['accepted'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM company_jobs').fetchone()[0],'Onaylandı')
            self.assertEqual(db.execute('SELECT verdict FROM episode_artifact_reviews WHERE artifact=?',(state['artifact'],)).fetchone()[0],'approved')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_translation_acceptances').fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM job_chain_events WHERE kind='result'").fetchone()[0],3)
        runtime.cycle(atolye.database,atolye.asset_root(),model_call=self.model)
        self.assertEqual(len(self.calls),count)

    def test_last_review_failure_rolls_back_both_decisions_and_chain(self):
        run,_=self.start();self.settle(run['id'])
        shown=self.act('review_preview',run=run['id'])
        decision={'preview':shown['id'],'approval':shown['approval'],'reviewer':'Örnek insan incelemesi',
                  'note':'Sentetik dosyalar karşılaştırıldı.','reviewed':True}
        with patch.object(episodes,'review',side_effect=ValueError('Sentetik son inceleme hatası')):
            self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'accept','request_id':identity(),**decision})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM company_jobs').fetchone()[0],'Onay bekliyor')
            self.assertFalse(db.execute('SELECT 1 FROM delivery_reviews').fetchone())
            self.assertFalse(db.execute('SELECT 1 FROM episode_artifact_reviews').fetchone())
            self.assertFalse(db.execute("SELECT 1 FROM job_chain_events WHERE kind='result'").fetchone())
        self.assertTrue(self.act('accept',**decision)['accepted'])

    def test_combined_pending_work_is_counted_before_another_translation_scope(self):
        first=self.shown();second=self.shown('transcript')
        cap=max(first['maximum_micros'],second['maximum_micros'])+1000
        self.fx.api('/api/model-butce',{'work':self.work,'micros':cap})
        first=self.shown();self.act('start',preview=first['id'],approval=first['approval'],confirmed=True)
        self.assertIn('bekleyen işler',self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'preview','request_id':identity(),
            'role':'transcript','language':'en','share_source':True,'model':'gemini-3.8-flash'}))
        self.assertEqual(self.calls,[])

    def test_changed_target_slot_rejects_start_before_creating_any_run(self):
        shown=self.shown()
        self.ep.save('subtitle','en',asset=self.ep.caption)
        error=self.fx.rejected('/api/bolum-ceviri-islem',{'work':self.work,'action':'start','request_id':identity(),
            'preview':shown['id'],'approval':shown['approval'],'confirmed':True})
        self.assertIn('hedef dil çıktısı',error)
        with atolye.database() as db:self.assertFalse(db.execute('SELECT 1 FROM personal_runs').fetchone())
        self.assertEqual(self.calls,[])

    def test_paired_phone_binds_same_translation_and_rejects_stale_language_review(self):
        run,_=self.start();state=self.settle(run['id']);calls=len(self.calls)
        with atolye.database() as db:delivery=db.execute('SELECT job,version FROM company_deliveries').fetchone()
        job,version=delivery
        self.fx.api('/api/ekip-denetim',{'job':job,'version':version,'reviewer':'Bağımsız örnek denetçi','verdict':'Geçti','note':'Sentetik çeviri dosyası, sözlük ve zamanlar kontrol edildi.'})
        server=atolye.ThreadingHTTPServer(('127.0.0.1',0),atolye.PhoneHandler)
        thread=threading.Thread(target=lambda:server.serve_forever(poll_interval=.01),daemon=True);thread.start()
        self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(2)))
        address='http://127.0.0.1:'+str(server.server_port)
        with patch.object(atolye,'PHONE_LAN_URL',address+'/telefon'):
            code=self.fx.api('/api/telefon-eslestir',{'action':'pair'})['code']
        def phone(path,data=None):
            headers={'Authorization':'Bearer '+code}
            if data is not None:headers['Content-Type']='application/json'
            request=http_fixture.Request(address+path,json.dumps(data).encode() if data is not None else None,headers)
            with http_fixture.urlopen(request,timeout=5) as response:return json.load(response)
        detail=phone('/api/telefon-teslim?job='+job)
        self.assertEqual(detail['translation']['artifact'],state['artifact'])
        source=self.ep.state()['plan']['sources']['timing']['asset']
        self.assertTrue(any(file['asset']==source and file['label'].startswith('Kaynak') for file in detail['files']))
        body={'job':job,'version':version,'action':'approve','confirmed':True,'review':detail['review'],'request_id':identity()}
        self.ep.act('review',artifact=state['artifact'],verdict='approved',reviewer='Örnek dil incelemesi',note='Sentetik dil dosyası kontrol edildi.')
        with self.assertRaises(HTTPError):phone('/api/telefon-teslim-karar',body)
        detail=phone('/api/telefon-teslim?job='+job);body.update(review=detail['review'],request_id=identity())
        self.assertEqual(phone('/api/telefon-teslim-karar',body)['action'],'approve')
        self.assertTrue(phone('/api/telefon-teslim-karar',body)['replayed'])
        self.assertTrue(self.state(run['id'])['accepted']);self.assertEqual(len(self.calls),calls)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT state FROM company_jobs').fetchone()[0],'Onaylandı')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM episode_translation_acceptances').fetchone()[0],1)

    def test_awaiting_review_worker_loop_never_blocks_revision_preview(self):
        run,_=self.start();state=self.settle(run['id'])
        self.assertEqual(state['state'],'awaiting_review')
        stop=threading.Event();errors=[]
        def loop():
            while not stop.wait(0.015):
                try:runtime.cycle(atolye.database,atolye.asset_root(),worker='bg',model_call=self.model)
                except Exception as exc:errors.append(exc);return
        thread=threading.Thread(target=loop,daemon=True);thread.start()
        try:
            for i in range(15):
                quoted=self.act('revision_preview',run=run['id'],parts=[0],feedback='Düzeltme denemesi '+str(i))
                self.assertEqual(len(quoted['operations']),1)
        finally:stop.set();thread.join(2)
        self.assertEqual(errors,[])

