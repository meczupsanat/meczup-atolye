"""L12 (K10): kodda gömülü gündem ve örnek plan yok. "Haftalık plan" (ADR-064) ve "Gündem ve Fırsatlar" (ADR-065) pencereleri kalktı.
Temiz kurulumda tarihi geçmiş etkinlik ya da kişisel eser adı görünmez."""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class NoEmbeddedAgenda(unittest.TestCase):
    def setUp(self):
        self.js = (WEB / 'atolye.js').read_text(encoding='utf-8')

    def test_archive_and_sample_plan_are_gone(self):
        for text in ('bulletinArchive', 'weeklyTemplate', 'Örnek haftalık plan', 'MESAM', 'Yelkensiz',
                     'Sesli Karşılaşmalar', 'redaksiyon notlarını', 'saltonline.org'):
            self.assertNotIn(text, self.js)

    def test_aradaki_pencereler_yok(self):  # ADR-064, ADR-065
        for text in ('Haftalık iş planı', 'Gündem ve Fırsatlar', 'room-resource'):
            self.assertNotIn(text, self.js)


if __name__ == '__main__':
    unittest.main()
