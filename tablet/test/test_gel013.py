"""GEL-013: real read-only Meczup stage reports from delivery and review records."""
import unittest
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import atolye
import test_workflow_operations as fixtures


class MeczupReturnReportTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected

    def plan(self,index=1):
        return {'request_id':f'{index:032x}',
          'work':self.fx.work,'title':'Eşik — üretimden kurguya',
          'goal':'Vokal ve kurgu teslimlerinin Meczup’a geri bildirilmesi',
          'stages':[
            {'room':'Müzisyen','agent':'Müzisyen','title':'Vokal seçimi',
             'brief':'Eşik ses sürümlerini not et. Gerçek kayıt dinlemiş gibi davranma.',
             'review_criteria':'Kullanıcı gerçek ses sürümünü dinleyerek onaylar.'},
            {'room':'Kurgu','agent':'Video Kurgucusu','title':'Klip kurgusu',
             'brief':'Eşik klip için zaman çizelgesi taslağı.',
             'review_criteria':'Görüntü/dosya bağlantısı ve sürümleri insan doğrular.'}
          ]}

    def open_plan(self,index=1):
        data=self.plan(index)
        preview=self.api('/api/meczup-plan-onizle',data)
        return self.api('/api/meczup-plan-onay',
               {**data,'approval':preview['approval'],'confirmed':True})

    def report(self,plan,work=None):
        return self.api('/api/meczup-plan-rapor?'+urlencode(
          {'plan':plan,'work':work or self.fx.work}))

    def approve(self,job,version):
        self.api('/api/ekip-denetim',{'job':job,'version':version,
           'reviewer':'Kullanıcı / bağımsız onay',
           'verdict':'Geçti','note':'Yalnız deneme teslim notu kontrol edildi, gerçek WAV/MP4 incelenmedi.'})
        self.api('/api/ekip-teslim',{'job':job,'version':version,'action':'approve'})

    def test_report_is_read_only_never_creates_job_or_fake_completion(self):
        job=self.open_plan()
        with atolye.database() as db:
            before=[db.execute('SELECT COUNT(*) FROM '+p).fetchone()[0]
                    for p in ('company_jobs','company_deliveries','delivery_reviews','tasks','model_usage')]
        view=self.report(job['plan'])
        self.assertEqual(view['total'],2)
        self.assertEqual(view['completed'],0)
        self.assertEqual(view['stages'][0]['state'],'Açık')
        self.assertEqual(view['stages'][1]['state'],'Önceki teslimi bekliyor')
        self.assertTrue(view['owner_approval_required'])
        self.assertFalse(view['external_actions_started'])
        self.assertIn('Oda çalışması gerekiyor',view['state'])
        self.assertIn('Müzisyen',view['next_action'])
        self.assertEqual(view['stages'][0]['delivery'],None)
        self.assertFalse(view['stages'][0].get('review_passed',False))
        with atolye.database() as db:
            after=[db.execute('SELECT COUNT(*) FROM '+p).fetchone()[0]
                    for p in ('company_jobs','company_deliveries','delivery_reviews','tasks','model_usage')]
        self.assertEqual(before,after)
        self.assertEqual(view['fingerprint'],self.report(job['plan'])['fingerprint'])

    def test_report_reflects_actual_delivery_review_and_handoff_not_fake_model(self):
        opened=self.open_plan(2)
        first=opened['id']
        draft=self.report(opened['plan'])
        self.assertEqual(draft['stages'][0]['job'],first)
        self.api('/api/ekip-teslim',{'job':first,'version':0,'action':'deliver',
             'note':'Yerel demo · ilk ses teslim notu'})
        pending=self.report(opened['plan'])
        self.assertEqual(pending['stages'][0]['state'],'Onay bekliyor')
        self.assertEqual(pending['stages'][0]['delivery']['version'],1)
        self.assertIsNone(pending['stages'][0]['review'])
        self.assertEqual(pending['completed'],0)
        self.assertNotEqual(draft['fingerprint'],pending['fingerprint'])
        self.approve(first,1)
        after=self.report(opened['plan'])
        self.assertEqual(after['stages'][0]['state'],'Devredildi')
        self.assertEqual(after['stages'][0]['review']['verdict'],'Geçti')
        self.assertTrue(after['stages'][0]['review_passed'])
        self.assertEqual(after['completed'],1)
        second=after['stages'][1]['job']
        self.assertTrue(second)
        self.assertEqual(after['stages'][1]['room'],'Kurgu')
        self.assertEqual(after['stages'][1]['agent'],'Video Kurgucusu')
        self.assertEqual(after['stages'][1]['state'],'Açık')
        self.api('/api/ekip-teslim',{'job':second,'version':0,'action':'deliver',
             'note':'Yerel demo · görüntü planı dosya değil.'})
        self.approve(second,1)
        final=self.report(opened['plan'])
        self.assertEqual(final['completed'],2)
        self.assertEqual(final['total'],2)
        self.assertIn('kullanıcı son kararına hazır',final['state'])
        self.assertIn('yayın kararı',final['next_action'])
        self.assertIn('gerçek ses/video/dosya doğrulaması',final['limitations'])
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM publication').fetchone()[0],0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM model_usage').fetchone()[0],0)

    def test_report_scope_blocks_unrelated_work_and_non_meczup_plan(self):
        opened=self.open_plan(3)
        other=self.api('/api/eser',{'title':'Diğer kişisel eser','kind':'Video',
                       'rooms':['Müzisyen','Kurgu']})['id']
        self.reject('/api/meczup-plan-rapor?'+urlencode({'work':other,'plan':opened['plan']}),None)
        self.reject('/api/meczup-plan-rapor?'+urlencode(
           {'work':self.fx.work,'plan':'0'*32}),None)
        # Old manual multi-room plans must not pretend to be Meczup-owned.
        old=self.api('/api/ekip-akisi',{'work':self.fx.work,'title':'Normal ekip akışı',
            'stages':self.plan(4)['stages']})
        self.reject('/api/meczup-plan-rapor?'+urlencode(
          {'work':self.fx.work,'plan':old['plan']}),None)

    def test_permissions_revoked_visible_as_blocker_not_hidden(self):
        opened=self.open_plan(5)
        self.api('/api/eser',{'id':self.fx.work,'title':'Eşik','kind':'Video',
              'rooms':['Müzisyen','social']})
        result=self.report(opened['plan'])
        self.assertEqual(result['blocked_rooms'],[2])
        self.assertIn('yeniden kontrol et',result['next_action'])
        self.assertEqual(result['completed'],0)
        self.assertEqual(result['stages'][1]['state'],'Önceki teslimi bekliyor')

    def test_report_ui_left_with_the_manual_plan_screen(self):
        """M3-soru (1): rapor yalnız elle plan ekranından açılıyordu; ekran kalktı, API eski planlar için kalır."""
        from urllib.error import HTTPError
        with self.assertRaises(HTTPError):
            urlopen(Request(self.fx.address+'/meczup-plan.js'),timeout=5)
        with urlopen(Request(self.fx.address+'/meczup-dialogue.js'),timeout=5) as response:
            self.assertNotIn('/api/meczup-plan-rapor',response.read().decode())


if __name__=='__main__':
    unittest.main()
