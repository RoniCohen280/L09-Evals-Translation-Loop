from pathlib import Path
import re
import unittest

from judge_tools import ORIG, R1, R3, levenshtein_sim
from noise import char_noise, word_noise


class OfflineTests(unittest.TestCase):
    def test_texts(self):
        for i in range(1, 5):
            text = Path(f"texts/t{i}.txt").read_text(encoding="utf-8")
            self.assertTrue(60 <= len(text.split()) <= 100)

    def test_prompts(self):
        for file in ("translator-fr.md", "translator-he.md", "translator-en.md", "judge.md"):
            agent = (Path(".claude/agents") / file).read_text(encoding="utf-8")
            version = "versions" if file == "judge.md" else "versions/A"
            self.assertEqual(agent.split("---\n")[2], (Path(version)/file).read_text(encoding="utf-8"))

    def test_distance(self):
        self.assertEqual(levenshtein_sim("", ""), 1)
        self.assertEqual(levenshtein_sim("ab", "a"), .5)
        self.assertGreater(levenshtein_sim(ORIG, R3), levenshtein_sim(ORIG, R1))

    def test_noise(self):
        for fn in (char_noise, word_noise):
            self.assertEqual(fn(ORIG, 0, 42), ORIG)
            with self.assertRaises(ValueError):
                fn(ORIG, 1.1, 42)
            for level in (.2, .4, 1):
                noisy = fn(ORIG, level, 42)
                self.assertEqual(noisy, fn(ORIG, level, 42))
                self.assertNotEqual(noisy, fn(ORIG, level, 7))
                self.assertEqual(re.sub("[a-zA-Z]", "", ORIG), re.sub("[a-zA-Z]", "", noisy))
