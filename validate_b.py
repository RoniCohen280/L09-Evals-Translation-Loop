"""Check the immutable baseline before dispatch and each matched pair before reporting."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

import ab_test
import checkpoint
import report
from confusion import labels
from loop_store import FIELDS, config, digest, exclusive, save_json
from noise import char_noise, word_noise
from run_loop import plan
from study_data import load, read
from subscription import TRANSLATOR, JUDGE

ARGS = SimpleNamespace(provider="codex", translator=TRANSLATOR, judge=JUDGE)
BASELINE = Path("runs/baseline-before-B.json")


def capture_check(step):
    link = report.evidence(step)
    file = Path(link.split("](")[1][:-1])
    with Image.open(file) as im:
        if im.format != "PNG" or im.width < 2000 or im.height < 1000:
            raise ValueError(f"Unexpected capture dimensions at {step}")
        im.verify()
    print(f"Verified {file}")


def protected_files():
    files = [Path(p) for p in ("results/A.csv", "runs/log-A.jsonl", "results/human.csv",
                                "results/confusion.png", "results/confusion.md",
                                "results/noise-A.png", "results/disagreements-A.md")]
    files.extend(Path("runs/A").rglob("*.json"))
    return {p.as_posix(): digest(p) for p in files}


def check_grid(version, jobs):
    folder = Path("runs") / version
    stored = json.loads((folder / "config.json").read_text("utf-8"))
    if stored != config(ARGS, jobs, version):
        raise ValueError(f"{version} configuration mismatch")
    rows = load(version)
    list(report.calls(version, rows))
    exported = {r["id"]: r for r in read(f"{version}.csv")}
    for job in jobs:
        key = job["id"]
        data = json.loads((folder / (key + ".json")).read_text("utf-8"))
        if any(data[k] != v for k, v in job.items()):
            raise ValueError(f"Original case changed for {key}")
        if any(exported[key][k] != ("" if data[k] is None else str(data[k])) for k in FIELDS):
            raise ValueError(f"CSV mismatch for {key}")
        inject = {"char": char_noise, "word": word_noise}.get(job["noise"])
        original = job["original"]
        expected = inject(original, job["level"], 42) if inject else original
        if data["noisy"] != expected:
            raise ValueError(f"Corrupted input changed for {key}")
        if [call["model"] for call in data["calls"]] != [TRANSLATOR] * 3 + [JUDGE]:
            raise ValueError(f"Model mismatch for {key}")
        if not all(data[field].strip() for field in ("fr", "he", "final")):
            raise ValueError(f"Missing translation for {key}")
    records = Path(f"runs/log-{version}.jsonl").read_text("utf-8").splitlines()
    for line in records:
        row = json.loads(line)
        if row != json.loads((folder / (row["id"] + ".json")).read_text("utf-8")):
            raise ValueError("Journal and log differ")
    return rows


def verify(finish):
    jobs = plan()
    a = check_grid("A", jobs)
    labels(a, read("human.csv"))
    for step in (4, 6, 9, 10):
        capture_check(step)
    before = protected_files()
    if BASELINE.exists():
        if json.loads(BASELINE.read_text("utf-8")) != before:
            raise ValueError("Baseline or recorded labels changed")
    elif not finish:
        save_json(BASELINE, before)
    else:
        raise ValueError("Missing baseline record")
    print("All 20 Version A inputs match the seed-42 grid. Labels and evidence verified.")
    if not finish:
        return
    b = check_grid("B", jobs)
    result = ab_test.report(a, b)
    path = Path("results/ab.md")
    if path.exists():
        if path.read_text("utf-8") != result:
            raise ValueError("Existing paired report differs. Preserving it.")
        try:
            report.evidence(11)
        except ValueError:
            checkpoint.capture(11)
    else:
        with checkpoint.automatic(11):
            with path.open("x", encoding="utf-8") as stream:
                stream.write(result)
    capture_check(11)
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish", action="store_true")
    options = parser.parse_args()
    with exclusive():
        verify(options.finish)
