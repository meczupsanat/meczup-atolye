"""Yol haritası 1: "Yerel işlem tamamlanamadı" asıl hatayı gizlemesin.

Yakalanan yerel hata (veritabanı, dosya, eksik alan) hata kaydına (S20) yazılır ve ekrana
tek satır Türkçe neden gider.
"""
import errno
import json
import sqlite3
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import atolye
import error_log
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals


class LocalFailureReasonTests(unittest.TestCase):
    def test_each_kind_gets_a_turkish_reason(self):
        cases = [
            (sqlite3.OperationalError('database is locked'), 'meşguldü'),
            (sqlite3.OperationalError('no such table: x'), 'sürüm geçişi'),
            (sqlite3.IntegrityError('UNIQUE constraint failed'), 'aynı kayıt'),
            (KeyError('work'), '(work)'),
            (TypeError('bad'), 'beklenmeyen biçimde'),
            (FileNotFoundError(2, 'yok'), 'dosya bulunamadı'),
            (OSError(errno.ENOSPC, 'full'), 'yer kalmadı'),
            (TimeoutError('t'), 'zaman aşımı'),
        ]
        for exc, expected in cases:
            with self.subTest(exc=type(exc).__name__):
                reason = error_log.local_reason(exc)
                self.assertIn(expected, reason)
                self.assertNotIn('Yerel işlem tamamlanamadı', reason)

    def test_private_text_never_reaches_the_reason(self):
        reason = error_log.local_reason(KeyError('"Gizli Eser Adı" ali@example.com'))
        self.assertNotIn('Gizli', reason)
        self.assertNotIn('ali@example.com', reason)


class LocalFailureThroughHandlerTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def _error(self, path, data=None):
        with self.assertRaises(HTTPError) as raised:
            self.fx.api(path, data)
        self.assertEqual(raised.exception.code, 400)
        return json.load(raised.exception)['error']

    def test_post_failure_is_logged_and_explained(self):
        with patch.object(atolye.Handler, 'post_workspace',
                          side_effect=sqlite3.OperationalError('database is locked')):
            message = self._error('/api/eser', {'title': 'X', 'kind': 'Video'})
        self.assertIn('Veritabanı o an başka bir işle meşguldü.', message)
        self.assertIn('Hata kaydına yazıldı.', message)
        items = self.fx.api('/api/hata-kaydi')['items']
        logged = [i for i in items if i['message'].startswith('OperationalError')]
        self.assertEqual(len(logged), 1)
        self.assertEqual(logged[0]['screen'], '/api/eser')
        self.assertEqual(logged[0]['origin'], 'server')
        self.assertTrue(logged[0]['stack'])

    def test_get_failure_is_logged_and_explained(self):
        with patch.object(atolye.Handler, 'get_workspace', side_effect=FileNotFoundError(2, 'yok')):
            message = self._error('/api/eserler')
        self.assertIn('Gerekli bir dosya bulunamadı.', message)
        listed = self.fx.api('/api/hata-kaydi')['items']
        self.assertTrue(any(i['message'].startswith('FileNotFoundError') for i in listed))

    def test_value_errors_keep_their_own_message_and_are_not_logged(self):
        with patch.object(atolye.Handler, 'post_workspace', side_effect=ValueError('Başlık gerekli.')):
            self.assertEqual(self._error('/api/eser', {'title': 'X', 'kind': 'Video'}), 'Başlık gerekli.')
        self.assertEqual(self.fx.api('/api/hata-kaydi')['items'], [])

    def test_reason_still_shown_when_the_log_cannot_open(self):
        handler = atolye.Handler.__new__(atolye.Handler)
        handler.path = '/api/eser'
        with patch.object(atolye, 'database', side_effect=sqlite3.DatabaseError('bozuk')):
            message = handler.local_failure(KeyError('work'))
        self.assertEqual(message, 'İstekte beklenen bir bilgi eksik (work).')


if __name__ == '__main__':
    unittest.main()
