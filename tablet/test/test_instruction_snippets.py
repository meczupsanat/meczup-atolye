import sqlite3
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunucu"))
import instruction_snippets as snippets


class SnippetTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        snippets.initialize(self.db)

    def test_persistence_and_order(self):
        parts = [{"id": "m1", "speaker": "Sen", "text": "ilk"},
                 {"id": "m2", "speaker": "Meczup", "text": "ikinci"}]
        snippets.save(self.db, "esik", "chat1", parts)
        self.assertEqual(snippets.read(self.db, "esik", "chat1"), parts)
        self.assertEqual(snippets.read(self.db, "other", "chat1"), [])
        snippets.save(self.db, "esik", "chat1", parts[::-1])
        self.assertEqual(snippets.read(self.db, "esik", "chat1"), parts[::-1])

    def test_reject_invalid_without_deleting_previous(self):
        parts = [{"id": "m1", "speaker": "Sen", "text": "valid"}]
        snippets.save(self.db, "esik", "chat1", parts)
        with self.assertRaises(ValueError):
            snippets.save(self.db, "esik", "chat1", [{"id": "m2", "speaker": "", "text": "bad"}])
        self.assertEqual(snippets.read(self.db, "esik", "chat1"), parts)


    def test_revision_conflict_preserves_existing_selection(self):
        snippets.save(self.db, "w1", "c1", [{"id":"x","speaker":"A","text":"first"}])
        with self.assertRaises(ValueError):
            snippets.save(self.db, "w1", "c1", [], expected_version=0)
        self.assertEqual(snippets.snapshot(self.db, "w1", "c1")["version"], 1)
        self.assertEqual(snippets.read(self.db, "w1", "c1")[0]["text"], "first")
        self.assertEqual(snippets.save(self.db, "w1", "c1", [], expected_version=1)["version"], 2)

if __name__ == "__main__":
    unittest.main()
