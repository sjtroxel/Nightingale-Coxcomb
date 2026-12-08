# Known answers: the scorer and the interval on NIH's saved GPT-4 answers

> **Evidence for Phase 1.5 Definition of done items 1 and 3** (`docs/phases/phase-1.5-score-and-publish-IMPLEMENTATION.md`
> §13). Item 1: the scorer re-scores GPT-4 to NIH's published counts. Item 3: the interval reproduces the planning
> figure 0.834 to 0.907 within its tolerance, and this code's own figure is recorded. **Run 2026-12-08 ~10:05 AM CST,
> by Opus 5.5, on the working tree over `842e37d`** (step 3a uncommitted, reviewed), Python 3.13.14. $0; no model
> call. The only real input is the pinned label file, read through the label reader (eight columns; no note
> decoded).

## The scorer's counts (item 1)

Reproduced through the phase's own code at step 2 (§14a) and asserted in `tests/test_known_answers.py`, which
runs in CI and never skips there:

| Set | GPT-4 correct | Share |
|---|---|---|
| All 1,015 judgments | 886 | 0.873 |
| Inclusion rules, 356 | 320 | 0.899 |
| Exclusion rules, 659 | 566 | 0.859 |
| After `exclusions-v1` (two removed), 1,013 | 884 | 0.873 |

## The tolerance check (item 3)

**The rule, set before `intervals.py` existed (D2):** on GPT-4's 1,015 judgments, each endpoint of the 95% interval
within 0.003 of the planning figure, 0.834 and 0.907 (`planning/07` §7.1, measured 2026-12-02 by code that left no
script). A miss would be investigated and recorded, the seed and the code left unchanged.

**Run once**, after Opus's review of step 3a, from a scratch script that imported the label reader, the exclusion
list, the scorer and `intervals.py` and nothing else. (A first attempt stopped at an import error before reading
the file; nothing was computed.) Every patient's count is (judgments GPT-4 got right, judgments), over all 53
patients; 10,000 re-draws at seed 20261202, built in 0.11 s; no re-draw left out.

**Result: PASS.**

| Judgments | Level | Estimate | Low | High |
|---|---|---|---|---|
| 1,015 | 95% | 886 / 1,015 = 0.872906 | **0.834101** | **0.906578** |
| 1,015 | 98.3% | 0.872906 | 0.824230 | 0.913707 |
| 1,013 | 95% | 884 / 1,013 = 0.872655 | 0.833718 | 0.906361 |
| 1,013 | 98.3% | 0.872655 | 0.823712 | 0.913548 |

Against the planning figure: **low +0.000101, high -0.000422**, each well inside 0.003 and of the size §8 expected
from Monte Carlo error alone (about 0.0007 between two independent implementations). Rounded to three places the
1,015 interval is the planning figure exactly. Which N the planning figure was measured on stays unknown (§18); the
1,013 interval also rounds to 0.834 to 0.906, so either fits.

**From here this code's figure is the reference**, with the planning figure kept beside it.
`tests/test_interval_tolerance.py` holds the check as a test (the rule above) and pins all four rows to float
rounding, so the script this time is in the repo and runs in CI. The 98.3% rows are recorded for reference only:
no comparison uses them on GPT-4 alone.

## `07` §6.4 item 5 and the comparisons on the real file

> Run 2026-12-08 by Sonnet 5.5 from `scratch/p1.5-s3b-comparisons-prompt.md`, through `instrument/comparisons.py`
> on the working tree over `842e37d` (steps 3a and 3b uncommitted), Python 3.13.14. $0; no model call. The only
> real input is the pinned label file (eight columns; no note decoded), the exclusion list applied: the 1,013
> judgments, over all 53 patients, 10,000 re-draws at seed 20261202. Asserted by `tests/test_comparisons.py`, which
> reads the real file and so runs in CI.

**Item 5: GPT-4's saved answers against themselves** (a copy of them stands in as the second result):

| Level | Estimate | Low | High | Re-draws left out | Wording |
|---|---|---|---|---|---|
| 95% | 0.0 | 0.0 | 0.0 | 0 | not distinguishable on this benchmark |
| 98.3% | 0.0 | 0.0 | 0.0 | 0 | not distinguishable on this benchmark |

Both are exactly 0.0 (not near it), as `07` §6.4 item 5 requires: the same arithmetic on the same counts, per re-draw.

**A result better by one judgment.** GPT-4's answers with one judgment it got wrong (annotation 20, `sigir-20141`, an
exclusion rule: GPT-4 said "not enough information", the consensus is "not excluded") answered with the consensus
label. 885 of 1,013 against 884 of 1,013.

| Level | Estimate (this minus GPT-4) | Low | High | Wording |
|---|---|---|---|---|
| 95% | 885/1,013 - 884/1,013 = 0.000987 | 0.0 | 0.003128 | (descriptive) |
| 98.3% | 0.000987 | **0.0** | 0.003976 | **not distinguishable on this benchmark** |

The re-draws that miss that one patient (about 36% of them) give exactly 0.0, so the low is exactly 0.0 at both
levels: one judgment cannot make two arms distinguishable.

**The smallest detectable difference before any run** (D5 as decided; `d` = 0.10, `k` = 3, N = 1,013, the 98.3%
level, 80% power): **0.0557 (5.6 points) with the power term; 0.0412 (4.1 points) without it.** z at the 98.3% level
2.3940, z at 80% power 0.8416, from the installed `statistics.NormalDist`.
