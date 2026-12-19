"""In-memory unit checks only. No reports, labels or plots are written."""
import unittest
from unittest.mock import patch
from ab_test import paired
from confusion import metrics, labels
from blind import sample
from plot import curves
from study_data import GRID, load


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(id=f"{t}-{n}-{l}", text=str(t), noise=n, level=l,
                          cosine_sim=.8, levenshtein_sim=.5, judge_score=4, meaning_preserved="yes")
                     for t in range(4) for n, l in GRID]

    def test_grid_and_baseline(self):
        with patch("study_data.read", return_value=self.rows):
            rows = load("A")
        self.assertEqual(curves(rows, "char")["judge_score"], [.8]*3)
        self.assertEqual(sample(rows), sample(rows[::-1]))
        self.assertEqual(len(set(sample(rows))), 10)

    def test_missing_rows(self):
        with patch("study_data.read", return_value=self.rows[:-1]), self.assertRaises(ValueError):
            load("A")

    def test_counts(self):
        self.assertEqual(metrics([1, 0, 1], [1, 1, 1]), (2, 1, 0, 0, 2/3, 2/3, 1))
        self.assertEqual(metrics([0], [0])[-2:], (None, None))

    def test_missing_label(self):
        with patch("confusion.worksheet", return_value=[["id", "a", "b", ""]]):
            with self.assertRaises(ValueError):
                labels([], [dict(id="id", original="a", final="b", human_kept="")])

    def test_sign_flips(self):
        self.assertEqual(paired([1, 1], [1, 1])[3:], (1, "undefined"))
        self.assertLess(paired([0]*20, [1]*20)[3], .05)
        self.assertEqual(paired([1]*20, [0]*20)[3], 1)
