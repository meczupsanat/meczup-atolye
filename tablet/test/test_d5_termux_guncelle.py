"""D5: Termux'ta tek komutla indir → SHA denetle → imzala → sertifika doğrula → kurulum ekranı.

Android araçları sahte (PATH'te küçük betikler); akışın kararları sınanır: bozuk SHA, yanlış sertifika ve
yanlış sürüm durur; doğru çıktıda imzalı APK yazılır ve kurulum ekranı açılır."""
import hashlib
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

TABLET = Path(__file__).resolve().parents[1]
CERT = 'd21fa92de8bf719fa9337bdcd92f1fc4acc66e03d01640918256b51973dfa29d'


def _exe(path, body):
    path.write_text('#!/usr/bin/env bash\n' + body, encoding='utf-8')
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


class TermuxUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='meczup-d5-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bin = self.tmp / 'bin'
        self.bin.mkdir()
        self.cert = CERT
        _exe(self.bin / 'zipalign', 'cp "${@: -2:1}" "${@: -1}"\n')
        _exe(self.bin / 'apksigner', 'if [[ $1 == sign ]]; then out=""; prev=""; for a in "$@"; do [[ $prev == --out ]] && out=$a; prev=$a; done; '
                                     'cp "${@: -1}" "$out"; else echo "Signer #1 certificate SHA-256 digest: $FAKE_CERT"; fi\n')
        _exe(self.bin / 'aapt', "echo \"package: name='sanat.meczup.atolye' versionCode='89' versionName='0.86-test.1'\"\n")
        _exe(self.bin / 'termux-open', 'echo "$@" > "$OPENED"\n')
        self.ci = self.tmp / 'ci'
        self.ci.mkdir()
        apk = self.ci / 'Meczup_Atolye_0.86-test.1_aligned-unsigned.apk'
        apk.write_bytes(b'PK\x03\x04 sahte apk')
        (self.ci / 'unsigned-sha256.txt').write_text(
            hashlib.sha256(apk.read_bytes()).hexdigest() + '  ' + apk.name + '\n')
        (self.ci / 'build-record.txt').write_text('SOURCE_COMMIT=' + 'a' * 40 + '\nVERSION=0.86-test.1\n'
                                                  'PACKAGE_IS_UNSIGNED=true\nNO_SECRETS_IN_CI=true\n')
        (self.ci / 'android-badging.txt').write_text("package: name='sanat.meczup.atolye' versionCode='89'\n")
        self.ks = self.tmp / 'meczup.p12'
        self.ks.write_bytes(b'anahtar')
        self.out = self.tmp / 'indirilenler'
        self.out.mkdir()

    def run_script(self, *args, cert=None, **env):
        full = {**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'FAKE_CERT': cert or self.cert,
                'OPENED': str(self.tmp / 'opened.txt'), 'MECZUP_KEYSTORE_PATH': str(self.ks),
                'MECZUP_KEYSTORE_PASSWORD': 'parola-deneme', 'MECZUP_OUT_DIR': str(self.out), 'HOME': str(self.tmp),
                **env}
        full.pop('ANDROID_SDK_ROOT', None)
        full.pop('ANDROID_HOME', None)
        return subprocess.run(['bash', str(TABLET / 'termux_guncelle.sh'), *args], env=full,
                              capture_output=True, text=True, timeout=60)

    def test_happy_path_signs_verifies_and_opens_installer(self):
        r = self.run_script(str(self.ci), MECZUP_EXPECTED_VERSION='0.86-test.1')
        self.assertEqual(r.returncode, 0, r.stderr)
        signed = self.out / 'Meczup_Atolye_0.86-test.1_imzali.apk'
        self.assertTrue(signed.is_file())
        self.assertIn('Sürüm 0.86-test.1 (kod 89)', r.stderr)
        self.assertIn('İmza doğrulandı', r.stdout)
        self.assertIn('application/vnd.android.package-archive', (self.tmp / 'opened.txt').read_text())
        self.assertNotIn('parola-deneme', r.stdout + r.stderr)

    def test_tampered_apk_wrong_certificate_and_wrong_version_stop(self):
        apk = next(self.ci.glob('*.apk'))
        original = apk.read_bytes()
        apk.write_bytes(original + b'x')
        r = self.run_script(str(self.ci))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('SHA-256 CI kaydıyla uyuşmuyor', r.stderr)
        apk.write_bytes(original)
        r = self.run_script(str(self.ci), cert='0' * 64)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('Sertifika kurulu APK ile eşleşmedi', r.stderr)
        self.assertFalse((self.tmp / 'opened.txt').exists())
        r = self.run_script(str(self.ci), MECZUP_EXPECTED_VERSION='0.85-test.1')
        self.assertIn('beklenen 0.85-test.1', r.stderr)

    def test_falls_back_to_ci_apksigner_jar_without_termux_apksigner(self):
        (self.bin / 'apksigner').unlink()
        (self.ci / 'apksigner.jar').write_bytes(b'jar')
        _exe(self.bin / 'java', 'shift 2; exec apksigner_jar "$@"\n')
        _exe(self.bin / 'apksigner_jar', 'if [[ $1 == sign ]]; then out=""; prev=""; for a in "$@"; do [[ $prev == --out ]] && out=$a; prev=$a; done; '
                                         'cp "${@: -1}" "$out"; else echo "Signer #1 certificate SHA-256 digest: $FAKE_CERT"; fi\n')
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main()
