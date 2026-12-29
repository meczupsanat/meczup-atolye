import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'sunucu'))
import atolye
import model_usage
import workspace_tools as studio


class ModelUsageTest(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY='test'))
        atolye.initialize()
        with atolye.database() as db:
            self.work = studio.project(db, {'title': 'Eşik', 'kind': 'Şarkı', 'rooms': ['Müzisyen']})
        self.model = atolye.MODELS['hafif']

    def budget(self, amount):
        with atolye.database() as db:
            model_usage.save_budget(db, {'work': self.work, 'micros': amount})

    def test_budget_and_usage_including_thoughts(self):
        answer = {'usageMetadata': {'promptTokenCount': 100, 'candidatesTokenCount': 20, 'thoughtsTokenCount': 30},
                  'candidates': [{'content': {'parts': [{'text': 'Taslak'}]}}]}
        # L5 (Ö46): ücretsiz anahtarla çağrı 0 $ yazılır; tarife ve düşünme payı ücretli (faturalı) anahtarla sınanır.
        self.enterContext(patch.object(atolye, 'API_KEY_PAID', 'test'))
        self.budget(0)
        with patch.object(atolye, 'gemini_request') as request:
            with self.assertRaisesRegex(RuntimeError, 'bütçesi'):
                atolye.ask_gemini(self.model, 'Örnek', self.work)
            request.assert_not_called()
        self.budget(30_000)  # üst sınır 8192 tokenla ayrılır (Tur 2), gerçek kullanım aşağıda
        # L5 (Ö16): metin isteminde ayrı token sayımı yok; üst sınır yerelde (bayt + 512).
        with patch.object(atolye, 'gemini_request', side_effect=[answer]) as request:
            self.assertEqual(atolye.ask_gemini(self.model, 'Örnek', self.work), 'Taslak')
            self.assertEqual([call.args[1] for call in request.call_args_list], ['generateContent'])
        with atolye.database() as db:
            row = db.execute("SELECT * FROM model_usage WHERE state='Tamamlandı'").fetchone()
            self.assertEqual((row['work'], row['micros'], row['input_tokens'], row['output_tokens']),
                             (self.work, 155, 100, 50))

    def test_parallel_reservation_and_interruption(self):
        self.budget(100)
        reserved = Event()
        release = Event()

        def first():
            with model_usage.reserve(atolye.database, self.work, '', 'Sohbet', self.model, 80):
                reserved.set()
                if not release.wait(3):
                    raise TimeoutError()

        with ThreadPoolExecutor() as pool:
            running = pool.submit(first)
            try:
                self.assertTrue(reserved.wait(3))
                with self.assertRaisesRegex(RuntimeError, 'bütçesi'):
                    with model_usage.reserve(atolye.database, self.work, '', 'Sohbet', self.model, 30):
                        self.fail('İkinci çağrı bütçeyi aştı.')
            finally:
                release.set()
            running.result()
        with atolye.database() as db:
            unknown = db.execute("SELECT id FROM model_usage WHERE state='Belirsiz'").fetchone()
            model_usage.reconcile(db, {'id': unknown['id'], 'micros': 10, 'note': 'Deneme teyidi'})
            model_usage.record(db, 'crashed', self.work, '', 'Sohbet', self.model, 'Çalışıyor', 40)
        atolye.initialize()
        with atolye.database() as db:
            row = db.execute("SELECT state,micros FROM model_usage WHERE id='crashed'").fetchone()
            self.assertEqual(tuple(row), ('Belirsiz', 40))

    def test_missed_live_publication_needs_new_approval(self):
        past = (datetime.now(timezone.utc) - timedelta(seconds=5)).isoformat(timespec='microseconds')
        future = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(timespec='microseconds')
        with atolye.database() as db:
            original = studio.insert_publication(db, 'X', 'test', 'Deneme', 'İçerik', None, None, past, None, 'live')
            db.execute("UPDATE publication SET status='Planlandı' WHERE id=?", (original,))
        atolye.initialize()
        with patch.object(atolye, 'send_publication', side_effect=AssertionError('Yayın gönderildi')):
            atolye.publication_tick()
        with atolye.database() as db:
            self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?', (original,)).fetchone()[0],
                             'Yayın saati geçti')
            payload = {'copy_source': original, 'platform': 'X', 'mode': 'live', 'account': 'test',
                       'title': 'Deneme', 'body': 'İçerik', 'due': future}
            copy = studio.save_publication(db, payload, 'test')
            self.assertEqual(db.execute('SELECT status FROM publication WHERE id=?', (copy,)).fetchone()[0],
                             'Onay bekliyor')
            self.assertEqual(studio.existing_publication_copy(db, payload)['id'], copy)
