"""L12 (K10): "Gündem ve Fırsatlar" ve "Haftalık plan" kodda gömülü metin değil; canlı veriden kurulur.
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

    def test_windows_read_live_endpoints(self):
        body = self.js[self.js.index('async function weeklyEntries'):self.js.index('async function showRoomResource')]
        for endpoint in ("api('/api/bugun')", "api('/api/firsatlar')", "api('/api/rutinler')"):
            self.assertIn(endpoint, body)
        # Boş kurulumda pencere boş kalmaz, durumu söyler.
        self.assertIn('Önümüzdeki 7 gün için tarihli iş yok.', self.js)
        self.assertIn('Şu an açık fırsat', self.js)


if __name__ == '__main__':
    unittest.main()
