# Phase 2.5 — The Pilot and the Tag (v0.2.5)

> **Scope doc.** Written 2026-12-06, the day Phase 2 split (`docs/phases/phase-2-test-set-and-local-model.md`,
> decision 1), from that doc's Part B and its decisions 4-6; `planning/03` §4, §4.1, §4.2, §5 and §6; `planning/05`
> §2, §3.1 and §5; `planning/07` (all of it: this phase fills and freezes it); `planning/08` §6; `planning/09` F1-F3;
> the Phase 1 and 1.5 scope docs; and Horizon Compact's Phase 3.5 scope doc, its `protocol/gate.py` and its tag record,
> read 2026-12-06.
> **APPROVED 2026-12-06 (his)**, with decisions 2 and 3 taken as recommended and decision 1 as he amended it: **no
> `low` effort.** Three more were made on the Phase 2 doc before the split (2026-12-06, his): **the pilot's effort
> levels** (that doc's decision 4, amended the same day: `medium` and `high`, never `low` unless he chooses it), **a
> small outside review before the lock** (decision 5), and **Horizon Compact's three ways of making the tag
> checkable** (decision 6). They are built here and not re-opened. The planning patches were applied the same day
> (`planning/03` §4.2 and §5, `planning/05` §3.1, `planning/07` §5 and §14).
>
> **Amended 2026-12-06, after the Phase 3 scope doc (no decision here changes):** "the scorer and the interval code"
> in the lock now means **the whole analysis**, which Phase 1.5 builds before the lock (Phase 3 decision 1), including
> the results JSON's writer and the memorization probe's match rule; the locked `07` carries the "no reply" kind and
> the 3-retry cap (Phase 3 decision 4). The review (Delivers 5) reads the analysis's outline along with `07`.
>
> **Amended 2026-12-06, after the Phase 4 scope doc (no decision here changes):** **the lock's format and the gate
> accept a dated, hashed arm-5 addendum**, which Phase 4 writes before the teacher's first call and completes with the
> exported model's digest before arm 5 is scored (`planning/07` §10.1, patched the same day). The teacher's test run
> and arm 5's run are official only against the lock and the addendum together. The locked `07` carries the Phase 4
> patches to §3 and §10.
>
> **Amended 2026-12-06, after the Phase 7 scope doc (no decision here changes):** the review script (Delivers 5) takes
> **its brief, its input files and its cap as parameters**, with the test call, the split reasoning budget, the
> printed worst case, the typed yes and the refusal to save an empty reply built in, so Phase 7's pre-launch review
> reuses it unchanged with the rest of line 7 (Phase 7 decision 3).
>
> **Amended 2026-12-10 (his, IMPLEMENTATION doc D1-D6, all as recommended; its §3):** **(A1, D1)** the pilot's fixed
> call is the TREC call with the most criteria **at or below the test set's largest (29)**, ties to the lowest request
> ID, `trec-202111__NCT00625846__exc`, not the 141-criterion call finding 3 and decision 3 (a) name, which would be cut
> off on every arm. **(A2, D2)** decision 1's projection scales to the test set: input counted exactly, thinking per
> call, visible output per criterion (pooled) × the test set's 1,094 criteria, × 1.5; the unscaled figure is printed
> beside it. **(A3, D3)** Delivers 2: **six Batches, one per arm and level**, not one per arm, in the fixed order, each
> after the previous one's charge is in the ledger, enforced in code. **(A4, D4)** decision 3's `max_tokens`: 1.5 ×
> max(the largest thinking at the chosen level + the largest visible reply to the 29-criterion call, the largest total
> output), up to the next 500, not a per-criterion maximum × 29. **(A5, D5)** the extra Haiku runs by a rule: four if
> line 2's projection with them stays at or under $13.00, else one, else none; his confirmation recorded. **(A6)**
> finding 5 is closed (the usage object reports `thinking_tokens`); the frozen set adds `score.py`, `fetch.py` and the
> inputs manifest. The reviewer (D6) is `google/gemini-4-carbon`.
>
> **Phase 2.5 is the second half of `planning/05`'s Phase 2.** Its IMPLEMENTATION doc is written and approved
> immediately before it is built.

## What this phase is for

**The benchmark's one-way door, walked through on purpose.** The pilot measures what the Claude arms' settings must
be, on TREC 2021 patients only; `planning/07` is filled in from it and from Phase 2's measurements, reviewed by a
reader who did not write it, read by him, locked, and tagged `eval-v1`. From then on the runner accepts an official
run only when the frozen files match the lock, and anything changed later is logged as a deviation or published as
exploratory (`planning/07` §14).

**Nothing on the test set has been seen by any arm when this phase ends,** and the record proves it to a stranger: the
raw-reply folders hold no SIGIR patient, the ledger holds no official charge, and an outside archive holds the
locked commit with its date.

**The test of a good Phase 2.5** (Horizon Compact's Phase 3.5 test, carried over): a reader who has never met him can
check, from public evidence alone, that `eval-v1` existed in this exact form before any official run, and that every
setting in it came from a recorded run on TREC patients by a rule written before that run.

## What scoping found

1. **`planning/07` §14 is stricter about run code than Horizon Compact turned out to be, and it would bite in Phase
   3.** §14 says "official runs run from a checkout of the tag", citing Horizon Compact's 2026-10-09 patch. What that
   patch actually said (its `planning/05` §3.1, read 2026-12-06) is that **the official analysis** runs from a checkout
   of the tag, while **run code may be fixed after the tag, each fix logged with its effect**; its gate checked the
   lock file and the hashes of the frozen files, not which commit was checked out (`protocol/gate.py`, read
   2026-12-06). Read literally, our §14 means a bug in Batch polling or in resuming a run, found during Phase 3's
   official runs, needs a new tag. A fix to code that cannot choose an answer (calling a model, retrying a transport
   failure, storing a reply) does not threaten the result, because the raw replies are kept and the instrument that
   reads them is frozen. Decision 2.

2. **`planning/07` §14's list of frozen code leaves out the code that decides which judgments are scored.** It names
   the request builder, the parser, the scorer and the interval code. The label reader (Phase 1.5) and the code that
   applies the alignment map and the exclusion list decide which rows are counted and what each is compared with, as
   much as the scorer does. Horizon Compact found the same gap on 2026-10-09 and added its loader to the frozen set.
   Decision 2.

3. **The pilot cannot run anything as large as the largest test call, so `max_tokens` needs a rule written in
   advance.** The largest test call shows 29 criteria (`planning/03` §2.1), and the visible reply grows with the
   criteria (`planning/04` §1.5); TREC calls average 7.1 (`planning/03` §2.2). Phase 2 records the test set's largest
   criterion count (its finding 9) without sending any test prompt to a model. `planning/03` §5's "including the
   largest prompt in the sample" was written about prompt size; for `max_tokens` the number of criteria matters more.
   Decision 3.

4. **The choice between the two levels needs a rule written before the pilot.** The Phase 2 doc's decision 4 fixed
   the two levels to try (as amended, `medium` and `high`); it did not say what result would decide between them.
   Choosing after seeing the pilot's numbers is a small forking path, on cost rather than accuracy (TREC has no
   criterion-level labels, Phase 2 finding 2), but a rule written first costs nothing. Decision 1.

5. **The thinking share may have to be computed rather than read.** The pilot measures "how much of the output is
   thinking" (`planning/03` §5). If the billed usage does not separate thinking from the visible reply (Phase 1 saves
   the whole usage object, so this is known before the pilot), the visible reply's tokens are counted with the free
   counting endpoint and subtracted from the billed output. Stated so the method is fixed before the numbers exist.

