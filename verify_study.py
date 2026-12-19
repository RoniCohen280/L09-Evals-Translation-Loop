"""Read-only audit for the submitted study, including clean Git checkouts."""
import json
from math import isclose
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

from ab_test import paired
from confusion import labels, metrics
from loop_store import config, digest, FIELDS
from noise import char_noise, word_noise
from report import build
from run_loop import plan
from study_data import load, read
from subscription import JUDGE, TRANSLATOR
from validate_b import capture_check


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_log(version, jobs):
    args = SimpleNamespace(provider="codex", translator=TRANSLATOR, judge=JUDGE)
    manifest = Path(f"runs/{version}/config.json")
    require(json.loads(manifest.read_text("utf-8")) == config(args, jobs, version), "Changed setup")
    data = {r["id"]: r for r in read(f"{version}.csv")}
    lines = Path(f"runs/log-{version}.jsonl").read_text("utf-8").splitlines()
    logs = {r["id"]: r for r in map(json.loads, lines)}
    require(len(lines) == len(logs) == len(data) == 20, "Expected 20 distinct rows")
    for job in jobs:
        key = job["id"]
        row = logs[key]
        require(all(row[k] == v for k, v in job.items()), f"Input mismatch {key}")
        require(all(data[key][k] == ("" if row[k] is None else str(row[k])) for k in FIELDS), key)
        fn = {"char": char_noise, "word": word_noise}.get(job["noise"])
        text = job["original"]
        require(row["noisy"] == (fn(text, job["level"], 42) if fn else text), key)
        require(all(row[k].strip() for k in ("fr", "he", "final")), key)
        calls = row["calls"]
        require([c["stage"] for c in calls] == ["fr", "he", "en", "judge"], key)
        require([c["model"] for c in calls] == [TRANSLATOR] * 3 + [JUDGE], key)
        for k in ("input_tokens", "output_tokens", "seconds"):
            require(isclose(row[k], sum(c[k] for c in calls), abs_tol=1e-6), f"{key} {k}")
        require(row["cost_usd"] is None and all(c["cost_usd"] is None for c in calls), key)
        require(row["judge_score"] == row["verdict"]["score"], key)
        require(row["meaning_preserved"] == row["verdict"]["meaning_preserved"], key)
    return logs


def main():
    files = Path("sources.sha256").read_text("utf-8").splitlines()
    for line in files:
        expected, path = line.split("  ", 1)
        require(digest(path) == expected, f"Inventory mismatch for {path}")
    jobs = plan()
    logs = [check_log(v, jobs) for v in "AB"]
    for key, r in logs[0].items():
        require(r["noisy"] == logs[1][key]["noisy"], key)
    a, b = load("A"), load("B")
    build()  # Recompute paired statistics and check the saved report without writing it.
    truth = labels(a, read("human.csv"))
    subset = [r for r in a if r["id"] in truth]
    actual = [truth[r["id"]] for r in subset]
    require(metrics(actual, [r["meaning_preserved"] for r in subset])[:4] == (3, 0, 0, 7), "Judge")
    require(metrics(actual, [r["cosine_sim"] >= .85 for r in subset])[:4] == (3, 1, 0, 6), "Cosine")
    for metric in ("judge_score", "cosine_sim"):
        values = paired([r[metric] for r in a], [r[metric] for r in b])
        print(metric, "A %.4f B %.4f delta %.4f p %.6f effect %s" % values)
    for dataset in (a, b):
        print("Mean edit similarity %.4f" % mean(r["levenshtein_sim"] for r in dataset))
    for step in (4, 6, 9, 10, 11):
        capture_check(step)
    print(f"Verified {len(files)} inventory entries, 20 pairs, 160 calls and 10 labels.")


if __name__ == "__main__":
    main()
