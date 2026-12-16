# Before the first official batch (IMPLEMENTATION doc §13), 2026-12-16

Written 2026-12-16 ~1:10 PM CST by Claude (Opus), before C3, from `docs/spend-ledger.csv`, `ledger.CAPS`,
`pilot-summary.json` and `planning/03` §4, the figures computed with the runner's own `pilot_cost_per_call` and
`projection`. **Nothing official has been sent; no test patient has been sent.**

Items 1, 2, 6 and 7 are recorded here. **Items 3, 4 and 5 are recorded on the morning of the first official submit,
in `run-log.md`, not here:** this file is committed in C3, and after C3 any edit to a tracked file closes the gate
(check 4) until the next commit. `run-log.md` stays untracked until a backup commit, which the gate does not read.

## 1. The rest of v1's spend, projected (D7)

**Spent: $1.75 of $30** (line 0 $0.97, line 1 $0.21, line 7 $0.57). §13's $1.73 plus the rehearsal's $0.02.

| # | Line | Cap | Spent | Central, whole line |
|---|---|---|---|---|
| 0 | `08` outside review | $0.97 | $0.97 | $0.97 |
| 1 | Skeleton, pilot, rehearsal | $1.25 | $0.21 | $0.21 (nothing more planned) |
| 2 | **The official Claude runs (this phase)** | **$13.00** | $0.00 | **$5.40** by `03` §4.1's rule; $4.11 by the pilot's scaled projection (`03` §4) |
| 3+4 | Teacher answers, fine-tune GPU (pooled) | $8.00 | $0.00 | $4.33 |
| 5 | Demo prompt development | $0.50 | $0.00 | $0.50 |
| 6 | Demo, two Sonnet builds | $5.00 | $0.00 | $5.10 (one build if the first costs over $2.50, `03` §4) |
| 7 | Outside reviews | $1.25 | $0.57 | $1.00 ($0.43 more, pre-launch) |
| | **Total** | **$29.97** | **$1.75** | **about $17.51** by §4.1's rule; **about $16.22** by the scaled one |

**No cut is forced.** At every cap the total is $29.97, under the $30. **The $15 re-plan point** is crossed during
line 6 (the demo's Sonnet builds): after line 2 the running total is about $7.15, after lines 3-5 about $11.98, after
line 6 about $17.08. `03` §4 already says so.

### Line 2, Batch by Batch

The projection is the pilot's mean cost per call at `high` × the Batch's requests × 1.5 (`spend.projection`), checked
against line 2's room. Every other money check is against the true worst case at `max_tokens` 6,000 (§2's figures).

| Batch | Requests | Pilot cost per call | Projection | Worst case | Computed balance before it, at projected costs |
|---|---|---|---|---|---|
| `eval-v1-haiku` | 210 | $0.00047242 | $0.1488 | $0.33 | $10.66 |
| `eval-v1-sonnet` | 210 | $0.0039054 | $1.2302 | $6.64 | $10.51 |
| `eval-v1-opus` part 1 | 105 | $0.0108868 | $1.7147 | $6.64 | $9.28 |
| `eval-v1-opus` part 2 | 105 | $0.0108868 | $1.7147 | $6.64 | **$7.57** |
| `eval-v1-haiku-run2` to `-run5` | 210 each | $0.00047242 | $0.1488 each | $0.33 each | $5.85, $5.70, $5.55, $5.41 |
| **Line 2** | | | **$5.4036** | | about $5.26 after |

**The computed balance:** $10.68 read 2026-12-16 before the rehearsal, less the rehearsal's $0.02 = **$10.66**,
**less whatever his other projects have spent on the shared balance since** (unknown here; the runner asks for a fresh
reading when the rule calls for one, `09` F6).

**The tightest point is Opus part 2:** a worst case of $6.64 against about $7.57, **a margin of about $0.93** if every
Batch costs its full projection. The projection carries 1.5× headroom; at the pilot's unscaled cost per call the
balance before part 2 is about $8.60 (margin about $1.96). **If his other projects spend more than that margin before
part 2, `authorize` refuses it, correctly, and nothing is sent.** The fix is his: a top-up of a few dollars, prepaid,
never past about $19.78 (`03` §4.1), and spent later on the demo lines anyway (D1).

**The monthly limits:** the organization's December spend read $0.21 (2026-12-16), $0.23 with the rehearsal; line 2
adds about $5.40, well inside the $20 a calendar month and the workspace's $19 a 31-day window. A Batch submitted in
January asks for a fresh reading (the existing rule: a reading from an earlier month).

## 2. Arm 5's cut rule, confirmed

The rule as `planning/05` §5.1 states it (patched 2026-12-06, his, the Phase 4 scope doc's decision 2 (a)), re-dated
by the calendar check to **Monday 2027-01-04**: arm 5 is kept only if **every** one of these is true that day, each
shown by a recorded fact:

1. Phase 2's export worked;
2. the toy run passed (an adapter exported by Phase 2's path loads in Ollama on the laptop, and its reply to a TREC
   call parses);
3. the teacher's timing run produced valid answers, and the sample-size rule gives at least 1,000 calls with the
   money left;
4. the projected cost to finish fits what remains of the pooled $8 and the $30 projection;
5. the run can start by 01/05.

Otherwise arm 5 moves to v1.1, with the failed condition recorded.

**Confirmed 2026-12-16: none of the five reads an arm's test score.** Each one is an engineering or money fact. Phase 3
now finishes about three weeks before 01/04, so arms 1-4's scores will be known on that day; the rule was written on
12/06 so that knowing them changes nothing. The teacher-beats-base rule (`07` §10.7) is separate. It is the only rule
that reads a score, and it was written before any score existed (Phase 4 scope doc).

## 3-5. That morning (recorded in `run-log.md`)

- **3. The price file re-read:** Anthropic's pricing page against `benchmark/prices.toml` (`date_read` 2026-12-10;
  the runner accepts it to 2027-01-09). Unchanged means nothing is edited. A changed price is a dated edit to
  `prices.toml`, committed before the submit (a tracked change closes the gate).
- **4. `models-check`:** written to `docs/phases/evidence/phase-3/models-check-<date>.json` on each Batch day, by the
  laptop's local date. `official-submit` refuses without that day's file showing all three IDs `active` (the second
  review's F9).
- **5. Ollama:** `make doctor` reads 0.40.22; the gate re-reads the version and the digest `2270a565...` at every
  local start and after every call.

## 6. The rehearsal

**Done.** `rehearsal.md`: every send path worked, $0.02 on line 1. Findings 1, 2 and 4 fixed; finding 3 decided (his,
2026-12-16, no code change, stated in the methods). `record-checks --rehearsal` passed every check at `a56f8ae`.

## 7. The scoring lock

**Written** 2026-12-16 ~1:00 PM by `lock-scoring --write`, from commit `a56f8ae`:
`src/nightingale_coxcomb/assemble.py` `03c84cc45b3d3c6a0e2eba2ab8781c3e9ae99d91d2d36aa0b9ba6f3c26d23e31`;
`lock.json` `c1446de36bb04b43c61eb07cf1a2e2fbb812bff909f677546f029df4144b20ff`. Both hashes checked independently
with `sha256sum`; `make lock-check` reads "1 scoring file(s) match". The file is read-only; both pre-commit fixers
exclude it. **Left: committed in C3, and CI green on C3.**
