"""SON_HAL 8f Dİ-8: PR'ın main'den kaç commit ileride olduğu CI'da sayılır; sınır aşılırsa yalnız uyarı."""
import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'pr_boyut.py'
WORKFLOW = ROOT / '.github' / 'workflows' / 'verify-atolye.yml'

_spec = importlib.util.spec_from_file_location('pr_boyut', SCRIPT)
pr_boyut = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr_boyut)


class PrBoyutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)
        env = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.invalid',
               'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.invalid'}
        self.git = lambda *a: subprocess.run(['git', *a], cwd=self.repo, check=True, capture_output=True, env=env)
        self.git('init', '-q', '-b', 'main')
        self.git('commit', '-q', '--allow-empty', '-m', 'taban')
        self.git('checkout', '-q', '-b', 'is')
        for n in range(3):
            self.git('commit', '-q', '--allow-empty', '-m', f'is {n}')

    def test_counts_commits_ahead_of_base(self):
        self.assertEqual(pr_boyut.ahead('main', 'HEAD', cwd=self.repo), 3)

    def test_over_limit_is_a_warning_not_a_failure(self):
        self.assertTrue(pr_boyut.message(61, 'origin/main').startswith('::warning title=PR boyutu (Dİ-8)::'))
        self.assertIn('61 commit', pr_boyut.message(61, 'origin/main'))
        self.assertFalse(pr_boyut.message(60, 'origin/main').startswith('::warning'))
        result = subprocess.run(['python3', str(SCRIPT), 'olmayan-dal'], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('::warning', result.stdout)

    def test_ci_runs_it_only_on_pull_requests_against_main(self):
        flow = WORKFLOW.read_text(encoding='utf-8')
        self.assertIn('python3 scripts/pr_boyut.py origin/main "${{ github.event.pull_request.head.sha }}"', flow)
        step = flow[flow.index('PR boyut freni (Dİ-8'):]
        self.assertIn("if: github.event_name == 'pull_request'", step[:200])


if __name__ == '__main__':
    unittest.main()
