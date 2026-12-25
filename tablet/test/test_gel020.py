"""End-to-end integration over HTTP with sample media and a fake provider."""
import hashlib
import unittest
import uuid
from unittest.mock import patch

import atolye
import test_gel011 as fixtures
from test_esik_acceptance import video
from kurgu01_sample import sample_wave

budgeted_gemini = atolye.ask_gemini

class IntegratedProductionTest(unittest.TestCase):
    def setUp(self):
        self.plan = fixtures.MultiRoomPlanTest()
        self.plan.setUp()
        self.addCleanup(self.plan.doCleanups)
        self.api = self.plan.api
        self.reject = self.plan.reject
        self.work = self.plan.fx.work

    def goal(self, action, **fields):
        return self.api('/api/otonom-hedef', {'action': action, 'work': self.work, **fields})

    def compile_plan(self):
        parts = []
        for text in ['Onaylı örnek sesi seç.', 'Kurgu için 3–15 saniyeyi incele.']:
            self.api('/api/meczup-sohbet', {'mode': 'local', 'message': text,
                                           'request_id': uuid.uuid4().hex})
            turns = self.api('/api/meczup-sohbet')['turns']
            turn = next(turn for turn in turns if turn['message'] == text)
            parts.append({'turn': turn['id'], 'side': 'message', 'text': text})
        self.assertEqual(self.plan.status(), (0, 0, 0, 0))
        payload = {'work': self.work, 'parts': parts, 'expected_version': 0}
        self.reject('/api/meczup-talimat-derle', {**payload, 'parts': [{**parts[0], 'text': 'Uydurma kayıt'}]})
        compiled = self.api('/api/meczup-talimat-derle', payload)
        self.assertEqual(compiled, self.api('/api/meczup-talimat-derle', payload))
        self.assertEqual(self.api('/api/talimat-parcalari?work='+self.work+'&conversation=meczup')['parts'],
                         compiled['parts'])
        data = {**self.plan.draft(), 'goal': compiled['brief'], 'selection_version': compiled['version']}
        return data, payload

    def attach(self):
        data, payload = self.compile_plan()
        stale = self.api('/api/meczup-plan-onizle', data)
        updated = self.api('/api/meczup-talimat-derle', {**payload, 'expected_version': 1,
                           'parts': list(reversed(payload['parts']))})
        self.reject('/api/meczup-plan-onay', {**data, 'approval': stale['approval'], 'confirmed': True})
        data.update(selection_version=updated['version'], goal=updated['brief'])
        preview, approved = self.plan.approve(data)
        self.assertEqual(preview['instruction_source']['parts'], updated['parts'])
        self.api('/api/meczup-talimat-derle', {**payload, 'expected_version': 2})
        self.assertTrue(self.api('/api/meczup-plan-onay', {**data, 'approval': preview['approval'],
                                                         'confirmed': True})['replayed'])
        fields = {'plan': approved['plan'], 'confirm': True, 'duration_seconds': 3600}
        goal = self.goal('attach_plan', **fields)
        self.assertEqual(self.goal('attach_plan', **fields)['id'], goal['id'])
        self.assertEqual(self.plan.status(), (1, 1, 1, 0))
        return approved, goal['id']

    def review(self, job, version, **fields):
        self.api('/api/ekip-denetim', {'job': job, 'version': version, 'reviewer': 'Bağımsız inceleyen',
                                      'verdict': 'Geçti', 'note': 'Örnek dosya kontrol edildi.'})
        self.api('/api/ekip-teslim', {'job': job, 'version': version, 'action': 'approve', **fields})

    def test_compiled_plan_to_local_media_and_exact_delivery_file(self):
        approved, goal = self.attach()
        audio = sample_wave()
        asset = self.plan.fx.asset('izinli.wav', audio)
        self.api('/api/ekip-teslim', {'job': approved['id'], 'version': 0,
             'action': 'deliver', 'asset': asset, 'note': 'İzinli ses seçimi.'})
        self.review(approved['id'], 1, source_clip={'job': approved['id'], 'version': 1, 'asset': asset,
                    'digest': hashlib.sha256(audio).hexdigest(), 'start_ms': 3000,'end_ms': 15000})
        status = self.goal('sync_plan', id=goal)
        self.assertEqual(status['completed_steps'], 1)
        second = status['steps'][1]['job']
        self.assertEqual(self.plan.status(), (2, 1, 1, 0))
        result = self.api('/api/ajan-kurgu01', {'work': self.work, 'source_job': approved['id'],
             'source_version': 1, 'start_ms': 3000, 'end_ms': 15000,
             'brief': 'Eşik için örnek sahne planı.', 'request_id': uuid.uuid4().hex})
        report = result['report']
        self.assertEqual(report['measurement']['frames_read'], 192000)
        video_bytes = video(1)
        video_id = self.plan.fx.asset('izinli-kurgu.mp4', video_bytes)
        clip = self.plan.fx.details(second)['source_clip']
        self.api('/api/ekip-teslim', {'job': second,'version':0,'action':'deliver','asset':video_id,
                 'note':'İzinli örnek video, kaynak 03–15 sn.','source_clip':clip,'confirmed_source_clip':True})
        self.assertEqual(self.goal('sync_plan', id=goal)['completed_steps'], 1)
        self.review(second, 1)
        self.assertEqual(self.goal('sync_plan', id=goal)['completed_steps'], 2)
        self.goal('complete', id=goal, evidence=['İzinli WAV teslimi v1', 'İzinli video teslimi v1'])
        self.assertEqual(self.plan.fx.details(second)['versions'][0]['digest'], hashlib.sha256(video_bytes).hexdigest())
        chain = self.plan.fx.details(second)['chain']
        self.assertEqual([(row['sender'], row['recipient']) for row in chain],
                         [('Kullanıcı','Meczup'),('Meczup','Kurgu'),('Kurgu','Video Kurgucusu'),
                          ('Video Kurgucusu','Kurgu'),('Kurgu','Meczup'),('Meczup','Kullanıcı')])
        self.assertEqual([row['version'] for row in chain[-3:]], [1,1,1])
        result = self.api('/api/meczup-plan-rapor?work='+self.work+'&plan='+approved['plan'])
        self.assertEqual(result['completed'], 2)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0], 0)

    def test_local_reviewed_draft_creates_a_single_downloadable_delivery(self):
        approved, goal = self.attach()
        first = approved['id']
        content = 'Örnek sahne planı\n03–06: Açılış\n06–15: Geçiş ve kapanış'
        draft_fields = {'id': goal,'position': 0,'content': content,'request_id': uuid.uuid4().hex}
        draft = self.goal('save_local_draft', **draft_fields)
        self.assertEqual(draft, self.goal('save_local_draft', **draft_fields))
        self.goal('review_draft', id=goal, position=0, version=draft['version'], min_chars=30)
        preview = self.goal('preview_draft_delivery', id=goal, position=0, version=draft['version'])
        submit = {'id': goal,'position': 0,'version': draft['version'],'confirm':True,
                  'request_id':uuid.uuid4().hex,'sha256':preview['sha256'],'company_version':preview['company_version']}
        self.reject('/api/otonom-hedef', {**submit,'action':'submit_draft_delivery','work':self.work,'sha256':'0'*64})
        delivery = self.goal('submit_draft_delivery', **submit)
        self.assertEqual(delivery, self.goal('submit_draft_delivery', **submit))
        job = self.plan.fx.details(first)
        self.assertEqual(job['state'], 'Onay bekliyor')
        version = job['versions'][0]
        self.assertEqual((atolye.asset_root()/version['asset']).read_text(), content)
        self.assertEqual(version['digest'], draft['sha256'])
        self.assertEqual(self.goal('sync_plan', id=goal)['completed_steps'], 0)
        self.review(first, 1)
        self.assertEqual(self.goal('sync_plan', id=goal)['completed_steps'], 1)

    def test_signed_gemini_preview_rejects_changed_brief_and_replays_one_call(self):
        approved, goal = self.attach()
        key, model = next((alias, model) for alias, model in atolye.MODELS.items()
                          if model in atolye.model_usage.RATES)
        payload = {'work':self.work,'id':goal,'position':0,'model':key,'request_id':uuid.uuid4().hex}
        with patch.object(atolye, 'API_KEY', 'fake'), patch.object(atolye, 'ask_gemini', budgeted_gemini), \
             patch.object(atolye, 'gemini_request') as provider:
            # L20 (soru 7): eser sınırı şart değil, aylık bütçe yeter; kayıtlı eski sınır sıfırsa çağrı yine olmaz.
            with atolye.database() as db:
                atolye.model_usage.save_budget(db, {'work':self.work, 'micros':0})
            self.reject('/api/otonom-hedef', {**payload,'action':'preview_model_draft'})
            with atolye.database() as db:
                atolye.model_usage.save_budget(db, {'work':self.work, 'micros':100000})
            first = self.goal('preview_model_draft', **{k:v for k,v in payload.items() if k!='work'})
            with atolye.database() as db:
                db.execute('UPDATE company_jobs SET brief=? WHERE id=?', ('Değişen özel brif.',approved['id']))
            self.reject('/api/otonom-hedef', {**payload,'action':'run_model_draft','approval': first['approval'],'confirm':True})
            provider.assert_not_called()
            payload['request_id'] = uuid.uuid4().hex
            preview = self.api('/api/otonom-hedef', {**payload,'action':'preview_model_draft'})
            self.assertIn('Değişen özel brif.', preview['prompt'])
            # L5 (Ö16, Ö46): ücretsiz anahtarla ayrı token sayımı yok, çağrı 0 $.
            provider.side_effect = [{'candidates':[{'content':{'parts':[{'text':'Deneme uzman çıktısı'}]}}],
                                    'usageMetadata':{'promptTokenCount':100,'candidatesTokenCount':10}}]
            request = {**payload,'action':'run_model_draft','approval':preview['approval'],'confirm':True}
            result = self.api('/api/otonom-hedef', request)
            self.assertEqual(result['kind'], 'draft_reviewed')
            self.assertEqual(result, self.api('/api/otonom-hedef', request))
            self.assertEqual([call.args[1] for call in provider.call_args_list], ['generateContent'])

    def test_room_snippets_read_and_write_use_correct_http_handler(self):
        fields = {'work':self.work,'conversation':'Kurgu:Video Kurgucusu:','expected_version':0,
                  'parts':[{'id':'example','speaker':'Sen','text':'İzinli örnek.'}]}
        saved = self.api('/api/talimat-parcalari', fields)
        from urllib.parse import urlencode
        self.assertEqual(saved, self.api('/api/talimat-parcalari?'+urlencode(
                         {k:fields[k] for k in ('work','conversation')})))
        self.reject('/api/talimat-parcalari', fields)
