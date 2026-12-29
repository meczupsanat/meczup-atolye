"""L15: hata kaydı gerçek hataları göstersin.

Ö29: sayfa kapanınca ya da telefon ağdan çıkınca kopan bağlantı (BrokenPipe, /api/olaylar)
hata sayılmaz, cevap ikinci kez yazılmaya çalışılmaz; eski birikmiş kayıtlar açılışta temizlenir.
Arka plan döngülerinde yakalanan hata hata kaydına "Arka plan işi" olarak yazılır (ağın olmaması hariç);
fiyat denetimi başarısızlıkta aralığı açar; Türkçe kipte ham İngilizce sistem hatası ekrana çıkmaz;
Java tarafında yakalanan yedek dışa/içe aktarım hatası da kayda gider.
"""
import io
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import error_log


class _GoneWriter(io.RawIOBase):
    def __init__(self, exc):
        self.exc = exc
        self.calls = 0

    def write(self, data):
        self.calls += 1
        raise self.exc


def _handler(writer):
    handler = atolye.Handler.__new__(atolye.Handler)
    handler.wfile = writer
    handler.request_version = 'HTTP/1.1'
    handler.requestline = 'GET /api/olaylar HTTP/1.1'
    handler.command = 'GET'
    handler.path = '/api/olaylar'
    handler.client_address = ('127.0.0.1', 1)
    handler.close_connection = False
    handler.log_request = lambda *a, **k: None
    return handler


class ClientGoneTests(unittest.TestCase):
    def test_reply_to_a_closed_page_is_not_an_error(self):
        for exc in (BrokenPipeError(32, 'Broken pipe'), ConnectionResetError(104, 'reset'),
                    ConnectionAbortedError(103, 'aborted')):
            with self.subTest(exc=type(exc).__name__):
                writer = _GoneWriter(exc)
                handler = _handler(writer)
                handler.reply(200, {'surum': 1})  # yükseltmez
                self.assertTrue(handler.close_connection)
                self.assertEqual(writer.calls, 1)  # ikinci kez yazmaya çalışmaz

    def _db(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        error_log.initialize(db)
        return db

    def test_client_gone_is_not_recorded_but_real_errors_are(self):
        db = self._db()
        self.assertIsNone(error_log.record_exception(db, BrokenPipeError(32, 'Broken pipe'), screen='/api/olaylar'))
        self.assertIsNone(error_log.record_exception(db, ConnectionResetError(104, 'reset')))
        self.assertIsNotNone(error_log.record_exception(db, ValueError('gerçek hata')))
        rows = [r['message'] for r in db.execute('SELECT message FROM app_errors')]
        self.assertEqual(rows, ['ValueError: gerçek hata'])

    def test_old_broken_pipe_rows_are_cleared_on_start(self):
        db = self._db()
        for message in ('BrokenPipeError: [Errno #] Broken pipe', 'ValueError: kalır'):
            db.execute("INSERT INTO app_errors(id,fingerprint,origin,version,message,first_seen,last_seen)"
                       " VALUES(?,?,?,?,?,?,?)", (message, message, 'server', 'x', message, 'a', 'a'))
        error_log.initialize(db)
        rows = [r['message'] for r in db.execute('SELECT message FROM app_errors')]
        self.assertEqual(rows, ['ValueError: kalır'])



class _Fresh(unittest.TestCase):
    def setUp(self):
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY=''))
        atolye._BACKGROUND_SEEN.clear()
        self.addCleanup(atolye._BACKGROUND_SEEN.clear)
        atolye.initialize()

    def errors(self):
        with atolye.database() as db:
            return [dict(r) for r in db.execute('SELECT origin,message,location,count FROM app_errors')]


class BackgroundFailureTests(_Fresh):
    def test_loop_error_is_recorded_once_per_window(self):
        def boom():
            raise ValueError('bozuk satır')
        for _ in range(3):
            try:
                boom()
            except ValueError as exc:
                atolye.background_failure('Oda taraması', exc, location='research_worker')
        rows = self.errors()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['origin'], 'worker')
        self.assertIn('Oda taraması: ValueError', rows[0]['message'])
        self.assertEqual(rows[0]['count'], 1)  # 5 dakikada bir kez

    def test_no_network_is_not_an_error(self):
        import socket
        for exc in (urllib.error.URLError(socket.gaierror(-2, 'Name or service not known')),
                    ConnectionResetError(), TimeoutError()):
            self.assertIsNone(atolye.background_failure('Finans masası', exc))
        self.assertIsNotNone(atolye.background_failure(
            'Finans masası', urllib.error.HTTPError('https://x', 401, 'yetki', None, None)))

    def test_research_loop_writes_swallowed_errors(self):
        stop = atolye.threading.Event()
        def radar(*a, **k):
            stop.set()
            raise KeyError('beklenmeyen')
        with patch.object(atolye, 'gemini_catalog_tick'), patch.object(atolye, 'free_key_billing_tick'), \
                patch.object(atolye.studio_automation, 'cycle'), \
                patch.object(atolye.character_engine, 'tasari_radar_cycle', side_effect=radar), \
                patch.object(atolye, 'yield_to_chat'):
            # ilk tur 8 sn bekler; bekleme kısaltılır, radar durdurma olayını kendisi kurar
            with patch.object(atolye.threading.Event, 'wait', lambda self, t=None: self.is_set()):
                atolye.research_worker(stop)
        self.assertTrue(any('Tasarı radarı: KeyError' in r['message'] for r in self.errors()))


