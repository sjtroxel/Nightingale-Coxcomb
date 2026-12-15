# Phase 3 — Official Runs, Arms 1-4 (v0.3)

> **Scope doc.** Written 2026-12-06, before any Phase 3 code, from `planning/05` §2, §3.1, §5 (Phase 3's row) and
> §5.3, `planning/07` §4, §6-§9, §11, §13 and §14 (as patched 2026-12-06), `planning/03` §4 and §4.1, `planning/04`
> §1.2, §1.5, §1.7, §1.9 and §4.2, `planning/06` §5 and §8.3, `planning/09` §10 (Phase 3's row), the scope docs for
> Phases 1-2.5, `docs/spend-ledger.csv`, and Horizon Compact's Phase 4 scope doc (its official grid), read
> 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with all five decisions at the end taken as recommended. Decision 1 amended the
> approved Phase 1.5 doc the same day (the whole analysis is built there, before the lock), and the planning patches
> were applied (`planning/03` §4.1, `planning/05` §5's Phase 3 row and status line, `planning/07` §6.1, §6.2 and
> §6.3). The Phase 1 doc's amendment block lists what its runner now builds for this phase.
>
> **Amended 2026-12-06, after the Phase 6 scope doc (no decision here changes):** the results JSON (Delivers 7) is
> written by Phase 1.5's analysis target from the committed replies and the pinned label file only, with nothing in it
> that differs between two runs on the same inputs, so Phase 6's CI check can re-score it and fail on any difference
> (Phase 6 decision 4). Each official request's body is committed beside its reply (the Phase 1 doc's amendment
> block, item 10).
>
> **Amended 2026-12-15 (his, approving the Phase 3 IMPLEMENTATION doc, D1-D7 as recommended):** (A1, D2) Delivers 6
> and DoD 5: the scoring runs from a commit whose frozen files match `lock.json` **and** whose scoring assembly
> (`src/nightingale_coxcomb/assemble.py`, written in this phase because the tag holds no code that reads a run folder)
> matches `benchmark/lock-scoring.json`, written before the first official Batch; not from a checkout of the tag.
> (A2) The deviations log is `benchmark/deviations-eval-v1.md`, because `07` is frozen and cannot take a section.
> (A3, D1) Delivers 2: the Opus arm is sent as **two Batches of 105** in the test set file's order, the second after
> the first is collected and charged, so its worst case fits the balance with no top-up. (A4, D4) The extra Haiku runs'
> spread is defined (the deviations log, entry 3). Also recorded there: a rehearsal of the official send path on 5 TREC
> calls before any test patient (D3), the probe as a raw completion over the 53 test patients (D5), the ledger allowed to
> differ from `HEAD` by appended rows only (D6), and no cut forced by the rest-of-v1 projection (D7).
>
> **The fifth scope doc of the series** (after 1, 1.5, 2 and 2.5). Phases 4-7 follow, one at a time, then the calendar
> check. This phase's IMPLEMENTATION doc is written and approved immediately before it is built.

## What this phase is for

**The first results.** Under `eval-v1`, the three Claude arms answer the test set by Batch, one arm at a time,
cheapest first; the open base model answers it on the laptop; the frozen code scores every arm, with intervals, the
paired comparisons fixed in advance, cost and time per judgment; and the results are committed as data. Whatever they
show is published (`planning/00` §4, principle 6: the project measures; it does not argue).

**The test of a good Phase 3** (Horizon Compact's, carried over): every official reply traces to the lock and the
commit it ran under; every number in the results traces to those replies through code that was frozen before any of
them existed; no run was repeated, cut or chosen because of what an earlier one showed; and the spend stayed inside
the plan by checks made before each batch, not by reading the bill afterwards.

## What scoping found

1. **Most of the analysis would be written after the lock, so the lock would not freeze it.** `planning/07` §14
   freezes "the scorer and the interval code" at the tag, and Phase 2.5 decision 2 adds the label reader and the code
   that applies the alignment map and the exclusion list. But the Phase 1.5 doc builds only part of the scorer
   (accuracy over N, by rule type, the floor, intervals) and leaves "the rest of `planning/07` §6.3" to this phase:
   the confusion matrices, "not enough information" recall, the ruling-out recall and precision, the jointly parsed
   accuracy, the evidence-sentence figures, the paired comparisons and their wording, the smallest detectable
   difference, cost and time per judgment, and the memorization probe's match rule. **Written here, after the tag,
   none of it would be in the lock**, and every one of those figures could then be computed by code written by
   someone who had seen the replies. Horizon Compact froze its analysis code at its tag for this reason (its Phase 3.5
   decision 1). Most of these figures also have a known answer on GPT-4's saved labels (ruling-out recall 28 of 33,
   `planning/07` §6.3, and precision 28 of 42, from the outside review's reasoning and so confirmed here rather than
   assumed; evidence precision 1.000 on the 405 rows with evidence, §2.1), so they can
   be proved before any arm runs. Decision 1.

2. **The decisions results could bend must be made before the first result exists.** Horizon Compact found that its
   re-plan point would arrive after its official results (its Phase 4 finding 3), so a cut chosen then is chosen by
   someone who knows the answers. Here the $15 re-plan point falls around Phase 4 or 5 on `planning/03` §4's central
   figures (about $0.97 + $0.40 + $9.05 before the GPU lines), after arms 1-4 are scored. Two decisions are exposed:
   **which cuts from `planning/05` §5.3 the spend forces**, and **arm 5's cut-or-keep on 12/28** (`planning/05` §5.1),
   which a reader of arm 4's score could be tempted to make on that score ("the fine-tune can't close that gap").
   Decision 2.

3. **The monthly limits can stop a batch that the balance would allow.** The ledger records an **organization
   monthly limit of $20** (shared with his other projects) and the workspace's **$19 monthly limit** (`planning/03`
   §4.1, Phase 0). `planning/09` F1's table puts the Opus batch's worst case at about $13 at `max_tokens` 6,000, and
   Phase 2.5's rule may set it higher. December already holds the pilot and the earlier arms, so the Opus batch's
   worst case can exceed the month's room under either limit even when the balance covers it. *Unverified:* how the
   API treats a batch whose cost crosses a monthly limit partway; a partial batch is the failure `planning/08` M11
   exists to prevent. Decision 3.

