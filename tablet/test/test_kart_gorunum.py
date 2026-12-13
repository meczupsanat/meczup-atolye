"""Yol haritası 21: görülüp geçilen bilgi kartı "gelmesin mi?" önerisine döner; karar kartı hiç gizlenmez."""
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import kart_gorunum
import owner_actions

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)


def fresh_db():
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    owner_actions.initialize(db)
    kart_gorunum.initialize(db)
    return db


def seen_days(db, kind, days, opened_on=None):
    for offset in range(days):
        when = NOW - timedelta(days=offset)
        kart_gorunum.record(db, {'seen': [kind]}, now=when)
        if opened_on == offset:
            kart_gorunum.record(db, {'opened': kind}, now=when)


def sweep(db):
    import unittest.mock as mock
    with mock.patch.object(owner_actions, '_sweep_junk', return_value=None), \
            mock.patch.object(owner_actions, '_sweep_empty_works', return_value=[]), \
            mock.patch.object(owner_actions, '_paid_key', return_value=False):
        return owner_actions.sweep(db, NOW)


class CardViewTests(unittest.TestCase):
    def test_only_known_kinds_and_days_are_counted(self):
        db = fresh_db()
        kart_gorunum.record(db, {'seen': ['agent', 'agent', 'uydurma', 'plan_wait']}, now=NOW)
        rows = {r['kind']: r['views'] for r in db.execute('SELECT kind, views FROM card_views')}
        self.assertEqual(rows, {'agent': 1, 'plan_wait': 1})
        with self.assertRaises(ValueError):
            kart_gorunum.record(db, ['agent'])

    def test_seen_seven_days_never_opened_becomes_a_suggestion(self):
        db = fresh_db()
        seen_days(db, 'plan_wait', 8)
        seen_days(db, 'agent', 8, opened_on=3)   # açıldı: öneri yok
        seen_days(db, 'hierarchy', 5)            # az gün: öneri yok
        self.assertEqual(kart_gorunum.passed(db, NOW), [('plan_wait', 8)])
        opened = sweep(db)
        self.assertEqual(len(opened), 1)
        item = next(i for i in owner_actions.pending(db) if i['remedy'] == 'kart_gizle')
        self.assertIn('Plan bekleyen iş', item['title'])
        self.assertIn('8 gününde', item['detail'])
        self.assertEqual(item['apply_label'], 'Gelmesin')
        # Açık öneri varken ikinci tur yeni satır açmaz.
        self.assertEqual(sweep(db), [])

    def test_apply_hides_only_info_cards_and_undo_brings_them_back(self):
        db = fresh_db()
        seen_days(db, 'agent', 7)
        sweep(db)
        key = next(i['key'] for i in owner_actions.pending(db) if i['remedy'] == 'kart_gizle')
        owner_actions.decide(db, key, 'apply')
        items = [{'kind': 'agent', 'id': 'a', 'lane': 'running'},
                 {'kind': 'agent', 'id': 'b', 'lane': 'blocked'},
                 {'kind': 'agent', 'id': 'c', 'lane': 'approval'},
                 {'kind': 'team', 'id': 'd', 'lane': 'running'}]
        self.assertEqual([i['id'] for i in kart_gorunum.filter_items(db, items)], ['b', 'c', 'd'])
        undone = owner_actions.decide(db, key, 'undo')
        self.assertIn('Yürüyen ajan görevi', undone['text'])
        self.assertEqual(len(kart_gorunum.filter_items(db, items)), 4)
        # Geri alınan öneri 30 gün yeniden açılmaz.
        self.assertEqual(sweep(db), [])

    def test_decline_waits_thirty_days(self):
        db = fresh_db()
        seen_days(db, 'publication', 9)
        sweep(db)
        key = next(i['key'] for i in owner_actions.pending(db) if i['remedy'] == 'kart_gizle')
        owner_actions.decide(db, key, 'decline')
        self.assertEqual(sweep(db), [])

    def test_front_end_reports_only_the_running_lane(self):
        source = (WEB / 'calisma.js').read_text(encoding='utf-8')
        self.assertIn("if (lane.open && key === 'running') todayReportSeen(shown);", source)
        self.assertIn("api('/api/kart-gorunum', {opened: item.kind})", source)
        self.assertEqual(kart_gorunum.HIDEABLE_LANES, {'running'})


if __name__ == '__main__':
    unittest.main()
