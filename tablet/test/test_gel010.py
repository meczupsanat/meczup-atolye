"""GEL-010: independent paid room model review only after exact owner preview approval."""
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import atolye
import test_workflow_operations as fixtures


class OptionalRoomReviewTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected

    def task(self,seq=1,**overrides):
        return {'title':'Eşik klip notu','brief':'Kurgu için kısa, somut öneri yaz.',
                'mode':'gemini','route':'agent','assigned_role':'Kurgu',
                'work':self.fx.work,'include_context':False,
                'room_review':True,'consent':True,
                'request_id':f'{seq:032x}',**overrides}

    def detail(self,id):
        return self.api('/api/ajan-gorevi?'+urlencode({'id':id}))

    def preview_submit(self, payload):
        review=self.api('/api/gorev-onizle',payload)
        return review,self.api('/api/gorev',{**payload,'context_approval':review['approval']})

    def test_explicit_review_requires_live_gemini_and_signed_preview(self):
        payload=self.task()
        with patch.object(atolye,'API_KEY','fake-key'):
            preview=self.api('/api/gorev-onizle',payload)
            self.assertEqual(preview['room_review_steps'],1)
            self.assertIn('Oda:Kurgu',preview['models'])
            self.reject('/api/gorev',payload)
            self.reject('/api/gorev',{**payload,'room_review':False,
                  'context_approval':preview['approval']})
            self.reject('/api/gorev',{**payload,'brief':'Değiştirilmiş görev',
                  'context_approval':preview['approval']})
            self.reject('/api/gorev',{**payload,'room_review':'true',
                  'context_approval':preview['approval']})
            self.reject('/api/gorev',{**payload,'mode':'demo'})
            result=self.api('/api/gorev',{**payload,'context_approval':preview['approval']})
            detail=self.detail(result['id'])
            self.assertEqual(detail['room_review_requested'],1)
            self.assertEqual(detail['models']['Oda:Kurgu'],atolye.MODELS['hafif'])

    def test_real_room_review_second_call_and_provenance_not_asset_claim(self):
        payload=self.task(seq=2)
        with patch.object(atolye,'API_KEY','fake-key'):
            _,created=self.preview_submit(payload)
            with atolye.database() as db:
                row=db.execute('SELECT * FROM tasks WHERE id=?',(created['id'],)).fetchone()
            def fake(model,prompt,work='',subject='',purpose=''):
                return 'Oda kontrolü: kaynak eksik; kullanıcı incelemeli.' if purpose.startswith('Oda denetimi') else 'Ajan taslağı: kamera planı öner.'
            with patch.object(atolye,'ask_gemini',side_effect=fake) as call:
                atolye.process(row)
                self.assertEqual(call.call_count,2)
                self.assertEqual(sum('Oda denetimi' in str(c) for c in call.call_args_list),1)
                # Idempotent resume must never charge a second paid room reviewer.
                atolye.process(row)
                self.assertEqual(call.call_count,2)
            details=self.detail(created['id'])
            self.assertEqual(len(details['room_ai_reviews']),1)
            r=details['room_ai_reviews'][0]
            self.assertEqual(r['room'],'Kurgu')
            self.assertEqual(r['review'],'Oda kontrolü: kaynak eksik; kullanıcı incelemeli.')
            self.assertIn('oda modeli değerlendirmeleri',details['result'].lower())
            self.assertEqual(details['state'],'Onay bekliyor')

    def test_opt_out_does_not_make_room_model_call(self):
        data=self.task(seq=3,room_review=False)
        with patch.object(atolye,'API_KEY','fake-key'):
            created=self.api('/api/gorev',data)
            with atolye.database() as db:
                row=db.execute('SELECT * FROM tasks WHERE id=?',(created['id'],)).fetchone()
            with patch.object(atolye,'ask_gemini',return_value='Öneri') as call:
                atolye.process(row)
                self.assertEqual(call.call_count,1)
            self.assertEqual(self.detail(created['id'])['room_ai_reviews'],[])

    def test_retry_inherits_review_without_repeat_model_charge(self):
        payload=self.task(seq=4)
        with patch.object(atolye,'API_KEY','fake-key'):
            _,made=self.preview_submit(payload)
            with atolye.database() as db:
                row=db.execute('SELECT * FROM tasks WHERE id=?',(made['id'],)).fetchone()
            with patch.object(atolye,'ask_gemini',return_value='Ayrı metin denetimi') as ask:
                atolye.process(row)
                self.assertEqual(ask.call_count,2)
                with atolye.database() as db:
                    db.execute("UPDATE tasks SET state='Hata' WHERE id=?",(made['id'],))
                new=self.api('/api/karar',{'id':made['id'],'action':'retry','consent':True})['id']
                with atolye.database() as db:
                    next_row=db.execute('SELECT * FROM tasks WHERE id=?',(new,)).fetchone()
                self.assertEqual(next_row['room_review_requested'],1)
                self.assertEqual(self.detail(new)['room_ai_reviews'][0]['inherited_from'],made['id'])
                atolye.process(next_row)
                self.assertEqual(ask.call_count,2)

    def test_ui_exposes_opt_in_and_real_cost(self):
        with urlopen(Request(self.fx.address+'/atolye.js'),timeout=5) as response:
            js=response.read().decode()
        # M3b-5: açık tercih artık Ayarlar → Sohbet ve görev'de (cihazda saklanır); varsayılan kapalı.
        self.assertIn("ownerPref('oda-degerlendirme')",js)
        self.assertIn("return localStorage.getItem('meczup-ayar-' + key) === '1'",js)
        with urlopen(Request(self.fx.address+'/'),timeout=5) as response:
            self.assertIn('id="setting-room-review"',response.read().decode())
        # M17: görev formu kalktı; tercih ekip işinden başlatılan ajan çalışmasına geçer, ücretliyse tek soru.
        with urlopen(Request(self.fx.address+'/calisma.js'),timeout=5) as response:
            studio=response.read().decode()
        self.assertIn("room_review:Boolean(window.geminiConnected && ownerPref('oda-degerlendirme'))",studio)
        self.assertIn('Ek ücretli oda Gemini denetimi de yapılacak.',studio)


if __name__=='__main__':
    unittest.main()