6. **The pilot's cost per call overstates the official runs' a little, which is the safe direction.** TREC calls
   average 7.1 criteria and 5,055 characters (`planning/03` §2.2); test calls average about 5.2 criteria and 4,436
   characters (§2.1). A projection of line 2 from the pilot's cost per call therefore runs high, not low. The
   re-projection says so, and also gives the figure scaled by criteria.

7. **Arm 5's training settings are written after the tag, and that is by design.** `planning/07` §10 items 1 and 3
   write the teacher's sample and the training settings into the settings file "before any teacher call" and "before
   training", in Phase 4. The lock covers `07`'s rules for arm 5, not values that cannot exist yet. **Phase 4 writes
   them as a dated, hashed addendum before it trains,** never as a change to `eval-v1`. Stated now so Phase 4 does not
   look like a deviation when it happens.

## Delivers

In build order.

1. **Live prices re-checked** on Anthropic's pricing page before the pilot (`planning/03` §6 check 1), and the price
   file updated if anything moved since 2026-12-06.
2. **The pilot** (`planning/03` §5, `planning/09` F2): NIH's prompt on TREC 2021 calls, by Batch, one batch per arm,
   **cheapest arm first** (Haiku, Sonnet, Opus), each submitted after the previous arm's charges are in the ledger.
   **5 calls per arm at `medium` and 5 at `high`** (Phase 2 doc, decision 4 as amended), chosen as decision 3 sets, `max_tokens`
   7,500, 30 calls in all. Its worst case is about $1.19 against line 1's $1.25. It records billed input and output,
   the thinking share (finding 5), cut-off and parse rates, and seconds per batch. Its replies are committed and
   published with the methods (`planning/03` §5).
