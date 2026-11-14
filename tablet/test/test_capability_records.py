"""Verify the persisted results behind the capability audit with fixture data."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import paper_portfolio
import test_workflow_operations as fixtures


class CapabilityRecordsTest(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.api = self.fixture.api
        self.work = self.fixture.work

    def test_opportunity_archive_updates_without_duplicate(self):
        payload = {'action':'save','title':'Deneme edebiyat çağrısı','url':'https://example.org/cagri',
                   'checked':'2026-11-14','due':'2026-12-01','note':'Yalnız deneme koşulları.'}
        self.api('/api/firsatlar', payload)
        self.api('/api/firsatlar', {**payload, 'note':'Güncel deneme koşulu.'})
        items = self.api('/api/firsatlar')['items']
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['note'], 'Güncel deneme koşulu.')
        self.api('/api/firsatlar', {'action':'archive','id':items[0]['id']})
        self.assertEqual(self.api('/api/firsatlar')['items'][0]['archived'], 1)
        self.api('/api/firsatlar', {'action':'restore','id':items[0]['id']})
        self.assertEqual(self.api('/api/firsatlar')['items'][0]['archived'], 0)

    def test_fed_snapshot_survives_source_error(self):
        fixture = [{'title':'Yerel Fed deneme duyurusu','url':'https://www.federalreserve.gov/deneme.htm',
                    'date':'Sat, 14 Nov 2026 10:00:00 GMT'}]
        with patch.object(atolye, 'fed_feed', return_value=fixture):
            first = self.api('/api/kaynak-tara', {})
        self.assertEqual(first['items'], fixture)
        with patch.object(atolye, 'fed_feed', side_effect=RuntimeError('Deneme kaynak kesintisi')):
            self.api('/api/kaynak-tara', {})
        saved = self.api('/api/kaynak-tara')
        self.assertEqual(saved['items'], fixture)
        self.assertEqual(saved['error'], 'Deneme kaynak kesintisi')

    def test_finance_backtest_and_paper_trade_persist_without_broker(self):
        self.api('/api/eser', {'id':self.work,'title':'Finans denemesi','kind':'Araştırma','rooms':['finance']})
        content = 'tarih,open,close\n' + ''.join(f'2026-01-{day:02d},100,{100 + day * 10}\n' for day in range(1, 11))
        asset = self.fixture.asset('deneme.csv', content.encode())
        report = self.api('/api/strateji-dene', {'work':self.work,'room':'finance','asset':asset,
            'fast':2,'slow':3,'cost':100,'holdout':False})
        self.assertEqual((report['fills'][0]['day'], report['fills'][0]['price']), ('2026-01-04',100))
        with atolye.database() as db:
            saved = json.loads(db.execute('SELECT result FROM strategy_test').fetchone()[0])
        self.assertEqual(saved, report)
        market = {'price':'100','bid':'99','ask':'101','fresh':True,'observed':atolye.now()}
        trade = {'id':'a' * 32,'work':self.work,'symbol':'BTC-USD','side':'Alış','quantity':'1'}
        with patch.object(paper_portfolio, 'quote', return_value=market) as quote:
            self.api('/api/sanal-islem', trade)
            self.api('/api/sanal-islem', trade)
            quote.assert_called_once()
            self.fixture.rejected('/api/sanal-islem', {**trade,'id':'b' * 32,'side':'Satış','quantity':'2'})
        book = self.api('/api/sanal-portfoy?' + urlencode({'work':self.work}))
        self.assertEqual(book['cash'], paper_portfolio.START_CASH - 10100)
        self.assertEqual(len(book['trades']), 1)
        self.assertEqual(book['positions'][0]['quantity'], 100000000)

    def test_private_context_must_match_preview_before_model_call(self):
        self.enterContext(patch.object(atolye, 'API_KEY', 'local-test-key'))
        asset = self.fixture.asset('deneme-ozel.txt', 'Yalnız test için özel metin.'.encode())
        scope = {'work':self.work,'room':'Müzisyen','agent':'Müzisyen'}
        self.api('/api/hafiza', {**scope,'kind':'Karar','note':'Deneme akustik tercihi.'})
        payload = {**scope,'message':'Deneme tercihimi değerlendir.','assets':[asset], 'mode':'gemini',
                   'model':'hafif','include_memory':True,'include_history':False}
        preview = self.api('/api/sohbet-onizle', payload)
        self.assertIn('özel metin', preview['prompt'])
        with patch.object(atolye, 'ask_gemini', return_value='[{"agent":"Müzisyen","text":"Yerel test yanıtı."}]') as model:
            self.fixture.rejected('/api/sohbet', payload)
            self.api('/api/hafiza', {**scope,'kind':'Karar','note':'İkinci deneme tercihi.'})
            self.fixture.rejected('/api/sohbet', {**payload,'approval':preview['approval'],'request_id':preview['request_id']})
            model.assert_not_called()
            current = self.api('/api/sohbet-onizle', payload)
            turn = self.api('/api/sohbet', {**payload,'approval':current['approval'],'request_id':current['request_id']})['id']
            model.assert_called_once()
        with atolye.database() as db:
            row = db.execute('SELECT replies,references_used FROM conversation WHERE id=?', (turn,)).fetchone()
        self.assertEqual(json.loads(row['replies'])[0]['text'], 'Yerel test yanıtı.')
        self.assertEqual(len(json.loads(row['references_used'])), 2)
