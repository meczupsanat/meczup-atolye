import hashlib
import unittest
import uuid

import test_workflow_operations as fixtures
import atolye
import studio_automation as auto


class FinanceAuditTest(unittest.TestCase):
    def setUp(self):
        self.fx=fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution');self.fx.setUp();self.addCleanup(self.fx.doCleanups)
        self.work=self.fx.work;self.fx.api('/api/eser',{'id':self.work,'title':'Kişisel piyasa denemesi','kind':'Araştırma','rooms':['finance','ledger']})

    def action(self,action,**data):return self.fx.api('/api/finans-islem',{'action':action,'work':self.work,'request_id':uuid.uuid4().hex,**data})

    def test_official_event_assessment_notice_and_counter_thesis_persist(self):
        with atolye.database() as db:
            event=auto.ingest(db,{'id':'f'*32,'kind':'Resmi veri'},[{'key':'fed-1','title':'Fed deneme kararı','url':'https://www.federalreserve.gov/deneme.htm','published':'2026-11-16','body':'Yalnız test verisi.'}],self.work,'finance')[0]
        fields={'event':event,'affected':'USD, altın, BTC','analysis':'Faiz koşuluna bağlı senaryo.','counter':'Enflasyon sürprizi bu fikri bozabilir.','fresh_until':'2099-01-01T00:00:00+00:00'}
        first=self.action('assessment',**fields);second=self.action('assessment',**fields);self.assertEqual(first['id'],second['id'])
        listed=self.fx.api('/api/finans-denetim?work='+self.work);self.assertEqual(len(listed['assessments']),1);self.assertEqual(listed['assessments'][0]['source_hash'],first['source_hash'])

    def test_versioned_same_data_backtest_and_slippage(self):
        strategy=self.action('strategy',version=0,title='İki ortalama',fast=2,slow=3,commission_bps=10,slippage_bps=50,counter='Yatay piyasada başarısız olabilir.',invalidates='Düşüş/likidite koşulu değişirse.')
        raw=('tarih,open,close\n'+''.join(f'2026-01-{i:02d},100,{100+i*2}\n' for i in range(1,26))).encode();asset=self.fx.asset('veri.csv',raw)
        a=self.action('backtest',version=1,asset=asset,holdout=True);b=self.action('backtest',version=1,asset=asset,holdout=True)
        self.assertEqual(a['result'],b['result']);self.assertEqual(a['data_sha256'],hashlib.sha256(raw).hexdigest());self.assertEqual(a['result']['fills'][0]['price'],100.49999999999999)
        self.assertTrue(a['result']['holdout']);self.assertGreater(a['result']['evaluated_bars'],0)

    def test_document_duplicate_is_proposal_and_usage_units_stay_separate(self):
        asset=self.fx.asset('fatura.txt',b'only fixture invoice')
        fields={'asset':asset,'currency':'TRY','amount':'100.50','counterparty':'Örnek','subject':'Kurgu','note':'Yerel test'}
        first=self.action('expense',**fields);second=self.action('expense',**fields);self.assertEqual(second['duplicate'],first['id'])
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM accounting_documents').fetchone()[0],1)
        self.action('usage',subject='Flow denemesi',unit='Flow kredisi',estimate='10',reserved='',provider_report='bilinmiyor',confirmed='',currency='kredi',source='Elle kayıt')
        self.action('usage',subject='Gemini denemesi',unit='API token',estimate='bilinmiyor',reserved='',provider_report='',confirmed='',currency='USD',source='Elle kayıt')
        with atolye.database() as db:self.assertEqual(db.execute('SELECT COUNT(DISTINCT currency) FROM usage_records').fetchone()[0],2)
