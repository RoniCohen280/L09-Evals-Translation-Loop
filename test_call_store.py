"""Exercise interruption recovery in temporary directories only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from call_store import Gate, SavedCalls
from subscription import TRANSLATOR, JUDGE


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.path = Path(self.enterContext(TemporaryDirectory()))
        self.provider = Mock()
        self.enterContext(patch("builtins.print"))
        self.info = self.enterContext(patch("call_store.inspect"))
        self.info.return_value = ({"type": "chatgpt", "planType": "plus"}, {TRANSLATOR, JUDGE},
                                  {"primary": {"usedPercent": 10},
                                   "credits": {"hasCredits": False, "unlimited": False}})

    def journal(self):
        return SavedCalls(self.provider, self.path, Gate())

    def test_resume_partial(self):
        self.provider.call.side_effect = [{"text": "a"}, TimeoutError(), {"text": "b"}]
        first = self.journal()
        saved = first.call(TRANSLATOR, "fr", "input")
        with self.assertRaises(TimeoutError):
            first.call(TRANSLATOR, "he", "a")
        second = self.journal()
        self.assertEqual(second.call(TRANSLATOR, "fr", "input"), saved)
        self.assertEqual(second.call(TRANSLATOR, "he", "a")["text"], "b")
        self.assertEqual(self.provider.call.call_count, 3)
        with self.assertRaises(ValueError):
            self.journal().call(TRANSLATOR, "fr", "changed")

    def test_missing_allowance(self):
        self.info.return_value = ({}, set(), {})
        with self.assertRaises(RuntimeError):
            self.journal().call(TRANSLATOR, "fr", "input")
        self.provider.call.assert_not_called()

    def test_reset(self):
        account, models, limits = self.info.return_value
        blocked = dict(limits, primary={"usedPercent": 100, "resetsAt": 150})
        self.info.side_effect = [(account, models, blocked), (account, models, limits)]
        gate = Gate()
        with patch("call_store.time.time", return_value=100), patch.object(
                gate.stopped, "wait", return_value=False) as wait:
            gate.check(self.provider)
            wait.assert_called_once_with(55)
