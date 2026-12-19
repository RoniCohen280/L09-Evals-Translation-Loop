"""Seeded perturbations of English text, preserving punctuation and digits."""
import argparse
import random
import re
from pathlib import Path

WORDS = "banana spaceship violin cactus teapot glacier hammock umbrella trumpet".split()
ROWS = ("qwertyuiop", "asdfghjkl", "zxcvbnm")
NEAR = {key: row[max(0, i-1):i] + row[i+1:i+2]
        for row in ROWS for i, key in enumerate(row)}


def _select(rng, items, level):
    if not 0 <= level <= 1:
        raise ValueError("level must be in [0, 1]")
    return rng.sample(items, round(len(items) * level))


def char_noise(text, level, seed):
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, c in enumerate(text) if c.lower() in NEAR]
    chosen = set(_select(rng, letters, level))
    for i in sorted(chosen):
        c = text[i]
        can_swap = (i+1 < len(text) and i+1 not in chosen
                    and text[i+1].lower() in NEAR and c != text[i+1])
        action = rng.randrange(3 if can_swap else 2)
        if action == 0:
            replacement = rng.choice(NEAR[c.lower()])
            chars[i] = replacement.upper() if c.isupper() else replacement
        elif action == 1:
            chars[i] = ""
        else:
            chars[i], chars[i+1] = chars[i+1], c
    return "".join(chars)


def word_noise(text, level, seed):
    rng = random.Random(seed)
    parts = re.split("([a-zA-Z]+)", text)
    for i in _select(rng, range(1, len(parts), 2), level):
        parts[i] = rng.choice([w for w in WORDS if w != parts[i].lower()])
    return "".join(parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--type", choices=("char", "word"), required=True)
    parser.add_argument("--level", type=float, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    noise = char_noise if args.type == "char" else word_noise
    print(noise(args.file.read_text(encoding="utf-8"), args.level, args.seed))
