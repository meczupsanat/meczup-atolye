"""M23: S28 sahip dokunuşu için bütün onay/elle iş kartları adlı (M4'te bulundu).

Önce kartın adı çoğu yerde CSS sınıfıydı (``article``, ``studio-record``'dan sonraki ilk sınıf); haftalık öneri
kaba kalıyordu. Artık masa Bugün satırı, telefon Onay kartı, özet bildirim satırları, Suno/Flow/finans kartları
``data-card`` taşır; ad tek sözlükte (``dokunus.js``) ve sunucunun ekran karşılığı ``owner_touch.CARD_LABELS``'ta.
"""
import re
import unittest
from pathlib import Path

import owner_touch

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def _js_card_names():
    src = (WEB / 'dokunus.js').read_text(encoding='utf-8')
    block = src[src.index('const S28_CARDS'):src.index('const ownerTouches')]
    names = set(re.findall(r":'([a-z-]+)'", block)) | {'model-bildirimi'}
    for f in WEB.glob('*.js'):
        text = f.read_text(encoding='utf-8')
        names |= set(re.findall(r"dataset\.card = '([a-z-]+)'", text))
        names |= set(re.findall(r"\? '([a-z-]+)'\s*(?://.*)?\n\s*: S28_CARDS", text))
        names |= set(re.findall(r"S28_CARDS\[[^\n]*?\] \|\| '([a-z-]+)'", text))
    return names


class KartAdlariTest(unittest.TestCase):
    def test_every_web_card_name_has_a_screen_label(self):
        names = _js_card_names()
        self.assertGreaterEqual(len(names), 20)
        self.assertEqual(sorted(n for n in names if n not in owner_touch.CARD_LABELS), [])

    def test_desk_and_phone_use_the_same_dictionary(self):
        calisma = (WEB / 'calisma.js').read_text(encoding='utf-8')
        telefon = (WEB / 'telefon.js').read_text(encoding='utf-8')
        self.assertIn('S28_CARDS[item.kind]', calisma)
        self.assertIn("S28_CARDS[String(key).split(':')[0]]", telefon)
        self.assertEqual(calisma.count('s28Notice(notice.kind)'), 1)
        self.assertEqual(telefon.count('s28Notice(notice.kind)'), 1)
        for name, f in (('suno-isi', 'suno.js'), ('flow-sahnesi', 'flow.js'), ('finans-raporu', 'finans.js')):
            self.assertIn(f"card.dataset.card = '{name}'", (WEB / f).read_text(encoding='utf-8'))

    def test_proposal_text_names_the_card(self):
        text = owner_touch._local_text('Sosyal Medya', {'card': 'flow-sahnesi', 'n': 6, 'category': 'elle'})
        self.assertIn('Flow sahnesi kartında 6 kez elle yapıldı', text)

    def test_touch_label_uses_the_original_text_in_english(self):
        src = (WEB / 'dokunus.js').read_text(encoding='utf-8')
        self.assertIn('MeczupDil.asli', src)
        self.assertIn('asli(el, name)', (WEB / 'dil.js').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
