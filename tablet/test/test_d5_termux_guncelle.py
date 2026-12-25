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

    def zip_of_ci(self):
        """CI çıktısı tek ZIP; GitHub onun özetini bildirir (A17). Döner: (yol, özet)."""
        archive = Path(shutil.make_archive(str(self.tmp / 'paket'), 'zip', self.ci))
        return archive, hashlib.sha256(archive.read_bytes()).hexdigest()

    def run_script(self, *args, cert=None, **env):
        if args == (str(self.ci),) and 'MECZUP_FROM_ATOLYE' not in env:  # doğrulanmış paket: özetini Atölye verir
            archive, digest = self.zip_of_ci()
            args, env = (str(archive),), {'MECZUP_EXPECTED_ZIP_SHA256': digest, **env}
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

    def test_roadmap_24_keeps_script_copy_and_allows_atolye_to_start_it(self):
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.tmp / 'meczup' / 'termux_guncelle.sh').is_file())
        self.assertTrue((self.tmp / 'meczup' / 'imzala_test_apk.sh').is_file())
        props = self.tmp / '.termux' / 'termux.properties'
        self.assertIn('allow-external-apps = true', props.read_text())
        self.assertIn('Termux ayarı açıldı', r.stderr)
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(props.read_text().count('allow-external-apps'), 1)
        self.assertNotIn('Termux ayarı açıldı', r.stderr)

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


    # ---- M14 (sahip, 8 Aralık sırası): önek, betik yolu, saklama süresi
    def test_m14_old_prefixed_sha_record_still_verifies(self):
        apk = next(self.ci.glob('*.apk'))
        (self.ci / 'unsigned-sha256.txt').write_text(
            hashlib.sha256(apk.read_bytes()).hexdigest() + '  delivery/' + apk.name + '\n')
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_m14_script_alone_finds_the_signer_inside_the_ci_output(self):
        alone = self.tmp / 'yalniz'
        alone.mkdir()
        shutil.copy(TABLET / 'termux_guncelle.sh', alone / 'termux_guncelle.sh')
        shutil.copy(TABLET / 'imzala_test_apk.sh', self.ci / 'imzala_test_apk.sh')
        full = {**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'FAKE_CERT': self.cert,
                'OPENED': str(self.tmp / 'opened.txt'), 'MECZUP_KEYSTORE_PATH': str(self.ks),
                'MECZUP_KEYSTORE_PASSWORD': 'parola-deneme', 'MECZUP_OUT_DIR': str(self.out), 'HOME': str(self.tmp)}
        archive, full['MECZUP_EXPECTED_ZIP_SHA256'] = self.zip_of_ci()
        full.pop('ANDROID_SDK_ROOT', None)  # CI'daki gerçek SDK araçları sahte APK'yı açamaz (run_script gibi)
        full.pop('ANDROID_HOME', None)
        r = subprocess.run(['bash', str(alone / 'termux_guncelle.sh'), str(archive)], env=full,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        (self.ci / 'imzala_test_apk.sh').unlink()
        archive, full['MECZUP_EXPECTED_ZIP_SHA256'] = self.zip_of_ci()
        r = subprocess.run(['bash', str(alone / 'termux_guncelle.sh'), str(archive)], env=full,
                           capture_output=True, text=True, timeout=60)
        self.assertIn('imzala_test_apk.sh bulunamadı', r.stderr)

    def test_m14_expired_artifact_reruns_the_run_then_downloads(self):
        log = self.tmp / 'gh.log'
        self._gh_download(expired='true')
        gh = (self.bin / 'gh').read_text()
        (self.bin / 'gh').write_text(gh.replace('case "$1 $2" in', f'echo "$@" >> {log}\ncase "$1 $2" in', 1))
        _exe(self.bin / 'sleep', 'exit 0\n')
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('saklama süresi dolmuş; koşuyu yeniden başlatıyorum', r.stderr)
        calls = log.read_text()
        self.assertIn('run rerun 4242', calls)
        self.assertLess(calls.index('run watch 4242'), calls.index('artifacts/900/zip'))

    def test_m14_ci_writes_sha_without_prefix_and_keeps_30_days(self):
        yml = (TABLET.parent / '.github' / 'workflows' / 'android-unsigned.yml').read_text()
        self.assertIn('(cd delivery && sha256sum "$(basename "$target")" > unsigned-sha256.txt)', yml)
        self.assertNotIn('sha256sum "$target" > delivery/unsigned-sha256.txt', yml)
        block = yml[yml.index('name: meczup-unsigned-build'):]
        self.assertIn('retention-days: 30', block[:400])

    # ---- Yol haritası 11 (13 Aralık): parmak izi biçimleri, Huawei'de açma, GitHub'a ulaşılamayınca ZIP
    def test_r11_fingerprint_formats_are_read(self):
        spaced = ' '.join(self.cert[i:i + 2].upper() for i in range(0, 64, 2))
        for line in (f'Signer (minSdkVersion=24, maxSdkVersion=2147483647) certificate SHA-256 digest: {self.cert}',
                     f'V2 Signer: certificate SHA-256 digest: {self.cert}',
                     f'V3.1 Signer (minSdkVersion=33): certificate SHA-256 digest: {spaced}',
                     f'Signer #1 certificate SHA-256 digest: {spaced}\r',
                     'Signer #1 certificate SHA-256 digest: ' + ':'.join(self.cert[i:i + 2] for i in range(0, 64, 2))):
            _exe(self.bin / 'apksigner', 'if [[ $1 == sign ]]; then out=""; prev=""; for a in "$@"; do [[ $prev == --out ]] && out=$a; prev=$a; done; '
                                         f'cp "${{@: -1}}" "$out"; else echo "Verifies"; printf \'%s\\n\' "{line}"; fi\n')
            for old in self.out.glob('*'):
                old.unlink()
            r = self.run_script(str(self.ci))
            self.assertEqual(r.returncode, 0, line + '\n' + r.stderr)
        _exe(self.bin / 'apksigner', 'if [[ $1 == sign ]]; then out=""; prev=""; for a in "$@"; do [[ $prev == --out ]] && out=$a; prev=$a; done; '
                                     'cp "${@: -1}" "$out"; else echo "Verifies"; fi\n')
        r = self.run_script(str(self.ci))
        self.assertIn('sertifika özeti okunamadı', r.stderr)

    def test_r11_installer_falls_back_without_type_and_then_prints_the_path(self):
        _exe(self.bin / 'termux-open', '[[ $1 == --content-type ]] && exit 1; echo "$@" > "$OPENED"\n')
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn('--content-type', (self.tmp / 'opened.txt').read_text())
        _exe(self.bin / 'termux-open', 'exit 1\n')
        for old in self.out.glob('*'):
            old.unlink()
        r = self.run_script(str(self.ci))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('İmzalı APK hazır', r.stderr)

    def test_r11_unreachable_github_uses_the_downloaded_zip_and_backup_key(self):
        downloads = self.tmp / 'storage' / 'downloads'
        downloads.mkdir(parents=True)
        shutil.make_archive(str(downloads / 'meczup-unsigned-build (1)'), 'zip', self.ci)
        key = downloads / 'Meczup_Atolye_Imza_Yedegi.p12'
        key.write_bytes(b'anahtar')
        _exe(self.bin / 'gh', 'exit 1\n')
        digest = hashlib.sha256((downloads / 'meczup-unsigned-build (1).zip').read_bytes()).hexdigest()
        r = self.run_script(MECZUP_KEYSTORE_PATH='', MECZUP_EXPECTED_ZIP_SHA256=digest)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('meczup-unsigned-build (1).zip kullanılıyor', r.stderr)
        (downloads / 'meczup-unsigned-build (1).zip').unlink()
        r = self.run_script(MECZUP_KEYSTORE_PATH='')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('https://github.com/meczupsanat/meczup-atolye/actions/workflows/verify-atolye.yml', r.stderr)

    # ---- L13 (Ö56): betik ve imzalayıcı yeni CI çıktısından yenilenir
    def _gh_download(self, expired='false'):
        archive, digest = self.zip_of_ci()
        api = 'api repos/meczupsanat/meczup-atolye/actions'
        _exe(self.bin / 'gh', f"""case "$1 $2" in
  "run list") echo 4242 ;;
  "{api}/runs/4242/artifacts") if [[ $* == *digest* ]]; then echo "900 sha256:{digest}"; else echo {expired}; fi ;;
  "{api}/runs/4242") echo "push main meczupsanat/meczup-atolye .github/workflows/verify-atolye.yml success" ;;
  "{api}/artifacts/900/zip") cat {archive} ;;
  "run rerun"|"run watch") exit 0 ;;
esac
""")

    def test_l13_github_output_renews_script_and_signer_and_signs_with_the_new_signer(self):
        keep = self.tmp / 'meczup'
        keep.mkdir()
        (keep / 'termux_guncelle.sh').write_text('# eski betik\n')
        (keep / 'imzala_test_apk.sh').write_text('# eski imzalayıcı\n')
        new_main = (TABLET / 'termux_guncelle.sh').read_text() + '\n# yeni sürüm işareti\n'
        new_signer = (TABLET / 'imzala_test_apk.sh').read_text().replace(
            "printf 'İmza doğrulandı.", "printf 'YENI-IMZALAYICI\\n'; printf 'İmza doğrulandı.")
        (self.ci / 'termux_guncelle.sh').write_text(new_main)
        (self.ci / 'imzala_test_apk.sh').write_text(new_signer)
        self._gh_download()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('YENI-IMZALAYICI', r.stdout)  # bu koşuda yeni imzalayıcı kullanıldı
        self.assertEqual((keep / 'termux_guncelle.sh').read_text(), new_main)
        self.assertEqual((keep / 'imzala_test_apk.sh').read_text(), new_signer)
        self.assertIn('Güncelleme betikleri yenilendi', r.stderr)
        self.assertFalse(list(keep.glob('.*.yeni')))

    def test_l13_broken_script_in_output_is_not_installed(self):
        keep = self.tmp / 'meczup'
        keep.mkdir()
        shutil.copy(TABLET / 'termux_guncelle.sh', keep / 'termux_guncelle.sh')
        (self.ci / 'termux_guncelle.sh').write_text('if then fi (\n')
        self._gh_download()
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((keep / 'termux_guncelle.sh').read_text(), (TABLET / 'termux_guncelle.sh').read_text())

    def test_l13_downloaded_zip_or_given_folder_does_not_replace_the_script(self):
        """Doğrulanmayan paketin betiği hiçbir zaman yerleşmez (A17: imzaya da gelmez)."""
        keep = self.tmp / 'meczup'
        keep.mkdir()
        shutil.copy(TABLET / 'termux_guncelle.sh', keep / 'termux_guncelle.sh')
        (self.ci / 'termux_guncelle.sh').write_text('# İndirilenler’den gelen betik\n')
        r = self.run_script(str(self.ci), MECZUP_FROM_ATOLYE='1')
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual((keep / 'termux_guncelle.sh').read_text(), (TABLET / 'termux_guncelle.sh').read_text())
        self.assertNotIn('yenilendi', r.stderr)

    def test_l13_gh_without_login_says_so(self):
        _exe(self.bin / 'gh', 'exit 1\n')
        r = self.run_script()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("gh auth login", r.stderr)

    def test_l13_vault_password_reaches_only_the_signer(self):
        envlog = self.tmp / 'env.log'
        self._gh_download()
        gh = (self.bin / 'gh').read_text()
        (self.bin / 'gh').write_text(gh.replace('case "$1 $2" in', f'env >> {envlog}\ncase "$1 $2" in', 1))
        _exe(self.bin / 'termux-open', 'env >> "$OPENED.env"; echo "$@" > "$OPENED"\n')
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('İmza doğrulandı', r.stdout)  # imzalayıcı parolayı aldı (sormadı)
        self.assertNotIn('parola-deneme', envlog.read_text())
        self.assertNotIn('parola-deneme', (self.tmp / 'opened.txt.env').read_text())
        self.assertNotIn('parola-deneme', r.stdout + r.stderr)

if __name__ == '__main__':
    unittest.main()
