"""Yol haritası 28: Sonraki tur önerileri ayda bir paket olur; sahibin seçtiği GitHub'a iş olarak gider."""
import unittest
import unittest.mock as mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

import atolye
import github_issues
import owner_actions
import scope_brake
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)


def sweep(db, now):
    with mock.patch.object(owner_actions, '_sweep_junk', return_value=None), \
            mock.patch.object(owner_actions, '_sweep_empty_works', return_value=[]), \
            mock.patch.object(owner_actions, '_paid_key', return_value=False):
        return owner_actions.sweep(db, now)


class IdeaPackageTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)
        self.work = self.fx.api('/api/eser', {'title': 'Gizli Kitap', 'kind': 'Kitap', 'rooms': ['Kurgu']})['id']
        with atolye.database() as db:
            scope_brake.capture(db, 'Sonraki tur önerisi: Telefon ekranına sesli özet eklensin.', source='Meczup')
            scope_brake.capture_answers(db, [{'agent': 'Video Kurgucusu',
                                              'text': 'Uygulamaya otomatik renk eşleme modülü eklenebilir.'}],
                                        source='Oda sohbeti', work=self.work, room='Kurgu')

    def package_rows(self, db):
        return [i for i in owner_actions.pending(db, 'tablet') if i['remedy'] == 'oneri_paketi']

    def test_monthly_package_opens_one_today_row_then_waits_thirty_days(self):
        with atolye.database() as db:
            sweep(db, NOW)
            rows = self.package_rows(db)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['title'], 'Bu ayın Atölye önerileri hazır: 2 öneri')
            self.assertEqual((rows[0]['apply_label'], rows[0]['client_open']), ('Paketi aç', 'sonraki-tur'))
            self.assertFalse([i for i in owner_actions.pending(db, 'phone') if i['remedy'] == 'oneri_paketi'])
            # Ay dolmadan yeni öneri gelse de ikinci paket açılmaz.
            scope_brake.capture(db, 'Sonraki tur önerisi: Karanlık mod eklensin.', source='Meczup')
            sweep(db, NOW + timedelta(days=10))
            self.assertEqual(len(self.package_rows(db)), 1)
            # Ay dolunca yalnız paketsiz öneriler yeni pakete girer; eski satır yerini yenisine bırakır.
            sweep(db, NOW + timedelta(days=31))
            rows = self.package_rows(db)
            self.assertEqual([r['title'] for r in rows], ['Bu ayın Atölye önerileri hazır: 1 öneri'])
        listed = self.fx.api('/api/sonraki-tur')
        current = [i['text'] for i in listed['items'] if i['package'] == listed['package']]
        self.assertEqual(current, ['Karanlık mod eklensin.'])

    def test_no_ideas_no_package_and_dismissed_ones_stay_out(self):
        with atolye.database() as db:
            for row in db.execute('SELECT id FROM next_round_ideas').fetchall():
                scope_brake.decide(db, {'id': row['id'], 'action': 'dismiss'})
            self.assertIsNone(scope_brake.monthly_package(db, NOW))
            sweep(db, NOW)
            self.assertFalse(self.package_rows(db))

    def test_owner_choice_goes_to_github_without_work_title_or_agent(self):
        item = next(i for i in self.fx.api('/api/sonraki-tur')['items'] if i['room'] == 'Kurgu')
        sent = []

        def requester(url, token, payload):
            sent.append((url, payload))
            return {'html_url': 'https://github.com/meczupsanat/meczup-atolye/issues/61', 'number': 61}

        with mock.patch.object(github_issues.secret_store, 'get_secret',
                               return_value={'repo': 'meczupsanat/meczup-atolye', 'token': 'github_pat_' + 'x' * 30}):
            result = atolye.next_round_to_github({'id': item['id']}, requester=requester)
        self.assertEqual(result['number'], 61)
        url, payload = sent[0]
        self.assertTrue(url.endswith('/repos/meczupsanat/meczup-atolye/issues'))
        self.assertTrue(payload['title'].startswith('Sonraki tur: Uygulamaya otomatik renk eşleme'))
        self.assertIn('Oda sohbeti', payload['body'])
        self.assertNotIn('Gizli Kitap', payload['title'] + payload['body'])
        self.assertNotIn('Video Kurgucusu', payload['title'] + payload['body'])
        after = next(i for i in self.fx.api('/api/sonraki-tur')['items'] if i['id'] == item['id'])
        self.assertEqual((after['state'], after['issue_url']),
                         ('promoted', 'https://github.com/meczupsanat/meczup-atolye/issues/61'))
        # İkinci kez gönderilmez; gönderilen öneri sonraki pakete girmez.
        with self.assertRaises(ValueError):
            atolye.next_round_to_github({'id': item['id']}, requester=requester)
        self.assertEqual(len(sent), 1)

    def test_without_github_connection_nothing_is_marked(self):
        item = self.fx.api('/api/sonraki-tur')['items'][0]
        with mock.patch.object(github_issues.secret_store, 'get_secret', return_value={}):
            with self.assertRaises(ValueError):
                atolye.next_round_to_github({'id': item['id']})
        after = next(i for i in self.fx.api('/api/sonraki-tur')['items'] if i['id'] == item['id'])
        self.assertEqual((after['state'], after['issue_url']), ('new', ''))

    def test_front_end_offers_send_only_when_connected_and_opens_box_from_today(self):
        js = (WEB / 'kayitlar.js').read_text(encoding='utf-8')
        self.assertIn("github.connected && !item.issue_url", js)
        self.assertIn("decide('github', 'GitHub’a iş olarak gönder')", js)
        self.assertIn('Bu ayın paketinde · ', js)
        self.assertIn('async function openNextRound()', js)
        calisma = (WEB / 'calisma.js').read_text(encoding='utf-8')
        self.assertIn("item.client_open === 'sonraki-tur'", calisma)


if __name__ == '__main__':
    unittest.main()
