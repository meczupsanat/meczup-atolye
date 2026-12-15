"""GEL-007: task routing never ignores work-room permissions or entry hierarchy."""
import json
import unittest
from urllib.parse import urlencode

import atolye
import test_workflow_operations as fixtures


class RoutingAndRetryTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api = self.fx.api
        self.reject = self.fx.rejected

    def project(self, rooms):
        return self.api('/api/eser', {'title': 'Dar yetkili örnek', 'kind': 'Video',
                                       'rooms': rooms})['id']

    def task(self, work='', title='İlk plan', brief='Başlangıcı değerlendir.',
             route='meczup', room='', assigned_role='', number=1):
        return {'title': title, 'brief': brief, 'work': work,
                'mode': 'demo', 'route': route, 'room': room,
                'assigned_role': assigned_role, 'include_context': False,
                'request_id': f'{number:032x}'}

    def record(self, payload):
        result = self.api('/api/gorev', payload)
        with atolye.database() as db:
            row = db.execute('SELECT * FROM tasks WHERE id=?', (result['id'],)).fetchone()
        return row

    def test_central_fallback_never_creates_unauthorized_tasari_job(self):
        work = self.project(['Kurgu'])
        preview = self.api('/api/gorev-onizle', self.task(work, number=10))
        self.assertEqual(preview['roles'], ['Kurgu'])
        self.assertEqual(preview['routing'], [{'room': 'Kurgu', 'agent': 'Kurgu'}])
        row = self.record(self.task(work, number=11))
        self.assertEqual(json.loads(row['roles']), ['Kurgu'])
        self.assertEqual(row['route'], 'meczup')
        with atolye.database() as db:
            jobs = list(db.execute('SELECT room,agent FROM company_jobs WHERE work=?', (work,)))
        self.assertEqual([(job['room'], job['agent']) for job in jobs],
                         [('Kurgu', 'Video Kurgucusu')])
        atolye.process(row)
        events = self.api('/api/ajan-gorevi?' + urlencode({'id':row['id']}))['events']
        self.assertIn(('Meczup','Kurgu'), [(e['sender'],e['recipient']) for e in events])

    def test_inaccessible_single_room_and_partial_multitarget_are_rejected(self):
        work = self.project(['Kurgu'])
        self.reject('/api/gorev-onizle', self.task(work, brief='Güfteyi değerlendir.',number=12))
        self.reject('/api/gorev', self.task(work, brief='Güfteyi değerlendir.',number=13))
        self.reject('/api/gorev', self.task(work,
                                           brief='Videoyu ve güfteyi değerlendir.',number=14))
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0], 0)

    def test_ambiguous_work_requires_explicit_room_without_tasari(self):
        work = self.project(['Kurgu','Redaktör'])
        self.reject('/api/gorev-onizle', self.task(work, number=15))
        row = self.record(self.task(work, route='room', room='Kurgu', number=16))
        self.assertEqual(row['route'], 'room')
        self.assertEqual(json.loads(row['roles']), ['Kurgu'])

    def test_retry_preserves_direct_room_route_even_without_work(self):
        row = self.record(self.task(route='room', room='Kurgu', number=17))
        self.assertEqual(row['route'],'room')
        with atolye.database() as db:
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?", (row['id'],))
        retried_id = self.api('/api/karar',{'id':row['id'],'action':'retry'})['id']
        with atolye.database() as db:
            retried = db.execute('SELECT * FROM tasks WHERE id=?',(retried_id,)).fetchone()
        self.assertEqual(retried['route'], 'room')
        self.assertEqual(json.loads(retried['roles']), json.loads(row['roles']))
        atolye.process(retried)
        events = self.api('/api/ajan-gorevi?' + urlencode({'id':retried_id}))['events']
        pairs = [(event['sender'], event['recipient']) for event in events]
        self.assertEqual(pairs[0], ('Sen','Kurgu'))
        self.assertEqual(pairs[-1], ('Kurgu','Sen'))
        self.assertNotIn(('Meczup','Kurgu'), pairs)

    def test_legacy_task_recovers_room_route_from_company_assignment(self):
        work = self.project(['Kurgu'])
        row = self.record(self.task(work, route='room', room='Kurgu', number=18))
        with atolye.database() as db:
            db.execute("UPDATE tasks SET route='' WHERE id=?",(row['id'],))
            db.execute("UPDATE tasks SET state='Hata' WHERE id=?",(row['id'],))
        retried_id = self.api('/api/karar',{'id':row['id'],'action':'retry'})['id']
        with atolye.database() as db:
            retried = db.execute('SELECT * FROM tasks WHERE id=?',(retried_id,)).fetchone()
        self.assertEqual(retried['route'], 'room')
        atolye.process(retried)
        events = self.api('/api/ajan-gorevi?' + urlencode({'id':retried_id}))['events']
        self.assertNotIn(('Meczup','Kurgu'), [(e['sender'], e['recipient']) for e in events])

    def test_direct_agent_approval_is_not_relabelled_as_meczup(self):
        row = self.record(self.task(route='agent', assigned_role='Kurgu', number=19))
        atolye.process(row)
        self.api('/api/karar',{'id':row['id'],'action':'approve'})
        events = self.api('/api/ajan-gorevi?' + urlencode({'id':row['id']}))['events']
        self.assertEqual((events[-1]['sender'],events[-1]['recipient']),
                         ('Sen','Video Kurgucusu'))

    def test_central_team_job_rejects_unauthorized_and_multiple_rooms(self):
        work = self.project(['Tasarı'])
        self.reject('/api/ekip', {'work':work, 'route':'meczup',
                                  'title':'Video planı', 'brief':'Klip kurgusu'})
        combined = self.project(['Müzisyen','Kurgu'])
        self.reject('/api/ekip', {'work':combined, 'route':'meczup',
                                  'title':'Müzik videosu', 'brief':'Güfte ve klip taslağı'})
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0], 0)

    def test_central_team_job_uses_only_clear_authorized_room(self):
        work = self.project(['Müzisyen','Kurgu'])
        response = self.api('/api/ekip', {'work':work, 'route':'meczup',
                              'title':'Güfte değerlendirmesi', 'brief':'Dizelerin melodisi'})
        with atolye.database() as db:
            row = db.execute('SELECT room,agent FROM company_jobs WHERE id=?',
                             (response['id'],)).fetchone()
        self.assertEqual((row['room'],row['agent']), ('Müzisyen','Müzisyen'))

    def test_central_team_job_refuses_ambiguous_fallback(self):
        work = self.project(['Kurgu','Redaktör'])
        self.reject('/api/ekip', {'work':work, 'route':'meczup',
                                  'title':'Yeni çalışma', 'brief':'Başlangıcı değerlendir.'})



if __name__ == '__main__':
    unittest.main()
