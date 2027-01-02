"""ADR-071: etiket bütün sözleriyle ve bugünün haberleriyle anlaşılır; Meczup neden konuşulduğuna bakar; bir sorunun aranan çaresini de okur."""
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote_plus

import atolye
import character_engine
import karakter
import meczup_sesi

SIMDI = datetime(2026, 12, 31, 18, tzinfo=timezone.utc)
BARAJ = ('Barajlarda susuzluk alarmı', 'Kuraklık çiftçiyi vurdu.', 'Wed, 30 Dec 2026 10:00:00 GMT')
DIZI = ('Susuz Yaz’da Bahar’ın isyanı', 'Dizinin yeni bölümü salı akşamı yayınlandı.', 'Wed, 30 Dec 2026 20:00:00 GMT')
ESKI = ('6 Şubat depremlerinde ölenler anıldı: Başımız sağ olsun', 'Yıl dönümünde tören.', 'Fri, 06 Feb 2026 08:00:00 GMT')
KAZA = ('Tortum’da otobüs devrildi, başımız sağ olsun mesajları', 'Kazada 23 kişi öldü.', 'Thu, 31 Dec 2026 08:00:00 GMT')


def rss(rows):
    return ('<rss><channel>' + ''.join(f'<item><title>{t}</title><link>https://ornek.org/{n}</link><description>{b}</description><pubDate>{g}</pubDate></item>'
                                       for n, (t, b, g) in enumerate(rows)) + '</channel></rss>').encode()


class Etiket(unittest.TestCase):
    def bul(self, title, *rows):
        return meczup_sesi.baglam({'title': title}, fetcher=lambda url: rss(rows), now=SIMDI)

    def test_kisa_soz_atilmaz(self):
        for tag in ('#Susuzyaz', '#SusuzYaz', '#susuzyaz', 'Susuz Yaz'):
            found = self.bul(tag, BARAJ, DIZI)
            self.assertIn('Bahar', found, tag)
            self.assertNotIn('Barajlarda', found, tag)

    def test_eski_yilin_haberi_bugunun_etiketi_degildir(self):
        for tag in ('#BaşımızSağOlsun', '#Başımızsağolsun', 'Başımız sağolsun'):
            found = self.bul(tag, ESKI, KAZA)
            self.assertIn('Tortum', found, tag)
            self.assertNotIn('Şubat', found, tag)
        self.assertEqual(self.bul('#BaşımızSağOlsun', ESKI), '')

    def test_ek_almis_etiket_bulunur_benzeyen_bulunmaz(self):
        row = lambda t: (t, '', KAZA[2])
        self.assertIn('çukur', self.bul('#KapatılamayanÇukurlar', row('Kapatılamayan çukurların faturası sürücüye')))
        self.assertIn('Yolda', self.bul('#ÇukurlarKapatılsın', row('Yolda kaldılar: Bu çukurlar artık kapatılsın')))
        self.assertEqual(self.bul('#SusuzYaz', row('Susuz geçen ayların ardından yazılan rapor')), '')

    def test_ilk_aramada_yoksa_otekine_bakar(self):
        asked = []

        def fetch(url):
            asked.append(url)
            return rss([BARAJ] if 'bing.com' in url else [DIZI])
        self.assertIn('Bahar', meczup_sesi.baglam({'title': '#Susuzyaz'}, fetcher=fetch, now=SIMDI))
        self.assertEqual(len(asked), 2)

    def test_istem_birden_cok_olayi_tahmin_ettirmez(self):
        h = meczup_sesi.Haber('metin', 1, '')
        self.assertIn('hangi olay', meczup_sesi.istem(h, etiket=True))
        self.assertNotIn('hangi olay', meczup_sesi.istem(h))


class Okuma(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(atolye, 'DB', Path(folder) / 'atolye.sqlite3'))
        self.enterContext(patch.object(meczup_sesi, 'arastirma', return_value=''))
        atolye.initialize()

    def oku(self, title, body, cozum):
        asked = []

        def fetch(url):
            asked.append(unquote_plus(url))
            return rss(cozum if 'çözüm' in asked[-1] else [])
        meczup_sesi.oku(atolye.database, 'e1', {'title': title, 'url': 'https://news.google.com/x', 'body': body, 'published': '2026-12-31'}, fetcher=fetch, now=SIMDI)
        with atolye.database() as db:
            return meczup_sesi.haber(db, 'ev:e1').metin, asked

    def test_bilimde_aranan_care_de_okunur(self):
        text, _ = self.oku('Yapay zekâ veri merkezlerinin su tüketimi artıyor', 'Veri merkezleri soğutma için su harcıyor.',
                           [('Veri merkezlerinin su tüketimine deniz altı çözümü', 'Merkez deniz suyuyla soğutuluyor.', 'Sat, 13 Jun 2026 08:00:00 GMT'),
                            ('Futbolda çözüm aranıyor', 'Maç ertelendi.', KAZA[2])])
        self.assertIn('ÇARESİ', text)
        self.assertIn('deniz suyuyla soğutuluyor', text)
        self.assertIn('2026-06-13', text)
        self.assertNotIn('Futbolda', text)

    def test_baska_haberde_care_aranmaz(self):
        text, asked = self.oku('Belediye başkanı istifa etti', 'Karar bugün açıklandı.', [])
        self.assertNotIn('ÇARESİ', text)
        self.assertFalse([u for u in asked if 'çözüm' in u])


class Bakis(unittest.TestCase):
    def test_suzerken_neden_konusulduguna_bakar(self):
        rule = character_engine.RELEVANCE_RULE
        for part in ('neden konuşulduğuna', 'kendi tanıtımı', 'burç'):
            self.assertIn(part, rule)

    def test_ornekler_yalniz_gundemde_gider_ve_kalip_degildir(self):
        asked = karakter.paylasim('Otobüs devrildi', 'Kazada 23 kişi öldü.')
        for part in ('mangal yapacak yer', 'ben inanıyorum', 'olay belirler', 'kalıp değil'):
            self.assertIn(part, asked)
        self.assertNotIn('mangal', karakter.paylasim('Meczup’un günlük notu'))


if __name__ == '__main__':
    unittest.main()