4. **`planning/07` does not say what happens to a request that never gets a reply.** §6.2 retries transport failures
   with the identical request and does not cap the retries; §6.1's failure kinds (unparseable, missing, invalid label,
   cut off, refused) are all kinds of reply. A Batch request that errors or expires every time, or a local call that
   crashes Ollama every time, has none. Without a rule written before the tag, the count would be decided after the
   arm's other answers are known. Decision 4.

5. **`planning/05` puts a results page here; `planning/06` holds every page until Phase 6.** `planning/05`'s Phase 3
   row delivers "results JSON; a plain results page". `planning/06` §8.3: "Nothing beyond the skeleton's single page
   before" Phase 6, and §5 and §11 require every number on the site to fit a claim template with its interval and
   count, beside the limits on the methods page. A results page without the methods page would put five setups'
   scores in front of a reader with none of the caveats `planning/07` §2 requires. Decision 5.

6. **A truncated local prompt in this phase would be an instrument fault, not an answer.** Phase 2 fixes the context
   size from the largest prompt counted in the model's own tokenizer, so no official prompt should be cut. If the
   truncation check still fails on one, the setting was wrong for that arm, and re-running the call is not a re-draw
   of the arm's answer: the arm never saw the whole prompt. So a truncation failure **stops the run**; it is never
   scored. The cause is found, logged as a deviation (`planning/07` §14), and the run resumes; a context change would be
   a new protocol version, reported beside the first.

7. **The extra Haiku runs are the one part of line 2 that can be cut without touching a primary comparison.** They
   measure run-to-run noise (`planning/07` §9) and are priced inside line 2 (`planning/09` F3). Run after the three
   official arms, a budget surprise cuts them rather than an arm.

## Delivers

In run order.

1. **Before the first official batch** (decision 2): the rest of v1's spend projected from the pilot's measured costs
   and Phase 2's token counts, line by line against `planning/03` §4; any cut it forces, from `planning/05` §5.3 in
   order, decided by him and recorded; **arm 5's cut rule** confirmed as the Phase 4 scope doc writes it; the price
   file re-checked live; **the model IDs re-checked** against the Models API and the lock (`planning/04` §1.9); the
   Ollama version and the local model's digest checked against the lock.
