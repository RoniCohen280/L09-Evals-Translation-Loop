# Agreement with ten recorded labels

Positive means meaning kept. The reference set contains 3 yes and 7 no labels.

ChatGPT assisted during manual labeling. The worksheet hid scores and conditions, but assistance could have influenced decisions in the same direction as the AI judge. These figures measure agreement with the recorded labels. They cannot establish accuracy against a fully independent evaluator.

The seed-1 selection maps worksheet IDs to Version A IDs. Both texts were verified before joining.

| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |
|---|---|---|---|---|---|---|---|
| Judge | 3 | 0 | 0 | 7 | 1.00 | 1.00 | 1.00 |
| Cosine >= 0.85 | 3 | 1 | 0 | 6 | 0.90 | 0.75 | 1.00 |

Judge has higher accuracy.

## Disagreements

- Judge had no false positives in the ten labeled pairs.
- Judge had no false negatives in the ten labeled pairs.
- Cosine false positive in t2-char-0.2 (cosine 0.9048).
  - "neighborhood library" became "neighborhood newspaper".
  - "14 May 2027" became "January 14, 2027".
  - "Mira Dallen" became "Mia Dalen".
  The seating capacity, lighting and reservation details stayed similar. The high overall similarity masked changes to who, what and when.
- Cosine had no false negatives in the ten labeled pairs.

## Join audit

| Worksheet ID | Version A ID |
|---|---|
| pair-01 | t1-none-0 |
| pair-02 | t1-word-0.4 |
| pair-03 | t1-char-0.4 |
| pair-04 | t4-word-0.4 |
| pair-05 | t2-none-0 |
| pair-06 | t2-char-0.4 |
| pair-07 | t4-word-0.2 |
| pair-08 | t2-char-0.2 |
| pair-09 | t2-word-0.2 |
| pair-10 | t3-char-0.2 |
