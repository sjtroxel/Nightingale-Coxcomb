# 03 — Cost Model

- **Status:** DRAFT, 2026-12-01. Workload figures were *measured* that day from NIH's files (repo at `1b3242c`, the
  label file as of 2026-08-30) and ClinicalTrials.gov. Prices are *not* live: they come from a model-price table
  cached 2026-11-03. **Re-check the live pricing page before any spend.**
- **Reads with:** `00` §4 (principle 11: $30 hard limit, re-plan at $15 spent), §5 (the arms), §8 (definition of
  done); `01` §1-§3 (the sources); `02` §2 (the pipeline).
- **Supersedes** the 2026-11-29 estimate, which counted prompts at characters/4, assumed the output length, and
  priced thinking at zero.
- **Patched 2026-12-03 (his, `08` §5):** §1 the teacher line (L1); §3.3 the demo's trial count is bounded by a
  selection rule (H3); §4 the outside reviews count inside the $30, the pilot cap is trimmed to its own bound and the
  demo caps total $5.50 (decision 3, L6); §4.1 spending is enforced across every provider, in code (M11, `08` §8 A4).
- **Patched 2026-12-03 (his, `09` §6.1, all as recommended):** §4 the pilot's bound; §4.1 the two-check spend rule
  (F1), the shared balance and the project's own key (F6), whose money; §5 the pilot's shape (F2); §6 check 3; §7.
- **Patched 2026-12-05 (Phase 0 step 10):** §4.1 item 3, the workspace exists and its limit is $19, not $19.78 (the
  Console takes whole dollars); the starting balance.
- **Patched 2026-12-06 (his, Phase 1 scope doc decisions 3 and 4):** §4 line 1 also covers the walking skeleton's
  calls, cap unchanged; §4.1 item 3, when the runner asks for a fresh balance reading.
- **Patched 2026-12-06 (his, Phase 2 scope doc decisions 4 and 5):** §4 line 7 also pays for a small review before
  `eval-v1` (at most $0.25), cap unchanged; §5 the proposed effort level is `medium`.
- **Patched 2026-12-06 (his, Phase 2 decision 4 as amended, Phase 2.5 decisions 1 and 3):** no `low` effort; the
  pilot runs `medium` and `high` on the same calls, the call with the most criteria among them; §4.2 lever 1.
- **Patched 2026-12-06 (his, Phase 3 scope doc decision 3):** §4.1 item 3, a third check against the monthly limits.
- **Patched 2026-12-07 (his, Phase 1 step 7):** §4.1 item 3, how the third check reads the two months' room.
- **Patched 2026-12-09 (Phase 2 step 6, IMPLEMENTATION doc §11):** §2.1, §3.1 and §4 line 2's central estimate
  re-projected on exact input counts from the free counting endpoint (`docs/phases/evidence/phase-2/token-counts.json`)
  at Batch prices checked live the same evening (unchanged from the table); §6 checks 1 and 2 done for line 2.
- **Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D1 and D3):** §5 the pilot's fixed call is the TREC call
  with the most criteria at or below 29, and the pilot runs as six Batches; §6 check 1 re-done for all three prices.
- **Patched 2026-12-11 (Phase 2.5 step 3, his confirmation ~12:22 PM):** §3.1 and §4 line 2 re-projected from the
  pilot's measured thinking and visible output at the chosen level (`high`), replacing the scenarios as the estimate;
  the ceiling re-stated at `max_tokens` 6,000; §4 line 1's spend recorded; the $15 re-plan point checked.
- **Patched 2026-12-16 (Phase 3's close, IMPLEMENTATION doc §14 step 8):** §3.1 and §4 line 2's estimate replaced by
  the measured cost of the official runs ($3.00, `docs/spend-ledger.csv`); §4 line 1's spend updated (the rehearsal's
  $0.02); the $15 re-plan point checked against the ledger.
- **Patched 2026-12-23 (his, Phase 5 Part B step 5):** §4 line 6's cap $8.50 and line 2's $9.50, total unchanged; one
  Sonnet build, not two.
- **Patched 2026-12-26 (Phase 6 Part A step 0):** §3.4, Vercel's free-plan terms checked.
- **Patched 2026-12-30 (his, Phase 6.6 IMPLEMENTATION doc D5):** §4, the live workspace's maximum is $3; no cap moves.

