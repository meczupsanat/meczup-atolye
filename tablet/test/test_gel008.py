"""GEL-008: traceable room receipts cannot masquerade as independent real-art reviews."""
import json
import unittest
from urllib.parse import urlencode

import atolye
import task_coordination
import test_workflow_operations as fixtures


class RoomReceiptTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api

    def task(self,route='meczup',number=1):
        payload={'title':'Eşik ön kontrolü','brief':'Klip girişini değerlendir.',
                 'mode':'demo','route':route,'include_context':False,
                 'request_id':f'{number:032x}'}
        if route=='agent':
            payload['assigned_role']='Kurgu'
        if route=='room':
            payload['room']='Kurgu'
        row_id=self.api('/api/gorev',payload)['id']
        with atolye.database() as db:
            return db.execute('SELECT * FROM tasks WHERE id=?',(row_id,)).fetchone()

    def details(self,task):
        return self.api('/api/ajan-gorevi?'+urlencode({'id':task['id']}))

    def test_central_task_records_room_receipts_without_claiming_real_asset(self):
        task=self.task()
        atolye.process(task)
        card=self.details(task)
        self.assertTrue(card['room_receipts'])
        self.assertEqual(len(card['room_receipts']),len(card['steps']))
        for receipt in card['room_receipts']:
            self.assertEqual(receipt['state'],'owner_review_required')
            self.assertEqual(receipt['route'],'meczup')
            self.assertTrue(any(item['key']=='owner' and not item['ok'] for item in receipt['checks']))
            self.assertTrue(any(item['key']=='real_asset' and not item['ok'] for item in receipt['checks']))
            self.assertTrue(any(item['key']=='demo' and not item['ok'] for item in receipt['checks']))
        self.assertIn('bağımsız eser denetimi DEĞİL',card['result'])

    def test_direct_agent_remains_direct_and_has_receipt(self):
        task=self.task('agent',2)
        atolye.process(task)
        receipt=self.details(task)['room_receipts'][0]
        self.assertEqual(receipt['route'],'agent')
        self.assertEqual(receipt['room'],'Kurgu')
        self.assertEqual(receipt['agent'],'Video Kurgucusu')
        self.assertEqual(self.details(task)['events'][-1]['recipient'],'Sen')

    def test_saved_receipt_replay_is_not_duplicated_or_silently_modified(self):
        task=self.task('room',3)
        atolye.process(task)
        first=self.details(task)['room_receipts']
        with atolye.database() as db:
            self.assertFalse(task_coordination.save(db,task,0,'Kurgu','Video Kurgucusu','room',
                                                    self.details(task)['steps'][0]['output']))
            with self.assertRaises(ValueError):
                task_coordination.save(db,task,0,'Kurgu','Video Kurgucusu','room',
                                       'İçeriği farklı bir yanıt')
        self.assertEqual(first,self.details(task)['room_receipts'])

    def test_retry_inherits_receipt_with_provenance_and_without_extra_steps(self):
        task=self.task('room',4)
        atolye.process(task)
        with atolye.database() as db:
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?",(task['id'],))
        retried=self.api('/api/karar',{'id':task['id'],'action':'retry'})['id']
        updated=self.api('/api/ajan-gorevi?'+urlencode({'id':retried}))
        self.assertEqual(len(updated['steps']),len(updated['room_receipts']))
        for record in updated['room_receipts']:
            self.assertEqual(record['inherited_from'],task['id'])
            self.assertEqual(record['route'],'room')
        with atolye.database() as db:
            row=db.execute('SELECT * FROM tasks WHERE id=?',(retried,)).fetchone()
        atolye.process(row)
        self.assertEqual(len(self.api('/api/ajan-gorevi?'+urlencode({'id':retried}))['room_receipts']),
                         len(updated['room_receipts']))

    def test_room_receipt_never_changes_job_approval(self):
        task=self.task('meczup',5)
        atolye.process(task)
        self.assertEqual(self.details(task)['state'],'Onay bekliyor')
        with atolye.database() as db:
            row=db.execute('SELECT * FROM tasks WHERE id=?',(task['id'],)).fetchone()
            self.assertEqual(row['state'],'Onay bekliyor')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM task_room_receipts WHERE task=?',
                                        (task['id'],)).fetchone()[0],len(json.loads(task['roles'])))


if __name__=='__main__':
    unittest.main()
