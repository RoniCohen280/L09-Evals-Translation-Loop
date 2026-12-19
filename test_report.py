from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import report


class TestReport(unittest.TestCase):
    def test_unknown_is_not_zero(self):
        call = dict(input_tokens=1, output_tokens=2, cost_usd=None)
        self.assertEqual(report.audit("group", [call]), "| group | 1 | 1 | 2 | unknown |")
        with self.assertRaises(ValueError):
            report.audit("group", [dict(call, cost_usd=-1)])

    def test_preserve_edits(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "evals.md"
            path.write_text(report.TEMPLATE, encoding="utf-8")
            report.save("edited", path)
            with self.assertRaises(FileExistsError):
                report.save("replacement", path)
            self.assertEqual(path.read_text("utf-8"), "edited")

    def test_missing_capture(self):
        with patch("report.digest", return_value="unused"), patch.object(Path, "glob", return_value=[]):
            with self.assertRaises(ValueError):
                report.evidence(10)
