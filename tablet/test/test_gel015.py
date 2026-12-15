"""GEL-015: owner-selectable, minimal Meczup plan status as signed chat context.

Real HTTP + SQLite exercises permissions, stale approvals, privacy and replay.
External Gemini is always a mock; no paid calls, publishing or media access.
"""
import json
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from unittest.mock import patch

import atolye
import test_workflow_operations as fixtures


class MeczupPlanChatStatusTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest(
            'test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected
        self.work=self.fx.work

    def make_plan(self, ident=1):
        plan={'request_id':f'{ident:032x}','work':self.work,
            'title':'Eşik · gerçek kayıtlar ve klip planı',
            'goal':'Müzisyen ve Kurgu teslimlerini ayrı insan denetimiyle yönet.',
            'stages':[
                {'room':'Müzisyen','agent':'Müzisyen','title':'Vokal ön kontrol',
                 'brief':'ÖZEL_AJAN_TALIMATI dış modele gönderilmemeli.',
                 'review_criteria':'İnsan gerçek ses kaydını dinlemeli.'},
                {'room':'Kurgu','agent':'Video Kurgucusu','title':'Klip sürekliliği',
                 'brief':'Görüntü ve ses için bir taslak çıkar.',
                 'review_criteria':'İnsan gerçek klibi ayrı incelemeli.'}
            ]}
        preview=self.api('/api/meczup-plan-onizle',plan)
        created=self.api('/api/meczup-plan-onay',
            {**plan,'approval':preview['approval'],'confirmed':True})
        return created['plan'],created['id']

    def chat(self,plan,idx=70,shared=False):
        return {'request_id':f'{idx:032x}','mode':'gemini','model':'gemini-test',
                'message':'Meczup, Eşik’in hangi aşaması hangi odayı bekliyor?',
                'include_shared':shared,'include_plan_status':True,
                'plan_work':self.work,'plan_id':plan}

    def preview(self,payload):
        with patch.object(atolye,'gemini_model',return_value='gemini-test'):
            return self.api('/api/meczup-sohbet-onizle',payload)

    def test_local_plan_picker_and_unapproved_plan_not_available(self):
        self.assertEqual(self.api('/api/meczup-sohbet-planlar')['items'],[])
        plan,job=self.make_plan()
        options=self.api('/api/meczup-sohbet-planlar')['items']
        self.assertEqual(len(options),1)
        self.assertEqual(options[0]['plan'],plan)
        self.assertEqual(options[0]['work'],self.work)
        self.assertEqual(options[0]['work_title'],'Eşik')
        self.assertNotIn('brief',str(options))
        with self.assertRaises(HTTPError) as cm:
            urlopen(Request(self.fx.address+'/api/meczup-sohbet-planlar'),timeout=5)
        self.assertEqual(cm.exception.code,401)

    def test_preview_minimizes_real_plan_no_private_deliveries_or_agent_briefs(self):
        plan,job=self.make_plan(2)
        self.api('/api/ekip-teslim',{
            'job':job,'version':0,'action':'deliver',
            'note':'MAHREM_TESLIM_NOTU yalnız yerel denetim kaydında kalmalı.'})
        payload=self.chat(plan,71,False)
        draft=self.preview(payload)
        self.assertIsNone(draft['shared_summary'])
        self.assertEqual(draft['plan_summary']['toplam'],2)
        self.assertIn('kullanıcının_seçtiği_onaylı_planın_güncel_kayıtları',draft['prompt'])
        self.assertIn('Onay bekliyor',draft['prompt'])
        self.assertIn('Müzisyen',draft['prompt'])
        for private in ('MAHREM_TESLIM_NOTU','ÖZEL_AJAN_TALIMATI',
                        'delivery_notes','sha256','source_asset',
                        'kullanıcı_onaylı_ilkeler','izinli_ortak_çalışma_bağlamı'):
            self.assertNotIn(private,draft['prompt'])
        # Preview is local; it never opens a new job, model call or publication.
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)

    def test_default_normal_chat_keeps_private_plan_outside_prompt(self):
        plan,job=self.make_plan(3)
        payload=self.chat(plan,72)
        no={**payload,'include_plan_status':False,'include_shared':False}
        preview=self.preview(no)
        self.assertIsNone(preview['plan_summary'])
        self.assertNotIn('kullanıcının_seçtiği_onaylı_planın_güncel_kayıtları',
                         preview['prompt'])
        self.assertNotIn('Eşik · gerçek kayıtlar ve klip planı',preview['prompt'])
        self.assertNotIn('ÖZEL_AJAN_TALIMATI',preview['prompt'])
        self.reject('/api/meczup-sohbet-onizle',
                    {**no,'include_plan_status':'yes'})

    def test_wrong_plan_and_cross_work_access_fail_closed(self):
        plan,job=self.make_plan(4)
        other=self.api('/api/eser',{'title':'Başka eser','kind':'Video',
                         'rooms':['Müzisyen','Kurgu']})['id']
        self.reject('/api/meczup-sohbet-onizle',
                    {**self.chat(plan,73),'plan_work':other})
        self.reject('/api/meczup-sohbet-onizle',
                    {**self.chat(plan,73),'plan_id':'0'*32})
        self.reject('/api/meczup-sohbet-onizle',
                    {**self.chat(plan,73),'plan_id':''})
        # Ordinary manual workflows cannot be impersonated as Meczup plans.
        manual=self.api('/api/ekip-akisi',{
            'work':self.work,'title':'Manuel odalar',
            'stages':[{
                'room':'Müzisyen','agent':'Müzisyen','title':'A',
                'brief':'Sadece insan görevi','review_criteria':'Kontrol'
            },{
                'room':'Kurgu','agent':'Video Kurgucusu','title':'B',
                'brief':'Sadece insan görevi','review_criteria':'Kontrol'
            }]})
        self.reject('/api/meczup-sohbet-onizle',
                    {**self.chat(plan,73),'plan_id':manual['plan']})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)

    def test_stale_signed_plan_status_requires_new_preview_no_fee(self):
        plan,job=self.make_plan(5)
        payload=self.chat(plan,74)
        before=self.preview(payload)
        # Real state changes from open to waiting for review.
        self.api('/api/ekip-teslim',{'job':job,'version':0,'action':'deliver',
                                     'note':'İlk teslim hazır.'})
        after=self.preview(payload)
        self.assertNotEqual(before['approval'],after['approval'])
        with patch.object(atolye,'API_KEY','mock-key'),patch.object(
                atolye,'gemini_model',return_value='gemini-test'),patch.object(
                atolye,'ask_gemini') as ask:
            self.reject('/api/meczup-sohbet',
                {**payload,'approval':before['approval'],'consent':True})
            ask.assert_not_called()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_conversation_requests').fetchone()[0],0)

    def test_explicit_paid_chat_replay_preserves_plan_scope_and_does_not_create_work(self):
        plan,job=self.make_plan(6)
        payload=self.chat(plan,75)
        approved=self.preview(payload)
        with patch.object(atolye,'API_KEY','mock-key'),patch.object(
                atolye,'gemini_model',return_value='gemini-test'),patch.object(
                atolye,'ask_gemini',return_value='İlk oda açık. Henüz teslim onayı yok.') as ask:
            request={**payload,'approval':approved['approval'],'consent':True}
            first=self.api('/api/meczup-sohbet',request)
            second=self.api('/api/meczup-sohbet',request)
            self.assertEqual(second['reply'],first['reply'])
            self.assertTrue(second['replayed'])
            ask.assert_called_once()
            prompt=ask.call_args.args[1]
            self.assertIn('kullanıcının_seçtiği_onaylı_planın_güncel_kayıtları',prompt)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
        different={**payload,'plan_id':'0'*32}
        self.reject('/api/meczup-sohbet',{**different,
                   'approval':approved['approval'],'consent':True})

    def test_static_user_interface_has_separate_consent_and_local_report(self):
        with urlopen(Request(self.fx.address+'/meczup-dialogue.js'),timeout=5) as res:
            js=res.read().decode()
        # M3-soru (1): elle plan ekranı kalktı; sohbet eski onaylı plan listesini yüklemez, plan durumu eklemez
        # (işin durumu sohbetteki canlı iş satırında, M2). Sunucu tarafı eski planlar için yukarıda sınanır.
        self.assertNotIn("'/api/meczup-sohbet-planlar'",js)
        self.assertNotIn("'/api/meczup-plan-rapor'",js)
        self.assertIn('include_plan_status:false',js)
        self.assertNotIn("api('/api/gorev'",js)
        self.assertNotIn('innerHTML',js)


if __name__=='__main__':
    unittest.main()