3. **The settings, by rules written before the pilot:**
   - **effort**, one level for all three Claude arms, by decision 1's rule;
   - **`max_tokens`**, by decision 3's rule, for the test set's largest call;
   - **line 2 re-projected** on the pilot's measured cost per call (finding 6), as the runner's check computes it
     (`planning/03` §4.1: cost per call, times calls, times 1.5), against $13.00;
   - **his decision on the extra Haiku runs** (one extra, or four for five in all; `planning/07` §9), priced inside
     line 2 at the chosen effort (`planning/09` F3).
4. **`planning/07` filled:** every `TBD-PILOT` and `TBD-BAKEOFF` value, each with the run it came from; the model IDs as
   Phase 2 finding 10 sets, with the Models API's record of each read on tag day; the local model's export digest,
   quantization and context size; the settings file (every seed, including the memorization probe's, `planning/07`
   §11; the noise runs); the alignment map, the exclusion list and the final N from Phase 2.
5. **The review before the lock** (Phase 2 doc, decision 5): another vendor's model, through OpenRouter, given the
   filled `07`, the settings file and the pilot's summary, and asked what would let a result be bent or a claim
   overstated. **A test call first, the reasoning budget split from the answer, the worst case printed before it
   sends, capped at $0.25 from line 7** (`planning/08` §6). The brief, the raw reply and a resolution for each finding
   are committed, as `planning/08a` and `08b` were. Every finding is fixed or answered in writing before the lock.
