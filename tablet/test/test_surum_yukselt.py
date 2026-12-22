"""D2: sürüm tek komutla üç dosyada birlikte yükselir."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('surum_yukselt', ROOT / 'scripts/surum_yukselt.py')
surum_yukselt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(surum_yukselt)


class SurumYukseltTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for rel in ('tablet/app/build.gradle', 'tablet/sunucu/build_info.py', 'project-state.json'):
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.tmp / rel)
        (self.tmp / 'docs/surumler').mkdir(parents=True)
        self.state = json.loads((ROOT / 'project-state.json').read_text(encoding='utf-8'))['current']

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_three_files_move_together(self):
        new_code = self.state['version_code'] + 1
        out = surum_yukselt.bump('9.99-test.1', root=self.tmp, today='2026-12-05',
                                 branch='docs/x', base='a' * 40)
        self.assertEqual(out['new'], ['9.99-test.1', new_code])
        gradle = (self.tmp / 'tablet/app/build.gradle').read_text(encoding='utf-8')
        self.assertIn("versionName '9.99-test.1'", gradle)
        self.assertIn(f'versionCode {new_code}', gradle)
        info = (self.tmp / 'tablet/sunucu/build_info.py').read_text(encoding='utf-8')
        self.assertIn("VERSION='9.99-test.1'", info)
        self.assertIn(f'VERSION_CODE={new_code}', info)
        cur = json.loads((self.tmp / 'project-state.json').read_text(encoding='utf-8'))['current']
        self.assertEqual((cur['version'], cur['version_code'], cur['branch'], cur['base_source_commit']),
                         ('9.99-test.1', new_code, 'docs/x', 'a' * 40))
        self.assertFalse(cur['user_device_acceptance']['installed_and_opened'])  # L16: yeni sürüm cihazda değil
        record = (self.tmp / cur['release_record']).read_text(encoding='utf-8')
        self.assertIn('9.99-test.1', record)
        self.assertIn(str(new_code), record)
        self.assertIn('not signed', record)

    def test_same_name_or_lower_code_refused(self):
        with self.assertRaises(SystemExit):
            surum_yukselt.bump(self.state['version'], root=self.tmp)
        with self.assertRaises(SystemExit):
            surum_yukselt.bump('9.99-test.1', code=self.state['version_code'], root=self.tmp)


if __name__ == '__main__':
    unittest.main()
