"""GEL-009: Crossref metadata search stays opt-in and cannot fake source reading."""
import unittest
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from unittest.mock import patch

import atolye
import test_workflow_operations as fixtures


class CrossrefAtlasTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.api=self.fx.api
        self.work=self.api('/api/eser',{'title':'Araştırma notları','kind':'Araştırma','rooms':['Tasarı']})['id']

    def listing(self):
        return self.api('/api/esin-atlasi?'+urlencode({'work':self.work}))

    def test_public_search_returns_bounded_metadata_without_auto_import(self):
        metadata=[{'title':'Açık kaynaklı notasyon çalışması','url':'https://doi.org/10.1234/abc',
                   'journal':'Araştırma Dergisi','date':'2026-09-01'}]
        with patch.object(atolye,'public_research',return_value=metadata) as search:
            found=self.api('/api/acik-kaynak',{'query':'notasyon'})
            search.assert_called_once_with('notasyon')
        self.assertEqual(found['items'],metadata)
        self.assertEqual(self.listing()['sources'],[])
        self.assertEqual(self.listing()['atoms'],[])

    def test_explicit_user_import_stays_link_only_and_idempotent(self):
        info={'work':self.work,'title':'Açık kaynaklı notasyon çalışması',
              'url':'https://doi.org/10.1234/abc','kind':'article',
              'access_state':'link_only','evidence':''}
        first=self.api('/api/esin-kaynak',info)
        self.assertFalse(first['duplicate'])
        self.assertTrue(self.api('/api/esin-kaynak',info)['duplicate'])
        saved=self.listing()['sources']
        self.assertEqual(len(saved),1)
        self.assertEqual(saved[0]['access_state'],'link_only')
        self.assertEqual(saved[0]['evidence'],'')
        self.assertEqual(self.listing()['atoms'],[])

    def test_import_cannot_claim_user_read_source_without_evidence(self):
        self.fx.rejected('/api/esin-kaynak',{'work':self.work,'title':'Hayalî içerik',
          'url':'https://doi.org/10.1234/abc','kind':'article',
          'access_state':'source_checked_by_user','evidence':''})
        self.assertEqual(self.listing()['sources'],[])

    def test_atlas_ui_explicit_query_and_save_controls_are_separate(self):
        with urlopen(Request(self.fx.address+'/gel005.js'),timeout=5) as reply:
            script=reply.read().decode()
        self.assertIn("api('/api/acik-kaynak',{query:phrase})",script)
        self.assertIn("api('/api/esin-kaynak',{work,title,url:link,kind:'article'",script)
        self.assertIn("access_state:'link_only'",script)
        self.assertIn("Yalnız bibliyografik kayıt bulundu",script)
        self.assertNotIn("eval(",script)


if __name__=='__main__':
    unittest.main()
