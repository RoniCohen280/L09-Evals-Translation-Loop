# The Translation Loop

**Roni Cohen** · Lecture 09 · Individual classroom study · English → French → Hebrew → English

[One-page evaluation](evals.md) · [Version A](results/A.csv) · [Version B](results/B.csv) · [Paired tests](results/ab.md) · [Label comparison](results/confusion.md)

## Research question

Can a translator preserve more meaning through three successive translations by explicitly checking names, numbers, dates and negations? How well do automatic metrics detect failures when the first translator receives damaged text?

### Executive summary

**The fact-checking prompt did not establish an improvement.** Across 20 matched inputs, Version B averaged 2.10 out of 5 on the judge scale, compared with 2.15 for A. Mean cosine similarity also fell slightly. Neither one-sided test reached the 0.05 threshold. These results do not establish equivalence or prove that B causes harm.

Word substitutions were more damaging than character edits. In A, replacing 40% of words reduced mean cosine from 0.9301 to 0.3569. A high score could still hide an important error. One translation scored 0.9048 after changing a library to a newspaper and moving its opening from May to January.

## Experimental design

```mermaid
flowchart LR
    O["Original English"] --> N["Clean or seeded noise"]
    N --> F["French translator"]
    F --> H["Hebrew translator"]
    H --> E["English translator"]
    O --> M["MiniLM and edit distance"]
    E --> M
    O --> J["Isolated rubric judge"]
    E --> J
    M --> J
    J --> L["CSV and JSONL records"]
    M --> L
    L --> P["Paired A/B tests"]
    O --> W["Blind worksheet for A"]
    E --> W
    W --> C["Agreement analysis"]
    L --> C
```

Each arrow between translators carries only the preceding text. Each blind call starts a fresh context. Python computes the metrics from the clean original and final English. The judge receives those two texts and the measurements, with no intermediate translations, noise category or version label. The runner logs all stages separately.

**Model substitution.** The lecture specifies Claude Haiku for translation and Sonnet for judging. This study used the existing ChatGPT subscription through Codex CLI 0.177.1 with `gpt-6-luna` and `gpt-6.1-terra`, respectively. The [Claude definitions](.claude/agents/) remain available. Codex combines the instruction and text in a user turn, while the Claude adapter uses a system prompt. Distinct contexts limit information leakage, but two OpenAI models can share biases. These results cannot be attributed to Claude.

### Four fictional English sources

| Source | Genre | Words | Details most at risk |
|---|---|---:|---|
| [t1](texts/t1.txt) | Research abstract | 72 | 84 volunteers, timing of a sketch, no improvement in color recall |
| [t2](texts/t2.txt) | Local news | 70 | Mira Dallen, 14 May 2027, 18 seats |
| [t3](texts/t3.txt) | Informal narrative | 65 | Idioms including “a piece of cake” and “cold feet” |
| [t4](texts/t4.txt) | Factual account | 64 | Nora Vell, Tomas Brindle, 8 April 2026, 48 forms, 7 incomplete, two negations |

Each source contributed one clean input and four corrupted inputs. [Noise generation](noise.py) uses seed **42** before the first translation only. Character edits replace letters with keyboard neighbors, delete them or swap adjacent letters. Word edits replace alphabetic spans with unrelated English words. The 20% and 40% levels describe sampled positions, not realized edit distance. The generator preserves digits and punctuation. Each version ran once per input, giving **40 loops and 160 included model calls**.

### Prompt comparison

| Component | [A · direct](versions/A/) | [B · factual verification](versions/B/) |
|---|---|---|
| Role | Translate between the specified languages | Act as a professional translator |
| Procedure | Translate the supplied text | Silently inventory names, numbers, dates and negations, preserve all facts and verify the inventory |
| Response | Translation only | Final translation only |

Only the three translator prompts changed. The [judge rubric](versions/judge.md), models, texts, corrupted inputs and scoring code stayed fixed. Compare the [A configuration](runs/A/config.json) with [B](runs/B/config.json). The clean t1 row in A reuses the pilot’s verified blind chain and verdict. Its extra same-session translation was excluded from the grid.

## Measurements

For original $x$, final $y$ and normalized multilingual MiniLM embeddings $u,v$, the [metric implementation](judge_tools.py) uses

