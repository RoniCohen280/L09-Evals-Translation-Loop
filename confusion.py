"""Compare the two predictors with the recorded, ChatGPT-assisted labels."""
import json
from pathlib import Path
from blind import worksheet, sample
from study_data import RESULTS, load, output, read


def labels(rows, answers):
    expected = {i: (orig, final) for i, orig, final, _ in worksheet(rows)}
    result = {}
    for row in answers:
        i = row["id"]
        if i in result or expected.get(i) != (row["original"], row["final"]):
            raise ValueError("Duplicate or mismatched worksheet row")
        answer = (row.get("human_kept") or "").strip().lower()
        if answer not in {"yes", "no"}:
            raise ValueError("Human labels must be completed by the user with yes or no")
        result[i] = answer == "yes"
    if result.keys() != expected.keys():
        raise ValueError("Incomplete worksheet")
    return {key: result[alias] for alias, key in zip(expected, sample(rows), strict=True)}


def metrics(actual, predicted):
    pairs = list(zip(actual, predicted, strict=True))
    tp, fp, fn, tn = [pairs.count(pair) for pair in ((1, 1), (0, 1), (1, 0), (0, 0))]
    return (tp, fp, fn, tn, (tp + tn) / len(pairs),
            tp / (tp + fp) if tp + fp else None, tp / (tp + fn) if tp + fn else None)


def disagreements(rows, truth):
    logs = {r["id"]: r for r in map(json.loads, Path("runs/log-A.jsonl").read_text("utf-8").splitlines())}
    lines = ["", "## Disagreements", ""]
    for name, predicate in [("Judge", lambda r: r["meaning_preserved"]),
                            ("Cosine", lambda r: r["cosine_sim"] >= .85)]:
        for positive, kind in [(True, "false positive"), (False, "false negative")]:
            errors = [r for r in rows if r["id"] in truth and predicate(r) == positive
                      and truth[r["id"]] != positive]
            if not errors:
                lines.append(f"- {name} had no {kind}s in the ten labeled pairs.")
            for r in errors:
                key = r["id"]
                record = logs[key]
                lines.append(f"- {name} {kind} in {key} (cosine {r['cosine_sim']:.4f}).")
                changes = [(a, b) for a, b in [("neighborhood library", "neighborhood newspaper"),
                           ("14 May 2027", "January 14, 2027"), ("Mira Dallen", "Mia Dalen")]
                           if a in record["original"] and b in record["final"]]
                if changes:
                    for a, b in changes:
                        lines.append(f'  - "{a}" became "{b}".')
                    lines.append("  The seating capacity, lighting and reservation details stayed similar. "
                                 "The high overall similarity masked changes to who, what and when.")
                else:
                    lines.append(f"  The judge reported “{record['verdict']['reason']}”")
    return lines


def compare(rows, truth):
    from matplotlib.figure import Figure
    data = {r["id"]: r for r in rows}
    scores = {
        "Judge": metrics(truth.values(), [data[i]["meaning_preserved"] for i in truth]),
        "Cosine >= 0.85": metrics(truth.values(), [data[i]["cosine_sim"] >= .85 for i in truth]),
    }
    kept = sum(truth.values())
    lines = ["# Agreement with ten recorded labels", "", "Positive means meaning kept. "
             f"The reference set contains {kept} yes and {len(truth) - kept} no labels.", "",
             "ChatGPT assisted during manual labeling. The worksheet hid scores and conditions, "
             "but assistance could have influenced decisions in the same direction as the AI judge. "
             "These figures measure agreement with the recorded labels. They cannot establish "
             "accuracy against a fully independent evaluator.", "",
             "The seed-1 selection maps worksheet IDs to Version A IDs. Both texts were verified before joining.", "",
             "| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |",
             "|---|---|---|---|---|---|---|---|"]
    fig = Figure(figsize=(11, 5.6), layout="constrained")
    fig.suptitle("Version A   |   10 ChatGPT-assisted reference labels", fontsize=17)
    for ax, (name, values) in zip(fig.subplots(1, 2), scores.items()):
        cells = ["undefined" if v is None else f"{v:.2f}" if isinstance(v, float) else str(v)
                 for v in values]
        lines.append("| " + " | ".join([name, *cells]) + " |")
        tp, fp, fn, tn = values[:4]
        ax.imshow([[tp, fn], [fp, tn]], cmap="Blues", vmin=0, vmax=len(truth))
        for index, (tag, n) in enumerate(zip(("TP", "FN", "FP", "TN"), (tp, fn, fp, tn))):
            ax.text(index % 2, index // 2, f"{tag} {n}", ha="center", va="center",
                    fontsize=16, color="white" if n >= 6 else "black")
        ax.set(title=name, xlabel="Predicted meaning kept", ylabel="Recorded meaning kept")
        ax.set_xticks([0, 1], ["Yes", "No"])
        ax.set_yticks([0, 1], ["Yes", "No"])
    a, b = (s[4] for s in scores.values())
    winner = "Judge" if a > b else "Cosine"
    lines.extend(["", "Accuracy is tied." if a == b else f"{winner} has higher accuracy."])
    lines.extend(disagreements(rows, truth))
    lines.extend(["", "## Join audit", "", "| Worksheet ID | Version A ID |", "|---|---|"])
    lines.extend(f"| pair-{n:02} | {i} |" for n, i in enumerate(sample(rows), 1))
    fig.savefig(RESULTS / "confusion.png", dpi=180)
    (RESULTS / "confusion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    with output(10):
        rows = load("A")
        compare(rows, labels(rows, read("human.csv")))
