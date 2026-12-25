"""Yol haritası 6: kart sade — kaynak iki kez yazılmaz, iç not paylaşım metnine girmez, düz metin kopya."""
import unittest

import atolye
import character_engine
import scope_brake
import test_workflow_operations as fixtures
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

ROUTE = {'agent': 'Araştırmacı', 'domain': 'sanat', 'room': 'Tasarı'}
URL = 'https://news.google.com/rss/articles/' + 'x' * 250


class PitchTextTests(unittest.TestCase):
    def test_repeated_excerpt_and_url_are_not_written_into_source_text(self):
        pitch = character_engine._compose_research_pitch('Fed releases economic projections - Reuters',
                                                         'Fed releases economic projections Reuters', URL, ROUTE)
        self.assertEqual(pitch['source_says'], 'Fed releases economic projections - Reuters')
        self.assertNotIn('https://', pitch['source_says'])

    def test_different_excerpt_is_kept_once(self):
        pitch = character_engine._compose_research_pitch('Sergi açıldı', 'Sergi açıldı. Müze yeni salonunu tanıttı.', URL, ROUTE)
        self.assertEqual(pitch['source_says'], 'Sergi açıldı — Müze yeni salonunu tanıttı.')

    def test_commentary_uses_turkish_room_name_not_internal_key(self):
        pitch = character_engine._compose_research_pitch('Sergi açıldı', '', URL, ROUTE)
        self.assertIn('Tasarı Odası’nda', pitch['commentary'])
        other = character_engine._compose_research_pitch('Sergi açıldı', '', URL, {**ROUTE, 'room': 'analysis'})
        self.assertIn('Analiz Masası odasında', other['commentary'])
        self.assertNotIn('analysis', other['commentary'])

    def test_title_is_not_cut_mid_word(self):
        head = 'Imagine Dragons ve Lil Baby yeni teklisini duyurdu ve dünya turnesinin tarihlerini açıkladı bugün'
        pitch = character_engine._compose_research_pitch(head, '', URL, ROUTE)
        tail = pitch['title'].split(': ', 1)[1]
        self.assertTrue(tail.endswith('…'))
        self.assertTrue(head.startswith(tail[:-1]))
        self.assertEqual(head[len(tail) - 1], ' ')


class PostRevisionTests(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def test_revision_without_model_keeps_body_and_stores_note_separately(self):
        post = self.fx.api('/api/karakter-akisi', {'action': 'generate', 'topic': 'Regaip Kandili', 'body': 'Kısa not.', 'platform': 'x'})['post']
        with atolye.database() as db:
            revised = character_engine.decide_post(db, {'id': post['id'], 'decision': 'revise', 'note': 'metin nerede'})
        self.assertEqual(revised['body'], post['body'])
        self.assertNotIn('Düzeltme notu uygulandı', revised['body'])
        self.assertEqual(revised['revision_note'], 'metin nerede')
        self.assertIs(revised['rewritten'], False)

    def test_copy_list_is_plain_text(self):
        with atolye.database() as db:
            scope_brake.capture(db, 'Sonraki tur önerisi: Haftalık rapor paneli eklensin.', source='Meczup')
        text = self.fx.api('/api/sonraki-tur?format=text')['text']
        self.assertIn('Haftalık rapor paneli eklensin.', text)
        for mark in ('##', '_(', '- '):
            self.assertNotIn(mark, text)
        self.assertIn('### ', self.fx.api('/api/sonraki-tur?format=md')['markdown'])


if __name__ == '__main__':
    unittest.main()