$$
s_{\rm cos}=u^\top v,\qquad d_{\rm cos}=1-s_{\rm cos},\qquad
s_{\rm edit}=1-\frac{D_{\rm Lev}(x,y)}{\max(1,|x|,|y|)}.
$$

$D_{\rm Lev}$ counts character insertions, deletions and substitutions. Cosine measures semantic proximity. The judge supplies both an ordinal score $J\in\{1,\ldots,5\}$ and a separate Boolean meaning decision. Plots use $J/5$. Tables and significance tests use the raw score.

For agreement, positive means **meaning kept**. The judge uses its Boolean decision. The cosine rule predicts positive at $s_{\rm cos}\geq0.85$.

$$
\mathrm{Accuracy}=\frac{TP+TN}{N},\qquad \mathrm{Precision}=\frac{TP}{TP+FP},\qquad \mathrm{Recall}=\frac{TP}{TP+FN}.
$$

## Findings

### Sensitivity to noise

Each entry averages four sources. The clean baseline is shared by the character and word panels.

| Condition | A judge | B judge | A cosine | B cosine | A edit | B edit |
|---|---:|---:|---:|---:|---:|---:|
| Clean | 4.25 | 4.25 | 0.9301 | 0.9494 | 0.8148 | 0.8384 |
| Character 20% | 3.00 | 3.00 | 0.9027 | 0.9009 | 0.7854 | 0.8508 |
| Character 40% | 1.25 | 1.25 | 0.7113 | 0.6207 | 0.5751 | 0.5975 |
| Word 20% | 1.25 | 1.00 | 0.5587 | 0.5550 | 0.6335 | 0.6016 |
| Word 40% | 1.00 | 1.00 | 0.3569 | 0.3888 | 0.4828 | 0.4752 |
| **All 20** | **2.15** | **2.10** | **0.6919** | **0.6829** | **0.6583** | **0.6727** |

![Two Version A panels comparing mean cosine, edit similarity and judge score divided by five across noise levels](results/noise-A.png)

All three measures showed a larger average drop under word noise in A. B had higher average character similarity but slightly lower semantic and judge means. A string can look closer to its source without preserving the same facts. See the [condition analysis](results/disagreements-A.md).

### Where the metrics disagree

- **A, t2, 20% character noise.** The final text preserved 18 seats and adjustable lighting, but “neighborhood library” became “neighborhood newspaper”, Mira Dallen became Mia Dalen and 14 May became 14 January. Cosine passed at 0.9048. The judge and recorded label both rejected it.
- **A, clean t3.** “A piece of cake” became “child’s play”. The judge accepted the passage, but cosine was 0.8385 and edit similarity was 0.6491. This illustrates disagreement over paraphrase. The case was outside the labeled sample.
- **B, t4, 20% character noise.** The final retained 48 and 7 but changed “Nora Vell and Tomas Brindle” to “Nora Vwl and Tomad Vrindle”. A checklist can preserve a corrupted name rather than recover its original spelling.

The [A log](runs/log-A.jsonl) and [B log](runs/log-B.jsonl) contain the original, damaged input, intermediate translations, final text, metrics, verdict and call usage for each case.

### Agreement with recorded labels

Seed **1** selected two A cases per condition and shuffled them under opaque IDs. The [worksheet](results/human.csv) showed only the text pair and hid scores and conditions. **ChatGPT assisted during manual labeling.** This assistance could align the recorded decisions with the model judge. Agreement here measures consistency with those ten decisions, not independently established accuracy.

![Two confusion matrices with recorded labels on rows and predictions on columns](results/confusion.png)

| Predictor | TP | FP | FN | TN | Accuracy | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Judge | 3 | 0 | 0 | 7 | 100% | 100% | 100% |
| Cosine ≥ 0.85 | 3 | 1 | 0 | 6 | 90% | 75% | 100% |

The entire difference comes from the library case. Both methods recovered all three positive labels. Neither had a false negative. One more disagreement would change sample accuracy by ten percentage points. [Join audit and findings](results/confusion.md)

### Paired inference

For each metric separately, $d_i=B_i-A_i$ pairs the same source, noise type and level. The null is that B does not improve on A. The directional alternative is a positive mean difference. The [test](ab_test.py) draws 10,000 random sign vectors with seed **0**, counts ties as exceedances and uses a plus-one correction.