2. **The Claude arms by Batch, one arm at a time, cheapest first** (`planning/03` §4.1): **Haiku 5.5, then Sonnet 5.5,
   then Opus 5.5**, each submitted only after the previous arm's charges are in the ledger and the runner's checks pass:
   the projection against line 2, the true worst case against the balance (fresh reading when Phase 1's rule asks),
   and **the worst case against the month's room under both monthly limits** (decision 3). Each needs his key and his
   typed yes. Results downloaded as soon as each batch ends (kept 29 days); transport failures handled by decision 4's
   rule.
3. **The base arm on the laptop** (`planning/04` §4.2): 210 calls through the exported model (or the fallback, as
   Phase 2 recorded), thinking off, temperature 0, fixed seed, the frozen context size, the truncation check on every
   call (finding 6), resumable, overnight if needed. **The run stops, rather than continuing, if Ollama's version or the
   model's digest changes mid-run** (a Windows-side update, `planning/04` §4.2); the change is logged and the run
   resumes only on the locked version.
4. **The extra Haiku runs**, as many as his Phase 2.5 decision set, after the three arms (finding 7), each a separate
   run, never merged with the first, which stays the official one (`planning/07` §9).
5. **The memorization probe** on the open base model (`planning/07` §11), after its official run: the 10 seeded SIGIR
   note halves, 50 tokens at temperature 0, the match rule frozen in the lock. Its result is published either way.
6. **The scoring, run once, from a checkout of the tag** (Phase 2.5 decision 2), by the frozen analysis (decision 1):
   for every arm, every figure in `planning/07` §6.3 and §8; the floor beside each arm; GPT-4's re-score on the final
   N; **P1 (open base vs Haiku 5.5) and P3 (Opus 5.5 vs Haiku 5.5)** with 98.3% paired intervals and the wording §7.2
   fixes (P2 waits for arm 5); the secondary comparisons at 95%, each comparison with GPT-4 carrying §2.1's caveat;
   the smallest detectable difference re-computed from the real disagreement rate beside its 4-6 point estimate; the
   extra Haiku runs' spread; the probe's result; and **the run log** of every run that started, including any that
   stopped, and why (`planning/07` §9).
7. **The results committed as data** (`planning/07` §13): the results JSON with its schema version, and the raw replies
   of every official call, so anyone can re-score them. A plain-text summary table in the phase's evidence folder for
   him to read. No page (decision 5).
8. **The record checks** (Horizon Compact's Phase 4, Delivers 10): every official reply carries the lock's hash and
   its commit; every arm has a reply or a recorded failure for each of its calls; no SIGIR patient appears in any
   development folder; and the ledger's Anthropic charges for line 2 match the sum the replies' billed usage implies.
9. **Measured cost replaces the estimates** in `planning/03` §4 line 2 (a dated patch), with the $15 re-plan point
   checked against the ledger's total.
10. **The plain-English explanation:** **paired tests**: why comparing two setups on the same judgments sees smaller
    differences than two separate intervals, why the primary comparisons get a 98.3% interval, and what "not
    distinguishable on this benchmark" does and does not mean. With a short check.

## The rules this phase must not break

- **Nothing outside `eval-v1` is official.** A run the gate refuses is not run under another label; anything outside
  the lock is exploratory and published separately (`planning/07` §14).
- **The run set is fixed before the first official batch** and never changed by what a run shows. A stop or a fault
  changes when a call runs, never which calls run; resuming fills missing request IDs and re-sends nothing that has a
  reply.
- **Content is never retried** (`planning/07` §6.2). A refusal, a cut-off or unparseable reply, a high failure rate:
  each is the arm's answer and is scored as `planning/07` §6.1 says. Only an infrastructure fault stops a run, and the
  fix is to resume.
- **No model ID changes mid-arm** (`planning/04` §1.9). A model withdrawn partway is reported as a partial arm, never
  completed on another model.
- **No paid batch without the runner's checks and his typed yes**, one arm at a time, cheapest first; the balance is
  never loaded past what the $30 allows (about $19.78; `planning/03` §4.1).
- **Every result is published, whichever way it falls**, with its interval and its count, and the GPT-4 caveat beside
  any comparison with GPT-4 (`planning/07` §2.1).
- **No test patient's reply becomes training data,** and no Claude reply becomes training data (`planning/05` §3.1).
  The official replies are committed as records only.

## Explicitly not in this phase

- **Arm 5:** the teacher, training, the export on the rented machine, its score, P2, the teacher's own test score and
  the teacher-beats-base rule. Phase 4.
- **Any page that shows these results,** the methods page, and the claim templates' wording on the site. Phase 6
  (decision 5). His public prose about the results: Phase 7.
- **Re-running anything** that has a reply, for any reason; and any prompt, setting or comparison not in the lock,
  except as published exploratory work.
- **The demo.** Phase 5, on its own track.

## Definition of done

1. **The projection, any forced cut, and arm 5's cut rule were recorded before the first official batch** (decision
   2), and the model IDs, prices, Ollama version and model digest were checked against the lock.
2. **Haiku 5.5, Sonnet 5.5 and Opus 5.5 have answered the test set under `eval-v1`,** one arm at a time, cheapest
   first, each batch after its checks and his typed yes, with every request a reply or a recorded failure by decision
   4's rule.
3. **The base arm has answered the test set** on the locked model and version, with the truncation check on every call
   and none failing (or every failure logged as a deviation, finding 6).
4. **The extra Haiku runs and the memorization probe have run,** or the extra runs were cut by decision 2's projection,
   with the reason recorded.
5. **The frozen analysis has produced every figure** in Delivers 6 from a checkout of the tag, and the results JSON and
   raw replies are committed.
6. **The record checks pass** (Delivers 8).
7. **Measured cost replaces line 2's estimate,** the $15 re-plan point is checked, and the total is under $30 by the
   ledger.
8. **`make check` and CI are green,** and the plain-English explanation of paired tests exists.

## Prerequisites

- **Phase 2.5 closed:** `eval-v1` tagged, locked and archived; the gate open to matching commits; the extra Haiku runs
  decided; `max_tokens` and effort fixed.
- **Phase 2 closed:** the test set, the alignment map, the exclusion list, the exported model (or the fallback), the
  context size.
- **The Phase 4 scope doc approved,** since it writes arm 5's cut rule (decision 2).
- **His:** the key for each batch; a fresh balance reading and a top-up when the runner asks (never past about $19.78);
  the monthly limits raised if decision 3 calls for it; the laptop left on, plugged in and awake for the base arm's
  run.

## Cost

**Line 2: central about $9.05, cap $13.00** (`planning/03` §4), re-projected by Phase 2.5 on the pilot's measured cost
per call. The extra Haiku runs are inside it. The base arm and the probe are free (electricity not counted,
`planning/07` §8). **A top-up is likely before the Opus batch**: the balance was $10.85 on 2026-12-05, and the Opus
batch's worst case alone is near or above it (`planning/09` F1).

## Known risks

- **The Opus batch needs a top-up and possibly raised limits** (finding 3, decision 3). Handled before its submission,
  never mid-batch.
- **A Batch can take up to 24 hours,** and the arms run one at a time, so the Claude arms alone may take three days of
  calendar time. Week 3 is Christmas (`planning/05` §5.1); the waits are hands-off, and the base arm can run during
  them.
- **A model is changed or withdrawn** between the tag and its batch (`planning/04` §1.9). Checked in Delivers 1;
  mid-arm, the arm is reported as partial.
- **The laptop sleeps, restarts or updates Ollama** during the base arm (`planning/04` §4.2). The run resumes; a version
  change stops it until the locked version is back.
- **The arms are not distinguishable** (`planning/04` §1.1, `planning/07` §7.2). That is a result, worded as §7.2 fixes
  it, never as "the same".
- **The free model is far behind.** That ships (`planning/00` §4, principle 6); the floor and the share of the distance
  closed give it its honest reading (`planning/06` §5).

## Decisions for him

Recommendations are Claude's; each decision is his. All five decided 2026-12-06 (his), as recommended; each keeps its
original framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his): (a), in Phase 1.5.** The Phase 1.5 doc amended. *Was:* **Where the rest of the
   analysis code is built** (finding 1). This amends the approved Phase 1.5 doc.
   - (a) **Recommended: in Phase 1.5,** before the tag. Phase 1.5 builds the whole analysis `planning/07` §6.3, §7.2,
     §8 and §11 describe, proved on GPT-4's saved labels wherever a known answer exists (28 of 33 ruling-out recall;
     28 of 42 precision, which the build confirms rather than assumes; evidence precision 1.000 on 405 rows) and on constructed arms elsewhere (the paired comparisons,
     the jointly parsed accuracy, cost per judgment, the probe's match rule). It stays $0 and offline, and the lock
     then freezes all of it. Phase 1.5 grows by about the scorer's size again; Phase 3 shrinks to running and checking.
     The Phase 1.5 doc gets a dated amendment, and its "not in this phase" line moves.
   - (b) In Phase 2.5, before the lock. The same freezing, but Phase 2.5 already holds the pilot, the review and the
     tag, and the review would then read analysis code written days before it.
   - (c) Here, after the tag. *Not recommended:* the code that computes most of the published figures would be written
     outside the lock.
2. **DECIDED 2026-12-06 (his): (a), yes.** Arm 5's rule is the Phase 4 scope doc's to write. *Was:* **Making the
   decisions results could bend before any result exists** (finding 2).
   - (a) **Recommended: yes.** Before the first official batch, the rest of v1's spend is projected from the pilot and
     the counts, and **any cut it forces from `planning/05` §5.3 is decided then**, in order; and **arm 5's 12/28
     cut-or-keep becomes a rule on schedule and cost, written in the Phase 4 scope doc**, never a judgment on arm 4's
     score. After the first result, a cut is made only if a later line actually overruns, and the methods page says
     when each cut was decided. Horizon Compact projected its rest-of-v1 spend from its pilot for the same reason
     (its Phase 4 decision 2).
   - (b) As planned: the $15 re-plan point and the 12/28 decision are taken when they arrive, after results are seen,
     and the methods page says so.
3. **DECIDED 2026-12-06 (his): (a), a third check; he raises a month's limit if a batch needs it.** `planning/03`
   §4.1 patched. *Was:* **The monthly limits and the Opus batch** (finding 3).
   - (a) **Recommended:** the runner adds **a third check**: each batch's worst case against the month's room under the
     workspace's $19 limit (from the ledger's Anthropic charges this month) and under the organization's $20 limit (from
     his Console reading, which takes in his other projects). **If a batch does not fit, he raises the limit for that
     month** by what the batch needs, before submitting it. The $30 stays a hard stop through the balance ceiling
     (about $19.78, `planning/03` §4.1), which the monthly limits only back up. A dated patch to `planning/03` §4.1.
   - (b) Hold the batch until the month changes, so January's room covers it. No limit changes, but the Opus arm moves
     past 2027-01-01, and the calendar has no slack (`planning/05` §5.1).