---

## 1. The finding first

**The prompts are cheap. The model's thinking is the cost, and nobody knows its size yet.** All three Claude arms
think by default, and Opus 5.5 cannot turn thinking off. Thinking is billed as output, at five times the input
price. On the criterion test, the same 210 calls cost the three Claude arms together about **$3.60 if they think
lightly, about $9 at a central guess, and about $19 if they think heavily.** That spread is wider than everything
else in this doc combined.

So **the first paid step is a pilot that measures thinking on patients outside the test set**, and the effort
setting is fixed from it before `07` is tagged (§5).

Two more findings change earlier docs:

- **A Sonnet 5.5 teacher is out of budget at any useful size** (§3.2). A Haiku 5.5 teacher fits. *(Superseded
  2026-12-02: no Claude teacher at all; the teacher is an open-weights model, `04` §2.1.)*
- **The demo costs about $1.35-4.35 per full build on Sonnet 5.5, not "roughly a dollar"** as `02` §2.6 said
  (corrected there). Prompt development runs on Haiku 5.5 and only the final builds run on Sonnet (§3.3).

## 2. What was measured

### 2.1 The criterion test (the 1,015 physician labels)

NIH's prompt was rebuilt in code from `trialgpt_matching/TrialGPT.py`, exactly as their pipeline builds it, for
every test pair whose trial is in `sigir/retrieved_trials.json`.

| measure | value |
|---|---|
| test pairs / found in the SIGIR file | 105 / 101 (the other 4 are in `trial_info.json`, `01` §2) |
| calls built | 202 (scaled to 210 below) |
| prompt size, system + user | mean 4,436 characters per call, largest 8,353; system part about 2,300 |
| criteria shown to the model | 1,055 across 202 calls; mean 5.2 per call, largest 29 |
| GPT-4's written reasoning per criterion (from the label file) | mean 184 characters, 90th percentile 303 |

The model sees more criteria (about 1,097 across 210 calls) than were labeled (1,015). It answers all of them, so
output is priced on all of them.

**Tokens.** Characters are converted at **3.5 per token**. That is deliberately pessimistic for English (4 is the
common rule of thumb), because current Claude models use a tokenizer that produces somewhat more tokens than older
ones. Before any spend, Anthropic's free token-counting endpoint replaces this ratio with exact counts (§6).
**[Measured 2026-12-09 (Phase 2 step 6): the 210 test calls are 305,851 input tokens per arm, the same count on
Haiku, Sonnet and Opus 5.5 call by call (they count text alike). That is 926,947 characters at 3.03 per token, so
the 3.5 assumed was not pessimistic enough: input is about 15% above the estimate below. The largest call is 2,832
tokens (`sigir-201421__NCT00997100__exc`), the median 1,351, far under Haiku's 100,000-token price tier. The two
candidate pilot calls: `trec-202134__NCT04141696__inc` (the most criteria) 6,455 tokens, and
`trec-202111__NCT00625846__exc` (29 criteria) 3,656.]**

- **Input per arm:** about 931,500 characters, so **about 0.27M tokens.**
- **Visible output per arm:** each criterion's answer is its reasoning plus sentence IDs and a label, about 235
  characters or 67 tokens. GPT-4's length is the proxy. That gives **about 80K tokens**, allowing 1.5x to 2x in
  case Claude writes more.
- **Thinking per call:** unmeasured. The scenarios below are 500, 2,000 and 5,000 tokens per call.

### 2.2 The teacher workload (TREC 2021, for the fine-tune)

The same prompt was built for every TREC 2021 pair: 75 patients, **30,874 calls**, mean 5,055 characters and 7.1
criteria per call. None of those patients is a test patient (`01` §2). **The full set is far more than a small
model's fine-tune needs, or than the budget allows** (§3.2). The teacher runs on a fixed, seeded sample of calls.

### 2.3 The demo's real trials (ClinicalTrials.gov, 2026-12-01)

These are recruiting studies open to children. Each row is the length of the eligibility text in characters,
measured on up to 50 studies per condition.

