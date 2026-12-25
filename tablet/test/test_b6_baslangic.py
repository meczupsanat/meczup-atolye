"""B6 (5 Aralık kararı): 17 başlangıç kararı kendiliğinden yüklenir, onay sorulmaz. Gerçek sunucuyla: boş kurulum, bekleyen
eski kurulum, reddetmiş sahip, tersini söylemiş sahip."""
import tempfile
import unittest
from pathlib import Path

import memory_seed
from deneme_duzeni import Atolye, eski_kod

ONCE = '1ef63e79641f821d1697252db40d3f8810d2d6ec'


class Baslangic(unittest.TestCase):
    def kararlar(self, a):
        return a.oku('SELECT seed_no,state FROM memory_decisions WHERE seed_no IS NOT NULL ORDER BY seed_no')

    def test_bos_kurulumda_onaysiz_yuklenir(self):
        with Atolye() as a:
            self.assertEqual(self.kararlar(a), [(n, 'active') for n in range(1, 18)])
            seed = a.api('/api/hafiza-katmanlari')['seed']
            self.assertEqual((seed['state'], len(seed['loaded'])), ('loaded', 17))
            esik = a.eser('Eşik', 'Video', ('Kurgu', 'Müzisyen'))
            self.assertTrue(esik)
            a.ucretli_anahtar()  # Ses ve Yankı eseri kitabın şiirini taşır: işi ücretsiz modele gitmez (A9)
            self.assertTrue(a.ver('Eşik için bölüm 1 kapanış kartının metnini yaz')[2])
            asked = ' '.join(a.istemler('ajanısın'))
            self.assertIn('Kapanış kartı biçimi', asked)
            # Başka işe taşınmaz.
            before = len(a.istemler('ajanısın'))
            self.assertTrue(a.ver('Bakır cezveler üzerine kısa bir yazı yaz')[2])
            other = ' '.join(a.istemler('ajanısın')[before:])
            self.assertNotIn('Kapanış kartı biçimi', other)
            self.assertNotIn('Bölüm 1 final', other)

    def test_geri_alinan_yeniden_yuklenmez(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Meczup'
            with Atolye(data=data, key=False) as a:
                gone = a.oku('SELECT id FROM memory_decisions WHERE seed_no=5')[0][0]
                a.api('/api/hafiza-katmanlari', {'action': 'revoke', 'id': gone, 'note': 'istemiyorum'})
            with Atolye(data=data, key=False) as a:
                rows = dict(self.kararlar(a))
                self.assertEqual((len(rows), rows[5]), (17, 'revoked'))

    def test_eski_kurulumda_bekleyen_reddedilen_ve_tersi_soylenen(self):
        with tempfile.TemporaryDirectory() as folder:
            code = eski_kod(ONCE, Path(folder) / 'kod')
            if code is None:
                self.skipTest('eski sürüm bu kopyanın geçmişinde yok')
            for name in ('bekleyen', 'reddeden'):
                data = Path(folder) / name / 'Meczup'
                with Atolye(data=data, key=False, kod=code) as a:
                    self.assertEqual(self.kararlar(a), [])  # eski davranış: onay bekliyor
                    if name == 'reddeden':
                        a.api('/api/hafiza-katmanlari', {'action': 'seed_decline'})
                    else:
                        a.api('/api/hafiza-katmanlari', {'action': 'add_decision', 'scope_kind': 'series', 'scope_key': 'Ses ve Yankı', 'title': 'Yayın',
                                                         'note': '10 bölüm bitmeden yayın yok', 'topics': [], 'forbids': [], 'confirmed': True})
                        self.assertEqual(len(a.oku("SELECT 1 FROM memory_decisions WHERE state='active'")), 1)
                with Atolye(data=data, key=False) as a:
                    rows = dict(self.kararlar(a))
                    print('---', name, rows)
                    if name == 'reddeden':
                        self.assertEqual(rows, {})
                        continue
                    self.assertEqual(len(rows), 17)
                    self.assertEqual({n for n, s in rows.items() if s != 'active'}, {11})  # "14 bölüm bitmeden yayın yok": son söz sahibin
                    newest = a.oku("SELECT note FROM memory_decisions WHERE state='active' ORDER BY created DESC LIMIT 1")[0][0]
                    self.assertEqual(newest, '10 bölüm bitmeden yayın yok')  # eski karar yeni söz gibi öne geçmez


if __name__ == '__main__':
    unittest.main()
