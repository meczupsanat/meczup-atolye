"""Tur 5 (27): masaüstünde açılışta yazılan adres gerçekten açılan adrestir. `--port 0` (boş olan kapıyı seç) verilince "…:0" yazıyordu."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.request

from deneme_duzeni import SERVER


class AcilanKapi(unittest.TestCase):
    def test_yazilan_adres_acilir(self):
        with tempfile.TemporaryDirectory() as temp:
            process = subprocess.Popen([sys.executable, str(SERVER / 'atolye.py'), '--port', '0', '--data-dir', temp + '/veri', '--lan'], text=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
            try:
                said = [next(process.stdout) for _ in range(2)]
                ports = [re.search(r':(\d+)', line.split('//')[1]).group(1) for line in said]
                print('  ', ' · '.join(line.strip() for line in said))
                self.assertEqual(ports[0], ports[1])  # telefon satırı zaten doğruydu
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{ports[0]}/', timeout=20) as page:
                    self.assertIn('Meczup Atölye', page.read().decode())
            finally:
                process.terminate()
                process.wait(20)
                process.stdout.close()


if __name__ == '__main__':
    unittest.main()
