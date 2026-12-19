"""Paired one-sided sign-flip test of B minus A."""
import random
from statistics import mean, stdev
from study_data import RESULTS, key, load, output


def paired(a, b):
    differences = [y - x for x, y in zip(a, b, strict=True)]
    observed = sum(differences)
    rng = random.Random(0)
    hits = 0
    for _ in range(10000):
        flipped = sum(d if rng.getrandbits(1) else -d for d in differences)
        hits += flipped >= observed
    sd = stdev(differences)
    effect = f"{mean(differences)/sd:.4f}" if sd else "undefined"
    return mean(a), mean(b), mean(differences), (hits + 1) / 10001, effect


def report(a, b):
    if len(a) != 20 or len(set(map(key, a))) != 20 or list(map(key, a)) != list(map(key, b)):
        raise ValueError("Unmatched A/B conditions")
    lines = ["# Paired A/B results", "", "H0 for each score is that B does not improve on A.",
             "20 pairs, one-sided sign flips, 10,000 draws, seed 0, plus-one correction.",
             "Effect is mean difference divided by its sample standard deviation.",
             "The tests use alpha 0.05 separately, without a multiple-testing correction.",
             "Interpret cautiously. Five conditions share each source text, so pairs may be correlated.", "",
             "| Metric | A | B | B minus A | p | Effect |", "|---|---|---|---|---|---|"]
    conclusions = []
    for metric in ("judge_score", "cosine_sim"):
        x, y, diff, p, effect = paired([r[metric] for r in a], [r[metric] for r in b])
        lines.append(f"| {metric} | {x:.4f} | {y:.4f} | {diff:.4f} | {p:.6f} | {effect} |")
        verdict = "shows improvement" if p <= .05 and diff > 0 else "does not establish improvement"
        conclusions.append(f"{metric} {verdict}")
    lines.extend(["", "At the unadjusted 5% level, " + " and ".join(conclusions) + "."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    with output(11):
        result = report(load("A"), load("B"))
        (RESULTS / "ab.md").write_text(result, encoding="utf-8")
        print(result)
