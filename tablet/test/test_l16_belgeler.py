"""L16: proje kaydı gerçekle karşılaştırılır; kabul adımları kalkmış ekranlara yönlendirmez."""
import copy
import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import kabul_adimlari

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('check_project_memory', ROOT / 'scripts/check_project_memory.py')
memory = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(memory)
STATE = json.loads((ROOT / 'project-state.json').read_text(encoding='utf-8'))


class ProjectStateFacts(unittest.TestCase):
    def errors(self, change=lambda state: None):
        state = copy.deepcopy(STATE)
        change(state)
        found = []
        # Keşif burada yeniden koşmaz; sayıyı CI'daki betik kendisi bulur.
        with patch.object(memory, 'ERRORS', found), redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()), \
                patch.object(memory, 'python_test_count', lambda: STATE['current']['tests']['counts']['python']):
            memory.check_facts(state, state['current'])
        return ' | '.join(found)

    def test_record_matches_the_repository(self):
        self.assertEqual(self.errors(), '')

    def test_stale_counts_date_and_installed_version_are_caught(self):
        self.assertIn('counts.python', self.errors(lambda s: s['current']['tests']['counts'].update(python=1150)))
        self.assertIn('counts.ekran', self.errors(lambda s: s['current']['tests']['counts'].update(ekran=709)))
        self.assertIn('updated_at', self.errors(lambda s: s.update(updated_at='2026-09-01')))
        vague = '0.83 (test numarası cihazda doğrulanacak)'
        self.assertIn('exact version', self.errors(lambda s: s['current']['installed_on_device'].update(version=vague)))
        self.assertIn('installed_and_opened', self.errors(
            lambda s: s['current']['user_device_acceptance'].update(
                installed_and_opened=not s['current']['user_device_acceptance']['installed_and_opened'])))


class StepsPointAtTodaysScreens(unittest.TestCase):
    def test_removed_screens_and_formats_are_not_named(self):
        text = ' '.join(s['do'] + ' ' + s['see'] for s in kabul_adimlari.STEPS)
        for gone in ('Model bağlantıları', 'Otonomi kuralları', 'K11 kart', 'zincir kart', 'Meczup’a devret', 'SUNO →',
                     'MİKS →', 'Yaşayan Meczup panel', 'Müzik panelinde', 'üretim formu', 'ajan-N-2', '0.83'):
            self.assertNotIn(gone, text)


if __name__ == '__main__':
    unittest.main()