class PriceWatchBackoffTests(_Fresh):
    def test_failure_widens_the_interval_and_success_resets_it(self):
        import price_watch
        now = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)
        calls = []
        def broken():
            calls.append(1)
            raise urllib.error.URLError('ağ yok')
        self.assertEqual(atolye.price_watch_tick(now, broken), [])
        self.assertEqual(atolye.price_watch_tick(now + timedelta(minutes=5), broken), [])
        self.assertEqual(len(calls), 1, '5 dakika sonra yeniden denenmez')
        atolye.price_watch_tick(now + timedelta(hours=1, minutes=1), broken)
        self.assertEqual(len(calls), 2)
        atolye.price_watch_tick(now + timedelta(hours=2), broken)
        self.assertEqual(len(calls), 2, 'ikinci başarısızlıktan sonra 2 saat')
        with atolye.database() as db:
            count, retry_at = price_watch.failed(db, now)
        self.assertEqual(count, 3)
        self.assertEqual(retry_at - now, timedelta(hours=4))
        with atolye.database() as db:
            for _ in range(10):
                count, retry_at = price_watch.failed(db, now)
        self.assertEqual(retry_at - now, timedelta(days=1), 'en çok bir gün')
        atolye.price_watch_tick(now + timedelta(days=2), lambda: '<html></html>')
        with atolye.database() as db:
            keys = {r[0] for r in db.execute('SELECT key FROM price_watch_state')}
        self.assertEqual(keys, {'checked'})
        self.assertEqual(self.errors(), [], 'ağın olmaması hata kaydına girmez')


class TurkishReasonTests(unittest.TestCase):
    def test_raw_system_text_becomes_turkish(self):
        cases = {
            '[Errno -2] Name or service not known': 'Adres bulunamadı',
            '<urlopen error [Errno 101] Network is unreachable>': 'Ağa ulaşılamadı',
            'HTTP Error 403: Forbidden': 'HTTP 403',
            'URLError': 'Ağa ulaşılamadı',
            'TimeoutError': 'zaman aşımı',
            'OSError': 'Dosya ya da ağ işlemi',
            'SomethingWeirdError: boom': 'Beklenmeyen',
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertIn(expected, error_log.plain(raw))
        for own in ('Parola yanlış.', 'Drive için Google hesabı bağlı değil', ''):
            self.assertEqual(error_log.plain(own), own)

    def test_agenda_feed_error_is_turkish(self):
        import character_engine
        data = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.multiple(atolye, DB=Path(data) / 'atolye.sqlite3', API_KEY=''))
        atolye.initialize()
        with atolye.database() as db:
            character_engine.list_agenda_feeds(db)
            feeds = character_engine.list_agenda_feeds(db)
        if not feeds:
            self.skipTest('varsayılan ek RSS kaynağı yok')
        def fail(url):
            raise urllib.error.URLError(OSError(-2, 'Name or service not known'))
        with atolye.database() as db:
            db.execute("UPDATE character_agenda_feeds SET enabled=1, next_due=''")
        character_engine.scan_agenda_feeds(atolye.database, limit=1, fetcher=fail)
        with atolye.database() as db:
            db.execute("UPDATE character_agenda_feeds SET last_error='[Errno -2] Name or service not known' "
                       "WHERE last_error=''")
            listed = character_engine.list_agenda_feeds(db)
        texts = [f['last_error'] for f in listed if f['last_error']]
        self.assertTrue(texts)
        for text in texts:
            self.assertNotIn('Errno', text)
            self.assertNotIn('Name or service', text)

    def test_backup_error_shows_turkish_but_logs_the_real_text(self):
        import nightly_backup
        source = Path(nightly_backup.__file__).read_text(encoding='utf-8')
        self.assertIn('error_log.sahibe(', source)  # Tur 1: yazılım hatası da Türkçe
        self.assertIn('on_error(raw if raw == message', source)


class JavaCaughtTests(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1] / 'app/src/main/java/sanat/meczup/tablet'

    def test_export_and_import_failures_are_noted(self):
        service = (self.ROOT / 'WorkshopService.java').read_text(encoding='utf-8')
        self.assertIn('CrashLog.caught(new File(getFilesDir(), "Meczup"), "yedek dışa aktarma", failure)', service)
        self.assertIn('CrashLog.caught(new File(getFilesDir(), "Meczup"), "yedek içe aktarma", failure)', service)

    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'Java yok')
    def test_caught_block_reaches_the_error_log(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        data = work / 'Meczup'
        (work / 'Dene.java').write_text(
            'package sanat.meczup.tablet;\n'
            'public class Dene { public static void main(String[] a) {\n'
            '  CrashLog.caught(new java.io.File(a[0]), "yedek dışa aktarma", new java.io.IOException("disk dolu"));\n'
            '}}\n', encoding='utf-8')
        subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(work / 'out'), str(self.ROOT / 'CrashLog.java'),
                        str(work / 'Dene.java')], check=True, capture_output=True)
        subprocess.run(['java', '-cp', str(work / 'out'), 'sanat.meczup.tablet.Dene', str(data)],
                       check=True, capture_output=True)
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        error_log.initialize(db)
        self.assertEqual(error_log.import_android_crashes(db, data), 1)
        row = db.execute('SELECT origin,screen,message FROM app_errors').fetchone()
        self.assertEqual(row['origin'], 'android')
        self.assertIn('yedek dışa aktarma', row['screen'])
        self.assertIn('IOException', row['message'])


if __name__ == '__main__':
    unittest.main()
