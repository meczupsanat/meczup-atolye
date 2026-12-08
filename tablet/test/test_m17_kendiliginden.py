"""M17-c (sahip, 8 Aralık 2026): M17 listesinde "Kendiliğinden" işaretli öğeler elle düğme olarak kalmaz.

Her öğe için önce otomatiğin gerçekten var olduğu doğrulanır; sonra elle düğme kalkar. Bu dosya parça parça
büyür (M17-c1, c2 …); kalkan düğme geri gelmez.

* c1 · "Devir özetini şimdi yenile": özet zincir olaylarıyla zaten yenileniyordu; bölüm açılınca güncel özet
  yerel kayıtlardan (0 token) kendiliğinden gelir, yalnız "kopyala" kalır.
* c1 · "Coinbase fiyatını getir": fiyat sanal portföy bölümü açılınca ve parite değişince kendisi gelir.
"""
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / 'sunucu' / 'web'


def source(name):
    return (WEB / name).read_text(encoding='utf-8')


class GoneButtons(unittest.TestCase):
    GONE = {
        'episode-studio.js': ('Devir özetini şimdi yenile',),
        'calisma.js': ('Coinbase fiyatını getir',),
    }

    def test_manual_buttons_do_not_come_back(self):
        for name, labels in self.GONE.items():
            text = source(name)
            for label in labels:
                self.assertNotIn(label, text, f'{name}: {label}')

    def test_handoff_summary_loads_when_opened(self):
        text = source('episode-studio.js')
        self.assertIn("devir.addEventListener('toggle',()=>{if(devir.open)showBrief()", text)
        self.assertIn("api(queryPath('/api/devir-ozeti',{work:work.id}))", text)
        self.assertIn("'Devir özetini kopyala'", text)

    def test_price_comes_by_itself(self):
        text = source('calisma.js')
        self.assertIn("symbol.addEventListener('change', () => void quote());", text)
        self.assertIn("section.addEventListener('toggle', () => { if (section.open) void quote(); });", text)


if __name__ == '__main__':
    unittest.main()
