"""Yol haritası 7: alaka süzgeci puanlı; eşiğin altı ve puansız yanıt sahibe kart açmaz."""
import json
import unittest

import atolye
import character_engine
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

ROUTE = {'agent': 'Gündem Editörü', 'domain': 'sanat', 'room': 'analysis'}


class RelevanceScoreTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def pipe(self, reply):
        prompts = []
        def tier(_t, prompt):
            prompts.append(prompt)
            return json.dumps(reply, ensure_ascii=False)
        with atolye.database() as db:
            result = character_engine._run_meczup_creative_pipeline(
                db, headline='Fed releases economic projections', excerpt='', url='https://example.org/fed',
                route_info=ROUTE, platform='x', model_call_by_tier=tier)
        return result, prompts

    def test_score_parsing(self):
        r = character_engine._relevance
        self.assertEqual(r({'alaka': 7}), 7)
        self.assertEqual(r({'alaka': '9'}), 9)
        for bad in ({}, {'alaka': True}, {'alaka': 11}, {'alaka': -1}, {'alaka': 'yüksek'}):
            self.assertIsNone(r(bad), bad)

    def test_prompt_asks_for_a_score(self):
        _, prompts = self.pipe({'alaka': 8, 'keep': True})
        self.assertIn('"alaka"', prompts[-1])
        self.assertIn('0–10', prompts[-1])

    def test_low_score_is_dropped_even_if_model_says_keep(self):
        result, _ = self.pipe({'alaka': 2, 'keep': True, 'meczup_note': 'Ekonomi de sanattır.'})
        self.assertTrue(result['reviewed'])
        self.assertFalse(result['keep'])
        self.assertEqual(result['relevance'], 2)

    def test_missing_score_opens_no_card(self):
        result, _ = self.pipe({'keep': True, 'meczup_note': 'Uygun.'})
        self.assertFalse(result['keep'])

    def test_score_at_threshold_is_kept(self):
        result, _ = self.pipe({'alaka': character_engine.RELEVANCE_MIN, 'keep': True})
        self.assertTrue(result['keep'])

    def test_radar_filter_drops_low_score(self):
        with atolye.database() as db:
            verdict = character_engine._meczup_filter_radar_signal(
                db, 'Imagine Dragons yeni tekli', '', free_model_call=lambda _p: '{"alaka":1,"keep":true,"rooms":["Müzisyen"],"note":"x"}')
        self.assertFalse(verdict['keep'])


class NameDetectionTests(unittest.TestCase):
    def hits(self, text):
        import sqlite3
        import trust_system
        return trust_system.real_person_hits(sqlite3.connect(':memory:'), text)

    def test_english_title_case_gives_no_overlapping_pairs(self):
        # L11 (Ö21): "Team" başlıktaki fiilin parçası; kurum öbeği kişi değil.
        self.assertEqual(self.hits('Imagine Dragons Team Up With Lil Baby on New Single'), ['Imagine Dragons', 'Lil Baby'])
        self.assertEqual(self.hits('Federal Reserve Board and Federal Open Market Committee release projections'), [])

    def test_publisher_and_headline_tail_are_not_people(self):
        self.assertEqual(self.hits('Selena Gomez and Benny Blanco Spotted Kissing at LA Dinner - People'),
                         ['Selena Gomez', 'Benny Blanco'])
        self.assertEqual(self.hits('Ünlü şarkıcı ile oyuncu sevgili mi? - Magazin Haber'), [])
        self.assertEqual(self.hits('Fed holds rates steady - The New York Times'), [])
        # Ad soyad gibi duran sonek yayıncı sayılmaz (güvenli yön).
        self.assertEqual(self.hits('Yeni şarkı - Sezen Aksu'), ['Sezen Aksu'])

    def test_turkish_names_still_found(self):
        self.assertEqual(self.hits('Bugün Sezen Aksu dinledik, sonra @birisi yazdı.'), ['@birisi', 'Sezen Aksu'])
        self.assertEqual(self.hits('Barış Manço’nun izinde bir akşam.'), ['Barış Manço’nun'])
        self.assertEqual(self.hits('Mustafa Kemal Atatürk anıldı.'), [])


if __name__ == '__main__':
    unittest.main()
