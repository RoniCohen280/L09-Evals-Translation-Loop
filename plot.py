"""Plot noise sensitivity with a common clean baseline."""
from statistics import mean
from study_data import RESULTS, load, output

METRICS = {"cosine_sim": 1, "levenshtein_sim": 1, "judge_score": 5}


def curves(rows, noise):
    groups = [[r for r in rows if r["level"] == level and r["noise"] == (noise if level else "none")]
              for level in (0, .2, .4)]
    return {m: [mean(r[m] / scale for r in group) for group in groups]
            for m, scale in METRICS.items()}


def draw(rows):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(12, 5), layout="constrained")
    fig.suptitle("Version A | Mean score across four texts", fontsize=18)
    panels = {}
    for ax, noise in zip(fig.subplots(1, 2), ("char", "word")):
        panels[noise] = curves(rows, noise)
        for marker, (metric, values) in zip(("o-", "s--", "^:"), panels[noise].items()):
            ax.plot([0, 20, 40], values, marker, lw=2, label=metric.replace("judge_score", "judge/5"))
        low = min(0, min(map(min, panels[noise].values())))
        ax.set(title=noise.capitalize() + " noise", xlabel="Noise (%)", ylabel="Mean score",
               xticks=[0, 20, 40], ylim=(low, 1))
        ax.grid(alpha=.25)
        ax.legend()
    fig.savefig(RESULTS / "noise-A.png", dpi=180)
    gaps = {m: mean(panels["char"][m][1:]) - mean(panels["word"][m][1:]) for m in METRICS}
    directions = {m: "word" if d > 0 else "char" if d < 0 else "tie" for m, d in gaps.items()}
    print("Lower scores averaged over 20% and 40% noise by metric are",
          ", ".join(f"{m} ({v})" for m, v in directions.items()) + ".")
    print("All metrics agree." if len(set(directions.values())) == 1 else "The metrics differ.")


if __name__ == "__main__":
    with output(9):
        draw(load("A"))
