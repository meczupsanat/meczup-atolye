"""GEL-005 HTTP regression: voluntary guide, manual evidence atlas, decision debt.

All outside network/model/publishing is disabled by the existing local fixture.
"""
import json
import sqlite3
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import test_workflow_operations as fixtures
import atolye
from backup_archive import export_archive, import_archive


class Gel005Test(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.reject=self.fx.rejected
        self.research=self.api('/api/eser',{'title':'Atölye esinleri',
          'kind':'Araştırma','rooms':['Tasarı']})['id']
        self.scope={'work':self.research}
        self.guide=lambda:self.api('/api/rehber-durum')
        self.atlas=lambda:self.api('/api/esin-atlasi?'+urlencode(self.scope))

    def req(self,number):
        return f'{number:032x}'

    def draft(self,req=1,base=0,goal='Şarkı ve video üzerinden araştırma yürütmek'):
        return self.api('/api/rehber-taslak',{'request_id':self.req(req),'base_version':base,
           'display_name':'Kişisel rehber','goal':goal})

    def source(self, title='Araştırma kaynağı', url='https://example.org/a', **extra):
        return self.api('/api/esin-kaynak',{**self.scope,'title':title,'url':url,
          'kind':'article','access_state':'link_only','evidence':'',**extra})

    def atom(self,source=None,idea='Kaynakları atomik esine ayır', locator='Bölüm 1'):
        return self.api('/api/esin-fikir',{**self.scope,'source':source or self.source()['id'],
          'locator':locator,'observation':'Kullanıcının gördüğünü aktardığı bilgi.',
          'idea':idea,'related_area':'Tasarı','risk':'İçerik doğrulanmamış olabilir',
          'proposed_test':'İki kaynak için idempotent kayıt testi yap.'})

    def test_guide_offline_suggest_no_mutation_of_works(self):
        before=self.api('/api/eserler')
        self.assertEqual(self.guide()['current']['version'],0)
        proposal=self.draft()
        self.assertIn('Müzisyen',proposal['rooms'])
        self.assertIn('Kurgu',proposal['rooms'])
        self.assertIn('Tasarı',proposal['rooms'])
        self.assertEqual(self.guide()['current']['version'],0)
        self.assertEqual(before,self.api('/api/eserler'))
        self.assertEqual(self.draft()['id'],proposal['id'])

    def test_three_turn_guide_conversation_to_reviewed_proposal(self):
        self.assertEqual(len(self.guide()['turns']),0)
        answers=['Bir şiirden şarkı üretmek istiyorum.',
                 'Ses taslağım ve yazdığım güfte mevcut, miks eksik.',
                 'Önce Eşik için sahne ve güfte taslağını karşılaştıracağım.']
        for idx, answer in enumerate(answers):
            payload={'request_id':self.req(100+idx),'message':answer}
            one=self.api('/api/rehber-sohbet',payload)
            self.assertFalse(one['replayed'])
            self.assertTrue(self.api('/api/rehber-sohbet',payload)['replayed'])
        self.assertTrue(self.guide()['ready_for_draft'])
        self.assertIsNone(self.guide()['next_question'])
        self.reject('/api/rehber-sohbet',{'request_id':self.req(109),'message':'Dördüncü'})
        proposed=self.api('/api/rehber-taslak',{'request_id':self.req(110),
          'base_version':0,'display_name':'Meczup','from_conversation':True})
        self.assertIn('Müzisyen',proposed['rooms'])
        self.assertIn('Tasarı',proposed['rooms'])
        self.assertEqual(self.guide()['current']['version'],0)

    def test_guide_owner_approval_edits_and_versioning(self):
        p=self.draft()
        request={'id':p['id'],'base_version':0,'request_id':self.req(12),
          'action':'approve','display_name':'Yeni Rehber','rooms':['Tasarı','Redaktör'],
          'confirmed':True}
        self.reject('/api/rehber-karar',{**request,'confirmed':False})
        result=self.api('/api/rehber-karar',request)
        self.assertEqual(result['version'],1)
        self.assertFalse(result['changed_work_access'])
        self.assertEqual(self.guide()['current']['rooms'],['Redaktör','Tasarı'])
        self.assertEqual(self.api('/api/rehber-karar',request)['version'],1)
        self.reject('/api/rehber-karar',{**request,'rooms':['Müzisyen']})
        other=self.draft(2,base=1,goal='Kitap düzenlemesi')
        self.assertEqual(self.api('/api/rehber-karar',{'id':other['id'],
          'base_version':1,'request_id':self.req(13),'action':'defer',
          'confirmed':True})['version'],1)
        self.assertEqual(self.guide()['current']['version'],1)
        self.assertEqual(self.api('/api/eserler')['works'][0]['rooms'],['Tasarı'])

    def test_guide_stale_profile_version_rejected_and_recovery(self):
        first=self.draft(3)
        second=self.draft(4)
        self.api('/api/rehber-karar',{'id':first['id'],'request_id':self.req(5),
           'base_version':0,'action':'approve','confirmed':True})
        self.reject('/api/rehber-karar',{'id':second['id'],'request_id':self.req(6),
           'base_version':0,'action':'approve','confirmed':True})
        self.reject('/api/rehber-taslak',{'request_id':self.req(7),
           'base_version':0,'display_name':'','goal':'Bir hedef'})
        self.assertEqual(self.guide()['current']['version'],1)
        atolye.initialize()
        self.assertEqual(self.guide()['current']['version'],1)

    def test_atlas_evidence_status_untrusted_and_scope(self):
        self.reject('/api/esin-kaynak',{**self.scope,'url':'http://127.0.0.1:3000/test',
          'title':'Yerel API','kind':'github','access_state':'link_only'})
        self.reject('/api/esin-kaynak',{**self.scope,'url':'https://example.org/a',
          'title':'Okudum','kind':'article','access_state':'source_checked_by_user',
          'evidence':''})
        source=self.source()
        self.assertFalse(source['duplicate'])
        self.assertTrue(self.source()['duplicate'])
        self.assertEqual(self.atlas()['sources'][0]['access_state'],'link_only')
        self.assertIn('otomatik URL',self.atlas()['policy'])
        self.assertEqual(len(self.atlas()['atoms']),0)

    def test_atlas_multiple_atoms_similar_detection_and_decision_gates(self):
        source=self.source()['id']
        first=self.atom(source,locator='00:08')
        second=self.atom(source,locator='00:14')
        duplicate=self.atom(source,locator='00:08')
        self.assertTrue(duplicate['duplicate'])
        self.assertIn(first['id'],second['similar_atoms'])
        self.assertEqual(len(self.atlas()['atoms']),2)
        unauthorized=self.reject('/api/esin-karar',{**self.scope,'atom':first['id'],
          'request_id':self.req(2),'action':'approved_for_experiment',
          'confirmed':True,'evidence':'Açık bir test var'})
        self.assertTrue(unauthorized)
        self.api('/api/esin-karar',{**self.scope,'atom':first['id'],
          'request_id':self.req(3),'action':'reviewed','confirmed':True,
          'evidence':'Gözlem ile yorum ayrıldı.'})
        consent={'work':self.research,'atom':first['id'],'request_id':self.req(4),
          'action':'approved_for_experiment','confirmed':True,
          'evidence':'İki kaynak ve kabul koşulu hazır.'}
        self.assertEqual(self.api('/api/esin-karar',consent)['state'],'approved_for_experiment')
        self.assertTrue(self.api('/api/esin-karar',consent)['replayed'])
        self.reject('/api/esin-karar',{**consent,'request_id':self.req(5)})
        self.assertEqual(len(self.atlas()['decisions']),2)

    def test_atlas_no_cross_work_or_cross_room_leak(self):
        foreign=self.api('/api/eser',{'title':'Başka esin','kind':'Araştırma',
                                      'rooms':['Tasarı']})['id']
        source=self.source()['id']
        self.reject('/api/esin-fikir',{**self.scope,'work':foreign,'source':source,
           'locator':'a','observation':'a','idea':'A','related_area':'A',
           'risk':'a','proposed_test':'a'})
        self.assertEqual(self.api('/api/esin-atlasi?work='+foreign)['sources'],[])
        self.reject('/api/esin-atlasi?work='+self.fx.work,None)
        self.assertEqual(len(self.atlas()['sources']),1)

    def test_gap_register_is_read_only_status_with_idempotent_notes(self):
        register=self.api('/api/gelisim-kayitlari')
        self.assertGreaterEqual(len(register['items']),25)
        self.assertTrue(any(x['id']=='VERSIYON-065' for x in register['items']))
        self.assertTrue(any(x['id']=='GEL-001' and x['state']=='device_pending'
            for x in register['items']))
        request={'item':'GEL-001','request_id':self.req(19),'kind':'blocker',
          'note':'Gerçek Eşik kaynağına kullanıcı cihazından erişim gereklidir.',
          'reference':'docs/gelistirmeler/GEL-001-064-gercek-kabul.md'}
        self.assertFalse(self.api('/api/gelisim-notu',request)['replayed'])
        self.assertTrue(self.api('/api/gelisim-notu',request)['replayed'])
        self.reject('/api/gelisim-notu',{**request,'note':'Farklı'})
        new=self.api('/api/gelisim-kayitlari')
        self.assertEqual(next(x for x in new['items'] if x['id']=='GEL-001')['state'],'device_pending')
        self.assertEqual(len([x for x in new['notes'] if x['item']=='GEL-001']),1)

    def test_backup_round_trip_persists_new_profile_atlas_and_register(self):
        self.draft()
        source=self.source()['id']
        self.atom(source)
        self.api('/api/gelisim-notu',{'item':'GEL-005-ATLAS','request_id':self.req(25),
          'kind':'comment','note':'İlk kaynak kayıt edildi.'})
        agent={'work':self.research,'room':'Tasarı','agent':'Araştırmacı'}
        catalog=self.api('/api/ajan-becerileri?'+urlencode(agent))
        packaged=next(x for x in catalog['skills'] if x['id']=='kaynak-incele')
        self.api('/api/ajan-beceri-karar',{**agent,'skill_id':'kaynak-incele',
          'sha256':packaged['sha256'],'enabled':True,'confirmed':True})
        proposed=self.api('/api/ajan-beceri-oner',{**agent,'skill_id':'ozel-kaynak-ornek',
          'name':'Kaynak parçasını karşılaştır','description':'Kaynağı fikirlerle karşılaştırır',
          'instructions':'Kaynağın görülen kesitini doğru başlığa bağla. Gözlemi ve öneriyi ayır. '
                         'Her öneriye kaynak, risk, ölçülebilir deney ve izin sınırı ekle.'})
        self.api('/api/ajan-beceri-onay',{'id':proposed['id'],'confirmed':True})
        store=self.fx.base / 'data'
        archive=self.fx.base / 'gel005-backup.zip'
        target=self.fx.base / 'restored'
        export_archive(store,archive)
        import_archive(archive,target)
        with sqlite3.connect(target/'atolye.sqlite3') as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM guide_proposals').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM inspiration_atoms').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM development_evidence').fetchone()[0],1)
            self.assertGreater(db.execute('SELECT COUNT(*) FROM development_register').fetchone()[0],24)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM agent_skill_bindings').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM agent_skill_versions').fetchone()[0],1)

    def test_new_meczup_ui_buttons_and_static_script_are_delivered(self):
        with urlopen(Request(self.fx.address+'/'),timeout=5) as reply:
            html=reply.read().decode('utf-8')
        for marker in ('id="open-guide"','id="open-atlas"','id="open-development"',
                       'src="/gel005.js"'):
            self.assertIn(marker,html)
        with urlopen(Request(self.fx.address+'/gel005.js'),timeout=5) as reply:
            code=reply.read().decode('utf-8')
        self.assertIn('async function showGuide()',code)
        self.assertIn('async function showInspirationAtlas(',code)
        self.assertIn('async function showDevelopmentAudit()',code)

    def test_owner_only_endpoints_do_not_open_phone_access(self):
        for endpoint in ('/api/rehber-durum','/api/esin-atlasi?work='+self.research,
                         '/api/gelisim-kayitlari'):
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(self.fx.address+endpoint),timeout=5)
            self.assertEqual(error.exception.code,401)


if __name__=='__main__': unittest.main()
