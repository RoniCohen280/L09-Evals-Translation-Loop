"""Input validation and shared analysis CLI."""
import argparse
import csv
from contextlib import nullcontext
from pathlib import Path

RESULTS = Path("results")
GRID = {("none", 0), ("char", .2), ("char", .4), ("word", .2), ("word", .4)}


def output(step):
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-capture", action="store_true")
    if parser.parse_args().no_capture:
        return nullcontext()
    from checkpoint import automatic
    return automatic(step)


def read(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return r["text"], r["noise"], r["level"]


def load(version):
    rows = read(f"{version}.csv")
    ids = {r["id"] for r in rows}
    if len(rows) != 20 or len(ids) != 20 or not all(ids):
        raise ValueError("Expected 20 unique run IDs")
    for r in rows:
        for col, low, high in [("level", 0, .4), ("cosine_sim", -1, 1),
                               ("levenshtein_sim", 0, 1), ("judge_score", 1, 5)]:
            r[col] = float(r[col])
            if not low <= r[col] <= high:
                raise ValueError(f"Invalid {col}")
        label = r["meaning_preserved"].strip().lower()
        if label not in {"true", "false", "yes", "no", "1", "0"}:
            raise ValueError("Invalid meaning_preserved")
        r["meaning_preserved"] = label in {"yes", "true", "1"}
    texts = {r["text"] for r in rows}
    expected = {(t, n, l) for t in texts for n, l in GRID}
    if len(texts) != 4 or not all(texts) or set(map(key, rows)) != expected:
        raise ValueError("Incomplete text and noise grid")
    return sorted(rows, key=key)
