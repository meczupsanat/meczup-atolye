"""L21 (Ö59 kalanı, Ö39 kalanı, Tur 5 küçüğü): English kipte tarih ve sayı biçimleri; çeviri istemi "art studio"
demez; onay gerekçesi Türkçe karakterli; Android'den metin ve bağlantı da paylaşılır."""
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import atolye
import ceviri
import paylasim
import trust_system

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'sunucu' / 'web'


class Language(unittest.TestCase):
    def test_dates_and_numbers_follow_the_chosen_language(self):
        self.assertIn("window.ekranYereli = () => (lang === 'en' ? 'en-GB' : 'tr-TR')",
                      (WEB / 'dil.js').read_text(encoding='utf-8'))
        for name in ('calisma.js', 'atolye.js', 'pazarlama.js', 'finans.js', 'meczup-dialogue.js'):
            lines = [line for line in (WEB / name).read_text(encoding='utf-8').splitlines()
                     if re.search(r"(Intl\.(DateTimeFormat|NumberFormat)\(|toLocaleString\()'tr-TR'", line)]
            # Yalnız saat dilimi parçalarını okuyan EKRAN_TR_SAAT sabit kalır (ekrana yazılmaz).
            self.assertEqual([l for l in lines if 'EKRAN_TR_SAAT' not in l], [], name)

    def test_translation_prompt_is_not_art_coded(self):
        text = ceviri.prompt('en', ['Bugün'])
        self.assertNotIn('art studio', text)
        self.assertIn('workshop', text)

    def test_reason_detail_keeps_turkish_letters(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(atolye, 'DB', Path(tmp) / 'atolye.sqlite3'):
                atolye.initialize()
                with atolye.database() as db:
                    reasons = trust_system.always_reasons(db, text='Merhaba, iş birliği teklifimiz var.')
        detail = next(r['detail'] for r in reasons if r['key'] == 'yazisma')
        self.assertEqual(detail, 'iş birliği')


class SharedText(unittest.TestCase):
    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'Meczup'
        self.data.mkdir()
        self.enterContext(patch.object(atolye, 'DB', self.data / 'atolye.sqlite3'))
        atolye.initialize()

    def test_kinds(self):
        self.assertEqual(paylasim.text_kind('bak https://youtu.be/abc')[0], 'YouTube bağlantısı')
        self.assertEqual(paylasim.text_kind('https://x.com/a/status/1')[0], 'X bağlantısı')
        self.assertEqual(paylasim.text_kind('https://www.bbc.com/turkce/x.')[1], 'https://www.bbc.com/turkce/x')
        self.assertEqual(paylasim.text_kind('https://www.bbc.com/turkce/x')[0], 'bağlantı (bbc.com)')
        self.assertEqual(paylasim.text_kind('Bir dize: gece iner')[0], 'metin')

    def test_link_lands_in_meczup_chat_and_asks(self):
        with atolye.database() as db:
            out = paylasim.share_text(db, 'Şuna bak https://www.youtube.com/watch?v=1', 'Video')
            row = db.execute('SELECT message, answer FROM meczup_conversation WHERE id=?', (out['id'],)).fetchone()
        self.assertTrue(row['message'].startswith('🔗 Video — Şuna bak'))
        self.assertIn('Tanıdığım: YouTube bağlantısı', row['answer'])
        self.assertIn('Ne yapmamı istersin?', row['answer'])
        with atolye.database() as db, self.assertRaises(ValueError):
            paylasim.share_text(db, '   ')

    def test_endpoint_is_tablet_only_and_android_reads_text(self):
        self.assertIn('/api/paylasim-metin', atolye.STUDIO_POST)
        src = (ROOT / 'sunucu' / 'atolye.py').read_text(encoding='utf-8')
        self.assertIn("if path=='/api/paylasim-metin':\n            if getattr(self,'phone_session',False):", src)
        java = (ROOT / 'app' / 'src' / 'main' / 'java' / 'sanat' / 'meczup' / 'tablet' / 'TabletActivity.java'
                ).read_text(encoding='utf-8')
        for piece in ('Intent.EXTRA_TEXT', 'Intent.EXTRA_SUBJECT', 'api/paylasim-metin', 'deliverSharedText()'):
            self.assertIn(piece, java)
        self.assertNotIn('yalnız dosya paylaşılabilir', java)


if __name__ == '__main__':
    unittest.main()