4. **DECIDED 2026-12-06 (his): (a), at most 3 retries, then "no reply".** `planning/07` §6.1, §6.2 and §6.3 patched
   the same day, before any lock. *Was:* **A request that never gets a reply** (finding 4).
   - (a) **Recommended:** a transport failure is retried with the identical request **up to 3 times** (Batch
     resubmissions, or local attempts after restarting Ollama); after that, the call counts as **wrong for every
     criterion in it, as its own kind, "no reply"**, reported beside the other kinds. The cap and the kind are fixed
     before any official run, so neither is chosen after seeing how the arm did.
   - (b) Retry without a cap until it succeeds, as §6.2 reads. Simple, but an arm could stall indefinitely, and the
     decision to stop would then be made with its other answers in view.
5. **DECIDED 2026-12-06 (his): (a), data only; the page in Phase 6.** `planning/05` §5's Phase 3 row patched. *Was:*
   **Where the results are shown in this phase** (finding 5).
   - (a) **Recommended: committed as data only:** the results JSON, the raw replies, and a plain summary table in the
     phase's evidence folder. **No results page until Phase 6**, when the methods page, the claim templates and his
     words exist beside it (`planning/06` §5, §8.3, §11). The data is public in the repo from this phase, as `planning/07`
     §13 requires.
   - (b) A plain results page now, as `planning/05`'s row has it, `noindex`, with the caveats written for it early.

## Left for the IMPLEMENTATION doc

The run order's commands and their checks; the batch IDs and how each batch's results are fetched and stored; the
third spend check's arithmetic and where the month's figures come from; the retry cap's mechanics (decision 4); the
base arm's run schedule and how a version change is detected; the probe's run; the results JSON's schema version and
the summary table; the record checks' code; the order of his commits.
