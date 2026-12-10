"""M21-d · Google raporları bağlı hesaptan kendiliğinden gelir; belirteç istenmez; sohbetten de getirilir."""
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import test_workflow_operations as fixtures
import atolye
import dis_servisler
import google_reports
import social_accounts
import sohbet_eylem
from oauth_refresh import ConnectionRequired


class FakeGoogle:
    def __init__(self):
        self.calls = []

    def __call__(self, url, token, payload=None, headers=None):
        self.calls.append(url)
        if url.endswith('/webmasters/v3/sites'):
            return {'siteEntry': [{'siteUrl': 'sc-domain:meczup.com', 'permissionLevel': 'siteOwner'},
                                  {'siteUrl': 'https://yabanci.com/', 'permissionLevel': 'siteUnverifiedUser'}]}
        if 'searchAnalytics' in url:
            return {'rows': [{'keys': ['meczup şiir'], 'clicks': 12, 'impressions': 300, 'ctr': 0.04, 'position': 3.2}]}
        if url.endswith('adsense.googleapis.com/v2/accounts'):
            return {'accounts': [{'name': 'accounts/pub-1234567890123456'}]}
        if 'reports:generate' in url:
            return {'headers': [{'name': 'DATE'}, {'name': 'ESTIMATED_EARNINGS', 'currencyCode': 'TRY'}],
                    'rows': [{'cells': [{'value': '2026-12-01'}, {'value': '4.20'}]}]}
        if 'googleAds:search' in url:
            self.ads_headers = headers
            return {'results': [{'campaign': {'name': 'Eşik'}, 'metrics': {'impressions': '10', 'clicks': '2', 'costMicros': '500000'},
                                 'customer': {'currencyCode': 'TRY'}}]}
        if url.startswith('https://gmail.googleapis.com') and '?labelIds' in url:
            return {'messages': [{'id': 'm1'}]}
        if url.startswith('https://gmail.googleapis.com'):
            return {'snippet': 'Merhaba', 'payload': {'headers': [{'name': 'From', 'value': 'a@b.com'},
                                                               {'name': 'Subject', 'value': 'İş birliği'}]}}
        raise AssertionError(url)


class M21dGoogleRaporTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.google = FakeGoogle()
        self.missing = set()
        patch.object(google_reports, 'request', self.google).start()
        patch.object(dis_servisler, 'google_token', self.token).start()
        self.addCleanup(patch.stopall)

    def token(self, db, folder, need):
        if need in self.missing:
            raise ConnectionRequired(f'Google izni eksik: {dis_servisler.NEEDS[need][1]}.')
        return 'ya29-bagli'

    def refresh(self, **kw):
        return google_reports.refresh(atolye.database, atolye.DB.parent, **kw)

    def latest(self):
        with atolye.database() as db:
            return google_reports.latest(db)

    def test_connected_account_fills_reports_once_a_day(self):
        self.missing = {'adsense'}
        self.assertEqual(self.refresh(), 2)  # Search Console + Gmail; AdSense izni yok, Ads belirteci yok
        found = self.latest()
        self.assertEqual({(i['service'], i['target']) for i in found['items']}, {('search', 'sc-domain:meczup.com'), ('gmail', '')})
        notes = {w['service']: w['note'] for w in found['waiting']}
        self.assertIn('AdSense raporları', notes['adsense'])
        self.assertIn('geliştirici belirteci yok', notes['ads'])
        calls = len(self.google.calls)
        self.assertEqual(self.refresh(), 0)  # 20 saat dolmadan yeniden çağrı yok
        self.assertEqual(len(self.google.calls), calls)
        self.missing = set()
        later = datetime.now(timezone.utc) + timedelta(hours=21)
        self.assertEqual(self.refresh(now=later), 3)
        self.assertIn('adsense', {i['service'] for i in self.latest()['items']})
        self.assertNotIn('adsense', {w['service'] for w in self.latest()['waiting']})

    def test_screen_needs_no_token_and_ads_token_is_kept_once(self):
        out = self.fx.api('/api/google-rapor', {'action': 'latest'})
        self.assertTrue(any(i['service'] == 'search' for i in out['items']))
        report = self.fx.api('/api/google-rapor', {'service': 'ads', 'target': '123-456-7890', 'developer_token': 'dev_tok'})
        self.assertEqual(report['rows'][0][0], 'Eşik')
        self.assertEqual(google_reports.ads_config(atolye.DB.parent)['customer'], '1234567890')
        self.assertEqual(self.refresh(only='ads', force=True), 1)
        self.assertEqual(self.google.ads_headers['developer-token'], 'dev_tok')
        source = (Path(atolye.__file__).parent / 'web' / 'calisma.js').read_text(encoding='utf-8')
        self.assertNotIn('Google OAuth erişim belirteci', source)
        self.assertIn("api('/api/google-rapor', {action:'latest'})", source)
        for scope in ('webmasters.readonly', 'adsense.readonly'):
            self.assertIn(scope, social_accounts.OAUTH_PROVIDERS['youtube']['scopes'])

    def test_chat_brings_report(self):
        text, _ = sohbet_eylem.from_reply(atolye.database, 'Bakıyorum. ⟦kaydet|rapor||Search Console⟧',
                                          conversation='c1')
        self.assertIn('Search Console · sc-domain:meczup.com', text)
        self.assertIn('meczup şiir · 12 · 300', text)
        self.missing = {'gmail_read'}
        text, _ = sohbet_eylem.from_reply(atolye.database, '⟦kaydet|rapor||gelen kutusu⟧', conversation='c2')
        self.assertIn('Gmail gelen kutusu raporunu getiremedim: Google izni eksik', text)


if __name__ == '__main__':
    unittest.main()