$$
T=\frac{1}{20}\sum_i d_i,\quad T_b^*=\frac{1}{20}\sum_i \epsilon_{bi}d_i,\quad
p=\frac{1+\sum_{b=1}^{10000}\mathbf{1}(T_b^*\ge T)}{10001},\quad d_z=\frac{T}{s_d}.
$$

Each sign is equally likely to be −1 or +1. The denominator $s_d$ is the sample standard deviation of paired differences.

| Metric | A | B | B − A | Effect $d_z$ | One-sided p |
|---|---:|---:|---:|---:|---:|
| Judge score | 2.1500 | 2.1000 | −0.0500 | −0.0980 | 0.811119 |
| Cosine similarity | 0.6919 | 0.6829 | −0.0090 | −0.0720 | 0.625937 |

Neither test rejects its null at the unadjusted 0.05 level. The sign-flip reference assumes exchangeable signs under the null. Five conditions share each source, so their differences may be correlated. Treat the [paired findings](results/ab.md) as exploratory.

### 10/90 audit

The accounting boundary treats A translations as product work and the A judges plus all B calls as evaluation work. The lecture’s 10/90 framing is a question about resource use, not a target value.

| Completed work | Calls | Input tokens | Output tokens | Summed call seconds | USD |
|---|---:|---:|---:|---:|---|
| A translations | 60 | 604,662 | 6,770 | 272.52 | Unreported |
| A judges | 20 | 218,748 | 1,847 | 84.71 | Unreported |
| B translations | 60 | 611,161 | 7,100 | 288.51 | Unreported |
| B judges | 20 | 219,533 | 1,885 | 87.25 | Unreported |
| **Total** | **160** | **1,654,104** | **17,602** | **733.00** | **Unreported** |

Evaluation accounted for **63.4% of tokens** and **62.8% of summed call time**. Totals use unrounded call durations. Four workers can run concurrently, so this is not elapsed wall time. The audit excludes the leakage control, local computation and any unlogged attempts. Codex reported no per-call USD amounts. Missing cost does not imply zero cost.

## Evidence gallery

Playwright rendered the saved reports and graphs in an isolated offline page. Each image has a companion JSON file with UTC capture time and hashes of the source artifacts and PNG. Open any image at full size to inspect details.

**Checkpoint 4 · Context leakage.** The blind chain saw only the preceding translation. Resuming the first translator’s conversation exposed the original to the control. Its cosine was 0.9534 versus 0.9451 blind. One comparison cannot establish a systematic effect. [Transcript](runs/t1-loop.md)

![Original, French, Hebrew, blind English, same-session English and differences](screenshots/04-translation-loop-20261219T130641281995Z.png)

**Checkpoint 6 · Metric self-test.** R3 reversed the approval decision yet had higher edit similarity than the faithful R1 paraphrase (0.7595 versus 0.7342). [Reference pairs](results/selftest.txt)

![MiniLM and Levenshtein self-test table for R1 and R3](screenshots/06-judge-selftest-20261219T123210079342Z.png)

**Checkpoint 9 · Noise sensitivity.** The word-noise panel shows a sharper loss of meaning at 20% corruption.

![Captured Version A character and word noise curves](screenshots/09-noise-A-20261219T132627572669Z.png)

**Checkpoint 10 · Evaluator comparison.** The capture includes the label mapping, confusion counts and the false positive.

![Recorded-label comparison and both confusion matrices](screenshots/10-confusion-20261219T134540037101Z.png)

**Checkpoint 11 · Paired test.** Both observed differences were negative. Neither test supports an improvement.

![Paired means, effect sizes, one-sided probabilities and conclusion](screenshots/11-paired-ab-20261219T135512710805Z.png)

## Development and classroom checklist

Roni Cohen led this individual submission. A Codex orchestrator coordinated six specialist roles. Development implemented the inputs and metrics. Experiment handled execution and recovery. Analysis implemented comparisons and plots. Screenshot built the capture checks. Documentation prepared reports. Independent Review checked the joins, design and calculations. These development roles are separate from the translators and judge used in the experiment.

