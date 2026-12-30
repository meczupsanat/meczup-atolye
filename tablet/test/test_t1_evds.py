"""Tur 1, madde 5 (devir notu 100): EVDS yeni adresinden okunur.

Eski adres (evds2) isteği EVDS'nin ana sayfasına yönlendiriyor; Atölye yönlendirmeyi izlemediği için sahip doğru anahtarla da
bağlanamıyordu. Taklit, TCMB'nin kılavuzundaki yeni adresi, soru işaretsiz yolu ve ``key`` başlığını şart koşar."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'sunucu')]
import dis_servisler as ds
import finance_desk as fd

KEY = 'AbC123xyz'


def evds(url, headers=None):
    if url.startswith('https://evds2.'):
        raise HTTPError(url, 302, 'Found', {}, None)
    if not url.startswith('https://evds3.tcmb.gov.tr/igmevdsms-dis/series=') or '?' in url:
        raise HTTPError(url, 404, 'Not Found', {}, None)
    if (headers or {}).get('key') != KEY:
        raise HTTPError(url, 403, 'Forbidden', {}, None)
    return json.dumps({'totalCount': 2, 'items': [{'Tarih': '24-12-2026', 'TP_MK_F_BILESIK': '9876.5'},
                                                  {'Tarih': '25-12-2026', 'TP_MK_F_BILESIK': None}]}).encode()


class Evds(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_dogru_anahtarla_baglanir_ve_gunluk_gelir(self):
        out = ds.evds_save(self.folder, {'key': KEY}, fetch=evds)
        self.assertEqual((out['last_day'], out['last']), ('2026-12-24', 9876.5))
        data, errors = fd.fetch_all(lambda url, headers=None: evds(url, headers) if 'evds' in url else b'', evds=ds.evds_config(self.folder))
        self.assertNotIn('BIST100', errors)
        self.assertEqual(data['BIST100'], {'2026-12-24': 9876.5})

    def test_neden_turkce_ve_dogru_soylenir(self):
        def yok(url, headers=None):
            raise URLError('[Errno -2] Name or service not known')
        for key, fetch, said in (('YanlisAnahtar', evds, 'anahtarı kabul etmedi'), (KEY, yok, 'ulaşılamadı'),
                                 (KEY, lambda url, headers=None: b'<!doctype html><html></html>', 'beklenen biçimde')):
            with self.assertRaises(ds.ServiceError) as seen:
                ds.evds_save(self.folder, {'key': key}, fetch=fetch)
            self.assertIn(said, str(seen.exception))
            self.assertNotRegex(str(seen.exception), r'Error|Errno|HTML')
        self.assertIsNone(ds.evds_config(self.folder))


if __name__ == '__main__':
    unittest.main()