6. **His read of the filled `07`** (Horizon Compact's tag day began this way), recorded with the time.
7. **The lock** (`planning/07` §14, as decision 2 sets): a committed file holding the SHA-256 of `07`, the prompt
   file, the frozen test set, the alignment map, the exclusion list, the settings file, and the frozen code. Written
   by a command that runs dry first and refuses to overwrite a lock that exists.
8. **The tag, made checkable** (Phase 2 doc, decision 6): **`eval-v1` tagged by him** on the lock's commit
   (`.claude/settings.json` denies Claude `git tag`), after CI is green on it; **a tag protection rule** so `eval-*`
   tags cannot be moved or deleted; **a copy of the repository at that commit in Software Heritage's public archive**;
   **a GitHub release** pointing at the tag. Every value read back from git, GitHub's API and Software Heritage's API
   into a **tag record**, as Horizon Compact's. **No model is called on tag day.**
9. **The official gate opened by the lock, as decision 2 sets:** the runner accepts an official run only when the lock
   exists and every frozen file matches it, and records the commit and the lock's hash on every reply; the official
   scoring runs only from a checkout of the tag. Everything else is refused with its reason. Shown by tests and by one
   dry run that sends nothing.
10. **The plain-English explanation:** **why the settings are frozen before the test**: forking paths, and what a
    lock, a protection rule and an outside archive each prove that a tag alone does not. With a short check.

## The rules this phase must not break

- **No arm sees a test patient.** The pilot runs TREC 2021 only; the runner's guards from Phase 1 still refuse every
  SIGIR patient outside an official run, and no official run happens in this phase.
- **Every setting comes from a rule written before the run that informs it** (decisions 1 and 3), and from a recorded
  run on TREC patients.
- **No paid call without both checks and his typed yes**: the pilot (line 1) and the review (line 7) are the phase's
  only spending.
- **The tag is his,** after his read of the filled `07`, on a commit with CI green.
- **No model is called on tag day.**
- **A lock is never overwritten.** A change after the tag is a logged deviation or exploratory work (`planning/07`
  §14), never a quiet edit.

## Explicitly not in this phase

- **The official runs**, the extra Haiku runs themselves, the memorization probe, scoring any arm. Phase 3.
- **Arm 5's teacher sample and training settings.** Phase 4, as a dated addendum before training (finding 7).
- **Anything built in Phase 2:** the test set, the alignment map, the export, the bake-off, the context size.
- **A pre-registration service** (Horizon Compact's decision 2 option (b)): an account and forms outside the key
  check's reach, for evidence the archive already gives.
- **The demo and the site.** Phases 5 and 6.

## Definition of done

1. **Prices re-checked, and the pilot ran:** 30 calls on TREC 2021 only, cheapest arm first, inside line 1, its
   charges in the ledger and its replies committed.
2. **The settings fixed by their rules:** effort by decision 1, `max_tokens` by decision 3, line 2 re-projected, and his
   decision on the extra Haiku runs recorded and priced inside line 2.
3. **Every `TBD` in `planning/07` is filled** with the run it came from, and the settings file is complete.
4. **The review ran inside its cap,** after a test call, with its brief, raw reply and resolutions committed and every
   finding fixed or answered before the lock.
5. **His read is recorded; the lock is written** (its dry run identical); **`eval-v1` exists on the lock's commit**, made
   by him with CI green; the tag protection rule, the Software Heritage copy and the release exist; every value is in
   the tag record.
6. **The gate works both ways:** an official run is refused when a frozen file differs or the lock is missing, and a
   dry run from a matching commit is accepted and sends nothing; official scoring is refused outside a checkout of the
   tag. Shown by tests and by the dry run.
7. **No arm has seen a test patient:** no SIGIR patient ID in any raw-reply folder, and no line 2 charge in the ledger.
8. **`make check` and CI green,** and the plain-English explanation of why the settings are frozen exists.

## Prerequisites

- **Phase 2 closed:** the test set built, aligned and hashed; the counts, including the largest criterion count; the
  local model chosen, exported (or the fallback taken) and its context size fixed.
- **Phases 1 and 1.5 closed:** the runner with Batch and the spend checks; the scorer and interval code that the lock
  freezes.
- **His:** the key for the pilot; his OpenRouter balance for the review (line 7 is counted in the ledger either way);
  his read of `07`; his decisions (the extra Haiku runs); the tag, its protection rule and the release on GitHub.

## Cost

**At most about $1.44:** the pilot's worst case, about $1.19, from line 1 (central about $0.40), and the review, at most
$0.25, from line 7. Software Heritage, GitHub's protection rules and releases are free.

## Known risks

- **The pilot shows heavy thinking.** Then decision 1's rule keeps `medium` rather than `high`, and if even `medium`
  does not fit, the levers in `planning/03` §4.2 go to him, in order, before the tag, never after. `low` is not one of
  them unless he chooses it.
- **The review comes back empty or cut off,** as `planning/08`'s did (2026-12-02, $0.97 for an empty reply). The test
  call and the split reasoning budget exist for this; a failed review is retried once inside the cap, or replaced by
  his and Claude's read, recorded as such.
- **The review finds a real flaw.** Then the flaw is fixed before the lock, which is the cheapest moment there will
  ever be. It may move the tag by a day.
- **Software Heritage's save takes time.** The request is queued; the tag record notes when it was asked for and when
  the archive confirmed it.
- **A model changes between the tag and Phase 3** (`planning/04` §1.9). The tag records each ID and its Models API
  record; Phase 3 checks them again before the first official batch, and a change is a logged deviation.
- **Calendar.** This phase shares week 2 with Phase 2 and the 12/17 re-plan. The pilot needs only Phase 1, so it can
  run during Phase 2's waits if the calendar check says so; the lock waits for both.

## Decisions for him

Recommendations are Claude's; each decision is his. All three decided 2026-12-06 (his); each keeps its original
framing under *Was:* as the record.

1. **DECIDED 2026-12-06 (his), as amended: no `low`.** His words: "we'll probably stay at medium or high for most
   stuff, I've heard bad things about low tbh so I'm not sure we should use it." **The rule, written before the
   pilot:** each level is tested on two things: no more than one of its 15 pilot replies (5 per arm) is cut off at
   7,500 tokens, and line 2's projection (the pilot's cost per call, times calls, times 1.5, all three arms, as
   `planning/03` §4.1 computes it) is at or under $13.00. **The official level is `high` if `high` passes both, else
   `medium` if `medium` passes both.** If neither passes, the levers in `planning/03` §4.2 go to him before the tag;
   `low` is used only if he chooses it. The extra Haiku runs are priced after the level is chosen, in the room left.
   *Was:* **When the official effort drops from `medium` to `low`** (finding 4). Written before the pilot runs.
   - (a) *Was recommended:* `medium`, unless more than one of its 15 replies is cut off or line 2's projection is over
     $13.00; then `low`, if `low` passes the same two tests; if neither passes, the levers go to him.
   - (b) No rule: he chooses the level after seeing the pilot. Simpler, but the choice is made with the costs in view.
2. **DECIDED 2026-12-06 (his): (a), Horizon Compact's practice.** `planning/07` §14 and `planning/05` §3.1 patched.
   *Was:* **What the lock freezes, and where official runs may run from** (findings 1 and 2).
   - (a) **Recommended: Horizon Compact's practice.** **Frozen:** `07`, the prompt file, the test set, the alignment
     map, the exclusion list, the settings file, and **the instrument**: the request builder, the parser, the label
     reader, the code that applies the alignment map and the exclusion list, the scorer and the interval code. **An
     official run is accepted from any commit whose frozen files match the lock,** and every reply records its commit
     and the lock's hash. **A fix to run code** (calling a model, Batch polling, retrying a transport failure, storing
     a reply) after the tag is allowed, and logged in `07`'s deviations with its effect on the runs; it cannot choose an
     answer, because the replies are kept raw and read by frozen code. **The official scoring runs only from a checkout
     of the tag.** Dated patches to `planning/07` §14 and `planning/05` §3.1.
   - (b) `07` §14 as written: official runs only from a checkout of the tag, so any run-code fix found during Phase 3
     needs a new tag and a deviation entry.
