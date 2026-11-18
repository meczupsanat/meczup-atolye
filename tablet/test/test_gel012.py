"""GEL-012: model planning suggestions have separate paid and owner job-creation gates."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen

import atolye
import test_workflow_operations as fixtures


class GeminiPlanDraftTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected

    def payload(self, index=1):
        return {'work':self.fx.work,
                'goal':'Eşik için güfte ses kaydını seç, sonra klibin sürekliliğini planla.',
                'model':'hafif','request_id':f'{index:032x}'}

    def output(self, room='Kurgu', agent='Video Kurgucusu'):
        return json.dumps({'title':'Eşik müzikten klibe',
         'stages':[{'room':'Müzisyen','agent':'Müzisyen',
                    'title':'Vokal seçkisi', 'brief':'Kayıt sürümleri için karar notu çıkar.',
                    'review_criteria':'Gerçek ses kaydı insan tarafından incelenecek.'},
                   {'room':room,'agent':agent,'title':'Klip taslağı',
                    'brief':'Ses girişini kurgu planıyla ilişkilendir.',
                    'review_criteria':'Gerçek görüntü ve altyazı ayrı doğrulanacak.'}]},
         ensure_ascii=False)

    def preview(self,data):
        with patch.object(atolye,'API_KEY','fake'), patch.object(
                atolye,'gemini_model',return_value='gemini-3.5-flash-lite'):
            return self.api('/api/meczup-plan-ai-onizle',data)

    def invoke(self,data,answer=None):
        with patch.object(atolye,'API_KEY','fake'),patch.object(
                atolye,'gemini_model',return_value='gemini-3.5-flash-lite'),patch.object(
                atolye,'ask_gemini',return_value=answer if answer is not None else self.output()) as caller:
            result=self.api('/api/meczup-plan-ai-oner',data)
            return result,caller.call_count

    def counts(self):
        with atolye.database() as db:
            return (db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],
                    db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],
                    db.execute('SELECT COUNT(*) FROM meczup_approved_plans').fetchone()[0])

    def test_preview_only_goal_and_allowed_room_catalog_no_private_files(self):
        data=self.payload()
        preview=self.preview(data)
        self.assertEqual(self.counts(),(0,0,0))
        self.assertEqual(preview['model'],'gemini-3.5-flash-lite')
        self.assertIn('Müzisyen',preview['prompt'])
        self.assertIn('Kurgu',preview['prompt'])
        self.assertIn(data['goal'],preview['prompt'])
        self.assertNotIn('MECZUP_GEMINI_KEY',preview['prompt'])
        self.assertIn('ücretli Gemini',preview['cost'])

    def test_no_consent_or_invalid_signature_never_calls_model(self):
        data=self.payload(2)
        preview=self.preview(data)
        with patch.object(atolye,'API_KEY','fake'),patch.object(
                atolye,'gemini_model',return_value='gemini-3.5-flash-lite'),patch.object(
                atolye,'ask_gemini') as caller:
            self.reject('/api/meczup-plan-ai-oner',data)
            self.reject('/api/meczup-plan-ai-oner',
                        {**data,'consent':True,'approval':'0'*64})
            self.reject('/api/meczup-plan-ai-oner',
                        {**data,'goal':'Farklı hedef','consent':True,'approval':preview['approval']})
            caller.assert_not_called()
        self.assertEqual(self.counts(),(0,0,0))

    def test_paid_model_returns_editable_proposal_only_and_is_idempotent(self):
        data=self.payload(3)
        preview=self.preview(data)
        payload={**data,'consent':True,'approval':preview['approval']}
        result,called=self.invoke(payload)
        self.assertEqual(called,1)
        self.assertEqual([s['room'] for s in result['stages']],['Müzisyen','Kurgu'])
        self.assertEqual((result['created_task'],result['created_job']),(False,False))
        self.assertEqual(self.counts(),(0,0,0))
        replay,called_again=self.invoke(payload)
        self.assertEqual(called_again,0)
        self.assertEqual(result,replay)
        self.assertEqual(self.counts(),(0,0,0))
        with atolye.database() as db:
            row=db.execute('SELECT state FROM paid_requests WHERE id=?',(data['request_id'],)).fetchone()
            self.assertEqual(row['state'],'Tamamlandı')
        # New owner-signed action, not the model proposal, is the job gate.
        plan={'request_id':f'{33:032x}', 'work':data['work'],
              'title':result['title'],'goal':result['goal'],
              'stages':result['stages']}
        draft=self.api('/api/meczup-plan-onizle',plan)
        self.assertEqual(self.counts(),(0,0,0))
        self.api('/api/meczup-plan-onay',
                 {**plan,'approval':draft['approval'],'confirmed':True})
        self.assertEqual(self.counts(),(1,0,1))

    def test_invalid_provider_json_or_forbidden_room_marks_request_uncertain_not_rebilled(self):
        data=self.payload(4)
        preview=self.preview(data)
        payload={**data,'consent':True,'approval':preview['approval']}
        for index,output in enumerate(('not valid json', self.output(room='Tasarı',agent='Proje Yürütücüsü'))):
            distinct={**payload,'request_id':f'{index+40:032x}'}
            distinct['approval']=self.preview(distinct)['approval']
            with patch.object(atolye,'API_KEY','fake'),patch.object(
                    atolye,'gemini_model',return_value='gemini-3.5-flash-lite'),patch.object(
                    atolye,'ask_gemini',return_value=output) as call:
                with self.assertRaises(HTTPError):
                    self.api('/api/meczup-plan-ai-oner',distinct)
                call.assert_called_once()
                with self.assertRaises(HTTPError):
                    self.api('/api/meczup-plan-ai-oner',distinct)
                call.assert_called_once()
            with atolye.database() as db:
                state=db.execute('SELECT state FROM paid_requests WHERE id=?',
                                 (distinct['request_id'],)).fetchone()
                self.assertEqual(state['state'],'Belirsiz')
        self.assertEqual(self.counts(),(0,0,0))

    def test_renaming_room_permissions_invalidates_paid_preview(self):
        data=self.payload(5)
        preview=self.preview(data)
        self.api('/api/eser',{'id':self.fx.work,'title':'Eşik','kind':'Video',
                              'rooms':['Müzisyen','Redaktör']})
        with patch.object(atolye,'API_KEY','fake'),patch.object(
                atolye,'gemini_model',return_value='gemini-3.5-flash-lite'),patch.object(
                atolye,'ask_gemini') as call:
            self.reject('/api/meczup-plan-ai-oner',
               {**data,'approval':preview['approval'],'consent':True})
            call.assert_not_called()
        self.assertEqual(self.counts(),(0,0,0))

    def test_ui_requires_human_review_separate_from_model(self):
        with urlopen(Request(self.fx.address+'/meczup-plan.js'),timeout=5) as response:
            script=response.read().decode()
        self.assertIn('/api/meczup-plan-ai-onizle',script)
        self.assertIn('/api/meczup-plan-ai-oner',script)
        self.assertIn('consent:true',script)
        self.assertIn('rows.replaceChildren()',script)
        self.assertIn('/api/meczup-plan-onay',script)


if __name__=='__main__':
    unittest.main()