| Stage | Classroom requirement | Evidence |
|---:|---|---|
| 1 | Prepare Python and the multilingual embedding model | [Environment check](preflight.py) and [dependencies](requirements-phase1.txt) |
| 2 | Write four English texts of 60–100 words | [Sources](texts/) |
| 3 | Define three single-hop translators | [Version A](versions/A/) |
| 4 | Compare blind and same-session English | [Pilot](pilot.py) and checkpoint 4 |
| 5 | Apply reproducible character and word noise | [Generator](noise.py) |
| 6 | Compare semantic and character metrics | [Self-test](results/selftest.txt) and checkpoint 6 |
| 7 | Use a separate rubric judge and test R3 | [Judge](versions/judge.md) used in all 40 loops. Standalone R3 judge output is unverified |
| 8 | Run the 20-case A grid and log intermediate text | [Runner](run_loop.py) and [A log](runs/log-A.jsonl) |
| 9 | Plot mean scores for both noise types | [Plot](results/noise-A.png) and checkpoint 9 |
| 10 | Collect ten labels and compare two predictors | [Review interface](human_review.py) and checkpoint 10 |
| 11 | Change translator prompts only and test paired differences | [B log](runs/log-B.jsonl) and checkpoint 11 |
| 12 | Summarize evidence, costs and limitations | [Evaluation](evals.md) |

The scope is the individual 12-stage classroom exercise. The slides describe a separate expanded paired homework assignment. This submission does not claim those extensions.

## Reproducibility

### Inspect the saved study without model calls

From the project root on Windows with Python 3.12 and uv, run the following in PowerShell. The recorded environment used Python 3.12.6. The [package snapshot](requirements-windows.txt) pins the installed versions.

```powershell
uv venv --python 3.12 .venv
$py = ".\.venv\Scripts\python.exe"
uv pip install --python $py -r requirements-windows.txt
uv pip check --python $py
& $py -m unittest discover
& $py verify_study.py
```

The verifier reads saved files, rebuilds the noise inputs, checks matched pairs, labels, token totals and screenshot hashes, and recomputes the permutation statistics. It does not invoke a hosted model. No credentials are needed to inspect the findings.

### Reproduce the study in a separate empty output directory

Use a **fresh working copy** and keep the submitted results intact. After installing the environment there, the following commands create a separate working directory containing code, prompts and inputs only. A live run consumes subscription allowance. Verify the active account and spending settings first. The recorded models may no longer be available.

```powershell
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
$new = New-Item -ItemType Directory -Path ..\L09-fresh-run -ErrorAction Stop
Copy-Item *.py,*.ps1,human_review.html -Destination $new.FullName
Copy-Item texts,versions -Destination $new.FullName -Recurse
Set-Location $new.FullName
& $py -m playwright install chromium
& $py judge_tools.py --selftest
codex login status
& $py subscription.py
```

For authorized live execution, use the absolute interpreter path set above. Stop on any error. The first two commands run the leakage comparison and the separate R3 judge demonstration.

```powershell
$models = @("--provider","codex","--translator","gpt-6-luna","--judge","gpt-6.1-terra")
& $py pilot.py --execute
& $py demo.py 7 @models --execute
& $py seed_a.py --import-clean
& $py run_loop.py --version A @models --execute
& $py finish_a.py
& $py human_review.py
# Continue only after all ten decisions are saved.
& $py confusion.py
& $py validate_b.py
& $py run_loop.py --version B @models --execute
& $py validate_b.py --finish
& $py report.py
```

[Call recovery](call_store.py) saves each returned Codex turn before the next stage. Restart the interrupted command with unchanged inputs. A turn interrupted before its reply was saved may need repeating. Unknown allowance stops dispatch. Known quota resets can pause the runner. Seeds fix perturbation, sampling and permutation draws, but hosted model outputs can vary. The repository excludes local session identifiers, backups and transient recovery files.

## Repository map

```text
texts/                 Four fictional source texts
versions/              Translator prompts A and B, shared judge
.claude/agents/        Lecture-compatible role definitions
runs/                  Translation logs, pilot comparison, run configurations
results/               CSV data, labels, analyses and figures
screenshots/           Five captures and hash metadata
*.py                   Pipeline, analysis, verification and offline tests
*.ps1                  Windows pilot and version launchers
sources.sha256         Reviewed file inventory
```

## Conclusion and next steps

B did not demonstrate a benefit on this grid. A translator checking a damaged input has no independent source for reconstructing a missing fact. A stronger study would vary corruption seeds, add more texts and language directions, recruit unaided raters, and estimate uncertainty at the source-text level. A held-out set would allow calibration of the cosine threshold without tuning it to the ten labels used here.
