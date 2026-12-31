"""Tur 2, iş 1: düşünen modelin çıktı sınırı düşünmeyi de kapsar (Google: ``maxOutputTokens``). Oda işleri ve paylaşım metinleri
1600 ile gidiyordu: yazı yarıda kesilip bitmiş gibi teslim ediliyor, paylaşım kartı hiç açılmıyordu.

Gerçek sunucu; taklit model 1400 token düşünür ve sınıra uyar."""
import unittest

import deneme_duzeni
from deneme_duzeni import Atolye
from test_yer_secimi import BIRKAC, SOZLER, acik, bagla, tara

SON = 'Kapının önüne bir kap su koymak da bu işin bir parçasıdır.'
YAZI = ' '.join(f'{n}. pencerenin altında başka bir kuş evi vardı ve her birinin taşı ayrı bir ustanın elinden çıkmıştı.' for n in range(1, 40)) + ' ' + SON


class YarimMetin(unittest.TestCase):
    def setUp(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)

    def test_oda_isi_yarida_kesilmez(self):
        with Atolye() as a:
            a.gemini.dusunce, a.gemini.metin = 1400, lambda _: YAZI
            _, _, geldi = a.ver('Kuş evleri üzerine kısa bir yazı yaz')
            self.assertTrue(geldi)
            text = a.oku('SELECT text FROM chain_results ORDER BY created DESC')[0][0]
            print(f'\n  sonuç {len(text)} harf, sonu: …{text[-60:]!r}')
            self.assertIn(SON, text)

    def test_yine_de_sigmayan_yazi_bitmis_gibi_teslim_edilmez(self):
        with Atolye() as a:
            a.gemini.dusunce, a.gemini.metin = lambda p: 32576 if "ajanısın" in p[:400] else 0, lambda _: YAZI  # geniş sınıra da sığmaz (ADR-068)
            a.ver('Kuş evleri üzerine kısa bir yazı yaz', 1)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM personal_runs WHERE state='blocked'"), 30))
            self.assertEqual(a.sonuc_sayisi(), 0)
            self.assertIn('yarıda kesti', str([i['detail'] for i in a.api('/api/bugun')['items']]))

    def test_paylasim_karti_acilir(self):
        with Atolye(ag=True, sosyal=True) as a:
            a.gemini.dusunce = 1400
            bagla(a, SOZLER)
            a.gemini.yer = lambda _: {'tasari_frame': 'Uzun bir çerçeve cümlesi. ' * 30, 'yer_nedeni': 'Sözüm orada.', 'konu_turu': 'kütüphane'}
            tara(a, BIRKAC)
            card = acik(a, BIRKAC)
            self.assertIsNotNone(card, 'haber seçildi ama kart açılmadı')
            self.assertEqual({p['platform'] for p in card['posts']}, set(SOZLER[BIRKAC]))
