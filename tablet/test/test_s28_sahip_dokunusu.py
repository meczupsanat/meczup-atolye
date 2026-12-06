"""S28: sahip dokunuşu ölçümü ve odaların haftalık otomasyon önerileri."""
import sqlite3
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import owner_touch
import scope_brake
import workspace_tools as studio
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

MONDAY = datetime(2026, 12, 7, 9, 30).astimezone().astimezone(timezone.utc)  # yerel Pazartesi 09:30


class ClassifyTests(unittest.TestCase):
    def test_labels_map_to_categories(self):
        cases = {
            'Onayla': 'onay', 'Reddet': 'onay', 'Sürüm 2’i indir': 'onay', 'Bu ay devam et': 'onay',
            'Geri al': 'duzeltme', 'Düzelt': 'duzeltme', 'Yeniden dene': 'yeniden', 'Yine de yerleştir': 'yeniden',
            'Suno’yu bağla': 'baglanti', 'Telefonu eşleştir': 'baglanti', 'Dosya ekle': 'elle',
            'Klibi getir': 'elle', 'Gönder': 'talimat', 'İş olarak başlat': 'talimat', 'Kaydet': 'elle',
        }
        for label, category in cases.items():
            self.assertEqual(owner_touch.classify(label), category, label)
        self.assertEqual(owner_touch.classify('Kurgu', tag='summary'), 'gezinme')
        self.assertEqual(owner_touch.classify('Müzik', nav=True), 'gezinme')
        self.assertEqual(owner_touch.classify('▷'), 'diger')


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        owner_touch.initialize(self.db)
        scope_brake.initialize(self.db)

    def tearDown(self):
        self.db.close()

    @contextmanager
    def database(self):
        with self.db:
            yield self.db

    def _touch(self, label, n=1, **extra):
        owner_touch.record(self.db, {'touches': [{'label': label, 'screen': 'Bugün', **extra} for _ in range(n)]})

    def test_only_counts_are_stored_and_always_approval_is_protected(self):
        self._touch('Onayla', 2, card='today-card', room='social', reason='Her zaman onay: Ana eser yayını')
        self._touch('Onayla', 1, card='today-card', room='social', reason='Onayına geldi: …')
        self._touch('Geri al', 1, room='Kurgu', work='w1')
        columns = [r[1] for r in self.db.execute('PRAGMA table_info(owner_touches)')]
        self.assertNotIn('label', columns)
        s = owner_touch.summary(self.db, 0)
        self.assertEqual((s['total'], s['protected'], s['categories']['onay']), (4, 2, 3))
        self.assertIn('Sahip dokunuşu: 4', s['line'])
        self.assertIn('2 korunan onay', s['line'])
        p = owner_touch.progress(self.db, 'w1')
        self.assertEqual((p['total'], p['automatable']), (1, 1))

    def test_weekly_proposal_goes_to_next_round_once_and_skips_protected(self):
        when = (MONDAY - timedelta(days=1)).isoformat(timespec='seconds')
        for label, card, room, reason in (('Yeniden dene', 'flow-card', 'Kurgu', ''),
                                          ('Onayla', 'publish-card', 'social', 'Her zaman onay: Ana eser yayını')):
            for _ in range(6):
                self.db.execute("INSERT INTO owner_touches(at,device,screen,card,category,protected,room) "
                                "VALUES(?,?,?,?,?,?,?)", (when, 'tablet', 'Bugün', card,
                                                         owner_touch.classify(label), int(bool(reason)), room))
        prompts = []

        def model(prompt):
            prompts.append(prompt)
            return '1: Flow klibi yön tutmadığında Kurgu sahneyi kendisi yeniden kırpsın. Sonra sorsun.'

        out = owner_touch.weekly(self.database, now=MONDAY, model_call=model, model_name='lite',
                                 room_labels={'Kurgu': 'Görsel ve Kurgu'})
        self.assertEqual([o['room'] for o in out], ['Kurgu'])  # korunan onay öneri konusu değil
        self.assertNotIn('publish-card', prompts[0])
        ideas = [dict(r) for r in self.db.execute('SELECT * FROM next_round_ideas')]
        self.assertEqual(len(ideas), 1)
        self.assertIn('Görsel ve Kurgu', ideas[0]['text'])
        self.assertIn('6 kez elle yeniden denendi', ideas[0]['text'])
        # aynı hafta ve sonraki hafta aynı grup tekrar önerilmez
        self.assertEqual(owner_touch.weekly(self.database, now=MONDAY, model_call=model), [])
        self.db.execute("DELETE FROM owner_touch_meta")
        self.assertEqual(owner_touch.weekly(self.database, now=MONDAY + timedelta(days=7), model_call=model), [])

    def test_without_model_local_text_and_not_before_monday_nine(self):
        when = (MONDAY - timedelta(days=2)).isoformat(timespec='seconds')
        for _ in range(5):
            self.db.execute("INSERT INTO owner_touches(at,device,screen,card,category,room) VALUES(?,?,?,?,?,?)",
                            (when, 'tablet', 'Müzik', 'suno-card', 'elle', 'Müzisyen'))
        self.assertEqual(owner_touch.weekly(self.database, now=MONDAY - timedelta(hours=2)), [])
        out = owner_touch.weekly(self.database, now=MONDAY, room_labels={'Müzisyen': 'Müzik Atölyesi'})
        self.assertEqual(len(out), 1)
        # M4/M9: iç kart anahtarı ekrana çıkmaz.
        self.assertIn('aynı ekranda 5 kez elle yapıldı', out[0]['text'])
        self.assertNotIn('suno-card', out[0]['text'])


class ApiTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_post_and_scorecard_line(self):
        saved = self.fx.api('/api/sahip-dokunusu', {'touches': [
            {'label': 'Onayla', 'screen': 'Bugün', 'card': 'today-card', 'room': 'Müzisyen'},
            {'label': 'Kurgu', 'tag': 'tab', 'screen': 'Atölye'}]})
        self.assertEqual(saved['saved'], 2)
        card = self.fx.api('/api/oda-karnesi?days=30')
        self.assertEqual(card['owner_touch']['total'], 2)
        self.assertEqual(card['owner_touch']['rooms'][0]['room'], 'Müzisyen')
        overview = self.fx.api('/api/sahip-dokunusu')
        self.assertEqual(overview['categories'], {'onay': 1, 'gezinme': 1})


if __name__ == '__main__':
    unittest.main()
