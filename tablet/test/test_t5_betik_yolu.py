"""Tur 5 (27): güncelleme betiği hangi klasörden, hangi yazılışla başlatılırsa başlatılsın aynı işi yapar. Eskiden betik paketin
klasörüne geçince göreli yollar boşa çıkıyordu: paket klasörü bulunamıyor, betik ~/meczup'a kopyalanmıyordu (sonraki "Güncelle"
"betik yok" derdi). Android araçları sahte (`test_d5_termux_guncelle`)."""
import os
import pty
import shutil
import subprocess
import unittest

import test_d5_termux_guncelle as d5


class BetikYolu(unittest.TestCase):
    def setUp(self):
        self.d = d5.TermuxUpdateTests('test_happy_path_signs_verifies_and_opens_installer')
        self.d.setUp()
        self.addCleanup(self.d.doCleanups)
        self.yer = self.d.tmp / 'inen'
        self.yer.mkdir()
        for name in ('termux_guncelle.sh', 'imzala_test_apk.sh'):
            shutil.copy(d5.TABLET / name, self.yer / name)

    def elle(self, *args, **ek):
        """Sahibin terminalde elle başlatması: doğrulanmayan pakette betik sorar, sahip "evet" yazar."""
        env = {**os.environ, 'PATH': f'{self.d.bin}:{os.environ["PATH"]}', 'FAKE_CERT': d5.CERT, 'OPENED': str(self.d.tmp / 'opened.txt'),
               'MECZUP_KEYSTORE_PATH': str(self.d.ks), 'MECZUP_OUT_DIR': str(self.d.out), 'HOME': str(self.d.tmp), 'MECZUP_GH_TIMEOUT': '1', **ek}
        for name in ('ANDROID_SDK_ROOT', 'ANDROID_HOME', 'MECZUP_KEYSTORE_PASSWORD'):
            env.pop(name, None)
        master, slave = pty.openpty()
        os.write(master, b'evet\nparola-deneme\n')
        try:
            return subprocess.run(['bash', *args], cwd=self.d.tmp, env=env, stdin=slave, capture_output=True, text=True, timeout=60)
        finally:
            os.close(slave)
            os.close(master)

    def imzali(self):
        return list(self.d.out.glob('*_imzali.apk'))

    def test_goreli_betik_yolu_betigi_yerine_koyar(self):
        r = self.elle('inen/termux_guncelle.sh', str(self.d.ci))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.imzali())
        kept = self.d.tmp / 'meczup'
        self.assertEqual(sorted(p.name for p in kept.iterdir()), ['imzala_test_apk.sh', 'termux_guncelle.sh'])

    def test_goreli_paket_klasoru(self):
        r = self.elle(str(self.yer / 'termux_guncelle.sh'), 'ci')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.imzali())

    def test_goreli_imza_deposu(self):
        r = self.elle(str(self.yer / 'termux_guncelle.sh'), str(self.d.ci), MECZUP_KEYSTORE_PATH='meczup.p12', MECZUP_OUT_DIR='indirilenler')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(self.imzali())


if __name__ == '__main__':
    unittest.main()
