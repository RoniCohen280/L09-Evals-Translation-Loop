# Version A disagreement analysis

Cosine passes at 0.85 or above. Judge decisions use meaning_preserved.
Disagreement alone cannot establish which decision is correct.

| Condition | N | Cosine only passes | Judge only passes | Disagree |
|---|---|---|---|---|
| none 0% | 4 | 0 | 1 | 25% |
| char 20% | 4 | 1 | 0 | 25% |
| char 40% | 4 | 0 | 0 | 0% |
| word 20% | 4 | 0 | 0 | 0% |
| word 40% | 4 | 0 | 0 | 0% |
| Overall | 20 | 1 | 1 | 10% |

## Mean scores and noise effects

Each mean covers four texts. Drop is the clean mean minus the average at 20% and 40%. Negative drops indicate higher scores under noise.

| Metric | Noise | Clean | 20% | 40% | Drop |
|---|---|---|---|---|---|
| cosine_sim | char | 0.9301 | 0.9027 | 0.7113 | 0.1231 |
| levenshtein_sim | char | 0.8148 | 0.7854 | 0.5751 | 0.1346 |
| judge / 5 | char | 0.8500 | 0.6000 | 0.2500 | 0.4250 |
| cosine_sim | word | 0.9301 | 0.5587 | 0.3569 | 0.4723 |
| levenshtein_sim | word | 0.8148 | 0.6335 | 0.4828 | 0.2567 |
| judge / 5 | word | 0.8500 | 0.2500 | 0.2000 | 0.6250 |

- cosine_sim showed larger drop for word noise.
- levenshtein_sim showed larger drop for word noise.
- judge / 5 showed larger drop for word noise.
