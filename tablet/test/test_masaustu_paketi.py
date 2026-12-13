"""Yol haritası 29: masaüstü paketi doğru dosyaları taşır, başlatıcılar çift tıklanır, ikinci açılış ağa gitmez,
tarayıcı bağlantı koduyla açılır."""
import importlib.util
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

TABLET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TABLET / 'sunucu'))
import atolye


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


paket = load('masaustu_paketi', TABLET.parent / 'scripts/masaustu_paketi.py')
kurulum = load('kurulum_masaustu', TABLET / 'kurulum.py')


class PackageTests(unittest.TestCase):
    def test_each_package_has_only_its_launcher_and_no_private_files(self):
        with tempfile.TemporaryDirectory() as temp:
            for target, launcher in paket.LAUNCHERS.items():
                with zipfile.ZipFile(paket.build(target, temp)) as archive:
                    names = archive.namelist()
                    self.assertIn(f'Meczup Atolye/{launcher}', names)
                    self.assertEqual([n for n in names if n.rsplit('/', 1)[-1] in paket.LAUNCHERS.values()],
                                     [f'Meczup Atolye/{launcher}'])
                    for required in ('kurulum.py', 'requirements.txt', 'BENI_OKU.txt', 'sunucu/atolye.py',
                                     'sunucu/web/index.html'):
                        self.assertIn('Meczup Atolye/' + required, names)
                    self.assertFalse([n for n in names if re.search(r'(/veri/|/calisma-ortami/|__pycache__|'
                                                                    r'\.sqlite3$|\.p12$|/test/|/app/)', n)])
                    mode = archive.getinfo(f'Meczup Atolye/{launcher}').external_attr >> 16
                    self.assertEqual(bool(mode & 0o111), target != 'windows')
                    readme = archive.read('Meczup Atolye/BENI_OKU.txt').decode('utf-8')
                    self.assertIn(launcher, readme)

    def test_windows_launcher_uses_crlf_and_checks_python(self):
        data = (TABLET / 'masaustu/Meczup Atolye.cmd').read_bytes()
        self.assertNotIn(b'\n', data.replace(b'\r\n', b''))
        self.assertIn(b'kurulum.py --baslat --ac', data)
        self.assertIn(b'python.org/downloads', data)
        for name in ('Meczup Atolye.command', 'Meczup Atolye.sh'):
            text = (TABLET / 'masaustu' / name).read_text(encoding='utf-8')
            self.assertIn('kurulum.py --baslat --ac', text)
            self.assertIn('3, 10', text)


class InstallerTests(unittest.TestCase):
    def test_second_launch_skips_pip_until_requirements_change(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / 'requirements.txt').write_text('tzdata==2026.6\n', encoding='utf-8')
            python = kurulum.runtime_python(base / 'calisma-ortami')
            python.parent.mkdir(parents=True)
            python.write_text('')
            self.assertFalse(kurulum.ready(base))
            (base / 'calisma-ortami' / kurulum.MARKER).write_text(kurulum.requirements_digest(base))
            self.assertTrue(kurulum.ready(base))
            (base / 'requirements.txt').write_text('tzdata==2027.1\n', encoding='utf-8')
            self.assertFalse(kurulum.ready(base))

    def test_linux_shortcut_points_at_the_launcher(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(kurulum.sys, 'platform', 'linux'):
            base, home = Path(temp) / 'paket', Path(temp) / 'ev'
            base.mkdir()
            (base / 'Meczup Atolye.sh').write_text('#!/bin/sh\n')
            entry = kurulum.linux_shortcut(base, home=home).read_text(encoding='utf-8')
            self.assertIn('Name=Meczup Atölye', entry)
            self.assertIn(f'Exec=sh "{base / "Meczup Atolye.sh"}"', entry)
        with tempfile.TemporaryDirectory() as temp:
            self.assertIsNone(kurulum.linux_shortcut(Path(temp), home=Path(temp)))  # başlatıcı yoksa dokunmaz


class BrowserOpenTests(unittest.TestCase):
    def test_pairing_url_matches_what_the_page_reads(self):
        url = atolye.local_pairing_url(8765)
        self.assertTrue(url.startswith('http://127.0.0.1:8765/#baglan='))
        page = (TABLET / 'sunucu/web/atolye.js').read_text(encoding='utf-8')
        pattern = re.search(r"const pairing = /(.+)/\.exec\(location\.hash\)", page).group(1)
        self.assertRegex('#' + url.split('#', 1)[1], pattern.replace('\\/', '/'))

    def test_open_in_browser_never_raises(self):
        with patch('webbrowser.open', side_effect=RuntimeError('tarayıcı yok')):
            atolye.open_in_browser(8765)


if __name__ == '__main__':
    unittest.main()
