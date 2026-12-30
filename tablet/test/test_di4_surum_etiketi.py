"""SON_HAL 8f Dİ-4: main'e birleşen sürüm kendiliğinden v<sürüm> etiketi + sürüm sayfası alır."""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'surum_etiketi.py'
WORKFLOW = ROOT / '.github' / 'workflows' / 'verify-atolye.yml'
SHA = 'a' * 64
COMMIT = 'b' * 40

_spec = importlib.util.spec_from_file_location('surum_etiketi', SCRIPT)
surum_etiketi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(surum_etiketi)


class SurumEtiketiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'docs' / 'surumler').mkdir(parents=True)
        state = {'current': {'version': '0.87-test.1', 'version_code': 91, 'application_id': 'sanat.meczup.atolye',
                             'release_record': 'docs/surumler/0.87-test.1.md'}}
        (self.root / 'project-state.json').write_text(json.dumps(state), encoding='utf-8')
        (self.root / 'docs/surumler/0.87-test.1.md').write_text('# 0.87-test.1 — sürüm kaydı\n\nDeğişenler.\n', encoding='utf-8')
        self.delivery = self.root / 'delivery'
        self.delivery.mkdir()
        (self.delivery / 'unsigned-sha256.txt').write_text(f'{SHA}  Meczup_Atolye_0.87-test.1_aligned-unsigned.apk\n')

    def tearDown(self):
        self.tmp.cleanup()

    def test_not_surum_commit_sha_ve_kayit_tasir(self):
        tag, body, pre = surum_etiketi.notes(self.root, COMMIT, self.delivery)
        self.assertEqual(tag, 'v0.87-test.1')
        self.assertTrue(pre)
        self.assertIn('sürüm kodu **91**', body)
        self.assertIn(COMMIT, body)
        self.assertIn(SHA, body)
        self.assertIn('APK bu sayfaya yüklenmez', body)
        self.assertIn('# 0.87-test.1 — sürüm kaydı', body)

    def test_baska_surumun_sha_si_alinmaz(self):
        (self.delivery / 'unsigned-sha256.txt').write_text(f'{SHA}  Meczup_Atolye_0.86-test.2_aligned-unsigned.apk\n')
        _, body, _ = surum_etiketi.notes(self.root, COMMIT, self.delivery)
        self.assertNotIn(SHA, body)
        self.assertIn('bulunamadı', body)

    def test_gecersiz_commit_ve_surum_reddedilir(self):
        with self.assertRaises(ValueError):
            surum_etiketi.notes(self.root, 'abc', self.delivery)
        for bad in ('', 'v0.86', '0.86-test.2; rm -rf /', '0.86 test'):
            with self.assertRaises(ValueError):
                surum_etiketi.tag_name(bad)
        self.assertEqual(surum_etiketi.tag_name('1.0'), 'v1.0')

    def test_komut_satiri_yalniz_etiketi_yazar(self):
        out = self.root / 'notlar.md'
        proc = subprocess.run([sys.executable, str(SCRIPT), '--kok', str(self.root), '--commit', COMMIT,
                               '--yapit', str(self.delivery), '--cikti', str(out)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), 'v0.87-test.1 on-surum')
        self.assertIn(SHA, out.read_text(encoding='utf-8'))
        bad = subprocess.run([sys.executable, str(SCRIPT), '--kok', str(self.root), '--commit', 'x',
                              '--cikti', str(out)], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, '')

    def test_gercek_depo_durumu_icin_not_hazirlanir(self):
        tag, body, _ = surum_etiketi.notes(ROOT, COMMIT, None)
        state = json.loads((ROOT / 'project-state.json').read_text(encoding='utf-8'))['current']
        self.assertEqual(tag, 'v' + state['version'])
        self.assertIn(state['release_record'], body)

    def test_ci_isi_yalniz_main_pushunda_ve_yesilden_sonra(self):
        yml = WORKFLOW.read_text(encoding='utf-8')
        job = yml[yml.index('\n  surum-etiketi:'):]
        self.assertIn('needs: [validation, python, tarayici, android]', job)
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", job)
        self.assertIn('contents: write', job)
        self.assertIn('zaten var; dokunulmadı', job)
        self.assertIn('scripts/surum_etiketi.py', job)
        self.assertNotIn('gh release upload', job)
        self.assertNotIn('.apk', job)
        head = yml[:yml.index('\njobs:')]
        self.assertIn('contents: read', head)
        self.assertEqual(yml.count('contents: write'), 1)


if __name__ == '__main__':
    unittest.main()
