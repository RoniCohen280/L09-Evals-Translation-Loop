"""Guard tests only. No live calls, output files or experiment data."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import Mock, patch

from pilot import Journal
from subscription import TRANSLATOR, JUDGE, allowed


class PilotGuards(unittest.TestCase):
    def test_limits(self):
        account = {"type": "chatgpt", "planType": "plus"}
        models = {TRANSLATOR, JUDGE}
        limits = {"primary": {"usedPercent": 40},
                  "credits": {"hasCredits": False, "unlimited": False}}
        self.assertTrue(allowed(account, models, limits))
        self.assertFalse(allowed(account, models, {}))
        self.assertFalse(allowed({}, models, limits))
        self.assertFalse(allowed(account, {TRANSLATOR}, limits))
        self.assertFalse(allowed(account, models, {**limits, "secondary": {"usedPercent": 100}}))
        limits["credits"]["hasCredits"] = True
        self.assertFalse(allowed(account, models, limits))

    def test_unknown_call_status_stops_retry(self):
        provider = Mock()
        provider.call.side_effect = TimeoutError
        with TemporaryDirectory() as tmp, patch("pilot.FOLDER", Path(tmp)), patch("pilot.verified"):
            with self.assertRaises(TimeoutError):
                Journal(provider).call(TRANSLATOR, "unit", "guard")
            with self.assertRaises(RuntimeError):
                Journal(provider).call(TRANSLATOR, "unit", "guard")
            provider.call.assert_called_once()

    def test_unverified_stops_call(self):
        provider = Mock()
        with patch("pilot.verified", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            Journal(provider).call(TRANSLATOR, "unit", "guard")
        provider.call.assert_not_called()