| condition | recruiting studies | median | 90th percentile | longest |
|---|---|---|---|---|
| acute lymphoblastic leukemia | 299 | 1,546 | 5,769 | 7,966 |
| medulloblastoma | 38 | 4,851 | 10,683 | 17,119 |
| osteosarcoma | 102 | 3,063 | 7,816 | 19,543 |
| neuroblastoma | 99 | 3,224 | 7,752 | 13,850 |

Real pediatric trials have longer criteria than the benchmark's. The demo model is assumed to see about 2,500
input tokens per call.

## 3. Line by line

All Claude prices are Batch API prices, which are half the standard rate. Per 1M tokens, input / output: **Haiku
5.5 $0.05 / $0.25; Sonnet 5.5 $1 / $5; Opus 5.5 $2 / $10.** These come from the 2026-11-03 table halved; re-check
them live.

### 3.1 The criterion test, three Claude arms (210 calls each)

*Re-projected 2026-12-11 (Phase 2.5 step 3) from the pilot at the chosen level, `high`
(`docs/phases/evidence/phase-2.5/pilot-summary.json`):* per arm, 1.5 × [305,851 input tokens × the input price + (210 ×
the mean thinking per call + 1,094 × the visible tokens per criterion) × the output price] (`07` §5, D2).

| measured at `high` | thinking per call | visible per criterion | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | all three |
|---|---|---|---|---|---|---|
| Haiku 968; Sonnet 0; Opus 233 | (as left) | 66.2; 49.5; 58.4 | $0.13 | $0.86 | $2.61 | **$3.60** |
| the four extra Haiku runs (`07` §9) | | | $0.51 | | | **$0.51** |
| **line 2's projection** | | | | | | **$4.11** |
| ceiling at `max_tokens` 6,000 (every call cut off) | | | $0.33 | $6.61 | $13.21 | **$20.15** |

The projection includes the 1.5 headroom; without it the three arms come to about $2.40. **It is well under the
scenarios below**, mostly because Sonnet 5.5 did not think on any pilot call and Opus 5.5 thought little (documented
behavior on JSON answers; the Phase 2.5 IMPLEMENTATION doc's §14a, step 2). **A caution the pilot cannot remove:** it
read 5 TREC calls per arm; the test calls may draw more thinking. The ceiling is the true bound and is above line 2's
cap, as it was at 8,000: the two-check rule (§4.1, `09` F1) governs it, not the cap.

*Measured 2026-12-16 (Phase 3, the official runs; `docs/spend-ledger.csv`, `benchmark/results/eval-v1-extras.json`):*
**line 2 spent $3.00**, against the $4.11 projection above and the runner's $5.40 (§4.1's per-batch rule). Every
Batch was charged as billed, rounded up to the cent; none was resubmitted.

| arm | thinking per call, mean (pilot) | visible output per call, mean | charged | projected above |
|---|---|---|---|---|
| Haiku 5.5 | 975 (968) | 441 | $0.09 | $0.13 |
| Sonnet 5.5 | 4 (0) | 321 | $0.65 | $0.86 |
| Opus 5.5 (two Batches) | 264 (233) | 349 | $1.90 | $2.61 |
| the four extra Haiku runs | | | $0.36 | $0.51 |
| **line 2** | | | **$3.00** | **$4.11** |

The caution above did not bite: the test calls drew about the pilot's thinking, and one reply of the three arms
reached `max_tokens` (one Haiku call, its 6 judgments cut off). Input was 305,851 tokens per arm, as counted.

*The scenarios below are the 2026-12-09 projection, kept for the record.*

*Re-projected 2026-12-09 (Phase 2 step 6): input is now the measured 305,851 tokens per arm (was about 266,000);
output is still each scenario's estimate. Every row rises by about 12 cents; the first figures, for the record,
were $3.63, $9.05, $19.26 and $26.43.*

| scenario | output tokens per arm | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 | all three |
|---|---|---|---|---|---|
| light (80K visible, 500 thinking per call) | 0.19M | $0.06 | $1.23 | $2.46 | **$3.75** |
| central (120K visible, 2,000 thinking per call) | 0.54M | $0.15 | $3.01 | $6.01 | **$9.17** |
| heavy (160K visible, 5,000 thinking per call) | 1.21M | $0.32 | $6.36 | $12.71 | **$19.39** |
| ceiling (every call hits `max_tokens` = 8,000) | 1.68M | $0.44 | $8.71 | $17.41 | **$26.55** |

