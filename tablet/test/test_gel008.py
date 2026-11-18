"""GEL-008: real opt-in room supervisor call, signed consent, restart safety."""
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import atolye
import room_coordination
import test_workflow_operations as fixtures


class RealRoomReviewTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected
        self.work=self.api('/api/eser', {
            'title':'Tasarı sınama','kind':'Araştırma','rooms':['Tasarı']})['id']

    def data(self, number, route='meczup', mode='gemini', reviewed=True, role='', room=''):
        return {'request_id':f'{number:032x}', 'title':'Başlangıcı değerlendir',
            'brief':'Birkaç güvenli öneri hazırla.', 'work':self.work,
            'route':route, 'room':room, 'assigned_role':role, 'mode':mode,
            'room_review':reviewed, 'include_context':False, 'consent':True}

    def approved(self, data):
        with patch.object(atolye,'API_KEY','test-gemini'):
            preview=self.api('/api/gorev-onizle',data)
            result=self.api('/api/gorev',{**data,'context_approval':preview['approval']})
        with atolye.database() as db:
            record=db.execute('SELECT * FROM tasks WHERE id=?',(result['id'],)).fetchone()
        return preview,record

    def test_real_review_requires_signed_new_explicit_consent(self):
        data=self.data(201)
        with patch.object(atolye,'API_KEY','test-gemini'):
            preview=self.api('/api/gorev-onizle',data)
            self.assertEqual(set(preview['models']), {'Tasarı','Oda::Tasarı','Meczup'})
            self.assertTrue(preview['room_review'])
            self.reject('/api/gorev',data)
            self.reject('/api/gorev',{**data,'context_approval':preview['approval'],
                                      'room_review':False})
            self.reject('/api/gorev',{**data,'context_approval':preview['approval'],
                                      'consent':False})
            task=self.api('/api/gorev',{**data,'context_approval':preview['approval']})
        with atolye.database() as db:
            row=db.execute('SELECT room_review,route FROM tasks WHERE id=?',(task['id'],)).fetchone()
            self.assertEqual((row['room_review'],row['route']), (1,'meczup'))

    def test_real_room_model_replaces_log_only_handoff_when_opted_in(self):
        _,task=self.approved(self.data(202))
        calls=[]
        def answer(model,prompt,work='',subject='',purpose='Gemini'):
            calls.append((purpose,prompt))
            if purpose.startswith('Oda denetimi'):
                self.assertIn('DENETLENECEK AJAN CEVABI',prompt)
                return 'Oda: İspat eksik, ajana düzeltme öner.'
            return 'Meczup raporu' if purpose=='Meczup' else 'Ajanın önerisi.'
        with patch.object(atolye,'API_KEY','test-gemini'),             patch.object(atolye,'ask_gemini',side_effect=answer):
            atolye.process(task)
        self.assertEqual([purpose for purpose,_ in calls],
                         ['Tasarı','Oda denetimi · Tasarı','Meczup'])
        overview=self.api('/api/ajan-gorevi?'+urlencode({'id':task['id']}))
        # The mocked Meczup returns a fixed phrase, but it must RECEIVE the
        # actual room report and the local handoff log must preserve it.
        self.assertIn('Oda: İspat eksik',calls[-1][1])
        self.assertTrue(any('Oda: İspat eksik' in event['message']
                            for event in overview['events']))
        pairs=[(event['sender'],event['recipient']) for event in overview['events']]
        self.assertIn(('Proje Yürütücüsü','Tasarı'),pairs)
        self.assertIn(('Tasarı','Proje Yürütücüsü'),pairs)
        self.assertIn(('Tasarı','Meczup'),pairs)
        self.assertEqual(pairs[-1], ('Meczup','Sen'))
        with atolye.database() as db:
            row=room_coordination.review(db,task['id'],0)
        self.assertEqual(row['state'],'Tamamlandı')

    def test_direct_room_uses_real_review_but_skips_meczup_model(self):
        _,task=self.approved(self.data(203,route='room',room='Tasarı'))
        purposes=[]
        def answer(model,prompt,work='',subject='',purpose='Gemini'):
            purposes.append(purpose)
            return purpose + ': yeterli açıklama.'
        with patch.object(atolye,'API_KEY','test-gemini'),             patch.object(atolye,'ask_gemini',side_effect=answer):
            atolye.process(task)
        self.assertEqual(purposes, ['Tasarı','Oda denetimi · Tasarı'])
        overview=self.api('/api/ajan-gorevi?'+urlencode({'id':task['id']}))
        pairs=[(event['sender'],event['recipient']) for event in overview['events']]
        self.assertNotIn(('Meczup','Tasarı'),pairs)
        self.assertEqual(pairs[-1],('Tasarı','Sen'))

    def test_direct_agent_and_demo_review_are_rejected(self):
        with patch.object(atolye,'API_KEY','test-gemini'):
            self.reject('/api/gorev-onizle',
                        self.data(204,route='agent',role='Tasarı'))
            self.reject('/api/gorev',self.data(205,route='agent',role='Tasarı'))
            self.reject('/api/gorev',self.data(206,mode='demo'))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM task_room_reviews').fetchone()[0],0)

    def test_uncertain_paid_review_is_never_silently_replayed(self):
        _,task=self.approved(self.data(207))
        calls=[]
        def answer(model,prompt,work='',subject='',purpose='Gemini'):
            calls.append(purpose)
            if purpose.startswith('Oda denetimi'):
                raise RuntimeError('Oda sağlayıcısı yanıtı belirsiz')
            return 'Ajan tamamlandı'
        with patch.object(atolye,'API_KEY','test-gemini'),             patch.object(atolye,'ask_gemini',side_effect=answer):
            with self.assertRaises(RuntimeError):
                atolye.process(task)
            with self.assertRaises(RuntimeError):
                atolye.process(task)
        self.assertEqual(calls,['Tasarı','Oda denetimi · Tasarı'])
        with atolye.database() as db:
            self.assertEqual(room_coordination.review(db,task['id'],0)['state'],'Belirsiz')

    def test_finished_review_survives_retry_without_new_room_charge(self):
        _,task=self.approved(self.data(208))
        purposes=[]
        def first(model,prompt,work='',subject='',purpose='Gemini'):
            purposes.append(purpose)
            if purpose=='Meczup':
                raise RuntimeError('Koordinatör çağrısı yanıtlanmadı')
            return purpose + ' yanıt'
        with patch.object(atolye,'API_KEY','test-gemini'),             patch.object(atolye,'ask_gemini',side_effect=first):
            with self.assertRaises(RuntimeError):
                atolye.process(task)
        self.assertEqual(purposes,['Tasarı','Oda denetimi · Tasarı','Meczup'])
        with atolye.database() as db:
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?",(task['id'],))
        with patch.object(atolye,'API_KEY','test-gemini'):
            self.reject('/api/karar',{'id':task['id'],'action':'retry','consent':True})
            restarted=self.api('/api/karar',{'id':task['id'],'action':'retry',
                                               'consent':True,'room_review_consent':True})['id']
        with atolye.database() as db:
            new_task=db.execute('SELECT * FROM tasks WHERE id=?',(restarted,)).fetchone()
            self.assertEqual(new_task['room_review'],1)
            self.assertEqual(room_coordination.review(db,restarted,0)['state'],'Tamamlandı')
        again=[]
        with patch.object(atolye,'API_KEY','test-gemini'),             patch.object(atolye,'ask_gemini',side_effect=lambda model,prompt,work='',subject='',purpose='Gemini':
                          (again.append(purpose) or 'Tamamlandı')):
            atolye.process(new_task)
        self.assertEqual(again,['Meczup'])

    def test_existing_tasks_default_to_no_extra_paid_room_review(self):
        payload={**self.data(209,mode='demo',reviewed=False)}
        result=self.api('/api/gorev',payload)
        with atolye.database() as db:
            task=db.execute('SELECT * FROM tasks WHERE id=?',(result['id'],)).fetchone()
            self.assertEqual(task['room_review'],0)
        atolye.process(task)
        with atolye.database() as db:
            self.assertIsNone(room_coordination.review(db,task['id'],0))


if __name__=='__main__':
    unittest.main()
