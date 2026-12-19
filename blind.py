"""Prepare an unscored worksheet without overwriting human labels."""
import csv
import json
import random
from pathlib import Path
from study_data import GRID, RESULTS, load


def sample(rows):
    rng = random.Random(1)
    selected = []
    for condition in sorted(GRID):
        group = [r["id"] for r in rows if (r["noise"], r["level"]) == condition]
        selected.extend(rng.sample(sorted(group), 2))
    rng.shuffle(selected)
    return selected


def worksheet(rows):
    logs = {}
    for line in Path("runs/log-A.jsonl").read_text(encoding="utf-8-sig").splitlines():
        record = json.loads(line)
        i = str(record["id"])
        if i in logs:
            raise ValueError("Duplicate log ID")
        logs[i] = record
    result = []
    for number, i in enumerate(sample(rows), 1):
        cells = [f"pair-{number:02}", logs[i]["original"], logs[i]["final"]]
        if any(not c.strip() or c.lstrip().startswith(("=", "+", "-", "@")) for c in cells):
            raise ValueError("Empty or spreadsheet-unsafe cell")
        result.append([*cells, ""])
    return result


if __name__ == "__main__":
    data = worksheet(load("A"))
    with (RESULTS / "human.csv").open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "original", "final", "human_kept"])
        writer.writerows(data)