**Opus 5.5 is about two-thirds of this line in every scenario.** The ceiling row is a true bound, because
`max_tokens` caps what a call can bill. But a call that hits the cap is cut off mid-answer and fails to parse.
So the cap is set from the pilot's largest call, with headroom, and `07` decides how a cut-off reply counts.

### 3.2 Teacher answers for the fine-tune

| teacher | calls | no thinking | 1,000 thinking per call | 3,000 thinking per call |
|---|---|---|---|---|
| Haiku 5.5 | 1,000 | $0.19 | $0.44 | $0.94 |
| Haiku 5.5 | 3,000 | $0.58 | $1.33 | $2.83 |
| Sonnet 5.5 | 1,000 | $3.87 | $8.87 | $18.87 |
| Sonnet 5.5 | 3,000 | $11.62 | $26.62 | $56.62 |
| Haiku 5.5, all 30,874 | 30,874 | $5.98 | $13.70 | — |

> **Superseded 2026-12-02 (`04` §2.1, his decision): the teacher is an open-weights model, not Claude**, because
> Anthropic's Commercial Terms D.4 restrict using the API to train other models. This table stays as the record of the
> Claude option. Line 3 of §4 becomes GPU time for the open teacher, re-priced in `05` once the teacher is picked.

**Was proposed: a Haiku 5.5 teacher on 3,000 seeded calls** (about 21,000 criterion answers), capped at $3. A Sonnet
teacher costs roughly 20 times as much per call. At the size a fine-tune needs, it would take most of the budget.
Haiku 5.5 is also one of the scored arms, so the fine-tune's question becomes "how much of Haiku's accuracy can a
4B model on a laptop learn from Haiku's own answers". That is a clean question to measure. **The teacher model
stays his decision** (`00` §9, item 3).

### 3.3 The demo

One full build covers four or five patient stories, **at most 40 trials**, and about 120 calls: a judgment call for
inclusion and one for exclusion per trial, plus one plain-language explanation call per trial. Visible output is
about 210K tokens. **The 40 is now a bound, not a hope** (*patched 2026-12-03, `08` H3*): §2.3 counted 299
recruiting leukemia studies open to children, and the hard rules alone will not cut that to ten per story. So each
story is shown a seeded random sample of up to 8 of the trials that passed (`02` §2.6), and the page says how many
passed. Without that rule this line would be several times larger.

| model | no thinking | 2,000 thinking per call | 5,000 thinking per call |
|---|---|---|---|
| Haiku 5.5 | $0.07 | $0.13 | $0.22 |
| **Sonnet 5.5** (decided) | **$1.35** | **$2.55** | **$4.35** |

**Proposed:** develop the prompts on Haiku 5.5, which costs pennies a build, and run Sonnet 5.5 only for the final
builds. Budget two Sonnet builds, one plus one rebuild. A rebuild is needed when the snapshot changes or a prompt
fix lands.

### 3.4 Everything that costs no API money

| item | cash cost | the real cost |
|---|---|---|
| The two open-model arms on the laptop (210 calls each, plus the bake-off) | $0 | time: hours per run. Measured 18 tokens/s for `qwen3:8b` split across CPU and GPU (`00` §5.5); a 4B model that fits fully should be faster, *unmeasured* |
| The scorer's 0.873 check against GPT-4's saved answers | $0 | none |
| ClinicalTrials.gov | $0 | rate courtesy, at most one request per second (`01` §3) |
| The static site on Vercel's free tier | $0 | none expected at this traffic; *plan terms checked 2026-12-26, Phase 6 Part A doc §2* |

### 3.5 The fine-tune GPU

A bf16 LoRA fine-tune of a 4B model (not QLoRA, which Unsloth advises against on Qwen3.5, `05` §4.5) on about 3,000 examples of about 1,800 tokens each, over two epochs, is about 11M
training tokens. On a rented RTX 4090 that is likely one to two hours. **The 2026-11-29 price range ($0.34-0.89 an
hour) is not re-checked; check it live** (`00` §9, check 5). Budgeted at $3, capped at $5. Free notebook GPUs
(Kaggle, Colab) are now doubtful, because their T4 and P100 cards are not known for bf16 support (`05` §5.2).
*Unchecked.* With an open teacher (`04` §2.1), line 3 is GPU time too; `05` pools lines 3-4 at $8.

