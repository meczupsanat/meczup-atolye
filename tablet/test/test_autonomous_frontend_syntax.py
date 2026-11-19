"""Guard autonomous UI against JavaScript parse errors and newline regressions."""
import shutil
import subprocess
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "sunucu" / "web" / "calisma.js"


class AutonomousFrontendSyntaxTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_javascript_parses(self):
        result = subprocess.run(["node", "--check", str(SOURCE)],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_goal_step_job_creation_uses_existing_company_pipeline(self):
        server = (SOURCE.parents[1] / "atolye.py").read_text(encoding="utf-8")
        self.assertIn("if action == 'create_step_job':", server)
        self.assertIn("next_step = autonomous_steps.next_action(db, identity)", server)
        self.assertIn("company_ops.make_job(db, {", server)
        self.assertIn("Görev açıklaması en az 20 karakter olmalı.", server)
        self.assertIn("step_work, step_room, step_agent = studio.scope(db, {", server)
        self.assertIn("autonomous_steps.link_job(db, identity, position, job_id)", server)

    def test_autonomous_panel_awaits_in_async_function(self):
        source = SOURCE.read_text(encoding="utf-8")
        self.assertIn("async function autonomousGoalPanel(", source)
        self.assertNotIn("async async function", source)
        self.assertIn("action:'checkpoint'", source)
        self.assertIn("action:'complete'", source)
        self.assertIn("action:'complete_step'", source)
        self.assertIn("action:'create_step_job'", source)
        self.assertIn("Bu adım için yeni görev aç", source)
        self.assertIn("next.kind === 'ready_to_complete'", source)
        self.assertIn("next.kind === 'verify_approved_delivery'", source)
        self.assertIn("next.kind === 'assign_existing_job'", source)
        self.assertIn(r"finishProof.value.split('\\n')", source)
        self.assertIn("await autonomousGoalPanel(work, refresh)", source)
        self.assertIn(r"checks.value.split('\n')", source)


if __name__ == "__main__":
    unittest.main()
