"""L15: hata kaydı gerçek hataları göstersin.

Ö29: sayfa kapanınca ya da telefon ağdan çıkınca kopan bağlantı (BrokenPipe, /api/olaylar)
hata sayılmaz, cevap ikinci kez yazılmaya çalışılmaz; eski birikmiş kayıtlar açılışta temizlenir.
"""
import io
import sqlite3
import unittest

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


if __name__ == '__main__':
    unittest.main()
