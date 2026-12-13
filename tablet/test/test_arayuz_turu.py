"""Yol haritası 19: masa her yeni sürümde pencereleri kendisi açar.

Sorunlu pencere Hata kaydına düşer; tur kipindeki istekler hiçbir şey kaydedemez.
"""
import json
import sqlite3
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import arayuz_turu
import atolye
import build_info
import error_log
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def memory_db():
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    error_log.initialize(db)
    arayuz_turu.initialize(db)
    return db


class TourRecordTests(unittest.TestCase):
    def test_problems_go_to_error_log_and_clean_windows_do_not(self):
        db = memory_db()
        result = arayuz_turu.record(db, {'version': '0.86-test.2', 'results': [
            {'window': 'Eserler', 'status': 'tamam', 'ms': 900},
            {'window': 'Bülten', 'status': 'bos', 'ms': 1200},
            {'window': 'Bağlantılar', 'status': 'yuklenemedi', 'detail': 'Gemini kotası doldu.', 'ms': 400},
            {'window': 'Yönetim', 'status': 'atlandi', 'ms': 50},
        ]})
        self.assertEqual((result['windows'], result['problems']), (4, 2))
        rows = db.execute('SELECT screen, message, version FROM app_errors ORDER BY screen').fetchall()
        self.assertEqual([r['screen'] for r in rows], ['Bağlantılar', 'Bülten'])
        self.assertIn('yüklenemedi: Gemini kotası doldu.', rows[0]['message'])
        self.assertIn('Bülten penceresi — boş açıldı', rows[1]['message'])
        self.assertEqual(rows[0]['version'], '0.86-test.2')
        latest = arayuz_turu.latest(db)
        self.assertEqual(latest['problems'], 2)
        self.assertEqual(len(latest['results']), 4)

    def test_same_problem_next_version_counts_instead_of_duplicating(self):
        db = memory_db()
        for version in ('a', 'b'):
            arayuz_turu.record(db, {'version': version, 'results': [{'window': 'Bülten', 'status': 'bos'}]})
        self.assertEqual(db.execute('SELECT count FROM app_errors').fetchone()[0], 2)

    def test_bad_input_is_refused_and_private_text_scrubbed(self):
        db = memory_db()
        with self.assertRaises(ValueError):
            arayuz_turu.record(db, {'results': 'yok'})
        with self.assertRaises(ValueError):
            arayuz_turu.record(db, {'results': [{'window': 'X', 'status': 'uydurma'}]})
        arayuz_turu.record(db, {'results': [{'window': 'Eserler', 'status': 'hata',
                                             'detail': 'ali@example.com "Gizli Eser" bozuk'}]})
        message = db.execute('SELECT message FROM app_errors').fetchone()[0]
        self.assertNotIn('ali@example.com', message)
        self.assertNotIn('Gizli Eser', message)

    def test_history_is_kept_short(self):
        db = memory_db()
        for _ in range(arayuz_turu.KEEP + 5):
            arayuz_turu.record(db, {'results': [{'window': 'Eserler', 'status': 'tamam'}]})
        self.assertEqual(db.execute('SELECT COUNT(*) FROM ui_tours').fetchone()[0], arayuz_turu.KEEP)


class TourThroughServerTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def post(self, path, data, tour=False):
        headers = {'Authorization': f'Bearer {atolye.TOKEN}', 'Content-Type': 'application/json'}
        if tour:
            headers['X-Meczup-Tur'] = '1'
        with urlopen(Request(self.fx.address + path, json.dumps(data).encode(), headers), timeout=5) as r:
            return json.load(r)

    def test_desk_learns_version_and_tour_result_reaches_error_log(self):
        self.assertEqual(self.fx.api('/api/atolye')['appVersion'], build_info.VERSION)
        saved = self.fx.api('/api/arayuz-turu', {'version': build_info.VERSION, 'results': [
            {'window': 'Bülten', 'status': 'bos', 'ms': 800}]})
        self.assertEqual(saved['problems'], 1)
        errors = self.fx.api('/api/hata-kaydi')['items']
        self.assertTrue(any(item['screen'] == 'Bülten' for item in errors))

    def test_tour_requests_cannot_save_anything(self):
        before = len(self.fx.api('/api/eserler')['works'])
        with self.assertRaises(HTTPError) as raised:
            self.post('/api/eser', {'title': 'Tur eseri', 'kind': 'Video'}, tour=True)
        self.assertEqual(raised.exception.code, 403)
        self.assertIn('Arayüz turunda kayıt yapılmaz', json.load(raised.exception)['error'])
        self.assertEqual(len(self.fx.api('/api/eserler')['works']), before)
        # Turun kendi sonucu ise kaydedilir.
        self.assertEqual(self.post('/api/arayuz-turu', {'results': [{'window': 'Eserler', 'status': 'tamam'}]},
                                   tour=True)['problems'], 0)


    def test_desk_can_frame_itself_but_no_other_site_can(self):
        # Tur çerçevesi aynı kökenden açılır; 'none' iken çerçeve hiç yüklenmiyordu.
        with urlopen(Request(self.fx.address + '/?tur=1'), timeout=5) as r:
            policy = r.headers['Content-Security-Policy']
        self.assertIn("frame-ancestors 'self'", policy)
        self.assertNotIn('frame-ancestors *', policy)

class TourFrontEndTests(unittest.TestCase):
    def test_tour_script_loads_first_and_blocks_writes(self):
        html = (WEB / 'index.html').read_text(encoding='utf-8')
        scripts = [line for line in html.splitlines() if '<script src=' in line]
        self.assertIn('/arayuz-turu.js', scripts[0])
        self.assertIn('/arayuz-turu.js', atolye.ASSETS)
        source = (WEB / 'atolye.js').read_text(encoding='utf-8')
        self.assertIn("options.headers['X-Meczup-Tur'] = '1'", source)
        self.assertIn('if (body) throw new Error(ARAYUZ_TURU_ENGEL)', source)
        for name in ('dokunus.js', 'kayitlar.js'):
            self.assertIn('arayuzTuruKipi', (WEB / name).read_text(encoding='utf-8'), name)

    def test_tour_runs_once_per_version_only_on_idle_desk(self):
        source = (WEB / 'arayuz-turu.js').read_text(encoding='utf-8')
        self.assertIn('IDLE_MS = 90000', source)
        self.assertIn('!isPhone', source)
        self.assertIn("localStorage.setItem(KEY, version)", source)
        self.assertIn("frame.src = '/?tur=1'", source)


if __name__ == '__main__':
    unittest.main()
