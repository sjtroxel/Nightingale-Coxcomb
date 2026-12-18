# Phase 4: the arm-5 rule, applied

> **The record of scope Delivers 6** (the scope doc's decision 2 (a), 2026-12-06; applied as soon as Part 1's record
> is complete, Part 1 IMPLEMENTATION doc D1 (a), 2026-12-17). Written 2026-12-18. **Arm 5 is kept only if every
> condition below is true, each shown by a recorded fact, and none reads an arm's test score.** Otherwise arm 5 moves
> to v1.1 with the failed condition named. No score was read to write this: the rates are TREC calls' and the
> console's, the money is the ledger's.

**Outcome: all five conditions hold. Arm 5 is kept; Part 2's IMPLEMENTATION doc is next.**

| # | Condition | Holds? | The recorded fact |
|---|---|---|---|
| 1 | **Phase 2's export worked** | yes | `benchmark/export/record.md`: the publisher's 4B converted and quantized by `export.sh` at `b12931` (`base-q4_k_m.gguf` `added93f...`, 393 tensors), loaded into Ollama and its smoke call parsed; the base arm ran its official run from it in Phase 3 (`benchmark/runs/official/eval-v1-base/`) |
| 2 | **The toy run passed**: an adapter exported by Phase 2's path loads in Ollama on the laptop and its reply to a TREC call parses (and, by D6, the zero-step identity check passed) | yes | `toy-run.md` §5-§7: the zero-step merge's export equal to the pod's base export in every tensor; the toy adapter merged, exported by `export.sh`, loaded as `nc-qwen3.5-4b-toy`; `benchmark/runs/dev/arm5-toy-check/`, outcome `reply`, parsed under `07` §6.1. Stage 2: `toy_run = "passed"`, `zero_step = "passed"` |
| 3 | **The timing run produced valid answers, and the sample-size rule gives at least 1,000 calls** with the money left | yes | `timing.json`: 19 of 20 valid at P=1 and at P=4 (the 27B passes `07` §10.1). `arm5 size` on `measurements.json`: **N = 3,000** (the cap; 3,663 would fit), **V = 300**. Stage 2: `n = 3000`, `viable = true` |
| 4 | **The projected cost to finish fits** what remains of the pooled $8 and the $30 projection | yes | Below |
| 5 | **Part 2 can start**: its doc can be approved within a day of Part 1's record (D1 (a)'s reading of "by 01/05") | yes, as a forecast | Below |

## Condition 4: the money

- **Lines 3-4 (pooled, $8.00):** $0.81 spent (the terminate test $0.01, the rental $0.80), so **R = $7.19**. Part 2's
  projection by the rule's own terms, F + N × (1.1a + t) = $0.63 + 3,000 × (1.1 × $0.001046 + $0.000641), is
  **$6.00**, which already holds the rule's 1.25 headroom on every per-call figure. It fits $7.19 with $1.19 left.
  The rule cannot project past R: N is the number of calls R buys.
- **The $30 projection:** $5.56 spent (`make ledger-check`, 2026-12-18) + Part 2's $6.00 + what lines 5-7 may still
  spend ($0.50 + $5.00 + $0.68) = **$17.74**; with the whole pool spent instead, $18.93. **Both under $30.**
- **The $15 re-plan point** (`00` §4 principle 11; `03` §4) is on money *spent*, which is $5.56. The projection
  passes $15 only if every remaining line spends to its cap, so it does not trigger the re-plan; the point is
  checked against the ledger again at Part 2's close, as at Phase 3's.

## Condition 5: Part 2 can start

Part 1's record is complete with this file, stage 2 and its lock (2026-12-18). Part 2 needs no outside party but a
rentable card: its IMPLEMENTATION doc is written from Part 1's measurements and `toy-run.md` §9's findings, and is
the next step. This is the one condition that is a forecast rather than a measurement, as decision 2 wrote it; it
fails only if the doc cannot be approved, which this record would then say.

## What this rule does not decide

- **The teacher-beats-base rule** (`07` §10.7, scope decision 3): the teacher answers the 210 test calls first in Part
  2, under the lock and stages 1-2; if the 95% interval of the paired difference with the base arm is not wholly above
  zero, arm 5 is reported as uninterpretable and no training money is spent. That is Part 2's, and it is the only rule
  that reads a score.
- **Anything about how good arm 5 will be.** Nothing here estimates it.