3. **DECIDED 2026-12-06 (his): (a).** `planning/03` §5 and `planning/07` §5 patched. *Was:* **Which TREC calls the
   pilot runs, and how `max_tokens` is set** (finding 3).
   - (a) **Recommended:** at each level, **the TREC 2021 call with the most criteria, plus 4 chosen by seed**, the same
     5 calls at both levels so the levels compare like for like. **`max_tokens` for the official runs:** the pilot's
     largest thinking at the chosen level, plus its largest visible tokens per criterion times the test set's largest
     criterion count (Phase 2 finding 9), plus 50% headroom, rounded up to the next 500. The pilot's replies that hit
     7,500 count toward decision 1, not toward this rule. A dated patch to `planning/03` §5 makes "the largest
     prompt" mean the most criteria.
   - (b) As `planning/03` §5 reads: the largest prompt by size, and `max_tokens` from the pilot's largest reply plus
     headroom, as `planning/07` §5 reads. Simpler, but it sizes the cap on TREC calls with far fewer criteria than the
     test set's largest, and a cut-off counts as wrong for every criterion in that call (`planning/07` §6.1).

## Left for the IMPLEMENTATION doc

The pilot's seed and its 30 calls; how the thinking share is computed if the usage does not report it (finding 5); the
settings file's format; the reviewer model, its live price, its test call and its reasoning budget; the brief; the
lock file's format, the command that writes it, and what the runner checks; the tag protection rule's settings, the
Software Heritage request, and the release, each checked live; the tag record's fields; the order of his commits.
