"""Offline runner checks. Temporary directories only."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import Mock, patch

import run_loop


class Runner(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch("builtins.print"))
        self.enterContext(chdir(self.enterContext(TemporaryDirectory())))
        Path("texts").mkdir()
        for i in range(1, 5):
            Path(f"texts/t{i}.txt").write_text("unit test")
        for v in ("A", "B"):
            folder = Path("versions", v)
            folder.mkdir(parents=True)
            for lang in ("fr", "he", "en"):
                (folder / f"translator-{lang}.md").write_text(v)
        Path("versions/judge.md").write_text("judge")
        self.args = SimpleNamespace(provider="test", translator="translator", judge="judge",
                                    version="A")
        self.jobs = run_loop.plan()
        self.provider = Mock()
        self.agents = Mock()
        self.agents.translate.return_value = (dict(fr="f", he="h", final="end"), [{}]*3)
        self.agents.evaluate.return_value = (dict(score=2, meaning_preserved=False), {})
        self.enterContext(patch.dict(sys.modules, {
            "agents": self.agents, "providers": self.provider,
            "judge_tools": SimpleNamespace(metrics=lambda a, b: dict(cosine_sim=0, levenshtein_sim=0)),
            "noise": Mock(char_noise=lambda *a: "c", word_noise=lambda *a: "w")
        }))

    def test_resume(self):
        self.assertEqual(len(self.jobs), 20)
        run_loop.run(self.args, self.jobs)
        run_loop.run(self.args, self.jobs)
        self.assertEqual(self.agents.translate.call_count, 20)
        self.assertEqual(len(Path("runs/log-A.jsonl").read_text().splitlines()), 20)
        self.args.version = "B"
        self.args.judge = "changed"
        with self.assertRaises(ValueError):
            run_loop.run(self.args, self.jobs)
        self.args.judge = "judge"
        run_loop.run(self.args, self.jobs)
        self.assertEqual(self.agents.translate.call_count, 40)

    def test_dry(self):
        with patch.object(sys, "argv", ["run_loop.py", "--version", "A"]):
            run_loop.main()
        self.provider.Provider.assert_not_called()
        self.assertFalse(Path("results").exists())

    def test_failure(self):
        self.agents.translate.side_effect = ValueError
        with self.assertRaises(RuntimeError):
            run_loop.run(self.args, self.jobs)
        self.assertEqual(Path("runs/log-A.jsonl").read_bytes(), b"")