## 4. The budget

Listed in the order the money is spent. "Cap" is the most this line may spend before work stops for a re-plan.

| # | line | central | cap |
|---|---|---|---|
| 0 | **Outside review of `00`-`07`** (`08`, Gemini 4 Carbon via OpenRouter, 2026-12-02): **spent** | $0.97 | $0.97 |
| 1 | Skeleton and pilot: the walking skeleton's Haiku 5.5 calls (under a cent at worst), then the pilot's 10 calls per Claude arm, **non-test patients** (TREC 2021): **spent $0.21** (skeleton $0.02, 2026-12-07; pilot $0.17, 2026-12-11; Phase 3's rehearsal $0.02, 2026-12-16) | $0.21 | $0.21 |
| 2 | Criterion test, three Claude arms, and the four extra Haiku runs: **spent $3.00, measured 2026-12-16** (§3.1; *was $4.11 projected from the pilot 2026-12-11, $9.17 and $9.05 before that*) | $3.00 | $3.00 |
| 3 | Teacher answers, 3,000 calls (*now an open-weights teacher, `04` §2.1; re-priced in `05`*; *in the end all of it was GPU time, on line 4*) | $0.00 | $0.00 |
| 4 | Fine-tune GPU, and the teacher's answers: **spent $3.56, 2026-12-20** (*was $4.33 with line 3, capped at $8.00*) | $3.56 | $3.56 |
| 5 | Demo prompt development on Haiku 5.5: **spent $0.42, 2026-12-23** | $0.42 | $0.42 |
| 6 | Demo, the Sonnet 5.5 rehearsals ($0.81, spent 2026-12-23), **one** build, and the outside read of its explanations (*was two builds, capped at $5.00*): **spent $6.01, 2026-12-23**; *reopened by $1.50 on 2026-12-27 (his) for the second build, the 7 trials of the corrected draw, and its reads, and closed the same day: **$7.24 in all*** | $7.24 | $7.24 |
| 7 | **Outside reviews, pre-tag and pre-launch**: a review of the filled `07` before `eval-v1` (at most $0.25, Phase 2.5), then the pre-launch review (`05` Phase 7), via OpenRouter | $1.09 | $1.25 |
| 8 | The trial finder's plain words, rehearsal and build (*added 2026-12-27, Phase 6.5; $6.00 until 2026-12-28*) | $5.90 | $7.15 |
| 9 | Your own situation, development and test (*added 2026-12-27, Phase 6.6*) | $1.00 | $2.00 |
| 10 | Your own situation, its first month live (*added 2026-12-27, Phase 6.6; $5.00 until 2026-12-28*) | $3.85 | $3.85 |
| | **Total** | **about $27.24** (*2026-12-28; was about $26.49 on 12-27, with lines 0-6 as spent, and about $17.20, $15.11, $16.20 and $21.47 before that*) | **$29.65** |

**What changed on 2026-12-27 (his, approved ~9:28 AM; `docs/phases/phase-6.6-own-situation.md`, decision 2):** three new lines for Phases 6.5 and 6.6, $13.00 at most. **Lines 1 to 6 are finished and closed at what they spent** ($13.20 together), so
the caps total **$28.42**, under the $30. Spent so far: $14.83. **The caps are ceilings, not targets:** the cheapest model that passes a bar written first is used, each paid step is rehearsed small, and the free checks run before anything is sent. Line 10's
central figure is its cap, because nobody knows yet how many people will come. After the first month the live reading is outside the $30, under a monthly maximum he sets: at most $5.

**What changed that evening (his, ~4:15 PM; Phase 6.5 IMPLEMENTATION doc, D6):** the rule that decides what a trial is about was found to be faulty, so the demo's draw was corrected, and 7 of its 32 trials are new. Their build and reads are estimated at about $1.40, on **line 6,
reopened by $1.50**. **It cost $1.23** ($0.75 the build, $0.24 each outside read), and line 6 closed again the same evening at $7.24. The caps total **$29.65**: 35 cents are left, so anything new has to come out of another line.

**What changed on 2026-12-28 (his, ~4:08 PM; Phase 6.5 IMPLEMENTATION doc §13.6):** **$1.15 moved from line 10 to line 8**, which are now $3.85 and $7.15. The first rehearsal of the plain words missed its bar, and the two checks added for what they leave out make a third call for every line. The total is unchanged, $29.65. He also said he would spend $40 on the project if it needed it.
**The limit stays $30** until something is named that needs more, with its price; line 10 can be looked at again before the launch.

**What changed on 2026-12-30 (his, ~9:12 AM; Phase 6.6 IMPLEMENTATION doc D5):** no cap moves. The live workspace's monthly maximum is **$3**, because line 10 holds $3.85 and the Console takes whole dollars. That is about 1,700 readings on Haiku 5.5 by estimate. The building is estimated at $0.30, and up to $1.20 if Sonnet 5.6 is needed, of line 9's $2.00. No top-up is needed.

**What changed on 2026-12-23 (his choice of Sonnet for the demo's explanations; Phase 5 Part B doc §10.5):** one build
measures at about $5.20, not the $2.55 this doc guessed, because every explanation call carries the same long
instructions. Line 6's cap goes from $5.00 to **$8.50** and line 2's from $13.00 to **$9.50**. Line 2 is finished at
$3.00, so no planned work loses room, and the caps still total $29.97. There is no second build.

**The $15 re-plan point, taken 2026-12-23 before it was reached (his).** Spent: **$9.63**. Re-measured on the last rehearsal, the
build is about $5.90, which ends near $15.50. He approved going past $15 for three things: the build, an outside model's read
of every explanation (about $1.20, line 6), and the pre-launch review (about $0.43, line 7). **That ends near $17.20.** The
$30 limit and every cap stand.

**What changed on 2026-12-03 (his decision, `08` §5 item 3):** every outside review counts inside the $30, today's
$0.97 included, so there is one total to watch rather than two. To make room: the pilot's cap drops from $1.50 to
$1.25, which §5 shows it cannot exceed even if every call hits its cap (at `max_tokens` 7,500, `09` F2); and the demo's two lines drop from
$7.00 to $5.50 together. **Read line 6 plainly: its cap now sits just under its central estimate.** Two Sonnet builds
fit only if the first comes in at or under $2.50. If it costs more, the demo gets one Sonnet build, which is already
item 3 of the cut list (`05` §5.3), and the page says so.

**Checked 2026-12-16 against the $15 re-plan point (Phase 3's close):** **spent $4.75** by the ledger (lines 0, 1, 2
and 7's pre-tag review). At the central figures for the rest (lines 3-4 $4.33, line 5 $0.50, line 6 $5.10, line 7's
pre-launch review $0.43) the plan spends about **$15.11**, crossing $15 only at the last line, the pre-launch review;
if any later line comes in a little under its central figure, it does not cross at all. The caps are unchanged; at
every cap the plan is still $29.97.

**Checked 2026-12-11 against the $15 re-plan point:** spent so far $1.16 (lines 0 and 1, `docs/spend-ledger.csv`);
after line 2 at its projection, about $5.27. At the new central figure the plan spends about $16.20, so it still
crosses $15, now later: at line 6 (the demo's Sonnet builds; lines 0-5 sum to about $10.10), where at the
2026-12-03 figures it crossed at line 5. The caps are unchanged.

**Read this honestly** (*as written 2026-12-03*). At the central guess, the plan spends about $21, which crosses the $15 re-plan point
during the demo phase. If every line hits its cap, the plan uses all but **3 cents** of the $30 limit, with no margin
for a re-run. **That is a plan that fits, but only just.** The pilot decides which version is real.

### 4.1 The limits, enforced by the accounts and by the code

*Rewritten 2026-12-03 (`08` M11 and `08` §8 A4).* The earlier version said loading $15 "covers lines 1-3 at their
caps", but lines 3-4 are now GPU time on another provider, and the review lines are on OpenRouter. A prepaid
Anthropic balance stops only Anthropic spending, and a batch submitted against a balance that runs out partway can
fail partway. Horizon Compact's harness refused a sweep that would pass its cap, and Musical Mycelium put every
operation that spends at scale behind a confirmation prompt, from Patchwork's `confirm_spend`. Both carry over:

1. **One spend ledger, committed in the repo,** across Anthropic, the GPU provider and OpenRouter: each charge with
   its date, line and source. The $30 and the $15 re-plan point are read against its total, never against one
   account.
2. **Before any paid batch, the runner makes two checks and refuses if either fails** (*rewritten 2026-12-03, `09`
   F1, his*: the earlier rule checked the true worst case against the line's cap, which would have refused the
   official runs at any `max_tokens` above about 3,800, and Opus alone above about 5,900):
   - **Against the line's remaining cap, a projection:** the pilot's measured cost per call for that arm, times the
     batch's calls, times 1.5. The pilot has nothing to project from, so it is checked by its true worst case (§5).
   - **Against the Anthropic balance, the true worst case:** each request's input tokens plus its full `max_tokens`,
     at the recorded price, so no batch can run out of money partway (`08` M11).

   Official runs are submitted **one arm at a time, cheapest first** (Haiku, Sonnet, Opus), each after the previous
   arm's real cost is in the ledger. The runner prints both figures and asks for a typed yes. A line can now overrun
   its own cap and use later lines' room; the $15 re-plan point exists to catch that, and the balance ceiling in item
   3 keeps the $30 a hard stop. *Whether the API reports the balance directly is unverified; if not, the ledger is
   the source.*
3. **Each account holds only what its lines may spend:** Anthropic prepaid, auto-reload off (`00` §9, check 4),
   on **a key of this project's own**. **His existing balance is used first**, topped up only when a batch's worst
   case needs it, and **never past the $30 less the other providers' caps** (about $19.78 now: $30 less $0.97, $8 and
   $1.25), so the $30 stays a hard stop in code. The balance is shared with his other projects' keys, so the ledger
   records it on the project's first day and reads every later balance against that start; if the Console offers a
   workspace with its own spend limit (*to check, Phase 0*), the key lives in one, with the limit at that ceiling
   (*patched 2026-12-03, `09` F1, F6, §6.1 item 5*; this said "$15 first", which no longer fits the two checks).
   (*Patched 2026-12-05, Phase 0 step 10:* the Console offers it, and the key lives in workspace
   `nightingale-coxcomb`; its limit is **$19 a month**, because the Console takes whole dollars only, rounded down
   from $19.78. The limit resets monthly, so it is a backstop per month; the ledger stays the project-wide total.
   His starting balance, 2026-12-05: **$10.85**, auto-reload off, under an organization monthly limit of $20.)
   (*Patched 2026-12-06, his, Phase 1 scope doc decision 3:* no API reports the prepaid balance to a regular key, so
   the ledger's readings are the source. The runner checks the worst case against the last reading less this
   project's charges since, and asks him for a fresh reading from the Console only when the last one is more than 7
   days old or the batch's worst case is more than half of that figure. His other projects' keys are his alone and
   rarely spend more than a cent or two between readings.) (*Patched 2026-12-06, his, Phase 3 scope doc decision 3:*
   **a third check before every paid batch**: its worst case against the month's room under the workspace's $19 limit
   (this project's Anthropic charges in the ledger this month) and under the organization's $20 limit (his Console
   reading, which takes in his other projects). A batch that does not fit is held until he raises that month's limit
   by what it needs; the balance ceiling, not the monthly limits, keeps the $30 a hard stop. *Unverified:* how the API
   treats a batch whose cost crosses a monthly limit partway, which is why the check is made before submitting.) (*Patched
   2026-12-07, his, Phase 1 step 7:* the workspace's room counts this project's charges over the last 31 days, not
   the calendar month, because when the Console's month starts is unverified; the organization's spend is a Console
   reading in the ledger, asked for together with the balance reading; Phase 1 IMPLEMENTATION doc §9, item 5a.) The
   GPU provider is loaded with Phase 4's pooled $8 and no more (`04` §2.5). OpenRouter holds his existing balance;
   the review script sets a separate, smaller reasoning budget so the answer always has room (`08` §6), and prints
   its worst case before it sends.

### 4.2 Levers if the pilot comes in heavy, cheapest to give up first

1. **Lower effort, the same for all three Claude arms**, set before `07` is tagged. This is the largest lever,
   and it keeps the arms comparable. *Patched 2026-12-06 (his):* `medium` is the floor; `low` is used only if he
   chooses it, so this lever is `high` to `medium`, and past that the levers below.
2. **One Sonnet demo build instead of two:** saves about $2.50.
3. **A free notebook GPU for the fine-tune:** saves about $3, if one fits.
4. **A smaller teacher sample** (1,000 calls instead of 3,000): saves about $1. It may weaken the fine-tune.
5. **Last, and his call alone:** change an arm. The five arms are a decided requirement (`00` §5.2), so this is
   listed only so the order is complete.

Splitting the test differently per arm, for example running Opus on fewer pairs, is **not** a lever. It would make
the arms' scores incomparable.

## 5. The pilot

- **What:** NIH's prompt, unchanged, on 10 TREC 2021 calls per Claude arm: **5 at the effort level proposed for the
  official runs and 5 at one level below**, each level's 5 chosen by seed and including the largest prompt in the
  sample (*patched 2026-12-03, `09` F2*: "10 calls ... at two levels" was ambiguous, and either reading failed the
  runner's check). *Patched 2026-12-06 (Phase 2.5 decision 3):* at each level, **the TREC 2021 call with the most
  criteria plus 4 chosen by seed**, the same 5 at both levels; "largest" means the most criteria, since the reply grows
  with them. *Patched 2026-12-10 (his, Phase 2.5 IMPLEMENTATION doc D1):* **the most criteria at or below the test
  set's largest (29)**, ties to the lowest request ID: `trec-202111__NCT00625846__exc`, 3,656 input tokens. The call with
  the most criteria overall has 141 and would be cut off on every arm. The 4 seeded calls come from the TREC 2021 calls
  with 1 to 29 criteria, seed `20261210`. *(D3:)* six Batches, one per arm and level, cheapest first. **No test patient is touched**, so nothing about the test set is seen
  before the official runs.
- **It measures:** input and output tokens as billed, how much of the output is thinking, and whether the replies
  parse. It does this at the effort level proposed for the official runs, and at one level below. *Patched
  2026-12-06 (his, Phase 2 scope doc decision 4, amended the same day):* **no `low`** (his: "I've heard bad things
  about low"), so the pilot runs **`medium` and `high`**, and the official level is chosen by `07` §5's rule.
- **It fixes, before `07` is tagged:** the effort level (one value for all three arms), `max_tokens`, and a
  re-projected line 2 of §4.
- **Cost:** at most about **$1.19** (*re-computed 2026-12-10 on counted inputs: about **$1.21** at the pool's average
  call size, $1.30 at its largest, against line 1's $1.23 room; each Batch is checked by its worst case against the room
  left after the previous one's charge, so line 1 cannot overrun*), with the pilot's `max_tokens` at **7,500** (*patched 2026-12-03, `09` F2*: at 8,000
  the worst case was about $1.26, a cent over line 1's cap). A reply that reaches 7,500 is itself the finding: that
  level thinks heavily.

The pilot results are published with the methods, like every other run.

## 6. Checks before the first dollar

1. **Prices, live,** from Anthropic's pricing page. The table here is dated 2026-11-03.
2. **Exact token counts** for all 210 test prompts and the pilot prompts, from the free token-counting endpoint.
   This replaces the 3.5 characters-per-token ratio. It needs the API key set up locally, which it is not as of
   2026-12-01. *[Done for the 210 test prompts and both candidate pilot calls, 2026-12-09 (§2.1); the pilot's
   seeded calls are counted by Phase 2.5's runner when drawn. Check 1 also done that evening for the three Batch
   prices.]*
3. **The account: prepaid credit, auto-reload off, the project's own key, the starting balance in the ledger** (§4.1;
   *patched 2026-12-03, `09` F6*). Whose money: decided 2026-12-03 (`00` §9,
   item 4).
4. **GPU rental price, live,** before line 4. Also check whether a free notebook GPU fits.

## 7. Open items

**His:**
1. ~~The teacher model.~~ Decided 2026-12-02: an open-weights teacher (`04` §2.1).
2. ~~Whose money (`00` §9, item 4), and whether to load $15 first (§4.1).~~ *Decided 2026-12-03 (`09` §6.1 item 5;
   §4.1).*
3. ~~Whether the demo gets one Sonnet build or two (§3.3).~~ *Settled by rule (§4): the second only if the first
   costs $2.50 or less.*

**Claude's:** the four checks in §6, as each becomes due.
