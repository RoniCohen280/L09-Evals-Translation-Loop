"""Offline aggregation and retry safeguards, with no experiment files."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from finish_a import disagreements, preserve
from study_data import GRID


class FinishTests(unittest.TestCase):
    def test_threshold_and_aggregate_privacy(self):
        rows = [dict(id="private-id", noise=n, level=l, cosine_sim=.85,
                     meaning_preserved=False, levenshtein_sim=1-l, judge_score=5)
                for n, l in GRID for _ in range(4)]
        content = disagreements(rows)
        self.assertIn("| Overall | 20 | 20 | 0 | 100% |", content)
        self.assertIn("| levenshtein_sim | char | 1.0000 | 0.8000 | 0.6000 | 0.3000 |", content)
        self.assertNotIn("private-id", content)

    def test_retry_preserves_files(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "unit.txt"
            preserve(path, b"first")
            preserve(path, b"first")
            with self.assertRaises(FileExistsError):
                preserve(path, b"second")
            self.assertEqual(path.read_bytes(), b"first")
