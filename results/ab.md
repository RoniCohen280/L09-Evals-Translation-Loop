# Paired A/B results

H0 for each score is that B does not improve on A.
20 pairs, one-sided sign flips, 10,000 draws, seed 0, plus-one correction.
Effect is mean difference divided by its sample standard deviation.
The tests use alpha 0.05 separately, without a multiple-testing correction.
Interpret cautiously. Five conditions share each source text, so pairs may be correlated.

| Metric | A | B | B minus A | p | Effect |
|---|---|---|---|---|---|
| judge_score | 2.1500 | 2.1000 | -0.0500 | 0.811119 | -0.0980 |
| cosine_sim | 0.6919 | 0.6829 | -0.0090 | 0.625937 | -0.0720 |

At the unadjusted 5% level, judge_score does not establish improvement and cosine_sim does not establish improvement.
