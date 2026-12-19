# The Translation Loop · Evaluation

**Roni Cohen · Lecture 09** · [Full study and evidence](README.md)

**Did factual verification help?** Neither test showed a significant improvement. Codex used `gpt-6-luna` for three isolated EN → FR → HE → EN translations and `gpt-6.1-terra` for judging in place of Claude Haiku and Sonnet. Shared model biases remain possible. Four texts (abstract, news, idioms and factual narrative) each ran clean and with 20% or 40% character or word noise before French (seed 42). B alone added a factual inventory and verification instruction.

| Mean | [A](results/A.csv) | [B](results/B.csv) | B − A | One-sided p |
|---|---:|---:|---:|---:|
| Judge (1–5) | 2.1500 | 2.1000 | −0.0500 | 0.811119 |
| Cosine | 0.6919 | 0.6829 | −0.0090 | 0.625937 |
| Edit similarity | 0.6583 | 0.6727 | +0.0143 | Untested |

The [paired test](results/ab.md) used 20 pairs and 10,000 sign flips (seed 0, α = 0.05). Failure to reject does not establish equivalence. In the [A curves](results/noise-A.png), cosine fell from 0.9301 clean to 0.7113 with 40% character noise and 0.3569 with 40% word noise.

**[Label comparison](results/confusion.md).** In TP/FP/FN/TN order, the judge scored 3/0/0/7 (100% agreement) and cosine ≥ 0.85 scored 3/1/0/6 (90%). Cosine passed a changed organization, date and name at 0.9048. Edit similarity penalizes faithful paraphrases. A fluent error can persuade a judge. ChatGPT assisted with manual labeling, so shared biases may inflate agreement.

**10/90 audit** · [A log](runs/log-A.jsonl) · [B log](runs/log-B.jsonl)

| Work | Calls | Input / output tokens | Call seconds | USD |
|---|---:|---:|---:|---|
| A translations | 60 | 604,662 / 6,770 | 272.52 | Unknown |
| A judges + all B | 100 | 1,049,442 / 10,832 | 460.48 | Unknown |

Testing used 63.4% of tokens and 62.8% of summed call time. Parallel calls overlap. The leakage control and unlogged attempts are excluded.

**Limits.** Five conditions share each source, with one run per cell and ten assisted labels. Add independent raters, more sources and repeated seeds before generalizing.
