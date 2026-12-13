"""Yol haritası 23: "Bu sürümde ne değişti" penceresi sahibin dilinde, yeni sürümde bir kez."""
import json
import re
import unittest
from pathlib import Path

import atolye
import build_info
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

SUNUCU = Path(__file__).resolve().parents[1] / 'sunucu'


class ReleaseNotesFileTests(unittest.TestCase):
    def setUp(self):
        self.notes = json.loads((SUNUCU / 'surum_notlari.json').read_text(encoding='utf-8'))

    def test_current_version_has_owner_lines(self):
        lines = self.notes['surumler'].get(build_info.VERSION)
        self.assertTrue(lines, 'yeni sürüm: tablet/sunucu/surum_notlari.json içine bu sürümün satırlarını yaz')
        self.assertLessEqual(len(lines), 12, 'pencere bir bakışta okunmalı')

    def test_lines_are_plain_words_for_the_owner(self):
        for version, lines in self.notes['surumler'].items():
            for line in lines:
                with self.subTest(version=version, line=line[:40]):
                    self.assertLessEqual(len(line), 160)
                    self.assertTrue(line.endswith('.'))
                    # Geliştirici dili sahibe gitmez: kod, dosya adı, commit, madde numarası yok.
                    self.assertNotRegex(line, r'`|\.py\b|\.js\b|\b[0-9a-f]{7}\b|SON_HAL|GEL-0|\bPR\b|\bCI\b')


class ReleaseNotesServerTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_endpoint_serves_this_version(self):
        data = self.fx.api('/api/surum-notlari')
        self.assertEqual(data['version'], build_info.VERSION)
        self.assertTrue(data['lines'])

    def test_desk_shows_once_and_not_in_tour_or_phone(self):
        source = (SUNUCU / 'web' / 'calisma.js').read_text(encoding='utf-8')
        check = source[source.index('async function checkReleaseNotes'):]
        check = check[:check.index('\n}\n')]
        self.assertIn('arayuzTuruKipi', check)
        self.assertIn('isPhone', check)
        self.assertIn("seen === data.version ? null : data", check)
        show = source[source.index('function showReleaseNotes'):]
        show = show[:show.index('\n}\n')]
        self.assertIn("localStorage.setItem('meczup-gorulen-surum', data.version)", show)
        self.assertIn("studioSection('Bu sürümde ne değişti')", show)
        self.assertIn('if (releaseNotesWaiting) lanes.unshift(releaseNotesLink());', source)
        self.assertIn('checkReleaseNotes();', (SUNUCU / 'web' / 'atolye.js').read_text(encoding='utf-8'))

if __name__ == '__main__':
    unittest.main()
