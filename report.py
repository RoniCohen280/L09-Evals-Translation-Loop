"""Build a short local Markdown report only from completed runs."""
import json
import math
import re
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile

import ab_test
from checkpoint import PRIVATE, SOURCES
from confusion import labels
from loop_store import digest
from study_data import load, read

TEMPLATE = ("# Translation Loop evaluation\n\nPending real A/B runs, student labels and five "
            "verified captures. Run python report.py after analysis.\n")
METRICS = ("cosine_sim", "levenshtein_sim", "judge_score")


def evidence(step):
    slug, report, graph = SOURCES[step]
    inputs = {name: digest(name) for name in (report, graph) if name}
    for meta in sorted(Path("screenshots").glob(f"{step:02}-{slug}-*.json"), reverse=True):
        png = meta.with_suffix(".png")
        if meta.is_symlink() or png.is_symlink() or not png.is_file():
            continue
        data = json.loads(meta.read_text("utf-8"))
        if (data["checkpoint"] == step and data["file"] == png.name
                and re.fullmatch(r"[0-9A-Za-z.-]+", png.name)
                and data["input_sha256"] == inputs and data["png_sha256"] == digest(png)):
            return f"[{step}]({png.as_posix()})"
    raise ValueError(f"Missing or stale capture {step}")


def calls(version, rows):
    raw = Path(f"runs/log-{version}.jsonl").read_text("utf-8").splitlines()
    logs = [json.loads(line) for line in raw]
    by_id = {r["id"]: r for r in logs}
    if len(logs) != len(rows) or len(by_id) != len(rows):
        raise ValueError("Incomplete logs")
    for row in rows:
        recorded = by_id[row["id"]]
        if any(recorded[k] != row[k] for k in (*METRICS, "noise", "level", "text", "meaning_preserved")):
            raise ValueError("CSV and journal disagree")
        if len(recorded["calls"]) != 4:
            raise ValueError("Incomplete call breakdown")
        yield from recorded["calls"]


def audit(name, group):
    def total(field):
        values = [r[field] for r in group]
        if any(v is not None and (not math.isfinite(v) or v < 0) for v in values):
            raise ValueError("Invalid usage")
        if None in values:
            return "unknown"
        return f"{sum(values):.6f}" if field == "cost_usd" else str(sum(values))
    cells = [name, str(len(group)), *(total(k) for k in ("input_tokens", "output_tokens", "cost_usd"))]
    return "| " + " | ".join(cells) + " |"


def build():
    a, b = map(load, "AB")
    labels(a, read("human.csv"))
    paired = ab_test.report(a, b)
    if Path("results/ab.md").read_text("utf-8") != paired:
        raise ValueError("Regenerate paired analysis")
    cfg, other = [json.loads(Path(f"runs/{v}/config.json").read_text("utf-8"))["common"] for v in "AB"]
    if cfg != other or cfg["seed"] != 42:
        raise ValueError("Inconsistent run settings")
    for key in ("provider", "translator", "judge"):
        if not re.fullmatch(r"[\w./:-]+", cfg[key]) or PRIVATE.search(cfg[key]):
            raise ValueError("Unsafe model identifier")
    table = []
    for v, rows in zip("AB", (a, b)):
        scores = " | ".join(f"{mean(r[k] for r in rows):.4f}" for k in METRICS)
        table.append(f"| [{v}](results/{v}.csv) | {scores} |")
    first = list(calls("A", a))
    product = [c for i, c in enumerate(first) if i % 4 != 3]
    testing = first[3::4] + list(calls("B", b))
    links = " · ".join("!" + evidence(step) for step in SOURCES)
    return f"""# Translation Loop evaluation

{cfg['provider']} used {cfg['translator']} for EN → FR → HE → EN and {cfg['judge']} for independent judging.
Four texts each ran once per condition, clean or with 20% or 40% character or word noise (seed 42).

| Version | Mean cosine | Mean Levenshtein similarity | Mean judge / 5 |
|---|---|---|---|
{table[0]}
{table[1]}

{paired.strip().splitlines()[-1]}

[Noise](results/noise-A.png) · [Human comparison](results/confusion.md) · [Paired test](results/ab.md)

<details><summary>Verified checkpoint images</summary>

{links}

</details>

Cosine can miss negation. Levenshtein penalizes faithful paraphrases. A judge can reward fluent factual errors.

## 10/90 audit

| Completed calls | Count | Input tokens | Output tokens | USD |
|---|---|---|---|---|
{audit("Product (A translations)", product)}
{audit("Testing (A judges and all B)", testing)}

Unlogged retries are excluded. Missing usage makes that total unknown.
ChatGPT assisted with manual labeling, so agreement with the ten recorded labels may reflect shared biases.
Four texts and one repeat limit generalization. Next, add texts, seeds and an unaided rater.
"""


def save(content, path=Path("evals.md")):
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        f.write(content)
    tmp = Path(f.name)
    try:
        if path.is_symlink() or (path.exists() and path.read_text("utf-8") != TEMPLATE):
            raise FileExistsError("Preserving existing report. Archive it before regenerating.")
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        save(build())
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f"Report withheld. {error}")
