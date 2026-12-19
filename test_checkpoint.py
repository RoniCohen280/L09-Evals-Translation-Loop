"""Offline guard checks. No browsers, experiment data or screenshots required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import checkpoint


class CaptureSafety(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.enterContext(patch.object(checkpoint, "ROOT", self.root))
        self.renderer = self.enterContext(patch.object(checkpoint, "render"))

    def tearDown(self):
        self.renderer.assert_not_called()

    def test_missing(self):
        for step in (4, 6, 9, 10, 11):
            with self.subTest(step=step), self.assertRaises(ValueError):
                checkpoint.capture(step)

    def test_failed_producer(self):
        with self.assertRaises(InterruptedError), checkpoint.automatic(4):
            raise InterruptedError

    def test_sensitive_empty_stale(self):
        file = self.root / "results" / "selftest.txt"
        file.parent.mkdir()
        for content in ("", "   ", "Authorization:", "API_KEY=", "C:/Users/"):
            file.write_text(content)
            with self.assertRaises(ValueError):
                checkpoint.capture(6)
        with self.assertRaisesRegex(ValueError, "Stale"):
            checkpoint.capture(6, since_ns=file.stat().st_mtime_ns + 1)


if __name__ == "__main__":
    unittest.main()
