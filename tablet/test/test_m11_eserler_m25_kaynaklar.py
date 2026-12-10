"""M11 (Eserler sadeleşsin + boş eser önerisi) ve M25 (Rutinler kaynak süzgeci)."""
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / 'scripts') not in sys.path:
    sys.path.insert(0, str(ROOT / 'scripts'))

import atolye
import ekran_envanteri
import owner_actions
import studio_automation as auto
import test_workflow_operations as fixtures


class M11EserlerVeM25KaynaklarTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def _create_work(self, title, kind='Video', rooms=None, days_ago=0):
        res = self.fx.api('/api/eser', {
            'title': title,
            'kind': kind,
            'rooms': rooms or ['Müzisyen'],
        })
        work_id = res['id']
        if days_ago:
            old_ts = (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat(timespec='seconds')
            with atolye.database() as db:
                db.execute('UPDATE works SET created=? WHERE id=?', (old_ts, work_id))
        return work_id

    def test_m11_empty_work_sweep_apply_undo_and_decline(self):
        old_ts = (datetime.now(timezone.utc) - timedelta(days=5)).isoformat(timespec='seconds')
        with atolye.database() as db:
            # Korunan "Eşik" eseri 5 günlük ve boş olsa bile önerilmez
            db.execute('UPDATE works SET created=? WHERE id=?', (old_ts, self.fx.work))

        senfoni_id = self._create_work('Senfoni', days_ago=5)
        yeni_id = self._create_work('Yeni Boş', days_ago=1)
        dolu_id = self._create_work('Dolu Eser', days_ago=5)
        self.fx.api('/api/eser-dosya?' + urlencode({'work': dolu_id, 'name': 'not.txt'}), binary=b'icinde dosya var')

        now = datetime.now(timezone.utc)
        with atolye.database() as db:
            opened = owner_actions.sweep(db, now=now)
            self.assertEqual(len(opened), 1)
            items = owner_actions.pending(db, 'tablet')
            bos_items = [x for x in items if x.get('remedy') == 'bos_eser']
            self.assertEqual(len(bos_items), 1)
            item = bos_items[0]
            self.assertEqual(item['apply_label'], 'Sil')
            self.assertIn('Senfoni', item['title'])
            self.assertTrue(item['key'].startswith('oto:'))
            self.assertNotIn(yeni_id, str(bos_items))
            self.assertNotIn(self.fx.work, str(bos_items))
            self.assertNotIn(dolu_id, str(bos_items))

            applied = owner_actions.decide(db, item['key'], 'apply')
            self.assertTrue(applied.get('ok'))
            self.assertIsNone(db.execute('SELECT id FROM works WHERE id=?', (senfoni_id,)).fetchone())

            undone = owner_actions.decide(db, item['key'], 'undo')
            self.assertTrue(undone.get('ok'))
            msg = undone.get('text') or ''
            self.assertIn('Senfoni', msg)
            self.assertIn('geri kondu', msg)
            self.assertIsNotNone(db.execute('SELECT id FROM works WHERE id=?', (senfoni_id,)).fetchone())

        # Reddedilince 30 gün bekler; 31. günde yeniden önerilir
        senfoni2_id = self._create_work('Senfoni 2', days_ago=5)
        with atolye.database() as db:
            owner_actions.sweep(db, now=now)
            item2 = [x for x in owner_actions.pending(db, 'tablet') if 'Senfoni 2' in x.get('title', '')][0]
            owner_actions.decide(db, item2['key'], 'decline')
            self.assertEqual(owner_actions.sweep(db, now=now + timedelta(days=1)), [])
            reopened = owner_actions.sweep(db, now=now + timedelta(days=31))
            self.assertTrue(reopened)
            self.assertIsNotNone(db.execute('SELECT id FROM works WHERE id=?', (senfoni2_id,)).fetchone())

    def test_m11_owner_direct_delete_and_undo_rejects_non_empty(self):
        empty_id = self._create_work('Geçici Eskiz', days_ago=0)
        res = self.fx.api('/api/eser', {'id': empty_id, 'action': 'delete'})
        self.assertTrue(res.get('ok'))
        self.assertTrue(str(res.get('id', '')).startswith('oto:'))
        with atolye.database() as db:
            self.assertIsNone(db.execute('SELECT id FROM works WHERE id=?', (empty_id,)).fetchone())
            undone = owner_actions.decide(db, res['id'], 'undo')
            msg = undone.get('text') or ''
            self.assertIn('Geçici Eskiz', msg)
            self.assertIsNotNone(db.execute('SELECT id FROM works WHERE id=?', (empty_id,)).fetchone())

        # Dosyası veya kampanyası olan eser doğrudan silinemez
        busy_asset_work = self._create_work('Dosyalı Eser')
        self.fx.api('/api/eser-dosya?' + urlencode({'work': busy_asset_work, 'name': 'ses.wav'}), binary=b'audio')
        self.fx.rejected('/api/eser', {'id': busy_asset_work, 'action': 'delete'})

        busy_campaign_work = self._create_work('Kampanyalı Eser')
        with atolye.database() as db:
            db.execute(
                "INSERT INTO campaigns(id, work, title, area, goal, audience, channel, metric, plan, partner, url, currency, budget, starts, ends, status, created) "
                "VALUES('cmp-1', ?, 'Kampanya', '', '', '', '', '', '', '', '', '', 0, '', '', 'Taslak', '2026-12-01')",
                (busy_campaign_work,),
            )
        self.fx.rejected('/api/eser', {'id': busy_campaign_work, 'action': 'delete'})

    def test_m25_useful_sources_first_and_one_tap_opportunity(self):
        self.fx.api('/api/eser', {'id': self.fx.work, 'title': 'Eşik', 'kind': 'Video', 'rooms': ['Kurgu', 'analysis']})
        self.fx.api('/api/rutin-islem', {
            'action': 'manual_event',
            'title': 'Yararlı Kaynak',
            'url': 'https://www.example.org/yararli',
            'kind': 'Topluluk sinyali',
            'body': 'Eşiğe uygun.',
        })
        self.fx.api('/api/rutin-islem', {
            'action': 'manual_event',
            'title': 'İkinci Kaynak',
            'url': 'https://www.example.org/ikinci',
            'kind': 'Resmi veri',
            'body': 'Daha yeni ama işaretli değil.',
        })
        with atolye.database() as db:
            rows = db.execute('SELECT id, title FROM source_events').fetchall()
            by_title = {r['title']: r['id'] for r in rows}
            auto.record_read(
                db,
                by_title['Yararlı Kaynak'],
                reviewed=True,
                keep=True,
                note='Analiz odası bu çağrıyı önceliklendirsin.',
            )
            auto.record_read(
                db,
                by_title['İkinci Kaynak'],
                reviewed=True,
                keep=False,
                note='Konu dışı.',
            )

        listed = self.fx.api('/api/rutinler')
        events = listed['events']
        self.assertEqual(events[0]['title'], 'Yararlı Kaynak')
        self.assertTrue(events[0]['reviewed'])
        self.assertTrue(events[0]['useful'])
        self.assertEqual(events[0]['meczup_note'], 'Analiz odası bu çağrıyı önceliklendirsin.')
        self.assertFalse(events[1]['useful'])

        # Tek dokunuş: room/reason/proposed gönderilmeden fırsata bağlanır
        linked = self.fx.api('/api/rutin-islem', {
            'action': 'opportunity',
            'id': events[0]['id'],
            'work': self.fx.work,
        })
        self.assertTrue(linked.get('opportunity'))
        with atolye.database() as db:
            opp = db.execute('SELECT work, room, reason, proposed FROM opportunities WHERE work=?', (self.fx.work,)).fetchone()
            self.assertIsNotNone(opp)
            self.assertEqual(opp['room'], 'analysis')
            self.assertIn('Analiz odası bu çağrıyı önceliklendirsin.', opp['reason'])
            self.assertTrue(opp['proposed'])

        # Eserin odalarında olmayan oda açıkça verilirse yine reddedilir
        self.fx.rejected('/api/rutin-islem', {
            'action': 'opportunity',
            'id': events[1]['id'],
            'work': self.fx.work,
            'room': 'marketing',
        })

    def test_m11_inventory_items_cleared(self):
        rows = ekran_envanteri.classify(ekran_envanteri.inventory())
        self.assertEqual([r for r in rows if r.get('madde') == 'M11'], [])


if __name__ == '__main__':
    unittest.main()
