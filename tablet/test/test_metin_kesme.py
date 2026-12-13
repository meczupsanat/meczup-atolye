"""Yol haritası 5: kartlardaki yazı kelime ortasından kesilmez."""
import unittest

import workspace_tools as studio
import acceptance_wizard
import kabul_adimlari


class ClipTest(unittest.TestCase):
    def test_short_text_is_unchanged(self):
        self.assertEqual(studio.clip('Kısa not.\nİkinci satır.', 90), 'Kısa not.\nİkinci satır.')
        self.assertEqual(studio.clip(None, 10), '')

    def test_cuts_at_sentence_end_when_it_is_far_enough(self):
        text = 'Bu bölüm ilk sahneyi kuruyor ve karakteri tanıtıyor. Sonra uzun bir açıklama gelir ve sınırı aşar.'
        out = studio.clip(text, 70)
        self.assertEqual(out, 'Bu bölüm ilk sahneyi kuruyor ve karakteri tanıtıyor. …')
        self.assertLessEqual(len(out), 70)

    def test_otherwise_cuts_at_word_end(self):
        text = 'Sürüm 0.86 ile gelen ekranı aç ve orada ne yazdığına bak, sonra devam et lütfen'
        out = studio.clip(text, 40)
        self.assertTrue(out.endswith('…'))
        self.assertLessEqual(len(out), 40)
        self.assertTrue(text.startswith(out[:-1]))
        self.assertEqual(out[:-1], out[:-1].rstrip())
        self.assertIn(text[len(out) - 1], ' ')  # kesilen yer kelime sınırı

    def test_never_longer_than_limit(self):
        for limit in (5, 20, 90, 108, 160, 320):
            for text in ('a' * 500, 'kelime ' * 100, 'Cümle bir. ' * 60):
                self.assertLessEqual(len(studio.clip(text, limit)), limit)

    def test_acceptance_step_list_has_no_mid_word_cut(self):
        long_steps = [s for s in kabul_adimlari.STEPS if len(s['do']) > 90]
        for step in long_steps:
            out = studio.clip(step['do'], 90)
            self.assertTrue(out.endswith('…'), step['id'])
            words = ' '.join(step['do'].split()).split(' ')
            for word in out.rstrip(' …').split(' '):
                self.assertIn(word.rstrip(',;:-–—'), [w.rstrip(',;:-–—') for w in words], step['id'])


if __name__ == '__main__':
    unittest.main()
