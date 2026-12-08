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

## GPT-4's figures through the analysis (`analyse`, step 4a)

> Run 2026-12-08 by Sonnet 5.5 from `scratch/p1.5-s4a-analysis-costs-probe-prompt.md`, through
> `instrument/analysis.py` on the working tree over `7b28362` (step 4a uncommitted), Python 3.13.14. $0; no model
> call. The only real input is the pinned label file (eight columns; no note decoded); the tables below were
> generated by `analyse` itself, not typed. Asserted by `tests/test_analysis.py`, which reads the real file and
> so runs in CI. Every proportion is over all 53 patients at 95%, 10,000 re-draws at seed 20261202; no re-draw
> was left out of any figure. The accuracy rows equal the tolerance check's (0.834101 to 0.906578 on the 1,015,
> 0.833718 to 0.906361 on the 1,013).

The known answers the prompt asked for, all reproduced on **both** N (the two excluded rows change none of the
ruling-out or evidence figures, and the test asserts the values rather than assuming it): accuracy 886 of 1,015
and 884 of 1,013; inclusion 320 of 356; exclusion 566 of 659 on the 1,015 (564 of 657 on the 1,013, both excluded
rows being exclusion rules GPT-4 had right); ruling-out recall 28 of 33 and precision 28 of 42; evidence precision
519 of 519 and recall 519 of 627, on 405 rows. "Not enough information" recall is 255 of 293, and every confusion
cell agrees with a plain comprehension over the `Judgment` and `Prediction` fields (a test, not the module).

**GPT-4's saved answers on 1,015 judgments** (`analyse`, 53 patients, 10,000 re-draws at seed 20261202):

| Figure | Count | Estimate | 95% low | 95% high | Re-draws left out |
|---|---|---|---|---|---|
| Accuracy over N (headline) | 886 of 1015 | 0.872906 | 0.834101 | 0.906578 | 0 |
| On inclusion rules | 320 of 356 | 0.898876 | 0.857585 | 0.936340 | 0 |
| On exclusion rules | 566 of 659 | 0.858877 | 0.809351 | 0.901710 | 0 |
| Accuracy among parsed answers only | 886 of 1015 | 0.872906 | 0.834101 | 0.906578 | 0 |
| Rate: wrong label | 129 of 1015 | 0.127094 | 0.093422 | 0.165899 | 0 |
| Rate: unparseable | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: missing | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: invalid label | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: cut off | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: refused | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: no reply | 0 of 1015 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Recall of "not enough information" | 255 of 293 | 0.870307 | 0.815602 | 0.916149 | 0 |
| Ruling-out recall | 28 of 33 | 0.848485 | 0.731707 | 0.956522 | 0 |
| Ruling-out precision | 28 of 42 | 0.666667 | 0.510638 | 0.821429 | 0 |
| Evidence precision, descriptive only (405 rows) | 519 of 519 | 1.000000 | 1.000000 | 1.000000 | 0 |
| Evidence recall, descriptive only (405 rows) | 519 of 627 | 0.827751 | 0.775079 | 0.879245 | 0 |

