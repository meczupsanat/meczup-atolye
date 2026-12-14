"""Yol haritası 36: PDF kaynakları ajana ulaşır; trend sentezi 500 harfte kesilmez."""
import json
import unittest

import test_workflow_operations as fixtures
import atolye
import atelier_hierarchy
import project_center
import source_research
from pdf_ornek import pdf_bytes

LINES = ['Esik siirinin ilk dizesi kapida bekler', 'ikinci dize esigin otesini anlatir']


class PdfKaynaklariTest(unittest.TestCase):
    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp(); self.addCleanup(self.fx.doCleanups)
        self.fx.api('/api/eser', {'id': self.fx.work, 'title': 'Eşik', 'kind': 'Video',
                                  'rooms': ['Kurgu', 'Redaktör', 'Tasarı']})

    def test_pool_pdf_reaches_the_agent(self):
        self.fx.asset('esik-siiri.pdf', pdf_bytes(LINES))
        with atolye.database() as db:
            excerpts = atelier_hierarchy.extract_pool_source_excerpts(db, atolye.asset_root(), self.fx.work)
        pdf = [e for e in excerpts if e['kaynak'] == 'esik-siiri.pdf']
        self.assertEqual(len(pdf), 1)
        self.assertIn(LINES[0], pdf[0]['icerik'])

    def test_broken_or_image_only_pdf_is_skipped_quietly(self):
        self.fx.asset('bozuk.pdf', b'%PDF-1.4\nbu bir pdf degil')
        with atolye.database() as db:
            excerpts = atelier_hierarchy.extract_pool_source_excerpts(db, atolye.asset_root(), self.fx.work)
        self.assertFalse([e for e in excerpts if e['kaynak'] == 'bozuk.pdf'])
        self.assertEqual(project_center.pdf_text(b'%PDF-1.4\nbozuk'), '')

    def test_pdf_text_respects_budget(self):
        text = project_center.pdf_text(pdf_bytes(LINES * 40), max_chars=100)
        self.assertLessEqual(len(text), 100)

    def test_read_source_extracts_pdf_text_instead_of_raw_bytes(self):
        with atolye.database() as db:
            got = source_research.read_source(db, self.fx.work, 'https://example.org/makale.pdf', confirmed=True,
                                              fetcher=lambda u: pdf_bytes(LINES))
        self.assertIn(LINES[1], got['content'])
        self.assertNotIn('endobj', got['content'])

    def test_read_source_rejects_pdf_without_text_layer(self):
        with atolye.database() as db:
            with self.assertRaisesRegex(ValueError, 'metin katmanı'):
                source_research.read_source(db, self.fx.work, 'https://example.org/tarama.pdf', confirmed=True,
                                            fetcher=lambda u: b'%PDF-1.4\n' + b'x' * 200)

    def test_trend_synthesis_sends_more_than_500_chars_per_source(self):
        long_text = 'kaynak ' * 600
        with atolye.database() as db:
            source_research.read_source(db, self.fx.work, 'https://example.org/uzun', confirmed=True,
                                        fetcher=lambda u: long_text.encode())
            prompts = []
            source_research.synthesize_trends(db, self.fx.work, model_call=lambda p: prompts.append(p) or '{"pitches":[]}')
        payload = json.loads(prompts[0][prompts[0].index('\n[') + 1:])
        self.assertGreater(len(payload[0]['text']), 500)
        self.assertLessEqual(sum(len(d['text']) for d in payload), source_research.TREND_TEXT_BUDGET + 1200)


if __name__ == '__main__':
    unittest.main()
