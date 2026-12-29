"""Tur 2, iş 0: CI'da Python takımı parçalara bölünür; hiçbir deneme atlanmaz, hiçbiri iki kez koşmaz."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import parca

AKIS = (Path(__file__).resolve().parents[2] / '.github/workflows/verify-atolye.yml').read_text(encoding='utf-8')


class CiParcalari(unittest.TestCase):
    def test_her_deneme_tam_bir_parcada(self):
        kac = {int(n) for n in re.findall(r'test/parca\.py \$\{\{ matrix\.parca \}\}/(\d+)', AKIS)}
        self.assertEqual(len(kac), 1, 'Python işi parca.py ile koşmuyor')
        kac = kac.pop()
        self.assertIn(f"parca: [{', '.join(str(n + 1) for n in range(kac))}]", AKIS)
        whole = Counter(t.id() for t in parca.denemeler(unittest.TestLoader().discover(str(parca.HERE))))
        parts = [Counter(t.id() for s in part for t in parca.denemeler(s)) for part in parca.bol(kac)]
        self.assertEqual(sum(parts, Counter()), whole)
        sizes = [sum(p.values()) for p in parts]
        self.assertGreater(min(sizes), 0, sizes)

    def test_betik_olarak_da_ayni_yerden_okur(self):
        """`python3 test/parca.py` çalışılan klasörü yola eklemez: ilk koşuda istasyon denemeleri `uzak_arac` bulunamadı diye düştü."""
        code = f'import sys; sys.path.insert(0, {str(parca.HERE)!r}); import parca, uzak_arac'
        out = subprocess.run([sys.executable, '-c', code], cwd=tempfile.gettempdir(), env={k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_surum_etiketi_butun_parcalari_bekler(self):
        self.assertIn('needs: [validation, python, tarayici, android]', AKIS)
        self.assertNotIn('unittest discover', AKIS)
