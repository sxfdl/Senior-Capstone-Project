"""Tests for the saved progress.

    python tests/test_progress.py -v
"""

import json
import os
import sys
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import levels            # noqa: E402
from progress import Progress   # noqa: E402
from support import cleanup, tmp_dir  # noqa: E402


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.folder = tmp_dir(self._testMethodName)
        self.path = self.folder / "progress.json"
        self.progress = Progress(self.path)

    def tearDown(self):
        cleanup()

    def test_a_fresh_save_starts_at_level_one(self):
        self.assertEqual(self.progress.unlocked, 1)
        self.assertTrue(self.progress.is_unlocked(1))
        self.assertFalse(self.progress.is_unlocked(2))
        self.assertEqual(self.progress.total_stars(), 0)
        self.assertEqual(self.progress.cleared(), 0)

    def test_unlock_is_written_and_reloaded(self):
        self.progress.unlock(3)
        again = Progress(self.path)
        self.assertEqual(again.unlocked, 3)
        self.assertTrue(again.is_unlocked(3))

    def test_record_keeps_the_best_result(self):
        self.progress.record(1, 500, 2)
        self.progress.record(1, 400, 1)
        self.assertEqual(self.progress.best_of(1), 500)
        self.assertEqual(self.progress.stars_of(1), 2)

    def test_clearing_a_level_unlocks_the_next_one(self):
        self.progress.record(1, 999, 3)
        self.assertTrue(self.progress.is_unlocked(2))
        self.assertEqual(self.progress.next_level(), 2)

    def test_failing_does_not_unlock_anything(self):
        self.progress.record(1, 10, 0)
        self.assertFalse(self.progress.is_unlocked(2))
        self.assertEqual(self.progress.next_level(), 1)

    def test_unlock_cannot_go_past_the_last_level(self):
        self.progress.unlock(999)
        self.assertEqual(self.progress.unlocked, levels.count())

    def test_last_level_does_not_create_a_phantom_unlock(self):
        self.progress.unlock(levels.count())
        self.progress.record(levels.count(), 10_000, 3)
        self.assertEqual(self.progress.unlocked, levels.count())

    def test_counts(self):
        self.progress.record(1, 500, 2)
        self.progress.record(2, 600, 3)
        self.assertEqual(self.progress.cleared(), 2)
        self.assertEqual(self.progress.total_stars(), 5)

    def test_reset_clears_everything(self):
        self.progress.record(1, 500, 3)
        self.progress.reset()
        self.assertEqual(self.progress.unlocked, 1)
        self.assertEqual(self.progress.total_stars(), 0)

    def test_a_broken_file_is_ignored(self):
        self.path.write_text("{not json at all", encoding="utf-8")
        self.assertEqual(Progress(self.path).unlocked, 1)

    def test_unknown_fields_and_bad_values_are_tolerated(self):
        self.path.write_text(
            json.dumps({"unlocked": 2, "stars": {"1": 99, "x": 3}, "best": {"1": "42"}}),
            encoding="utf-8",
        )
        progress = Progress(self.path)
        self.assertEqual(progress.unlocked, 2)
        self.assertEqual(progress.stars_of(1), 3)
        self.assertEqual(progress.best_of(1), 42)

    def test_a_missing_folder_does_not_crash_saving(self):
        nested = self.folder / "a" / "b" / "progress.json"
        progress = Progress(nested)
        progress.record(1, 100, 1)
        self.assertTrue(nested.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)


