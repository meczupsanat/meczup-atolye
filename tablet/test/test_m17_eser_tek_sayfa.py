"""M17-b (sahip, 8 Aralık 2026 — M17 listesinin eki onaylı): eser tek sayfa, bir işe en çok 2 dokunuş.

Eser ekranındaki "Diğer" ayrı ekran doğuran 10 düğmelik bir yığındı. Şimdi:
* "⚡ Uçtan uca zincir & onay paketi" yok: işin durumu sohbet satırında, sonuç sohbete gelir (M26).
* Sayfada küçük "Son işler" bölümü (çalışan / sonucu gelen); ayrıntı Meczup'a sorulur.
* Kalanlar tek kapalı "Elle seçenekler" altında (eser → Elle seçenekler → iş: 2 dokunuş).
* "Sağlayıcılar ve biçimler" eserle ilgili değil: Ayarlar'da.
"""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


class WorkPage(unittest.TestCase):
    def setUp(self):
        self.source = (WEB / 'project-center.js').read_text(encoding='utf-8')
        start = self.source.index('async function showProjectCenter(')
        self.page = self.source[start:self.source.index('\nfunction projectDocuments(', start)]

    def test_chain_button_and_providers_left_the_work_page(self):
        self.assertNotIn('Uçtan uca zincir', self.page)
        self.assertNotIn('Sağlayıcılar ve biçimler', self.page)
        self.assertNotIn("companyDetails('Diğer')", self.page)

    def test_recent_work_and_one_closed_manual_section(self):
        self.assertIn("element('h3','Son işler')", self.page)
        self.assertEqual(self.page.count('elleSecenekler('), 1)
        self.assertIn('other.open=Boolean(keepOtherOpen)', self.page)  # kapalı açılır; yenilemede açık kalır

    def test_providers_live_in_settings(self):
        # Tur 6 (Ö4): Ayarlar'da ayrı satır değil, Ayarlar → Yönetim'in içinde.
        management = (WEB / 'calisma.js').read_text(encoding='utf-8').split('async function showManagement', 1)[1].split('async function showSetup', 1)[0]
        self.assertIn('showFileFormats()', management)
        self.assertNotIn("'Dosya biçimleri',()", self.page)

    def test_manual_helper_is_one_closed_line(self):
        helper = (WEB / 'calisma.js').read_text(encoding='utf-8')
        block = helper[helper.index('function elleSecenekler('):]
        block = block[:block.index('\n}\n')]
        self.assertIn("companyDetails('Elle seçenekler')", block)
        self.assertNotIn('.open = true', block)


if __name__ == '__main__':
    unittest.main()
