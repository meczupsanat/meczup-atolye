import unittest
from pathlib import Path


class AutonomousUIContractTests(unittest.TestCase):
    def test_required_phrases_are_split_on_real_newlines(self):
        source=(Path(__file__).resolve().parents[1]/"sunucu"/"web"/"calisma.js").read_text()
        self.assertEqual(source.count("required.value.split('\\n')"),2)
        self.assertNotIn("required.value.split('\\\\n')",source)

    def test_explicit_consent_remains_required_for_paid_generation_and_delivery(self):
        source=(Path(__file__).resolve().parents[1]/"sunucu"/"web"/"calisma.js").read_text()
        self.assertIn("action:'run_model_draft'",source)
        self.assertIn("action:'submit_draft_delivery'",source)
        self.assertIn("window.confirm(",source)


if __name__=="__main__":
    unittest.main()
