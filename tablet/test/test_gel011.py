"""GEL-011: signed human-reviewed multi-room Meczup plans via real HTTP/SQLite."""
import json
import unittest
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import atolye
import test_workflow_operations as fixtures


class MultiRoomPlanTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected

    def draft(self, number=10):
        return {'request_id': f'{number:032x}', 'work': self.fx.work,
            'title': 'Eşik | çok odalı video akışı',
            'goal': 'Önce güfte ve vokal, sonra video kurgusu. Gerçek dosyaya insan bakacak.',
            'stages': [
                {'room':'Müzisyen','agent':'Müzisyen',
                 'title':'Güfte ve vokal seçimi',
                 'brief':'Güfteyi ve klipteki vokali birlikte değerlendir, gerçek kaydı görmüş gibi konuşma.',
                 'review_criteria':'İnsan hangi ses sürümünün kullanılacağını onaylayacak.'},
                {'room':'Kurgu','agent':'Video Kurgucusu',
                 'title':'Güfte içeren video kurgusu',
                 'brief':'Güfte ile video zamanlamasını denetle; Eşik filmi için taslak hazırla.',
                 'review_criteria':'Klip ve ses zamanlaması, dosya bütünlüğü ayrı doğrulanacak.'}
            ]}

    def status(self, work=None):
        with atolye.database() as db:
            return (db.execute('SELECT COUNT(*) FROM company_jobs').fetchone()[0],
                    db.execute('SELECT COUNT(*) FROM company_workflows').fetchone()[0],
                    db.execute('SELECT COUNT(*) FROM meczup_approved_plans').fetchone()[0],
                    db.execute('SELECT COUNT(*) FROM tasks').fetchone()[0])

    def approve(self, d):
        preview=self.api('/api/meczup-plan-onizle',d)
        return preview,self.api('/api/meczup-plan-onay',{**d,'approval':preview['approval'],'confirmed':True})

    def test_preview_never_creates_job_model_cost_or_publication(self):
        d=self.draft()
        before=self.status()
        preview=self.api('/api/meczup-plan-onizle',d)
        self.assertEqual(preview['count'],2)
        self.assertEqual([x['room'] for x in preview['stages']],['Müzisyen','Kurgu'])
        self.assertEqual(before,self.status())
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
        self.assertIn('yereldir',preview['fee'])
        self.assertIn('yalnız ilk',preview['notice'].lower())

    def test_approval_requires_signature_and_exact_plan(self):
        d=self.draft(11)
        preview=self.api('/api/meczup-plan-onizle',d)
        self.reject('/api/meczup-plan-onay',{**d,'approval':preview['approval']})
        self.reject('/api/meczup-plan-onay',{**d,'approval':'0'*64,'confirmed':True})
        mutated={**d,'title':'Başka başlık','approval':preview['approval'],'confirmed':True}
        self.reject('/api/meczup-plan-onay',mutated)
        changed=json.loads(json.dumps(d))
        changed['stages'][1]['brief']='Farklı görev'
        self.reject('/api/meczup-plan-onay',{**changed,'approval':preview['approval'],'confirmed':True})
        self.assertEqual(self.status(),(0,0,0,0))
        actual=self.api('/api/meczup-plan-onay',{**d,'approval':preview['approval'],'confirmed':True})
        self.assertFalse(actual['replayed'])
        self.assertEqual(self.status(),(1,1,1,0))
        with atolye.database() as db:
            link=db.execute('SELECT route FROM company_assignments WHERE job=?',
                            (actual['id'],)).fetchone()
            self.assertEqual(link['route'],'meczup')

    def test_replay_is_idempotent_and_request_id_cannot_be_reused(self):
        d=self.draft(12)
        preview,created=self.approve(d)
        second=self.api('/api/meczup-plan-onay',
                        {**d,'approval':preview['approval'],'confirmed':True})
        self.assertTrue(second['replayed'])
        self.assertEqual((created['id'],created['plan']),
                         (second['id'],second['plan']))
        self.assertEqual(self.status(),(1,1,1,0))
        changed={**d,'goal':'Farklı hedef'}
        next_preview=self.api('/api/meczup-plan-onizle',changed)
        self.reject('/api/meczup-plan-onay',
                    {**changed,'approval':next_preview['approval'],'confirmed':True})
        self.assertEqual(self.status(),(1,1,1,0))

    def test_not_authorized_and_ambiguous_rooms_rejected(self):
        d=self.draft(13)
        only_one=json.loads(json.dumps(d))
        only_one['stages'][1]['room']='Müzisyen'
        only_one['stages'][1]['agent']='Müzisyen'
        self.reject('/api/meczup-plan-onizle',only_one)
        evil=json.loads(json.dumps(d))
        evil['stages'][1]['room']='Tasarı'
        evil['stages'][1]['agent']='Proje Yürütücüsü'
        self.reject('/api/meczup-plan-onizle',evil)
        alien=json.loads(json.dumps(d))
        alien['stages'][1]['agent']='Aranjör'
        self.reject('/api/meczup-plan-onizle',alien)
        wrong=json.loads(json.dumps(d))
        wrong['stages'][1]['agent']='Araştırmacı'
        self.reject('/api/meczup-plan-onizle',wrong)
        self.assertEqual(self.status(),(0,0,0,0))

    def test_revoked_room_invalidates_preview_before_opening_jobs(self):
        d=self.draft(14)
        preview=self.api('/api/meczup-plan-onizle',d)
        self.api('/api/eser',{'id':self.fx.work,'title':'Eşik',
              'kind':'Video','rooms':['Müzisyen','social']})
        self.reject('/api/meczup-plan-onay',
          {**d,'approval':preview['approval'],'confirmed':True})
        self.assertEqual(self.status(),(0,0,0,0))

    def test_prior_delivery_review_opens_next_room_preserving_meczup_route(self):
        d=self.draft(15)
        _,created=self.approve(d)
        jobs=self.api('/api/ekip?'+urlencode({'work':self.fx.work}))['jobs']
        self.assertEqual(len(jobs),1)
        first=jobs[0]
        self.assertEqual(first['agent'],'Müzisyen')
        self.assertEqual(first['room'],'Müzisyen')
        self.assertEqual(first['state'],'Açık')
        # The plan does not automatically perform a paid agent call or publish.
        self.assertEqual(self.status(),(1,1,1,0))
        self.api('/api/ekip-teslim',{'job':first['id'],'version':0,
             'action':'deliver','note':'Yerel örnek ses işaretleri ve insan inceleme notu.'})
        self.assertEqual(self.status(),(1,1,1,0))
        # The real delivery-review gate is mandatory for the handoff.
        self.reject('/api/ekip-teslim',
                    {'job':first['id'],'version':1,'action':'approve'})
        self.api('/api/ekip-denetim',{'job':first['id'],'version':1,
             'reviewer':'Kullanıcı','verdict':'Geçti',
             'note':'Örnek ses notu kontrol edildi; gerçek kayda dair iddia yok.'})
        self.api('/api/ekip-teslim',
                    {'job':first['id'],'version':1,'action':'approve'})
        with atolye.database() as db:
            jobs=list(db.execute('SELECT * FROM company_jobs ORDER BY rowid'))
            self.assertEqual(len(jobs),2)
            nxt=jobs[1]
            self.assertEqual((nxt['room'],nxt['agent']),
                             ('Kurgu','Video Kurgucusu'))
            self.assertEqual(nxt['parent'],first['id'])
            route=db.execute('SELECT route,origin FROM company_assignments WHERE job=?',
                             (nxt['id'],)).fetchone()
            self.assertEqual(route['route'],'meczup')
            self.assertIn('Meczup',route['origin'])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)
        saved=self.api('/api/meczup-planlar?'+urlencode({'work':self.fx.work}))
        self.assertEqual(saved['items'][0]['plan'],created['plan'])
        self.assertEqual(saved['items'][0]['workflow']['stages'][1]['state'],'Açık')

    def test_manual_plan_screen_and_its_entries_are_gone(self):
        """M3-soru (1), sahip 21:35: elle plan ekranı ve girişleri kalktı; süreci Meczup kurar (M2b), özel
        yol Meczup'a söylenir (M3-soru (3)). Sunucu API'si eski planlar için kalır (yukarıdaki testler)."""
        from urllib.error import HTTPError
        with self.assertRaises(HTTPError) as gone:
            urlopen(Request(self.fx.address+'/meczup-plan.js'),timeout=5)
        self.assertEqual(gone.exception.code,404)
        for path,marker in (('/meczup-dialogue.js','showMeczupPlan('),('/meczup-dialogue.js','Plan olarak aç'),
                            ('/','open-meczup-plan'),('/','meczup-plan.js'),('/personal-studio.js','open-meczup-plan')):
            with urlopen(Request(self.fx.address+path),timeout=5) as response:
                self.assertNotIn(marker,response.read().decode(),path)


if __name__=='__main__':
    unittest.main()