Confusion matrix, inclusion rules (rows the consensus, columns GPT-4's four labels then the six failure kinds; NEI is "not enough information"):

| consensus \ arm | included | not included | NEI | n/a | unparseable | missing | invalid label | cut off | refused | no reply |
|---|---|---|---|---|---|---|---|---|---|---|
| included | 135 | 1 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| not included | 2 | 18 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NEI | 2 | 7 | 158 | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| n/a | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 |

Confusion matrix, exclusion rules (rows the consensus, columns GPT-4's four labels then the six failure kinds; NEI is "not enough information"):

| consensus \ arm | excluded | not excluded | NEI | n/a | unparseable | missing | invalid label | cut off | refused | no reply |
|---|---|---|---|---|---|---|---|---|---|---|
| excluded | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| not excluded | 5 | 414 | 17 | 48 | 0 | 0 | 0 | 0 | 0 | 0 |
| NEI | 1 | 11 | 97 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| n/a | 0 | 1 | 0 | 45 | 0 | 0 | 0 | 0 | 0 | 0 |

**GPT-4's saved answers on 1,013 judgments** (`analyse`, 53 patients, 10,000 re-draws at seed 20261202):

| Figure | Count | Estimate | 95% low | 95% high | Re-draws left out |
|---|---|---|---|---|---|
| Accuracy over N (headline) | 884 of 1013 | 0.872655 | 0.833718 | 0.906361 | 0 |
| On inclusion rules | 320 of 356 | 0.898876 | 0.857585 | 0.936340 | 0 |
| On exclusion rules | 564 of 657 | 0.858447 | 0.808708 | 0.901308 | 0 |
| Accuracy among parsed answers only | 884 of 1013 | 0.872655 | 0.833718 | 0.906361 | 0 |
| Rate: wrong label | 129 of 1013 | 0.127345 | 0.093639 | 0.166282 | 0 |
| Rate: unparseable | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: missing | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: invalid label | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: cut off | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: refused | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Rate: no reply | 0 of 1013 | 0.000000 | 0.000000 | 0.000000 | 0 |
| Recall of "not enough information" | 255 of 293 | 0.870307 | 0.815602 | 0.916149 | 0 |
| Ruling-out recall | 28 of 33 | 0.848485 | 0.731707 | 0.956522 | 0 |
| Ruling-out precision | 28 of 42 | 0.666667 | 0.510638 | 0.821429 | 0 |
| Evidence precision, descriptive only (405 rows) | 519 of 519 | 1.000000 | 1.000000 | 1.000000 | 0 |
| Evidence recall, descriptive only (405 rows) | 519 of 627 | 0.827751 | 0.775079 | 0.879245 | 0 |

Confusion matrix, inclusion rules (rows the consensus, columns GPT-4's four labels then the six failure kinds; NEI is "not enough information"):

| consensus \ arm | included | not included | NEI | n/a | unparseable | missing | invalid label | cut off | refused | no reply |
|---|---|---|---|---|---|---|---|---|---|---|
| included | 135 | 1 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| not included | 2 | 18 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NEI | 2 | 7 | 158 | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| n/a | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 |

Confusion matrix, exclusion rules (rows the consensus, columns GPT-4's four labels then the six failure kinds; NEI is "not enough information"):

| consensus \ arm | excluded | not excluded | NEI | n/a | unparseable | missing | invalid label | cut off | refused | no reply |
|---|---|---|---|---|---|---|---|---|---|---|
| excluded | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| not excluded | 5 | 412 | 17 | 48 | 0 | 0 | 0 | 0 | 0 | 0 |
| NEI | 1 | 11 | 97 | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| n/a | 0 | 1 | 0 | 45 | 0 | 0 | 0 | 0 | 0 | 0 |

**The floor** (the constant-per-type script, `floor_predictions`, on the 1,013):

| Figure | Count | Estimate | 95% low | 95% high | Re-draws left out |
|---|---|---|---|---|---|
| Accuracy over N (headline) | 656 of 1013 | 0.647581 | 0.597137 | 0.691058 | 0 |
| On inclusion rules | 174 of 356 | 0.488764 | 0.418283 | 0.559194 | 0 |
| On exclusion rules | 482 of 657 | 0.733638 | 0.672793 | 0.786196 | 0 |
| Accuracy among parsed answers only | 656 of 1013 | 0.647581 | 0.597137 | 0.691058 | 0 |

The floor is the constant-per-type script; its other figures are not tabled (it never rules a patient out, so its
ruling-out precision is "none predicted", with all 10,000 re-draws left out, shown by a constructed test).

**Runtime of `analyse`** (the re-draws built once beforehand, 0.1 s, shared by every arm): five runs on the real
file, GPT-4 on the 1,013 judgments, **0.263 to 0.279 s** (the 1,015: 0.249 to 0.264 s), about a quarter of a
second an arm, against §18's estimate of about a second. No timing is asserted.

## The committed reference file (`benchmark/results/reference-gpt4.json`, step 4b)

> Run 2026-12-08, Sonnet 5.5, on the working tree over `7b28362` (steps 4a and 4b uncommitted), Python 3.13.14.
> $0; no model call. NIH's saved GPT-4 answers through `make score`, the whole analysis, written by
> `instrument/results.py`. Every figure below is **read back from the committed JSON**, not from the code, and each
> count is asserted as an integer by `tests/test_score.py`. `make score-check` recomputes both files in CI and fails
> on any byte that differs.

**The files:** `benchmark/results/reference-gpt4.json` **17,986 bytes**, SHA-256
`8708b1f3cfcc14a72539378d1d3a3267ef78e389c5403ec83d107551681a2656`; `web/src/data/page.json` 2,143 bytes, SHA-256
`156b4c7ab6244f9bffcb6662e24e89ccefb7dbae83201a6a23309f66d3447b2a`. **Both change whenever any file in `instrument/`
does**, because each carries the SHA-256 of all 15 of its `.py` files (D3); the figures stay, the hashes do not, so
these two digests record this run and are not a pin. The label file is revision `1cfcafde94a1560a33b4addc1638664fe28fc059`,
SHA-256 `14c547184fac9b013cd17441fd028845b40150c76b022e58334f5494077e5234`; the exclusion list is version 1.

**`as_published`: GPT-4 on all 1,015 judgments, no exclusion applied** (the figures as NIH published them). The
published values written beside them (`planning/07` §1): accuracy 0.873, inclusion 0.899, exclusion 0.859, and each
rounds to its published value (`matches_published` all true).

| Figure | Count | Estimate | 95% low | 95% high | Re-draws left out |
|---|---|---|---|---|---|
| Accuracy over N | 886 of 1015 | 0.872906 | 0.834101 | 0.906578 | 0 |
| On inclusion rules | 320 of 356 | 0.898876 | 0.857585 | 0.936340 | 0 |
| On exclusion rules | 566 of 659 | 0.858877 | 0.809351 | 0.901710 | 0 |
| Recall of "not enough information" | 255 of 293 | 0.870307 | 0.815602 | 0.916149 | 0 |
| Ruling-out recall | 28 of 33 | 0.848485 | 0.731707 | 0.956522 | 0 |
| Ruling-out precision | 28 of 42 | 0.666667 | 0.510638 | 0.821429 | 0 |
| Evidence precision (405 rows) | 519 of 519 | 1.000000 | 1.000000 | 1.000000 | 0 |
| Evidence recall (405 rows) | 519 of 627 | 0.827751 | 0.775079 | 0.879245 | 0 |

**`results["gpt-4"]`: the re-score on the 1,013** (role `reference`, `gpt4_anchoring` true; cost, time and one-time
costs `null`), the figures every later result sits beside:

| Figure | Count | Estimate | 95% low | 95% high | Re-draws left out |
|---|---|---|---|---|---|
| Accuracy over N | 884 of 1013 | 0.872655 | 0.833718 | 0.906361 | 0 |
| On inclusion rules | 320 of 356 | 0.898876 | 0.857585 | 0.936340 | 0 |
| On exclusion rules | 564 of 657 | 0.858447 | 0.808708 | 0.901308 | 0 |
| Wrong label (rate over N) | 129 of 1013 | 0.127345 | 0.093639 | 0.166282 | 0 |
| Ruling-out recall | 28 of 33 | 0.848485 | 0.731707 | 0.956522 | 0 |
| Ruling-out precision | 28 of 42 | 0.666667 | 0.510638 | 0.821429 | 0 |
| Evidence precision (405 rows) | 519 of 519 | 1.000000 | 1.000000 | 1.000000 | 0 |
| **The floor** (`floor`) | 656 of 1013 | 0.647581 | 0.597137 | 0.691058 | 0 |

The 1,015 accuracy interval equals step 3's reference (`tests/test_interval_tolerance.py`) to six places, and the
1,013 one equals its 1,013 reference. **The comparisons block is `compare({"gpt-4": ...})`:** P1, P2 and P3 are
absent, each with its missing IDs named (`P1`: `open-base`, `claude-haiku-5-5`; `P2`: `open-fine-tuned`, `open-base`;
`P3`: `claude-opus-5-5`, `claude-haiku-5-5`), no secondary comparison, no teacher rule, and the smallest detectable
difference before any run at N = 1,013: 5.6 points with the power term (0.055681), 4.1 without (0.041198).

**Runtime of `make score-check`** (build both files from the real label file, compare bytes; five runs, the label
file and the manifest read each time): **0.87 to 0.94 s** in process (the line the target prints) and **1.18 to
1.31 s** wall, `uv run` start-up and imports included. CI's runtime is read from C4's run.

*Re-written at Opus's step 4b review, 2026-12-08 ~1:50 PM:* two checks added to `instrument/results.py` (IMPLEMENTATION
§14a) changed its hash, so `make score` was re-run. **Only the `instrument/results.py` line of each file changed**;
every figure above is as it was, and the byte counts are unchanged. The digests are now: `reference-gpt4.json`
`afc09ea5822ba7e5fe5da2f7b54d08bb833c11aa70a5e9f6174f9affd2e271a1`; `page.json`
`23d25bc0a3f0ee838ef49dd75b5f93626150070ac8d65dc44bca60a530d4182c`. `make score-check` then ran in 1.04 s in process.

**In CI** (C4, `7759f91`, run 48145715037, 2026-12-08, green): both files matched byte for byte on a fresh checkout
with the label file fetched; `make score-check` **0.57 s** in process.
