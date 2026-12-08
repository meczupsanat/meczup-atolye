"""GEL-006: serbest Meczup sohbeti görev değildir; bağımsız görev yolları korunur."""
import json
import sqlite3
import unittest
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
from backup_archive import export_archive,import_archive


class MeczupDialogueTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected
        self.work=self.fx.work
        self.tasari=self.api('/api/eser',{'title':'Esin Tasarı','kind':'Araştırma',
          'rooms':['Tasarı','Kurgu']})['id']

    def req(self,index):
        return f'{index:032x}'

    def chat(self,message='merhaba',number=1,mode='local',shared=False):
        return {'request_id':self.req(number),'message':message,
                'mode':mode,'include_shared':shared}

    def test_hello_is_free_chat_and_never_creates_a_task(self):
        with atolye.database() as db:
            before=db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0]
            jobs=db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0]
        result=self.api('/api/meczup-sohbet',self.chat())
        self.assertFalse(result['created_task'])
        self.assertIn('yerel kip',result['reply'].lower())
        state=self.api('/api/meczup-sohbet')
        self.assertEqual(state['turns'][0]['message'],'merhaba')
        self.assertIn('görev',state['policy'])
        self.assertEqual(self.api('/api/meczup-sohbet',self.chat())['id'],result['id'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],before)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],jobs)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0],0)

    def test_model_preview_requires_explicit_consent_and_rejects_changed_context(self):
        self.api('/api/meczup-kisisel-profil',{'request_id':self.req(88),
            'base_version':0,'mission':'Özgün şarkı çalışması','principles':'Bağırma yok',
            'priorities':'Eşik','boundaries':'Onaysız yayın yok','confirmed':True})
        payload=self.chat('merhaba',5,'gemini',True)
        payload['model']='gemini-test'
        with patch.object(atolye,'API_KEY','test-key'),\
             patch.object(atolye,'gemini_model',return_value='gemini-test'),\
             patch.object(atolye,'ask_gemini',return_value='Merhaba! Biraz konuşalım.') as ask:
            preview=self.api('/api/meczup-sohbet-onizle',payload)
            self.assertIn('Eşik',preview['prompt'])
            self.assertIn('Bağırma yok',preview['prompt'])
            self.assertIn('yeni_mesaj',preview['prompt'])
            self.assertIn('eser',preview['shared_summary'])
            self.reject('/api/meczup-sohbet',{**payload,'approval':preview['approval']})
            self.reject('/api/meczup-sohbet',{**payload,'approval':'0'*64,'consent':True})
            self.reject('/api/meczup-sohbet',{**payload,'approval':preview['approval'],
              'consent':True,'message':'farklı'})
            self.assertEqual(self.api('/api/meczup-sohbet')['turns'],[])
            completed=self.api('/api/meczup-sohbet',{**payload,'approval':preview['approval'],
                'consent':True})
            self.assertEqual(completed['reply'],'Merhaba! Biraz konuşalım.')
            self.assertFalse(completed['created_task'])
            self.assertTrue(self.api('/api/meczup-sohbet',{**payload,'approval':preview['approval'],
                'consent':True})['replayed'])
            ask.assert_called_once()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)

    def test_model_without_shared_context_cannot_see_private_profile_or_titles(self):
        self.api('/api/meczup-kisisel-profil',{'request_id':self.req(77),
            'base_version':0,'mission':'Gizli ilkeler','confirmed':True})
        payload=self.chat('selam',4,'gemini',False)
        with patch.object(atolye,'gemini_model',return_value='gemini-test'):
            preview=self.api('/api/meczup-sohbet-onizle',payload)
        self.assertIsNone(preview['shared_summary'])
        self.assertNotIn('Gizli ilkeler',preview['prompt'])
        self.assertNotIn('Eşik',preview['prompt'])
        self.assertNotIn('Esin Tasarı',preview['prompt'])

    def test_shared_meczup_context_excludes_private_room_agent_notes(self):
        self.api('/api/hafiza',{'work':self.tasari,'room':'Tasarı',
          'agent':'Araştırmacı','kind':'Ajan notu',
          'note':'Yalnız Araştırmacı oda klasöründe görülecek özel taslak.'})
        self.api('/api/hafiza',{'work':self.tasari,'room':'Tasarı',
          'agent':'','kind':'Karar',
          'note':'Atölye çapında ortak karar: özgün eser kullan.'})
        data=self.chat('Hangi ortak kararımız var?',19,'gemini',True)
        with patch.object(atolye,'gemini_model',return_value='gemini-test'):
            review=self.api('/api/meczup-sohbet-onizle',data)
        self.assertIn('Atölye çapında ortak karar',review['prompt'])
        self.assertNotIn('Yalnız Araştırmacı oda klasöründe',review['prompt'])

    def test_replay_and_mutation_are_idempotent(self):
        self.api('/api/meczup-sohbet',self.chat('merhaba',3))
        self.reject('/api/meczup-sohbet',self.chat('başka mesaj',3))
        self.reject('/api/meczup-sohbet',self.chat('deneme',4,shared='yes'))
        self.assertEqual(len(self.api('/api/meczup-sohbet')['turns']),1)

    def task(self,route='meczup',role='',room='',work=None):
        payload={'title':'Eşik sahne planı','brief':'Eşik klibinin ilk sahnesini değerlendir.',
          'route':route,'mode':'demo','work':work or self.tasari,
          'request_id':self.req({'meczup':31,'room':32,'agent':33}[route]),
          'include_context':False}
        if role:payload['assigned_role']=role
        if room:payload['room']=room
        return payload

    def run_task(self,payload):
        task=self.api('/api/gorev',payload)['id']
        with atolye.database() as db:
            row=db.execute('SELECT * FROM tasks WHERE id=?',(task,)).fetchone()
        atolye.process(row)
        return self.api('/api/ajan-gorevi?'+urlencode({'id':task}))

    def test_meczup_room_agent_room_meczup_owner_path(self):
        result=self.run_task(self.task())
        path=[(row['sender'],row['recipient']) for row in result['events']]
        self.assertEqual(path[:4],[('Sen','Meczup'),('Meczup','Tasarı'),
             ('Tasarı','Proje Yürütücüsü'),('Proje Yürütücüsü','Tasarı')])
        self.assertIn(('Tasarı','Meczup'),path)
        self.assertEqual(path[-1],('Meczup','Sen'))
        self.assertIn('Meczup kontrolü',result['result'])
        self.assertEqual(result['team_jobs'][0]['route'],'meczup')

    def test_direct_room_and_direct_agent_bypass_meczup_command(self):
        room=self.run_task(self.task('room',room='Tasarı'))
        pairs=[(row['sender'],row['recipient']) for row in room['events']]
        self.assertEqual(pairs[:3],[('Sen','Tasarı'),('Tasarı','Proje Yürütücüsü'),
                                     ('Proje Yürütücüsü','Tasarı')])
        self.assertNotIn(('Meczup','Tasarı'),pairs)
        self.assertEqual(pairs[-1],('Tasarı','Sen'))
        self.assertIn('Doğrudan',room['result'])
        agent=self.run_task(self.task('agent',role='Kurgu'))
        pairs=[(row['sender'],row['recipient']) for row in agent['events']]
        self.assertEqual(pairs[0],('Sen','Video Kurgucusu'))
        self.assertNotIn(('Meczup','Kurgu'),pairs)
        self.assertIn(('Video Kurgucusu','Kurgu'),pairs)
        self.assertEqual(pairs[-1],('Video Kurgucusu','Sen'))

    def test_model_plan_only_uses_meczup_when_task_traverses_meczup(self):
        with patch.object(atolye,'API_KEY','fixture-key'):
            agent={**self.task('agent',role='Kurgu'),'mode':'gemini'}
            room={**self.task('room',room='Tasarı'),'mode':'gemini'}
            central={**self.task('meczup'),'mode':'gemini'}
            self.assertEqual(list(atolye.task_context_models(agent,['Kurgu'])),['Kurgu'])
            self.assertEqual(list(atolye.task_context_models(room,['Tasarı'])),['Tasarı'])
            self.assertEqual(list(atolye.task_context_models(central,['Tasarı'])),['Tasarı','Meczup'])

    def test_existing_room_and_agent_conversation_remains_unaffected(self):
        before=self.api('/api/meczup-sohbet')
        role={'work':self.tasari,'room':'Tasarı','agent':'Araştırmacı',
              'message':'Sadece fikirleri konuşalım','mode':'local',
              'include_memory':True,'include_history':False}
        self.api('/api/sohbet',role)
        row=self.api('/api/sohbet?'+urlencode({k:role[k] for k in ('work','room','agent')}))
        self.assertEqual(len(row['turns']),1)
        self.assertEqual(self.api('/api/meczup-sohbet')['turns'],before['turns'])

    def test_new_chat_static_ui_and_main_entry_are_separate(self):
        with urlopen(Request(self.fx.address+'/'),timeout=5) as response:
            page=response.read().decode()
        self.assertIn('src="/meczup-dialogue.js"',page)
        self.assertIn('Sohbeti aç',page)
        self.assertIn('Yeni talimat',page)
        with urlopen(Request(self.fx.address+'/masa.js'),timeout=5) as response:
            source=response.read().decode()
        block=source[source.index("byId('bottom-brief').addEventListener('submit'"):]
        block=block[:block.index('});')+3]
        self.assertIn('showMeczupChat(brief)',block)
        self.assertNotIn('showComposer(true)',block)
        with urlopen(Request(self.fx.address+'/meczup-dialogue.js'),timeout=5) as response:
            chat=response.read().decode()
        self.assertIn('chosenTextFrom',chat)
        self.assertNotIn('meczupTaskDraft',chat)  # M17: taslak formu yok, iş sunucuda başlar
        self.assertNotIn("api('/api/gorev'",chat)

    def test_owner_only_and_backup_preserves_chat(self):
        self.api('/api/meczup-sohbet',self.chat('bir şiir fikri',11))
        for path in ('/api/meczup-sohbet',):
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(self.fx.address+path),timeout=5)
            self.assertEqual(err.exception.code,401)
        archive=self.fx.base/'chat-backup.zip';target=self.fx.base/'chat-restored'
        export_archive(self.fx.base/'data',archive)
        import_archive(archive,target)
        with sqlite3.connect(target/'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM meczup_conversation').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0],0)


if __name__=='__main__':
    unittest.main()
