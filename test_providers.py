"""Offline interface and isolation tests. No external processes or evidence."""
import json
from unittest import TestCase
from unittest.mock import Mock, patch
from agents import translate, evaluate
from providers import Provider, decode


class Isolation(TestCase):
    def test_roles(self):
        p = Mock()
        p.call.side_effect = [{"text": s} for s in ("first", "second", "third", "{}")]
        stages, _ = translate(p, "T", "A", "start")
        self.assertEqual([c.args[-1] for c in p.call.call_args_list], ["start", "first", "second"])
        with self.assertRaises(ValueError):
            evaluate(p, "J", "start", stages["final"], {})
        self.assertEqual(json.loads(p.call.call_args.args[-1]),
                         dict(ORIGINAL="start", FINAL="third", metrics={}))

    def test_no_api(self):
        with patch("providers.shutil.which", return_value="cli"), patch(
                "providers.invoke", return_value=("Logged in using API key", "")):
            with self.assertRaises(RuntimeError):
                Provider("codex", "T", "J")
            with self.assertRaises(ValueError):
                Provider("codex", "T", "T")

    def test_codex(self):
        lines = [dict(type="item.completed", item=dict(type="agent_message", text="value")),
                 dict(type="turn.completed", usage=dict(input_tokens=3))]
        output = "\n".join(map(json.dumps, lines))
        with patch("providers.shutil.which", return_value="cli"), patch(
                "providers.invoke", side_effect=[("Logged in using ChatGPT", ""), (output, "")]) as run:
            reply = Provider("codex", "T", "J").call("T", "prompt", "input")
            self.assertIsNone(reply["cost_usd"])
            self.assertEqual(reply["input_tokens"], 3)
            command, body, directory = run.call_args.args
            self.assertIn("--ephemeral", command)
            self.assertIn("read-only", command)
            self.assertTrue(body.endswith("input"))
            self.assertNotIn("input", command)
        lines[0]["item"]["type"] = "command_execution"
        with self.assertRaises(ValueError):
            decode("codex", "\n".join(map(json.dumps, lines)))

    def test_claude(self):
        raw = dict(subtype="success", result="text", usage=dict(input_tokens=2, cache_read_input_tokens=3))
        answer = decode("claude", json.dumps(raw))
        self.assertEqual(answer["input_tokens"], 5)
        self.assertIsNone(answer["cost_usd"])
