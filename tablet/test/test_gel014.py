"""GEL-014: preserve chat request outcomes without phantom retries or charges."""
import sqlite3
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request,urlopen

import atolye
import meczup_dialogue
import test_workflow_operations as fixtures


class ChatRequestRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected

    def msg(self,index=1,mode='local'):
        return {'request_id':f'{index:032x}','message':'Meczup, selam nasılsın?',
                'mode':mode,'include_shared':False,
                **({'model':'gemini-test'} if mode=='gemini' else {})}

    def status(self,payload):
        return self.api('/api/meczup-sohbet-durum?'+urlencode({'request_id':payload['request_id']}))

    def test_original_reply_replayed_in_full_without_second_turn(self):
        data=self.msg(1)
        first=self.api('/api/meczup-sohbet',data)
        second=self.api('/api/meczup-sohbet',data)
        self.assertEqual(first['id'],second['id'])
        self.assertEqual(first['reply'],second['reply'])
        self.assertTrue(second['replayed'])
        self.assertFalse(second['created_task'])
        self.assertEqual(self.status(data)['reply'],first['reply'])
        self.assertEqual(len(self.api('/api/meczup-sohbet')['turns']),1)

    def test_gemini_receipt_and_no_duplicate_paid_model(self):
        data=self.msg(2,'gemini')
        with patch.object(atolye,'API_KEY','unit-key'),patch.object(
                atolye,'gemini_model',return_value='gemini-test'),patch.object(
                atolye,'ask_gemini',return_value='Merhaba, düşüncelerini dinliyorum.') as call:
            preview=self.api('/api/meczup-sohbet-onizle',data)
            payload={**data,'approval':preview['approval'],'consent':True}
            first=self.api('/api/meczup-sohbet',payload)
            second=self.api('/api/meczup-sohbet',payload)
            self.assertEqual(first['reply'],second['reply'])
            self.assertTrue(second['replayed'])
            self.assertEqual(call.call_count,1)
        result=self.status(data)
        self.assertEqual(result['status'],'done')
        self.assertEqual(result['reply'],'Merhaba, düşüncelerini dinliyorum.')
        self.assertFalse(result['created_task'])

    def test_gemini_failure_becomes_uncertain_never_auto_retried(self):
        data=self.msg(3,'gemini')
        with patch.object(atolye,'API_KEY','unit-key'),patch.object(
                atolye,'gemini_model',return_value='gemini-test'),patch.object(
                atolye,'ask_gemini',side_effect=RuntimeError('Hizmet zaman aşımı')) as call:
            preview=self.api('/api/meczup-sohbet-onizle',data)
            payload={**data,'approval':preview['approval'],'consent':True}
            with self.assertRaises(HTTPError):
                self.api('/api/meczup-sohbet',payload)
            unknown=self.status(data)
            self.assertEqual(unknown['status'],'uncertain')
            self.assertNotIn('Hizmet zaman aşımı',unknown['message'])
            self.assertIn('otomatik',unknown['message'])
            self.assertEqual(len(self.api('/api/meczup-sohbet')['turns']),0)
            self.assertIn(data['request_id'],
                          [p['request_id'] for p in self.api('/api/meczup-sohbet')['unresolved_requests']])
            with self.assertRaises(HTTPError):
                self.api('/api/meczup-sohbet',payload)
            self.assertEqual(call.call_count,1)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)

    def test_inflight_request_status_and_restart_marks_unknown(self):
        data=self.msg(4,'gemini')
        with patch.object(atolye,'API_KEY','unit-key'),patch.object(
                atolye,'gemini_model',return_value='gemini-test'):
            preview=self.api('/api/meczup-sohbet-onizle',data)
            with atolye.database() as db:
                db.execute('BEGIN IMMEDIATE')
                claimed=meczup_dialogue.claim(db,{**data,
                    'approval':preview['approval'],'consent':True},atolye.TOKEN,'gemini-test')
                self.assertIsNone(claimed['existing'])
            self.assertEqual(self.status(data)['status'],'pending')
            with atolye.database() as db:
                meczup_dialogue.initialize(db)
            self.assertEqual(self.status(data)['status'],'uncertain')
            self.assertEqual(len(self.api('/api/meczup-sohbet')['turns']),0)
            with self.assertRaises(HTTPError):
                self.api('/api/meczup-sohbet',{**data,
                    'approval':preview['approval'],'consent':True})

    def test_old_database_schema_migrates_without_losing_chat(self):
        with atolye.database() as db:
            db.execute('DROP TABLE meczup_conversation_requests')
            db.execute("""CREATE TABLE meczup_conversation_requests (
               request_id TEXT PRIMARY KEY,digest TEXT NOT NULL,
               state TEXT NOT NULL,turn TEXT,created TEXT NOT NULL)""")
            db.execute('INSERT INTO meczup_conversation_requests VALUES(?,?,?,?,?)',
                      (f'{5:032x}','oldhash','pending',None,'2026-11-18T10:00:00+00:00'))
            meczup_dialogue.initialize(db)
            cols=[row['name'] for row in db.execute('PRAGMA table_info(meczup_conversation_requests)')]
            self.assertIn('error',cols)
            row=db.execute('SELECT state,error FROM meczup_conversation_requests').fetchone()
            self.assertEqual(row['state'],'uncertain')
            self.assertIn('yeniden',row['error'])
            meczup_dialogue.initialize(db)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_conversation_requests').fetchone()[0],1)

    def test_unknown_request_and_invalid_ids_do_not_create_calls(self):
        no=self.status({'request_id':f'{55:032x}'})
        self.assertEqual(no['status'],'not_found')
        self.reject('/api/meczup-sohbet-durum?request_id=bad',None)
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_conversation_requests').fetchone()[0],0)

    def test_static_ui_has_manual_status_check_and_sharing_off_by_default(self):
        with urlopen(Request(self.fx.address+'/meczup-dialogue.js'),timeout=5) as res:
            js=res.read().decode()
        self.assertIn('/api/meczup-sohbet-durum',js)
        # M3-soru (1): plan durumu paylaşımının kutusu elle plan ekranıyla kalktı; plan durumu hiç gönderilmez.
        self.assertIn('include_plan_status:false',js)
        # M12: belirsiz istekler tek satır "Yarım kalan N istek" (durum kendiliğinden yoklanır, Yeniden dene / Bırak).
        self.assertIn("'Yarım kalan '",js)
        self.assertNotIn("api('/api/gorev'",js)


if __name__=='__main__':
    unittest.main()
