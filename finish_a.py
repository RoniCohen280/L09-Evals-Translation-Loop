"""Finish the complete A run without exposing predictions in the worksheet."""
import csv
import json
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import blind
import checkpoint
import plot
import report
from loop_store import FIELDS, exclusive
from study_data import RESULTS, load, read


def verified_rows():
    rows = load("A")
    list(report.calls("A", rows))
    logged = [json.loads(line) for line in Path("runs/log-A.jsonl").read_text("utf-8").splitlines()]
    by_id = {r["id"]: r for r in logged}
    for row in read("A.csv"):
        log = by_id[row["id"]]
        if any(row[k] != ("" if log[k] is None else str(log[k])) for k in FIELDS):
            raise ValueError("CSV fields differ from the exported log")
    return rows


def disagreements(rows):
    lines = ["# Version A disagreement analysis", "",
             "Cosine passes at 0.85 or above. Judge decisions use meaning_preserved.",
             "Disagreement alone cannot establish which decision is correct.", "",
             "| Condition | N | Cosine only passes | Judge only passes | Disagree |",
             "|---|---|---|---|---|"]
    for name, level in [("none", 0), ("char", .2), ("char", .4), ("word", .2),
                        ("word", .4), ("all", None)]:
        group = [r for r in rows if level is None or (r["noise"], r["level"]) == (name, level)]
        votes = [(r["cosine_sim"] >= .85, r["meaning_preserved"]) for r in group]
        a, b = votes.count((True, False)), votes.count((False, True))
        title = f"{name} {level:.0%}" if level is not None else "Overall"
        lines.append(f"| {title} | {len(group)} | {a} | {b} | {(a+b)/len(group):.0%} |")
    lines.extend(["", "## Mean scores and noise effects", "",
                  "Each mean covers four texts. Drop is the clean mean minus the average "
                  "at 20% and 40%. Negative drops indicate higher scores under noise.", "",
                  "| Metric | Noise | Clean | 20% | 40% | Drop |", "|---|---|---|---|---|---|"])
    drops = {}
    for noise in ("char", "word"):
        for metric, values in plot.curves(rows, noise).items():
            drop = values[0] - mean(values[1:])
            label = "judge / 5" if metric == "judge_score" else metric
            drops.setdefault(label, {})[noise] = drop
            cells = " | ".join(f"{v:.4f}" for v in [*values, drop])
            lines.append(f"| {label} | {noise} | {cells} |")
    lines.append("")
    for metric, pair in drops.items():
        delta = pair["char"] - pair["word"]
        larger = "character" if delta > 0 else "word"
        effect = "equal drops" if abs(delta) < 1e-12 else f"larger drop for {larger} noise"
        lines.append(f"- {metric} showed {effect}.")
    return "\n".join(lines) + "\n"


def preserve(path, content):
    if path.is_symlink() or (path.exists() and path.read_bytes() != content):
        raise FileExistsError(f"Preserving differing artifact {path}")
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(content)


def sheet(data):
    path = RESULTS / "human.csv"
    header = ["id", "original", "final", "human_kept"]
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f)
            if next(reader, []) != header or sorted(r[:3] for r in reader) != sorted(r[:3] for r in data):
                raise ValueError("Existing worksheet differs. Preserved for review.")
        return
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([header, *data])


def graph(rows):
    target = RESULTS / "noise-A.png"
    with TemporaryDirectory(dir=RESULTS) as tmp:
        original = plot.RESULTS
        try:
            plot.RESULTS = Path(tmp)
            plot.draw(rows)
        finally:
            plot.RESULTS = original
        png = (Path(tmp) / target.name).read_bytes()
    if target.exists():
        preserve(target, png)
        try:
            return report.evidence(9)
        except ValueError:
            checkpoint.capture(9)
    else:
        with checkpoint.automatic(9):
            preserve(target, png)
    return report.evidence(9)


def main():
    with exclusive():
        rows = verified_rows()
        sheet(blind.worksheet(rows))
        preserve(RESULTS / "disagreements-A.md", disagreements(rows).encode())
        print(graph(rows))


if __name__ == "__main__":
    main()
