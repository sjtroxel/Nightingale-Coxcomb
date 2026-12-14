# Phase 2.5 — The Pilot and the Tag (v0.2.5): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-10, immediately before the build, from the
> approved scope doc `phase-2.5-pilot-and-tag.md` (its findings 1-7, Delivers 1-10, decisions 1-3, its four amendment
> blocks and its "Left for the IMPLEMENTATION doc" list); `planning/03` §2.1, §3.1, §4, §4.1, §4.2 and §5;
> `planning/07` (all of it); `planning/08` §6 and `08a`; the Phase 3 scope doc (what it expects from this phase); the
> Phase 2 IMPLEMENTATION doc §10.4, §11 and §13a; the code this phase builds on (`run/cli.py`, `run/spend.py`,
> `run/gate.py`, `run/records.py`, `run/prices.py`, `run/count_tokens.py`, `instrument/request_body.py`, `score.py`,
> `ledger.py`); `docs/spend-ledger.csv`; and Horizon Compact's Phase 3.5 IMPLEMENTATION doc §5-§7 and §11-§13, its
> `protocol/gate.py`, `protocol/sets.py`, `prereg.lock` and `tag-record.md`, all read the same morning. Every outside
> fact below was checked live that day unless it says otherwise (§2). **APPROVED 2026-12-10 ~7:35 AM (his), D1-D6 all as
> recommended (§15); the amendments of §3 applied the same morning (step 0).** Each
> step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.

## 1. What this phase delivers

**The Claude arms' settings measured on TREC 2021 patients by rules written before the measurement, `planning/07`
filled, reviewed by an outside model, read by him, hashed into a lock, and tagged `eval-v1`, checkable from outside,
with the runner's official gate verifying the lock.** In detail:

- the Sonnet and Opus prices added to the price file, read live (§2);
- **the pilot:** 30 calls (5 TREC calls × 2 effort levels × 3 arms), by Batch, cheapest first, each batch checked by
  its true worst case against line 1's room (§5);
- **the settings fixed by their rules**, which are code committed before the first pilot batch: the effort level,
  `max_tokens`, line 2 re-projected, the extra Haiku runs (§6);
- **the official settings file**, `benchmark/settings/eval-v1.toml`, and every `TBD` in `planning/07` filled (§6.5,
  §7);
- **the review** by another vendor's model through OpenRouter, after a test call, inside $0.25, with a script Phase 7
  reuses (§8);
- **the lock** (`benchmark/lock.json`), written by a command that runs dry first and never overwrites, and `make
  lock-check` in `make check` (§9);
- **the gate**, verifying the lock, with an official dry run that sends nothing, and the guard that official scoring
  runs only from a checkout of the tag (§10);
- **tag day:** his read, the lock commit, CI green, the tag protection rule, `eval-v1`, the Software Heritage copy, the
  release, the dry runs against the tag, and the tag record (§11);
- the plain-English explanation of why settings are frozen before the test (§12).

**Cost: at most about $1.48**, line 1's room for the pilot ($1.23, enforced per batch, §5.3) and the review's $0.25
(line 7). Central about $0.50. **No arm sees a test patient.** The official dry run builds the test calls in memory
and sends nothing.

## 2. Facts checked live 2026-12-10

| Thing | Found | Checked against |
|---|---|---|
| **Batch prices, per million tokens** | **Haiku 5.5 $0.05 in / $0.25 out** (prompts up to 100,000 tokens); **Sonnet 5.5 $1 / $5; Opus 5.5 $2 / $10**. Unchanged from `planning/03` §3 and `benchmark/prices.toml` (read 2026-12-07) | Anthropic's pricing page, `platform.claude.com/docs/en/about-claude/pricing` |
| Standard prices | Haiku $0.10 / $0.50; Sonnet $2 / $10; Opus $4 / $20 | the same page |
| Prompt-length tiers | **Haiku 5.5 only** (over 100,000 tokens: $0.25 / $1.25 by Batch). The page: Claude 4.6 and later, except Haiku 5.5, "include the full 1M token context window at standard pricing" | the same page |
| **The thinking share is reported** | Every saved Claude reply's `usage` carries **`output_tokens_details.thinking_tokens`**, and `output_tokens` includes it: the skeleton's standard reply billed 1,703 output tokens of which 906 thinking; its Batch reply 210 and 0. The thinking text itself comes back empty (a signature only) | `benchmark/runs/dev/skeleton-*/` reply records, 2026-12-07 |
| What a Claude request sends | `model`, `max_tokens`, `system`, one user message, `output_config.effort`, nothing else; API version `2026-10-21`, SDK 2.17.0 | `instrument/request_body.py`; the skeleton's provenance |
| **The ledger** | charges: line 0 $0.97 (OpenRouter), line 1 $0.02 (the skeleton). **Line 1's room $1.23; line 7's room $1.25.** Last balance reading $10.85 (2026-12-07), $0.02 charged since, **computed balance $10.83**; workspace room $18.98; organization room $19.94 (reading of 2026-12-07) | `docs/spend-ledger.csv`; `ledger.CAPS` |
| **The TREC 2021 pool** | 30,874 calls: 1,278 with no criteria, 762 with more than 29, **28,834 with 1 to 29**; over those, 4,995 characters a call on average (median 4,728, 99th percentile 8,630, largest 15,225) and 6.51 criteria (median 5). **74 calls have exactly 29**; the lowest request ID among them is `trec-202111__NCT00625846__exc`, the bake-off's fixed call. The call with the most criteria overall is `trec-202134__NCT04141696__inc`, **141** | `all_trec_calls()`, run in the scratchpad (counts only; nothing drawn, §5.1) |
| The two candidate fixed calls, counted | `trec-202134__NCT04141696__inc` **6,455** input tokens; `trec-202111__NCT00625846__exc` **3,656**; the same on all three models | `docs/phases/evidence/phase-2/token-counts.json` (2026-12-09) |
| The test set | 210 calls, **1,094 criteria shown** (5.21 a call), largest 29; **305,851 input tokens per Claude arm** | `benchmark/testset/testset-v1.toml`; `token-counts.json` |
| **OpenRouter candidates** (per million, in / out) | **`google/gemini-4-carbon` $4 / $20** (`08`'s reviewer); `google/gemini-4-neon` $3 / $15; `openai/gpt-6.2-sol` $2 / $10; `x-ai/grok-4.7` $2 / $6. All list `reasoning` among their parameters | `GET openrouter.ai/api/v1/models` (public, no key) |
| **Splitting the reasoning budget on OpenRouter** | `reasoning.max_tokens` caps the reasoning directly on **Gemini thinking models** and some Qwen models; on OpenAI and Grok models only `reasoning.effort` is honored and a `max_tokens` value is mapped to an effort. Reasoning tokens count as output | OpenRouter's reasoning-tokens guide, through Context7 (`/websites/openrouter_ai`) |
| GitHub tag rulesets; Software Heritage's save endpoint | **Not checked today.** Last used 2026-10-13 by Horizon Compact (its `tag-record.md`: a `tag` ruleset with restrict updates, restrict deletions and block force pushes, no bypass; one POST to `archive.softwareheritage.org/api/1/origin/save/git/url/<repo>/`, visited in seconds). Re-read on tag day (§11), because a check now would send this repository's address to an outside service for no gain | Horizon Compact's record |

## 3. What writing this doc found, and the amendments

1. **"The TREC call with the most criteria" is a 141-criterion call, and it would spend the pilot's one allowed
   cut-off at every level.** At 7,500 tokens, 141 criteria leave about 53 tokens a criterion before any thinking;
   `planning/03` §2.1 estimated about 67 visible tokens a criterion and allowed up to twice that. It would be cut off
   on every arm at both levels, so decision 1's test ("no more than one of its 15 replies cut off") would be decided
   by a call five times larger than anything in the test set, and it would say nothing about a 29-criterion reply,
   which is what `max_tokens` must hold. The bake-off met the same problem and took the TREC call with the most
   criteria **at or below 29** (Phase 2 §9's dated patch, his). **D1.**
2. **Scope finding 5 is closed: the thinking share is read, not computed.** The usage object reports
   `thinking_tokens` (§2). The visible reply is `output_tokens` less `thinking_tokens`. No counting call is needed.
3. **"One batch per arm" cannot hold two effort levels in one run as the runner is built.** A run pins one settings
   block (`run.json`: model, effort, `max_tokens`), and a request ID is a call, so the same call at two levels would
   collide in one run folder. Six runs, one per arm and level, each its own Batch, keep every record as it is. **D3.**
4. **Decision 3's `max_tokens` rule, read literally, is the rule Phase 2 had to revise.** "Its largest visible
   tokens per criterion times 29" takes a maximum of a ratio, and on a 1-criterion call the reply's fixed parts (the
   braces, the keys, a sentence of framing) divide by 1. The bake-off's version of the same rule gave 581 tokens a
   criterion on a 1-criterion call, over 25,000 tokens in all, and was replaced (Phase 2 D6, revised 2026-12-09, his).
   With D1's fixed call, the pilot replies to a 29-criterion call directly, so no ratio is needed. **D4.**
5. **The effort rule's projection runs about twice high, enough to decide the level by itself.** Decision 1 projects
   line 2 from "the pilot's cost per call, times calls, times 1.5". The pilot's calls show about 11 criteria each on
   average (the 29-criterion call and four drawn from a pool averaging 6.5); the test set's show 5.21. Visible output
   grows with criteria, so the unscaled projection overstates output by roughly 2×, on top of the 1.5 margin. Scope
   finding 6 called this the safe direction, and for the budget it is; but the same figure decides between `high`
   and `medium`, so it can push the official level to `medium` when `high` fits. Line 2's input is already counted
   exactly (305,851 tokens an arm), so only output needs projecting. **D2.**
6. **The pilot's worst case, on real counts: about $1.21, against line 1's room of $1.23.** The scope doc's $1.19
   assumed estimated inputs. With the 29-criterion call at 3,656 tokens and four calls of the pool's average size, the
   six batches' worst cases sum to about **$1.21** (Opus $0.795, Sonnet $0.398, Haiku $0.020, each request's input
   counted, × 1.05, + 100, plus 7,500 output tokens). An unlucky draw of four of the pool's largest calls would make it
   **$1.30**. **This cannot overrun line 1:** each batch's worst case is checked against the room left after the
   previous batch's real charge (§5.3), and the real charges will sit far below their worst cases unless every reply
   runs to 7,500. The one consequence: if the earlier batches did run near their caps, the last batch (Opus at `high`)
   is refused, and that refusal is itself the finding that the model thinks heavily, which goes to him with
   `planning/03` §4.2's levers before anything else is sent.
7. **The runner's line check is not the one `planning/03` §4.1 gives the pilot.** `spend.authorize` checks an
   *expected* cost (4,000 output tokens assumed a reply) against line 1's room. §4.1: "The pilot has nothing to project
   from, so it is checked by its true worst case." Built here (§5.3).
8. **A Batch's turnaround is not recorded.** `batch-<n>.collected.json` holds when it was collected, not when the Batch
   ended; the scope doc's "seconds per batch" needs the Batch object's `created_at` and `ended_at`, read at collect and
   added as optional fields, so Phase 1's records still load (§5.2).
9. **`max_tokens` decides whether Phase 3 can send the Opus arm in one Batch.** The Opus batch's true worst case is
   about $0.68 of input plus $0.0021 per token of `max_tokens` (210 calls at $10 a million): **$13.28 at 6,000; $16.43
   at 7,500; $17.48 at 8,000; $19.58 at 9,000; $21.68 at 10,000.** The balance is never topped past about $19.78, and
   the workspace allows $19 in 31 days less December's other charges. So at roughly 6,500 to 7,000 or more (depending on what the Sonnet arm costs), the Opus batch will
   not fit in December's room after the pilot and the first two arms, and above about 9,000 it fits under no balance
   this project may hold. Splitting Opus into two Batches of 105 calls halves each one's worst case and keeps the
   rule's purpose (no Batch runs out of money partway). **That choice is Phase 3's** (its decision 3); this phase
   records the figure beside the chosen `max_tokens` so it is made with the number in view.
10. **The frozen code is wider than `instrument/`.** `score.py` wires the label file, the exclusion list and the
    instrument into results, and `fetch.py` is how `instrument/labels.py` checks the label file against the manifest:
    either one, changed, could change which judgments are scored or against what. Horizon Compact froze its loader
    for the same reason. Both join the frozen set, with the inputs manifest (§9.1; smaller choice 5).
11. **The price file holds Haiku only.** Sonnet and Opus are added from today's read. Neither has a prompt-length tier,
    and the file's schema requires a `max_prompt_tokens`; it is set to 1,000,000 (the context window the page names),
    with a comment saying no lower tier exists.
12. **Ollama's version is part of what the lock records**, and the Windows app updated itself once already (0.40.17
    to 0.40.21, between 12/07 and 12/09). Its automatic update is turned off before the tag (his step, §11), not
    before Phase 3 as Phase 2 §10.4 had it, so the version the lock records is the one Phase 3 runs.

**The amendments, applied at step 0 once he decides** (a dated block on the scope doc; dated patches to the planning
docs named):
- **(A1, D1)** the pilot's fixed call is the TREC call with the most criteria at or below the test set's largest:
  scope doc decision 3 and finding 3, `planning/03` §5, `planning/07` §5's `max_tokens` row.
- **(A2, D2)** the effort rule's projection: scope doc decision 1, `planning/07` §5's effort row.
- **(A3, D3)** six Batches, one per arm and level: scope doc Delivers 2 ("one batch per arm").
- **(A4, D4)** the `max_tokens` rule: scope doc decision 3, `planning/07` §5's `max_tokens` row.
- **(A5, D5)** the extra Haiku runs' rule: `planning/07` §9.
- **(A6)** scope finding 5 closed (finding 2 above); the frozen set as §9.1 lists it: `planning/07` §14.

## 4. The layout

New and changed files. Everything under `run/` is run code; everything §9.1 lists is frozen at the lock.

```
benchmark/prices.toml                        Sonnet 5.5 and Opus 5.5 added (§2); date_read 2026-12-10
benchmark/settings/pilot.toml                NEW, written once by `pick-pilot`: the 5 calls, seed, max_tokens 7,500
benchmark/settings/eval-v1.toml              NEW, the official settings (§6.5); frozen
benchmark/runs/dev/pilot-<arm>-<effort>/     NEW, six runs (§5.2)
benchmark/lock.json                          NEW, written once by `lock --write` (§9)
src/nightingale_coxcomb/run/pilot.py         NEW: the draw, the order, the summary and the three rules (§5, §6)
src/nightingale_coxcomb/run/cli.py           pick-pilot, pilot-submit, pilot-collect, pilot-summary, lock,
                                             lock-check, official --dry-run
src/nightingale_coxcomb/run/spend.py         the line check by worst case for line 1 (§5.3); the line a charge goes to
src/nightingale_coxcomb/run/records.py       EvalSettings (§6.5); CollectedRecord's two optional time fields
src/nightingale_coxcomb/run/backends.py      reads created_at / ended_at at collect; check_calls' official form (§10.2)
src/nightingale_coxcomb/run/lock.py          NEW: the frozen sets, the hashing, the lock file, its writer and reader
src/nightingale_coxcomb/run/gate.py          verifies a lock (§10); the tag-checkout guard
src/nightingale_coxcomb/review.py            NEW: the outside review through OpenRouter, parameterized (§8)
docs/phases/evidence/phase-2.5/              pilot-summary.json and .md; models-check.json; the review's brief, raw
                                             reply and resolutions; tag-record.md
docs/freezing-explained.md                   NEW, the plain-English explanation (§12)
Makefile                                     lock-check inside check
```

**Where the lock's code lives.** `run/lock.py` and `run/gate.py` are run code, not frozen: a bug in the gate is fixed
and logged like any run-code fix (`planning/07` §14), and the gate's own tests pin what it refuses. This is Horizon
Compact's split (its `protocol/` was not in a frozen set).

## 5. The pilot

### 5.1 The calls (`pick-pilot`)

- **The fixed call** (D1, recommended): the TREC 2021 call with the most criteria at or below the test set's largest
  (29), ties to the lowest request ID: **`trec-202111__NCT00625846__exc`**, 29 criteria, 3,656 input tokens on all three
  models. The bake-off's fixed call too, so the methods page can show the same call answered by every setup.
- **The 4 seeded calls:** drawn by `random.Random(20261210)` over the pool sorted by request ID, by position, 4
  distinct, written out as `draw_pairs` is (the same on every Python). **The pool:** every TREC 2021 call with 1 to 29
  criteria, less the fixed call (28,833 calls). Calls with no criteria test nothing; calls above 29 are larger than any
  test call (Phase 2 §9's same two exclusions).
- **The same 5 calls at both levels and on all three arms** (scope decision 3), the fixed call last in the file, as
  the bake-off's was.
- **`pick-pilot` writes `benchmark/settings/pilot.toml` once** (refused if it exists, as `pick-bakeoff` is), with each
  call's criterion count, the seed and `max_tokens = 7500`. **Nothing is drawn before this doc is approved and the code
  committed:** the draw in §2 is counts only, so the seed cannot have been chosen by its result.

### 5.2 The runs, the Batches, and the order (D3, recommended)

**Six runs, one Batch each, in a fixed order:** `pilot-haiku-medium`, `pilot-haiku-high`, `pilot-sonnet-medium`,
`pilot-sonnet-high`, `pilot-opus-medium`, `pilot-opus-high`. Each run's settings come from `pilot.toml` and the arm and
level, never typed: Haiku `claude-haiku-5-5`, Sonnet `claude-sonnet-5-5`, Opus `claude-opus-5-5`; `max_tokens` 7,500.

- **`pilot-submit --arm haiku --effort medium`** (paid, his terminal). The run ID is made from the arm and level, never
  free text. **It refuses unless every run before it in the order has a collected Batch whose charge is in the
  ledger** (`batch_already_charged`), so "cheapest first, each after the previous charge" is enforced, not
  remembered. Then everything `batch-submit` does today: the key-variable refusal, the price file, the calls built and
  `check_calls` (TREC only), the free counts, the checks (§5.3), the printout, the typed yes.
- **`pilot-collect --arm haiku --effort medium`** (his terminal): as `batch-collect`, over the run's own five calls,
  and it also saves the Batch object's `created_at` and `ended_at` into the collected record (finding 8). The charge
  goes to line 1.
- A transport failure is resubmitted as today (at most 3, `planning/07` §6.2); a reply is never re-drawn.
- Every reply is saved write-once with its provenance, as Phase 1 built; the six folders are committed (C3) and
  published with the methods (`planning/03` §5).

Batches usually end within an hour; the order means six round trips. Two or three of them fit in a session.

### 5.3 The spend checks

`spend.authorize` gains the line and how the line is checked. **For line 1 the check is the true worst case against
the line's room** (finding 7): each request's counted input × 1.05 + 100, plus 7,500, at the Batch price. The three
other checks (computed balance, workspace room, organization room) and the fresh-reading rule are unchanged. The
printout says which check governs the line. The skeleton's commands keep working (they are line 1 too, and pass the
stricter check by a wide margin).

**The per-batch worst cases, at the pool's average call size:** Haiku about $0.010 a level, Sonnet about $0.20, Opus
about $0.40. Line 1's room before the first batch is $1.23 (finding 6).

### 5.4 What is measured (`pilot-summary`)

Free; reads the six run folders and sends nothing. For each reply: input, output, **thinking** and **visible**
(output less thinking) tokens, the criteria shown, `stop_reason`, and the frozen parser's outcome (parsed in full, a
criterion missing, unparseable, an invalid label, cut off, refused). For each arm and level: the cost per call at the
Batch price, cut-offs, parse rate, thinking share, and the Batch's turnaround. Then **the three rules of §6, applied
by code committed before the first batch**, each printed with its inputs. Written to
`docs/phases/evidence/phase-2.5/pilot-summary.json` (write-once) and a short `.md` table for him to read.

**A level whose replies are incomplete** (a "no reply" after the retries, or a run not yet collected) is reported as
not assessable, and the rule does not choose it; that case goes to him (smaller choice 3). **[Amended 2026-12-10
~8:30 AM (his): nor does the rule pass over it to the next level; §6.1.]** A refusal counts as a reply,
as it will in scoring (`planning/07` §6.1), and is listed.

## 6. The settings, by their rules

### 6.1 The effort level (scope decision 1, with D2's projection)

**Decided, unchanged:** each level passes if (i) **no more than one of its 15 replies is cut off** (`stop_reason`
`max_tokens` at 7,500), and (ii) **line 2's projection is at or under $13.00**. **`high` if it passes both, else
`medium` if it passes both**; if neither, `planning/03` §4.2's levers go to him before the tag. Never `low` unless he
chooses it. **[Amended 2026-12-10 ~8:30 AM (his, at Opus's review of step 1): a level that is not assessable stops
the rule.** Taken high first, the rule chooses the first level that passes, but if it meets a level that is not
assessable before one that passes, it chooses nothing and the decision goes to him. Not assessable is not failed: a
missing `high` reply is no evidence that `high` fails, so it may not hand the choice to `medium`. Code:
`pilot._choose`; §14a, step 1.]**

**The projection (D2, recommended (a)):** for each arm at that level,

```
1.5 × [ 305,851 × input price
      + (210 × the level's mean thinking tokens per call
         + 1,094 × the level's visible tokens per criterion, pooled) × output price ]
```

summed over the three arms. "Pooled" is the level's total visible tokens over its total criteria shown, so one short
call cannot dominate. Input is the exact count; thinking is taken per call, since it need not grow with criteria;
visible output is scaled to the test set's 1,094 criteria. The unscaled figure (cost per call × 210 × 1.5, as decided)
is printed beside it for the record, with the criteria behind each.

### 6.2 `max_tokens` (scope decision 3, with D4's reading)

**D4, recommended (a):**

```
max_tokens = round up to the next 500 of  1.5 × max( T + V29 ,  L )
```

- **T**, the largest thinking tokens among the chosen level's 15 replies;
- **V29**, the largest visible tokens among the chosen level's 3 replies to the 29-criterion fixed call (one per arm);
- **L**, the largest total output among the chosen level's 15 replies, so a reply that ran to 7,500 (cut off, its
  visible part unknown) still raises the figure rather than vanishing from it.

Summing the largest thinking and the largest 29-criterion visible reply, each from wherever it occurred, is the
conservative reading. The figure and the Opus batch's worst case at it (finding 9) are printed together.

### 6.3 Line 2 re-projected

At the chosen level, both ways (§6.1), against $13.00; a dated patch to `planning/03` §3.1 and §4 line 2, with the
pilot's measured thinking replacing the 500 / 2,000 / 5,000 scenarios. The $15 re-plan point is checked against it.

### 6.4 The extra Haiku runs (D5, recommended (a))

**A rule written now:** **four extra runs (five in all, Musical Mycelium's count)** if line 2's projection at the
chosen level plus four Haiku runs projected the same way stays at or under $13.00; **else one extra** if that fits;
**else none**, and the methods page says so. The rule's result is his to confirm, on the record (DoD 2). They run in
Phase 3, after the three arms, each a separate run (Phase 3 finding 7).

### 6.5 The official settings file (`benchmark/settings/eval-v1.toml`)

Written once by `pilot-summary --write-settings` from the rules' results and Phase 2's numbers, then read by him.
Frozen at the lock. A new model, `EvalSettings`, reads it (unknown keys refused, every field required):

```toml
[claude]                      # the three Claude arms
models = { haiku = "claude-haiku-5-5", sonnet = "claude-sonnet-5-5", opus = "claude-opus-5-5" }
effort = "high"               # or "medium", by §6.1; the rule's printout is in pilot-summary.json
max_tokens = 0                # by §6.2
extra_haiku_runs = 4          # by §6.4, his confirmation recorded
fallbacks = "none"            # planning/07 §5

[local]                       # arms 4 and 5 share everything here but the model
host = "http://localhost:11434"
base_model = "nc-qwen3.5-4b-base"
base_digest = "2270a565fa0dc1321c0672e3975a9a07d66ab645c4222a65b903a91f3466dce1"
gguf_sha256 = "added93fb73e9a0db709b49e8373d7d684b45e15f14e8a1f37061b32a5cc8718"
quantization = "Q4_K_M"
ollama_version = "0.40.21"
num_ctx = 16384
num_predict = 8192
seed = 20261202
top_k = 20
top_p = 0.95
presence_penalty = 0
think = false

[seeds]                       # every seed the analysis or a later draw uses (planning/07 §3)
bootstrap = 20261202          # instrument/intervals.py SEED; also the memorization probe's (§11)
held_out_slice = 20261202
pilot = 20261210              # for the record

[inputs]                      # what the settings came from
pilot_summary = "docs/phases/evidence/phase-2.5/pilot-summary.json"
models_check = "docs/phases/evidence/phase-2.5/models-check.json"
local_proof = "docs/phases/evidence/phase-2/ollama-measure-export.json"
```

The values shown for `[local]` are Phase 2's, read from `benchmark/export/record.md` and its §14a; they are re-read
from the files when the settings are written, not copied from this doc. **The local seed is a choice** (smaller choice
6): the skeleton used 20261207 and the bake-off 20261209; the official runs take the evaluation seed.

## 7. `planning/07` filled

Each value with the run or file it came from, as a dated patch, every `TBD-PILOT` and `TBD-BAKEOFF` marker removed:

| Row (§5 unless named) | Value from |
|---|---|
| Claude arms: effort | `pilot-summary.json` (§6.1) |
| Claude arms: `max_tokens` | `pilot-summary.json` (§6.2), with the Opus batch's worst case beside it |
| Claude arms: model IDs | `models-check.json`, read on the day of the read (§11 step 1): each ID, display name, lifecycle and limits |
| Local arms: model | Qwen3.5-4B, exported (`benchmark/export/record.md`; the bake-off, D5, `bakeoff-*` runs) |
| Local arms: context size, reply cap | 16,384 and 8,192 (Phase 2 D6 revised; the proof, `evidence/phase-2/ollama-measure-export.json`) |
| Local arms: export digest, quantization, Ollama version | `record.md`; the settings file |
| §4 the alignment map, the exclusion list, N | already filled 2026-12-09 (N 959); the lock names the two files |
| §9 the extra Haiku runs | §6.4's result and his confirmation |
| §14 the frozen set | §9.1's list (A6) |
| A new short section, **"The settings file and the lock"** | the paths, and that `lock.json` is the authority for every hash |

The status line says "filled 2026-12-xx; taggable once reviewed and read".

## 8. The review before the lock (scope Delivers 5; D6)

### 8.1 The reviewer and the budget (D6, recommended (a))

**(a) `google/gemini-4-carbon`** through OpenRouter, $4 / $20: `08`'s reviewer, whose reasoning held real findings
(`08` §3), and a Gemini model, so **`reasoning.max_tokens` caps its reasoning directly** (§2). The budget, all output
priced at $20 a million:

| Part | Tokens | Worst case |
|---|---|---|
| Test call: about 200 input; reasoning capped at 1,024; answer capped at 256 | 1,280 out | about $0.03 |
| Review: about 21,000 input (the brief and the inputs, about 64 KB at 3 characters a token) | 21,000 in | about $0.084 |
| Review: reasoning capped at **3,000**, answer at **3,500** | 6,500 out | $0.13 |
| **Total** | | **about $0.24**, inside $0.25 |

If the inputs come out larger than estimated, the script refuses and the inputs are trimmed (the analysis outline
first), never the caps raised past the line. **Tight by design:** a 3,500-token answer is about 2,600 words, which held
`08`'s findings. The alternatives are in D6.

### 8.2 The script (`python -m nightingale_coxcomb.review`)

Run by him in his own terminal; standard library only (`urllib`). **Parameters:** `--brief`, `--input` (repeated),
`--model`, `--reasoning-tokens`, `--answer-tokens`, `--cap`, `--line`, `--out-dir`. The order:

1. refuse if `OPENROUTER_API_KEY` is set in the environment (the key is typed, as Anthropic's is);
2. read the model's live price from OpenRouter's public model list, and refuse if it is missing or not a number;
3. estimate input tokens at **2.5 characters a token** (pessimistic: no free count exists for these models) and print
   the worst case for the test call and the review together, against the cap and the line's room in the ledger;
4. the typed `yes`; the key into `getpass`;
5. **the test call**: a two-sentence question with the same reasoning settings, scaled down. **The review is refused
   unless the test reply has non-empty text and reports its reasoning tokens apart from the answer**;
6. the review call: `max_tokens` = reasoning + answer, `reasoning.max_tokens` = the reasoning cap, the reasoning text
   excluded from the reply;
7. **every reply saved raw, write-once, before anything reads it** (it was billed); **an empty or cut-off answer is
   reported as a failure and exits non-zero**; it is never saved as a review;
8. the charge appended to the ledger (provider `openrouter`, line 7) from the cost OpenRouter reports for the call,
   rounded up to the cent; if no cost is reported, from the tokens at the live price (*which field carries the cost
   is checked at build, from OpenRouter's docs*).

Phase 7 reuses it unchanged with its own brief, inputs and cap (scope amendment of 2026-12-06).

### 8.3 The brief, the inputs, and what is kept

**Given:** the filled `07`, `eval-v1.toml`, `pilot-summary.md`, an outline of the analysis (the module list of
`instrument/` with each module's first docstring paragraph, generated, about 6 KB), and a one-page brief modeled on
`08a`. **Asked:** what in this filled spec, these settings or this analysis would let a result be bent or a claim
overstated; where the settings and the evidence disagree; what a hostile methodologist attacks first. Its cutoff
warning stays (`08a`'s "do not correct a dated fact from memory"). **Not given:** any test-set file, any reply, the
label file.

**Kept, committed:** the brief, the inputs' hashes, both raw replies, and a resolutions file: each finding marked
confirmed, partly right or rejected, with Claude's reason and **his decision**; accepted fixes made before the lock.
**If the review fails twice** (empty, cut off or refused, inside the cap), it is replaced by his and Claude's read,
recorded as such (scope Known risks).

## 9. The lock

### 9.1 What it freezes (scope decision 2, with finding 10)

| Kind | What | Hashed as |
|---|---|---|
| **Spec** | `docs/planning/07-EVAL-SPEC.md` | the file |
| **Prompt** | `benchmark/prompts/matching-v1/` (4 files) | each file, and the set |
| **Test set** | `benchmark/testset/testset-v1.jsonl` and `.toml` | each file |
| **Alignment and exclusions** | `benchmark/alignment/alignment-v1.jsonl`, `benchmark/exclusions/exclusions-v2.toml` | each file |
| **Settings** | `benchmark/settings/eval-v1.toml` | the file |
| **Inputs** | `benchmark/inputs/manifest.toml` (the label file's and every input's SHA-256) | the file |
| **Instrument and analysis** | every `.py` file under `src/nightingale_coxcomb/instrument/`, plus `score.py` and `fetch.py` (*changed 2026-12-13, Opus's review of step 4:* every file under `instrument/` except bytecode, since Python imports a compiled `.so` before the `.py`; only `.py` files are there, so no hash changed) | each file, and the set |
| For the record only | `uv.lock`; the commit the lock was written from | the file; the hash |

**Run code** (everything else in the package, `run/` included) may be fixed after the tag, each fix logged in `07`'s
deviations with its effect (`planning/07` §14, as decided).

### 9.2 Hashing, and the file

**Each set's hash is Horizon Compact's scheme:** SHA-256 over each file's repo-relative POSIX path, a zero byte, its
bytes, a zero byte, in sorted path order, so a rename or an added file changes it. **A set is listed from the disk by
its pattern, not filtered through git**, so an untracked module inside `instrument/` (which Python would import) shows
as a difference; `__pycache__` and `.pyc` are never listed. The writer refuses unless every listed file is tracked and
unmodified against `HEAD`.

`benchmark/lock.json` (the path Phase 1's `gate.py` already names), sorted keys, two-space indent:

```json
{
  "lock_version": 1,
  "protocol": "eval-v1",
  "written_from_commit": "<40 hex>",
  "files": { "docs/planning/07-EVAL-SPEC.md": "<sha256>", "...": "..." },
  "sets": {
    "prompt": { "sha256": "...", "files": { "...": "..." } },
    "instrument": { "sha256": "...", "files": { "...": "..." } }
  },
  "claude": { "haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5",
              "effort": "...", "max_tokens": 0 },
  "local": { "base_model": "...", "base_digest": "...", "ollama_version": "0.40.21" },
  "record_only": { "uv_lock_sha256": "..." }
}
```

The model identities repeat the settings file's on purpose: the gate compares the request it would send against the
lock, not only against a file the lock hashes (Horizon Compact's "model identity, not model config").

### 9.3 The commands

- **`lock`** (free): computes everything and prints it; writes nothing. **`lock --write`**: the same, then writes
  `lock.json` with `open("x")`; **refused if the file exists** ("a lock is never overwritten"), and refused if any
  frozen file is untracked or modified. Arm 5's addendum (Phase 4) is a second file beside it, never a change to it.
- **`lock-check`** (in `make check`, so CI runs it): before a lock exists, passes and says so; after, fails naming
  every frozen file that differs. Once `eval-v1` exists, a change to a frozen file fails CI until it is logged as a
  deviation and handled as `07` §14 says.

## 10. The gate

### 10.1 The checks (`gate.check_official`)

Each a function returning its failures; all run, all reported together (Horizon Compact's form, `official refused:
instrument differs from eval-v1: src/nightingale_coxcomb/instrument/parser.py`):

1. the lock exists, parses, and its `lock_version` is known;
2. every frozen file's hash equals the lock's; every set's hash equals the lock's, naming each file added, removed or
   changed;
3. the arm is one the lock names, and the request it would send (model, effort, `max_tokens`; for the local arm,
   model, digest and the options) equals the lock's;
4. **no tracked file differs from `HEAD`** (`git status --porcelain --untracked-files=no`), so the commit every reply
   records is the code that ran;
5. for the local arm, Ollama's version and the model's digest equal the lock's (read from `/api/version` and
   `/api/show`, neither of which runs a model).

On success it returns the lock's own SHA-256, which Phase 3 writes into every official reply's `lock_sha256`
(already a field, `None` until now).

### 10.2 The official dry run (scope DoD 6)

`official --arm <haiku|sonnet|opus|base> --dry-run`: the gate; then the 210 test calls read through
`count_tokens.read_test_calls` (the one reader of the test set's file, so no new path to it, and
`tests/test_architecture.py`'s rule gains this one dated use), built into request bodies, and checked by
**`check_calls`' official form: every call a test call, and exactly the frozen set's 210**. It prints the arm, the
request settings, the lock's hash and the count, and **sends nothing, asks for no key, writes nothing**. Without
`--dry-run`, `official` is refused: "the official send path is Phase 3's". Outside an official command, every SIGIR
patient is still refused as before.

### 10.3 Official scoring only from the tag

`gate.check_tag_checkout(tag="eval-v1")`: `HEAD` is the commit `eval-v1` points to, no tracked file differs, and the
lock matches. Phase 3's scoring command calls it first; this phase builds and tests it (a temporary git repository in
the tests, tagged and untagged).

### 10.4 Tests

On a synthetic lock in a temporary tree, so they hold in CI after the tag: refused with no lock; refused for one byte
changed in each kind of frozen file, for an untracked file added to `instrument/`, for a file removed, for a model ID,
effort or `max_tokens` that differs, for a dirty tree; accepted when everything matches, with the dry run sending
nothing (the fake client records zero calls). The lock writer refuses to overwrite. And the tests that assert "no
lock" today (in `tests/test_cli.py` and `tests/test_count_tokens.py`) are rewritten when the lock is committed (Horizon Compact met exactly this on its tag day).

## 11. Tag day

Nothing on this list calls a model. Each step that changes the repository or GitHub is his; Claude reads each one
back.

1. **Before `P`:** `models-check` (his terminal; `models.retrieve` is a read) into
   `docs/phases/evidence/phase-2.5/models-check.json`; **Ollama's automatic update turned off** (his, the Windows
   app) and its version read; **his read of the filled `07`**, recorded with the time; the review's resolution
   committed (C6) with CI green.
   **[done 2026-12-14 ~8:14 AM CST.]** `models-check` ~8:06 AM, his terminal: all three IDs `active`,
   `deprecated_at` and `retires_at` null, `max_tokens` 128,000 each (the settings' 6,000 fits); the file written
   read-only. Ollama's "Auto-download updates": off (his word: he turned it off 2026-12-13); `make doctor` read
   **0.40.22**, equal to the settings' `ollama_version`. **His sign-off on `07`, ~8:14 AM, after a skim; the full
   text not re-read:** he confirmed six decisions Claude listed as the ones the tag makes permanent (effort `high`
   for all three Claude arms, Sonnet 5.5's zero thinking reported as a result; `max_tokens` 6,000; the local arm's
   model, quantization, Ollama version, context, reply cap, temperature 0 and thinking off, the reply cap kept
   despite the loop; P1-P3 at 98.3% with "this benchmark can't tell" wording; no fallbacks, no re-draws, arm 5
   scored once; the two methods-page caveats). Every filled value had his confirmation when it was filled
   (2026-12-09 to 12-13), and the outside review checked the file the day before. C6 `512d6fe`: CI green (run
   49150909935).
2. **`lock`** (dry run), checked by Claude against `sha256sum` of each frozen file; then **`lock --write`** (his).
   **[done 2026-12-14 ~8:15 AM CST.]** The dry run's 29 file hashes each equal `sha256sum`'s; the prompt and
   instrument set hashes (`ce8e5290...`, `9eeabff7...`) recomputed outside the project's code and equal; 4 prompt
   files and 18 instrument files, none missing; no frozen path differs from `HEAD`; identities equal `eval-v1.toml`
   and the export record's digest. His `lock --write` printed the same lines; `benchmark/lock.json` (read-only,
   written from `512d6fe`); `lock-check`: 29 match. Found before `P`: the end-of-file fixer crashed on the read-only
   lock, so both fixers now exclude it (`tests/test_precommit_config.py` lists it).
3. **The lock commit `P`** (his): `lock.json` and the rewritten "no lock" tests; `make check` green; pushed; **CI green
   on `P`**, its run ID recorded.
   **[done 2026-12-14 ~8:36 AM: `948d16d`, 7 files, `make check` green 2,738; CI run `49310503326` green. The
   end-of-file fixer's crash on the read-only lock was found and fixed before the commit; `tag-record.md` §2.]**
4. **The ruleset** (his, GitHub settings, Rules, New tag ruleset): `eval tags`, target `refs/tags/eval-*`; restrict
   updates, restrict deletions, block force pushes; no bypass list; **not** restrict creations (it would refuse the
   tag itself). Created before the tag. Read back with `gh api repos/{owner}/{repo}/rulesets/<id>`.
   **[done 2026-12-14 8:38 AM: ruleset `29484871`, read back, every field as planned; `tag-record.md` §3.]**
5. **The tag** (his): `git tag -a eval-v1 <P> -m "eval-v1: evaluation spec v1"`, then `git push origin eval-v1`.
   **[done 2026-12-14 8:40 AM: tag object `d3d1e09d`, pointing to `P`; read back locally, by `ls-remote` and the API.]**
6. **The archive** (his, one `curl` POST to Software Heritage's save endpoint, the exact command given on the day after
   reading the API's current page); Claude polls until `succeeded` and reads the snapshot: `refs/tags/eval-v1` must
   point to the tag object and through it to `P`.
   **[done 2026-12-14 ~8:43 AM: request `2761242`, `succeeded`, visit `full` at 14:42:27Z; snapshot
   `swh:1:snp:a8e0f151...`, `refs/tags/eval-v1` -> `d3d1e09d` -> `948d16dc`; `tag-record.md` §5.]**
7. **The release** (his): on `eval-v1`; the title and notes are his words (Horizon Compact's was the tag name and an
   empty body).
   **[done 2026-12-14 8:43 AM: title `eval-v1`, body empty, his choice; `tag-record.md` §6.]**
8. **The dry runs against the tag**, from a worktree of `eval-v1` with its own environment (`uv sync --frozen`): all
   four arms accepted; then one byte changed in each of the spec, a prompt file, the test set, the settings and
   `instrument/parser.py`, each refused, undone before the next; each message kept verbatim.
   **[done 2026-12-14 ~8:47 AM, by Claude: four arms accepted (210 calls each, lock `c1446de3...`), five one-byte
   changes each refused, each file restored to its hash; `tag-record.md` §7. The worktree removed.]**
9. **The record commit `R`** (his): `tag-record.md` (every value read back from git, the GitHub API and the Software
   Heritage API), the DoD audit, `ROADMAP.md`, START HERE, version `0.2.5`, `docs/freezing-explained.md`. `R` changes
   no frozen file.
   **[built 2026-12-14 ~9 AM; his commit.]**

**If something goes wrong on the day:** a tag on the wrong commit, before anything official has run, is deleted (his,
after removing the ruleset) and remade, and the record says so. After the archive visit it cannot be quietly redone;
the archive keeps both, and the record explains both.

## 12. The plain-English explanation (`docs/freezing-explained.md`)

Why settings are frozen before the test: forking paths in one paragraph; what the pilot is allowed to see (TREC) and
why its rules were committed as code before it ran; what each of the four pieces proves that a tag alone does not (the
lock: which bytes; the ruleset: the tag was not moved; the archive: an outside party saw this commit on this date; the
release: a public pointer); and what the lock deliberately does not freeze (run code) and why that is safe (the raw
replies are kept and read by frozen code). With a short check.

## 13. Definition of done, and the proof of each

| # | Scope doc item | Proof |
|---|---|---|
| 1 | Prices re-checked; the pilot ran, 30 calls, TREC only, cheapest first, inside line 1, charges in the ledger, replies committed | `prices.toml` (2026-12-10); `pilot.toml`; the six run folders; six ledger rows naming their Batches; `pilot-submit`'s order check |
| 2 | Effort, `max_tokens`, line 2 re-projected, the extra Haiku runs decided and priced | `pilot-summary.json`; his confirmation in §14a; the `03` patch |
| 3 | Every `TBD` in `07` filled with its source; the settings file complete | `grep TBD` finds none in `07`; `eval-v1.toml` read by `EvalSettings` |
| 4 | The review inside its cap, after a test call; brief, raw reply, resolutions committed; every finding answered | the evidence folder; the ledger's line 7 row |
| 5 | His read recorded; the lock written (its dry run identical); `eval-v1` on the lock's commit with CI green; ruleset, archive and release exist; every value in the tag record | `tag-record.md` |
| 6 | The gate works both ways | §10.4's tests in CI; tag day's dry runs (§11 step 8) |
| 7 | No arm has seen a test patient | `runs-check`; a grep for `sigir-` across `benchmark/runs/` returning nothing; no line 2 row in the ledger |
| 8 | `make check` and CI green; the explanation exists | CI on `R`; `docs/freezing-explained.md` |

### 13a. The DoD audit, 2026-12-14 ~9:00 AM (tag day, before `R`)

| # | Met? | The proof |
|---|---|---|
| 1 | **yes** | `benchmark/prices.toml` `date_read` 2026-12-10; `pilot.toml`; six run folders `benchmark/runs/dev/pilot-*`, 30 replies, all TREC; six line 1 ledger rows dated 2026-12-11 ($0.17 in all); cheapest first by `pilot-submit`'s order check |
| 2 | **yes** | `pilot-summary.json`; effort `high`, `max_tokens` 6,000 and the extra Haiku runs confirmed by him (§14a, step 3); `planning/03` re-projected (C4 `50f30cd`) |
| 3 | **yes** | `grep TBD docs/planning/07-EVAL-SPEC.md`: 0; `eval-v1.toml` read by `EvalSettings` in every dry run on tag day |
| 4 | **yes, past its planned cap** | The test call, brief, raw reply and resolutions are in `evidence/phase-2.5/` (`review-brief.md`, `review/`, `review-resolutions.md`); all nine findings decided by him (2026-12-13 ~12:52 PM). **The review cost $0.57 against the $0.25 this phase planned for it**: the first reply came back empty (Gemini 4 takes no reasoning budget), and its continuation ran in two more steps, each capped and each his decision (§14a, step 5). Line 7's own cap, $1.00, held: $0.57 spent, $0.43 left for the pre-launch review |
| 5 | **yes, his read as a skim** | `evidence/phase-2.5/tag-record.md`: his sign-off on `07` (~8:14 AM, after a skim, the full text not re-read, six decisions confirmed); the lock written, identical to its dry run; `eval-v1` on `P` with CI green (`49310503326`); ruleset `29484871`, archive snapshot `swh:1:snp:a8e0f151...`, release `481796607`; every value read back |
| 6 | **yes** | §10.4's tests in `tests/test_gate.py` and `tests/test_lock.py` (CI green on `P`); tag day's dry runs from a worktree of the tag: four arms accepted, five one-byte changes refused (`tag-record.md` §7) |
| 7 | **yes** | `grep -rl "sigir-" benchmark/runs/`: nothing; `runs-check`: 357 tracked records, none modified or deleted; no line 2 row in `docs/spend-ledger.csv` |
| 8 | **yes, pending one read** | `make check` exit 0 before `R`; `docs/freezing-explained.md`, with a four-question check (his answers pending). **CI on `R` is read after his commit** |

## 14. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-10 ~7:45 AM: D1-D6 as recommended; the amendments applied]** | He reads this doc and takes D1-D6; the amendments (§3) applied | him; Opus | ~~C1~~ C2 (his, 2026-12-10 ~7:50 AM: folded into C2) |
| 1 **[done 2026-12-10 ~8:35 AM: built (Sonnet), reviewed (Opus), `pick-pilot` run; §14a]** | Prices; `pick-pilot` and its draw; `pilot-submit` / `pilot-collect` with the order check; the line-1 worst-case check; the Batch times; `pilot-summary` with **the three rules in code**; tests | Sonnet (from a `scratch/` prompt); Opus reviews; Opus runs `pick-pilot` | C2 **[`08142ac`, pushed 2026-12-10 ~8:30 AM, CI green]** |
| 2 **[done 2026-12-11 ~10:18 AM; §14a]** | **The pilot:** six Batches in order, each submitted and collected in his terminal | him (Opus reads each result back) | C3 **[`7f566d0`, pushed, CI green]** |
| 3 **[done 2026-12-11 ~12:40 PM; §14a]** | `pilot-summary`; the rules' results; his confirmation (effort, extra runs); `eval-v1.toml`; `07` filled; `03` re-projected | Opus; him | C4 **[`50f30cd`, pushed 2026-12-12 ~1:49 AM, CI green]** |
| 4 **[done 2026-12-13 ~9:55 AM: built (Sonnet), reviewed (Opus), three fixes at review; §14a]** | `run/lock.py`, `lock`, `lock-check`, the gate, the official dry run, the tag-checkout guard, `review.py`; tests | Sonnet; Opus reviews | C5 |
| 5 **[done 2026-12-13 ~1:00 PM: three review steps, $0.57 on line 7; nine findings resolved, his decisions; `07` patched; §14a]** | The brief; the test call and the review (his terminal, his OpenRouter key); the resolutions; fixes | Opus; him | C6 |
| 6 **[done 2026-12-14 ~9:00 AM: §11 steps 1-8; `R` built; §13a]** | Tag day (§11) | him; Opus reads back | P **[`948d16d`, pushed, CI green]**, R |

**Step 4 may be built while the pilot's Batches run** only in a separate worktree: the pilot's replies record whether
the tree was clean, and they should. Otherwise it follows step 3. **The commits are his**, each after `make check`,
`phase 2.5: ...`.

**Against the calendar:** Phase 2.5 was planned for week 2 (12/14-12/20), estimated 3-4 sessions (the calendar
check). Starting 12/10 it is about four days early. The pilot's six round trips and the review are the two pieces
that wait on something outside.

## 14a. As built

**Step 1 (2026-12-10, built by Sonnet from `scratch/p2.5-s1-pilot-code-prompt.md`, reviewed by Opus ~8:15-8:35 AM).**
`make check` green, **2,544 passed** (2,419 before the step).

- **Prices:** Sonnet 5.5 and Opus 5.5 in `benchmark/prices.toml` (Batch $1 / $5 and $2 / $10 a million),
  `date_read` 2026-12-10; neither has a prompt-length tier, so `max_prompt_tokens` is the 1,000,000 context window.
- **Line 1 by the true worst case** (`spend.authorize(line=...)`; any line but "1" refused). `expected_cost`,
  `OUTPUT_TOKENS_ASSUMED` and `Figures.expected` deleted: nothing else used them.
- **The Batch times:** `CollectedRecord.batch_created_utc` / `batch_ended_utc`, optional, so Phase 1's committed
  `collected.json` files load unchanged.
- **`run/pilot.py`** (new): the draw, the order check, the reading, the three rules, the JSON. **Complete** is one
  function (`incomplete_reason`), used by both the order check and `--write`: every submitted Batch collected, a reply
  record for all 5 calls, each collected Batch named in a ledger charge row. A reply is **not assessable** (never zero)
  when its thinking count is absent or not a whole number, thinking exceeds output, the stop reason is unknown, or
  `run.json`'s pin differs from the arm and level. `load_test_counts` fails closed unless the saved counts give 210 a
  model summing to 305,851. `pilot.py` imports `bakeoff._positions` (a private name) so the draw uses the identical
  loop.
- **Commands:** `pick-pilot`, `pilot-submit`, `pilot-collect`, `pilot-summary [--write]`; `_plan` and the collect
  path take an optional target, the skeleton's pair by default. `--write-settings` (§6.5) is step 3's, not built here.
- **Opus's review found no defect.** Checked against real files, not only the fakes: Phase 1's saved Haiku replies
  carry `usage.output_tokens_details.thinking_tokens`, and `read_reply` on both parses them in full at a cost matching
  hand arithmetic ($0.00048465); `run.json` pins the Anthropic section directly, so the pin check reads it;
  `load_test_counts` on the real file gives 210 / 305,851 for all three models.
- **One change at review, his call (~8:30 AM): a level that is not assessable stops Rule 1** (§6.1's amendment).
  Sonnet had built the literal reading (an unassessable `high` falls through to `medium`, flagged for him); now it
  chooses nothing, and the printout says which level stopped it. Two tests changed, one added.
- **`pick-pilot` run by Opus (free, ~8:22 AM):** `benchmark/settings/pilot.toml`, in draw order:
  `trec-202175__NCT04023201__inc` (2 criteria), `trec-202153__NCT01130181__inc` (4),
  `trec-202131__NCT04461678__inc` (2), `trec-202146__NCT04630145__exc` (5), then the fixed call
  `trec-202111__NCT00625846__exc` (29). A second run refused; `pilot-summary` with no runs reports all six not
  assessable and chooses nothing. The 4 drawn calls are small (the test set averages about 5.2 criteria a call), so
  the fixed call is 29 of the pilot's 42 criteria and dominates the pooled visible-per-criterion figure, as D2's
  formula has it.

**Step 2 (2026-12-11 ~9:35-10:18 AM, done; his terminal, Opus reading each run back).** Order and charges as in
§5.2; all six runs 5 of 5 replies, **none of the 30 cut off, all 30 parsed in full**, no refusals. **Line 1 spent
$0.17** (six rows), room left $1.06.

- **`pilot-haiku-medium`** `msgbatch_01JjSd3dAqKBGihtxo1JDGDn`, 83 s; **`pilot-haiku-high`**
  `msgbatch_01SUpxUwRJBZyMGDTqkB3PkG`, 169 s; **`pilot-sonnet-medium`** `msgbatch_01XZNqVjoa4DiBey7i1Y2pnE`, 103 s;
  **`pilot-sonnet-high`** `msgbatch_01UqXJvoJDFqMPfhvWHvfndd`, 122 s. $0.01, $0.01, $0.02, $0.02 in the ledger (each
  rounded up to the cent; Haiku's true cost is about a quarter of a cent). **`pilot-opus-medium`**
  `msgbatch_0119XBi7SyTkbNGbBXfbxwz8`, 116 s, $0.05; **`pilot-opus-high`** `msgbatch_01SSLsZhimeiXbi5e2BYVTyL`, 104 s,
  $0.06. Opus thought on 1 of 5 at `medium` (the 29-criterion call, 543) and 3 of 5 at `high` (916 on that call).
- **`pilot-summary` (printed, not yet `--write`; that is step 3):** Rule 1 **`high`** (projection $3.5994, medium
  $3.0649; 0 of 15 cut off at each); Rule 2 **`max_tokens` 6,000** (T 2,354, V29 1,535, L 3,889, all Haiku `high`;
  1.5 x 3,889 = 5,833.5), the Opus Batch's true worst case at 6,000 $13.28; Rule 3 **4 extra Haiku runs** (room
  $9.4006, one run $0.1263). All three go to him for confirmation at step 3.
- **Sonnet 5.5 did not think at either level: `thinking_tokens` 0 and no thinking block on all 10 replies.** Haiku
  thought on 8 of 10 (both misses are 2-criterion calls at `medium`). The requests are as designed (no `thinking`
  field; `output_config.effort` only). **Checked live 2026-12-11** (platform.claude.com `thinking.md`,
  `adaptive-thinking.md`, `prompting-claude-sonnet-5-5.md`): with no `thinking` field Sonnet 5.5 runs adaptive
  thinking, and the prompting page's "Reasoning tasks with JSON output" says that on a JSON answer to a task needing
  a few steps "the model often answers without thinking first, particularly at `low` and `medium` effort", with lower
  accuracy; its remedies are a "Think the problem through before you answer." line or `xhigh`. NIH's prompt ends
  "Plain JSON output:", and its per-criterion explanation carries Sonnet's reasoning in the visible text.
- **His decision (~10:05 AM): option 1, the design unchanged.** The prompt stays NIH's and the same for every arm; no
  `xhigh`; Rule 1 as committed. Sonnet's not thinking is a result, reported on the methods page with the docs cited.
  Rejected: the "think first" line in the shared prompt (a new prompt version for every arm, all six runs redone,
  worst case past line 1's room) and an `xhigh` level (reopens the committed rule).
- **One test fixed at C3 (Opus):** `test_every_committed_collected_record_still_loads_without_the_new_fields` assumed
  no pilot record was committed; it now requires the Batch times absent on Phase 1's records and present on the
  pilot's. `make check` green, 2,550.
- **Small, for step 4:** a second `pilot-submit` on a run with an uncollected Batch is refused correctly, but the
  message says "run batch-collect first"; for the pilot it should name `pilot-collect`.
- **Note for step 3:** §14's "the pilot's replies record whether the tree was clean, and they should" cannot hold for
  a Batch: the collect step reads `git status` after submit has written the run's own untracked files, so every
  Batch reply records `git_clean: false` (Phase 1's `skeleton-batch` replies do too).

**Step 3 (2026-12-11 ~12:20-12:40 PM, Opus; his confirmation ~12:22 PM).** `make check` green, **2,569 passed**
(2,550 before the step).

- **`pilot-summary --write`** wrote `docs/phases/evidence/phase-2.5/pilot-summary.json` (write-once, read-only). Opus
  recomputed every rule's figure by hand from the run numbers before he was asked; each matched.
- **His confirmation, on the record: effort `high`, `max_tokens` 6,000, 4 extra Haiku runs**, all as the rules chose.
  Recorded in `docs/phases/evidence/phase-2.5/pilot-summary.md` (the short table, the rules, the hand check).
- **Built (Opus, not Sonnet: small, and he was leaving):** `run/eval_settings.py`, the `EvalSettings` model (every
  field required, unknown keys refused; the Claude arms checked against `pilot.MODELS`, `max_tokens` a multiple of
  500, thinking off for the local arms) and the builder that reads every value from its file: the rules' results
  from the written summary, the local model, digests, quantization and Ollama version from `benchmark/export/record.md`
  (each must appear in exactly one form), the context size and reply cap from Phase 2's proof, the seeds from
  `intervals.SEED`, `pilot.toml` and `07` §3. **`pilot-summary --write-settings`** writes it once after a read-back
  check, refused before the summary exists. 19 tests in `tests/test_eval_settings.py`.
- **`benchmark/settings/eval-v1.toml` written** (write-once, read-only); every value matches §6.5's expected ones.
  `models_check` names the file tag day writes (§11 step 1); it does not exist yet.
- **`planning/07` filled:** the four §5 rows (effort, `max_tokens`, the local model, context size, reply cap) with
  their sources; §9 the four extra runs; a new §14.1, "The settings file and the lock"; the status line. **`grep TBD`
  finds none** (DoD 3): five older mentions of the markers in patch notes and prose reworded to say what they waited
  on, as the status line records.
- **`planning/03` re-projected:** §3.1 from the pilot at `high` (the three arms $3.60, the extra Haiku runs $0.51,
  line 2 **$4.11**; the ceiling at 6,000 **$20.15**, governed by the two-check rule as before); §4 line 1 spent $0.19,
  line 2 central $4.11, the total central about **$16.20** (was $21.47); the $15 re-plan point now crossed at line 6
  rather than line 5. Caps unchanged.
- **Left for later steps:** the Models API read for `07`'s model-ID row and `models-check.json` (tag day, needs his
  key); the review (step 5).
- **Committed as C4, `50f30cd`** (his, 2026-12-12 ~1:49 AM), pushed, CI green.

**Step 4, before the build (2026-12-13 ~9:00 AM, Opus).** Handed to a fresh Sonnet session through
`scratch/p2.5-s4-lock-gate-review-prompt.md`. Opus reviews the result before his C5. Writing the prompt found the
following, all within the approved design:

- **The lock cannot name the test set's folder.** `tests/test_architecture.py` forbids the string `benchmark/testset`
  anywhere in `run/` except `count_tokens.TEST_SET_PATH`, but §9.1 freezes both test-set files. `run/lock.py` builds
  their paths from `TEST_SET_PATH` (the `.jsonl` and its `.toml` sibling). The dry run also checks that the bytes
  `read_test_calls` read hash to the lock's value.
- **`models-check` wrote Phase 1's path,** where a file already exists, so on tag day (§11 step 1) `write_once`
  would have refused it. It now writes `docs/phases/evidence/phase-2.5/models-check.json`, the path that
  `eval-v1.toml`'s `[inputs]` names.
- **`lock --write` also refuses while a file named in `[inputs]` is missing** (today, `models-check.json`). Opus
  added this from §11's order; it is not in §9.3, and it is his to overrule.
- **Step 2's small fix is folded in:** the open-Batch refusal names the command that collects that run (`pilot-collect
  --arm ... --effort ...` for the pilot, `batch-collect --run ...` for the skeleton).
- **§8.2's open question, read live** (OpenRouter's docs through Context7, `/websites/openrouter_ai`):
  **`usage.cost`** is the total charged to the account, and the reasoning tokens are in
  `usage.completion_tokens_details.reasoning_tokens`. Usage comes back on every response; `usage: {include: true}` is
  deprecated and has no effect. Whether `reasoning.exclude` still exists is left for Sonnet to check at build.
- **The test call also checks that the reasoning did not exceed its cap** (§18's open question about whether Gemini
  honors `reasoning.max_tokens`), as well as non-empty text and reasoning reported apart from the answer.

**Step 4, as built (2026-12-13; built by Sonnet ~9:00-9:16 AM, reviewed by Opus ~9:20-9:55 AM).** `make check`
green: 2,569 passed before, 2,706 after the build, **2,709 after the review** (web 145). Nothing sent, no lock
written, no review run. Sonnet's report: `scratch/p2.5-s4-report.md` (gitignored).

- **Built:** `run/lock.py` (`lock`, `lock --write`, `lock-check`, now in `make check`, so CI runs it unedited: the
  workflow calls `make check` with `fetch-depth: 0`); `gate.check_official` with §10.1's five checks, all reported
  together; `gate.check_tag_checkout`; `official --arm {haiku,sonnet,opus,base} --dry-run` (bare `official` is now a
  usage error; without `--dry-run` it is refused before anything is read); `backends.check_official_calls`;
  `models-check` taking its path from `eval-v1.toml`'s `[inputs]`; `review.py` and its free `outline`; step 2's
  message fix. Tests: `tests/lock_tree.py` (a synthetic tree in `tmp_path`), `test_lock.py`, `test_gate.py` (the old
  "no lock" gate tests moved here; `test_the_real_lock_does_not_exist_yet` is **the test tag day rewrites**),
  `test_review.py`.
- **Checked by Opus on the real repository:** all 29 file hashes from `lock` (the dry run) equal `sha256sum`; both
  set hashes recomputed outside the module (prompt `ce8e5290...`, instrument `9eeabff7...`) equal `lock`'s; every
  frozen path clean against `HEAD` (`50f30cd`); `official --arm haiku --dry-run` refused with `NO_LOCK`; the
  `:latest` fix read live Ollama (below) and found the model, digest `2270a565...` equal to the settings file's.
- **Sonnet's choices, kept:** the test set's two files sit in `files`, not a set; `gate.request_settings(arm,
  EvalSettings)` maps the settings onto `AnthropicSettings` / `OllamaSettings`, and check 3 and the dry run's bodies
  both use it; `read_test_calls` is pinned by an AST test (every mention of the name in `run/`, with its function,
  equals `cli.count_tokens` and `cli.official`); the brief is the system message and the inputs one user message,
  each under `===== FILE: path =====`; `reasoning.exclude` still exists (read through Context7 at build: the text is
  left out, the tokens are billed and count against `max_tokens`) and is sent; `lock.json` is written read-only;
  `lock-check` also fails on an edited lock; `--line` takes 0-7; `batch_submit` takes `collect_command`. **Added
  beyond the prompt:** the tag guard refuses a `lock.json` not in `HEAD`; `review` also checks the $30 limit,
  refuses a ledger dated after today, prices output at the dearer of `completion` and `internal_reasoning` plus any
  request fee, and accepts only `finish_reason` `stop`; the end-of-file and whitespace fixers skip `review.py`'s
  saved files, so committing them cannot rewrite a read-only record.
- **Three fixes at review (Opus):** (1) **the official gate also refuses a lock that is not committed in `HEAD`**,
  as the tag guard already did: an untracked lock passes check 4 (tracked files only), and the commit each reply
  records would not hold it. (2) **The instrument set lists every file under `instrument/` except bytecode** (§9.1,
  dated): Python imports a compiled `parser.*.so` before `parser.py`, and a `.py`-only list would not see it (found
  by Sonnet, left open). Only `.py` files are there today, so no hash changed. (3) **`lock --write` also refuses a
  modified or untracked `uv.lock`**, whose hash the lock records with the commit. One test each. And `CLAUDE.md`'s
  line on official runs now says what `07` §14 has said since 12/06 (official runs from any commit whose frozen files
  match the lock; official scoring from the tag).
- **Where this doc was wrong:** §10.1 check 5 names `/api/show`, which returns no digest; the check reads
  `/api/version` and `/api/tags` through the existing `read_identity`. §8.3's outline is about 2.3 KB, not 6 KB.
  §10.2's ID check is not independent in the dry run (the expected IDs and the calls come from one read of one file);
  what proves the set is the SHA-256 match with the lock, plus `read_test_calls`' count of 210.
- **Found, his decision, before the lock: Ollama is 0.40.22, the settings file pins 0.40.21.** Read live
  (`/api/version`). 0.40.22 was published 2026-12-05 and **updated llama.cpp**, the engine that runs the GGUF, so the
  difference is not cosmetic. As things stand the `base` arm is refused at the gate. **Recommended:** turn off
  "Auto-download updates" (the Ollama app's Settings; present in both versions, read from Ollama's source at each
  tag), then reinstall 0.40.21 (`OllamaSetup.exe` is still on its GitHub release). The model store is kept across a
  reinstall; the digest is read again afterward. The alternative, re-running the free local proof on 0.40.22 and
  rewriting `eval-v1.toml`, means replacing a committed write-once file and amending `07`'s local-model row and the
  export record, which says 0.40.21.
- **Found and fixed by Sonnet, run code:** `eval-v1.toml` names `nc-qwen3.5-4b-base` without a tag, and Ollama lists
  it as `nc-qwen3.5-4b-base:latest` (as the bake-off's requests sent it). `read_identity` matched exactly, so the gate
  and Phase 3 would not have found the model. Now a name with no tag means `:latest`, for `/api/tags` and `/api/ps`.
- **Tag day, corrected:** Sonnet's list ran the four dry runs right after `lock --write`. There they are refused (the
  lock is not yet in `HEAD`, and the rewritten test is a modified tracked file). They belong where §11 puts them,
  step 8, from a worktree of the tag. The order up to `P`: `models-check` (his), Ollama settled, `lock`, Opus checks it
  against `sha256sum`, `lock --write` (his), `test_the_real_lock_does_not_exist_yet` rewritten, `make check`, `P`.
- **For step 5:** the four inputs are 52,704 characters (07 46,576; settings 1,574; pilot summary 2,217; outline
  2,337). The brief's room under the $0.25 cap is computed at step 5 from the price read live then.

**Step 4, the Ollama version (2026-12-13 ~9:31-9:50 AM; his decision, Opus's work).** C5 is in: `87533d5`. **His
call (~9:31 AM): stay on Ollama 0.40.22** ("I don't like the idea of going backwards"), over reinstalling 0.40.21.
- **The proof re-run on 0.40.22** (Opus, free, local, about 5 minutes):
  `measure-ollama --out docs/phases/evidence/phase-2.5/ollama-measure-export-0.40.22.json --settings
  benchmark/settings/bakeoff.toml --model nc-qwen3.5-4b-base --num-predict 8192 --proof-call
  trec-202175__NCT04284436__exc`. **Every result equals Phase 2's on 0.40.21:** all 14 over-long variants refused
  with HTTP 400; the proof call not refused, `prompt_eval_count` 1,930, window check `ok`, `eval_count` 8,192
  (`length`, as before; 203 seconds); the largest TREC call 5,760; all 22 window readings the same. Same model, digest
  `2270a565...`, `Q4_K_M`. Phase 2's proof stays where it is. (Phase 2's record did not say which settings file it
  ran with; seeds do not touch what the proof measures, so `bakeoff.toml` was used, and this time the command is
  recorded.)
- **A first run was discarded, uncommitted:** it read no window (`effective_ctx` null everywhere), because
  `truncation.effective_context` matched `/api/ps` names exactly, the same `:latest` problem Sonnet fixed in
  `backends.py`. Fixed (`backends.is_model`, shared; one test), the file deleted and the proof run again. The window
  check itself never used that reading (it uses the request's `num_ctx`), so the verdicts did not change.
- **Ollama echoes the untagged name:** one free 1-token chat with `nc-qwen3.5-4b-base` answered as
  `nc-qwen3.5-4b-base`, so `check_reply`'s model-mismatch rule will not refuse the official base arm's replies (the
  bake-off had always sent `:latest`, so this path was untried).
- **The version now comes from the proof, not the export record** (`run/eval_settings.py`): the record says, truly,
  that the export was made on 0.40.21. The proof is refused unless it passed and unless it measured the record's
  digest and quantization (seven tests). `LOCAL_PROOF` names the new file.
- **`eval-v1.toml` rewritten** (deleted, then `pilot-summary --write-settings`): exactly two lines differ from C4's,
  `ollama_version` (0.40.22) and `[inputs] local_proof`. The live identity equals the new file's. **`07` patched**
  (dated, status line and the local-model row).
- **His, before the tag:** in the Ollama app's Settings, turn off "Auto-download updates", and do not click "Restart
  to update" until Phase 4 is done.

**Step 5, the first review attempt and the fix (2026-12-13 ~10:00-10:45 AM).** `e760a0d` (the Ollama change) pushed,
CI green. **The brief** (`docs/phases/evidence/phase-2.5/review-brief.md`, Opus, 4,360 characters; it states one fact
the inputs do not carry: the local proof call ran to its 8,192 cap) and **the outline** (`instrument-outline.txt`,
2,341 bytes, written without a trailing blank line so the end-of-file fixer cannot change hashed bytes). A free dry
run of `review` priced it live ($4 / $20 a million, unchanged) at a worst case of $0.2488 against $0.25.

- **His run, ~10:17 AM (`scratch/run-review.sh`): the test call answered (18 reasoning tokens, $0.000936); the
  review came back EMPTY.** Gemini 4 Carbon spent all 6,500 tokens of `max_tokens` reasoning (`finish_reason`
  `length`, native `MAX_TOKENS`), although `reasoning.max_tokens` was 3,000. 17,788 input tokens. Charged $0.201152
  ($0.21 in the ledger, rounded up; with the test call, **$0.22 on line 7**). Both replies are kept raw in
  `docs/phases/evidence/phase-2.5/review/`. The reasoning came back encrypted, so nothing could be salvaged from it.
- **Why, read live afterward (OpenRouter's Gemini 4 migration guide, through Context7):** "**No reasoning budget.**
  `reasoning.max_tokens` does not set a thinking budget, and reasoning cannot be turned off. Use `reasoning.effort`."
  The public model list agrees: Carbon's `reasoning` entry is `mandatory`, efforts `high`, `medium`, `low`, and has no
  `supports_max_tokens`. **§2 of this doc (read 2026-12-10) was wrong for Gemini 4**, and step 4's prompt had Sonnet
  re-check `reasoning.exclude` but not the cap: Opus's miss, and the same lesson as `08`'s empty review. **The test
  call could not catch it:** it reasoned 18 tokens, far under its cap, so it showed nothing about whether the cap
  holds. The review was also served by another provider ("Google AI Studio", the test call by "Google").
- **The guide also says a length stop can be resumed:** the reply carries a continuation token
  (`reasoning_details`, id `gemini-continuation`); the same request, with the stopped turn appended and `max_tokens`
  set above the output so far, continues it.
- **The fix in `review.py` (Opus; his instruction, ~10:27 AM: fix it, no report pieced from fragments).** (1) **A
  reasoning cap is refused for a model the live list does not mark `supports_max_tokens`**: the command then needs
  `--reasoning-effort`, which is sent instead and is shown as not capping anything. Today's run would have been
  refused before any spend. (2) **A length stop with a continuation token is continued**, each step saved raw and
  charged (`review-2.raw.json`, ...), the visible text of every step joined, **each step sent only if its worst case
  fits what `--cap` has left**, counting all of `max_tokens` at the output price (fail closed: the guide reads it as
  cumulative, which would cost less); a step that writes more than its room stops the review; `--max-steps`
  (default 4). (3) **`review resume --out-dir DIR --cap --line`** continues a stopped review from its saved request
  and replies, with no test call. 18 new tests (65 in `test_review.py`), one of them reading today's real saved reply:
  it would resume at `max_tokens` 13,000, worst case $0.353. `make check` green, 2,735.
- **For his decision:** resume today's stopped review (`scratch/resume-review.sh`, `--cap 0.36`). Worst case $0.353;
  under the guide's reading about $0.20 (17,788 input tokens again, about $0.071, and at most 6,500 new output
  tokens, $0.13). That puts this review at up to $0.58 against the plan's "at most $0.25" (`03` line 7, §8.1): the
  line's $1.25 cap is unchanged, and at least $0.67 would stay for Phase 7's review.

**Step 5, the resume (2026-12-13 ~11:36 AM, his terminal, his yes to up to $0.36).** Step 2 ran: **$0.22716
($0.23 in the ledger; line 7 now $0.45)**. It finished reasoning (5,963 tokens) and **began the review** (about 537
visible tokens, starting "## 1. Verdict ... **Not safe to freeze yet.**"), then stopped at its room. The script then
refused step 3, as built. **Two facts read from the real steps, and the worst case corrected to them:** a
continuation **re-bills the last step's input and output as input** (step 2: 24,290 prompt tokens = 17,788 + 6,502),
which the estimate had missed (the over-pessimistic output figure hid it); and **`max_tokens` is cumulative** (step 2
stopped at exactly 6,500 new tokens under 13,000), so the worst case had been about double. Now: the input counted is
at least the last step's input plus output, the new output the step's room, and the check that a step writes no more
than its room stays. Two tests changed or added; `make check` green, 2,736. **Step 3's worst case: $0.2532**
((24,290 + 6,500) in, 6,500 out); `scratch/resume-review.sh` now `--cap 0.26`. This review would then total up to
$0.71 on line 7, leaving at least $0.54 for Phase 7.

**Step 5, a step past the cap asks again (2026-12-13 ~11:45 AM; his design, Opus had built a dead end).** He asked
why the script stops at the cap instead of re-estimating and asking him. It now does: a continuation step whose worst
case would pass the cap prints what has been spent, what is written so far and the step's new worst case, and asks
"Type yes to spend up to $X more on step N"; his `yes` raises the cap by exactly that amount, a `no` stops with every
step kept. The line's room and the $30 limit are checked first and are never raised by a `yes`. Three tests (68 in
`test_review.py`).

**Step 5, the review finished and resolved (2026-12-13 ~11:48 AM - 1:00 PM).** Step 3 (~11:48 AM, his terminal):
**$0.1137588, $0.12 in the ledger**; no reasoning, 4,142 answer tokens, `finish_reason` `stop`; 24,274 of its 30,790
input tokens were served from cache (about a twentieth of the price), which steps 1-2 were not. **The review:**
`review/review.md`, 15,727 characters, the three steps' text joined; **$0.543 billed, $0.57 on line 7** (each call
rounded up), against the plan's $0.25. Line 7 has $0.68 left for Phase 7.
- **Verdict "not safe to freeze yet", nine findings, each checked against the repository by Opus**
  (`docs/phases/evidence/phase-2.5/review-resolutions.md`): 3 confirmed (1, 4, 8; 9's six points), 5 partly right
  (2, 3, 5, 6, and 1's cause), 1 rejected as a fix (7). Two of the reviewer's failure scenarios were wrong on the code:
  temperature 0 is in the frozen request builder (2), and the bootstrap already handles zero denominators (6).
- **Finding 1 shown, not argued:** the proof call re-sent with the official local settings and its reply kept
  (`proof-call-0.40.22.raw.json`, SHA-256 `c8232344...`): a repetition loop inside the first criterion's reasoning.
- **His decisions (~12:52 PM): every recommendation, Option A for finding 1** (settings kept; the loop recorded; local
  comparisons read beside cut-off rates). Applied to `07` as dated patches (status line lists them); no frozen value
  changed. Finding 3's three exact values were Opus's, accepted with the rest.
- `tests/test_review.py` pins the finished record (three steps, the last `stop`, `review.md` their text joined).
  `make check` green, 2,738.

## 15. Decisions for him

Recommendations are Claude's; each decision is his. **All six DECIDED 2026-12-10 ~7:35 AM (his): (a), as recommended.**

- **D1. The pilot's fixed call** (finding 1).
  - (a) **Recommended: the TREC call with the most criteria at or below 29**, ties to the lowest request ID:
    `trec-202111__NCT00625846__exc` (3,656 tokens). It has exactly the test set's largest criterion count, so the
    pilot measures the reply `max_tokens` must hold; it is the bake-off's rule and call.
  - (b) As written: the call with the most criteria overall, `trec-202134__NCT04141696__inc` (141 criteria, 6,455
    tokens). It will very likely be cut off on every arm at both levels, spending each level's one allowed cut-off on
    a call unlike any test call.
- **D2. Which projection the effort rule reads** (finding 5).
  - (a) **Recommended: input counted exactly, thinking per call, visible output scaled to the test set's 1,094
    criteria, × 1.5** (§6.1). It projects the test set rather than the pilot's calls, which show about twice the
    criteria; the 1.5 margin stays.
  - (b) As decided: the pilot's cost per call × 210 × 1.5. Safe for the budget, but about 2× high on output, so it can
    choose `medium` when `high` fits.
- **D3. How the pilot is batched** (finding 3).
  - (a) **Recommended: six runs, one Batch per arm and level**, in the fixed order, each submitted only after the
    previous one's charge is in the ledger (enforced in code).
  - (b) Three Batches, one per arm, holding both levels: needs a run to carry two settings and request IDs that name
    the level, a change to the record format Phase 1 built, for fewer round trips.
- **D4. How `max_tokens` reads the pilot** (finding 4).
  - (a) **Recommended: 1.5 × max(the largest thinking + the largest visible reply to the 29-criterion call, the
    largest total output), up to the next 500** (§6.2). No ratio, so a 1-criterion reply cannot inflate it.
  - (b) As written: the largest visible tokens per criterion × 29: the rule the bake-off replaced.
  - (c) A fixed 8,000 (the cost model's ceiling row), refused only if the pilot shows a reply that would not fit:
    simplest, and the figure every line 2 number was priced at.
- **D5. The extra Haiku runs, by a rule written now** (§6.4).
  - (a) **Recommended: four extra if line 2's projection with them stays at or under $13.00, else one, else none**;
    his confirmation recorded either way.
  - (b) He chooses after the pilot, with the price in view. The runs cost pennies each, so the forking path is small;
    a rule still costs nothing.
- **D6. The reviewer** (§8.1). Its quality on this kind of read cannot be ranked from a price list; this is a judgment.
  - (a) **Recommended: `google/gemini-4-carbon`** ($4 / $20): `08`'s reviewer, whose reasoning found real faults;
    its reasoning can be capped directly. The tightest fit: 3,000 reasoning and 3,500 answer tokens inside $0.25.
  - (b) `google/gemini-4-neon` ($3 / $15): the same direct cap, about 60% more room (about 5,000 and 6,000), a
    mid-tier model by Google's own description.
  - (c) `openai/gpt-6.2-sol` ($2 / $10): a third vendor and the most room, but OpenRouter caps an OpenAI model's
    reasoning only through an effort level, so the guard against `08`'s empty reply rests on the test call alone.

## 16. Smaller choices made in this doc (any of them his to overrule)

1. **The pilot's seed, `20261210`**, and its pool (§5.1), chosen before any draw.
2. **Run IDs made from arm and level**, never typed, so the order check can find them.
3. **A level whose replies are incomplete is not assessable**, and the rule does not choose it (§5.4). **[Amended
   2026-12-10 ~8:30 AM (his): nor does it fall through to the next level; §6.1.]**
4. **Line 1's check is the worst case for the skeleton's commands too**, not only the pilot's: they are the same line.
5. **`score.py`, `fetch.py` and the inputs manifest are frozen** (finding 10).
6. **The local arms' seed is the evaluation seed, 20261202** (§6.5).
7. **The lock is JSON at `benchmark/lock.json`**, the path Phase 1 named, not TOML as Horizon Compact's was.
8. **The review's input tokens estimated at 2.5 characters a token**, since OpenRouter offers no free count.
9. **Ollama's automatic update turned off before the tag**, not before Phase 3 (finding 12).

## 17. Deliberately not in this phase

Everything in the scope doc's "Explicitly not in this phase", and also:
- **The official send path.** `official` without `--dry-run` is refused; Phase 3 builds the sending, the official
  runs' folder, the projection check against line 2 and whether the Opus arm is split into two Batches (finding 9).
- **Scoring any arm**, or running the analysis on any reply; the pilot's replies are read for format, length and cost
  only, never for accuracy (TREC has no criterion-level labels).
- **A change to the prompt or the parser**, whatever the pilot's replies look like. A format problem found in the
  pilot goes to him as a finding; `07` §5's last row says it would reopen the format for every arm at once.
- **The README's status line beyond Phase 2**, and anything bound for the site.

## 18. What is uncertain, named

- **How much Claude 5.5 thinks at `medium` and `high` on these calls.** The whole phase exists to measure it; two of
  the skeleton's Haiku replies at `medium` thought 0 and 906 tokens.
- **Whether a Batch at `high` on Opus finishes in minutes or hours**, and so how many sessions the six round trips take.
- **Which field carries OpenRouter's reported cost**, and whether Gemini 4 Carbon honors `reasoning.max_tokens` exactly
  (the test call checks the second).
- **Whether GitHub's tag rulesets and Software Heritage's save endpoint work today as they did on 2026-10-13.** Read
  again on tag day.
- **How the Windows app turns off Ollama's updates** (carried from Phase 2 §10.4).
- **Whether the pilot shows a format problem** on any arm, which would reopen `07` §5's format row before the tag.

## Sources checked live 2026-12-10

Anthropic's pricing page (`platform.claude.com/docs/en/about-claude/pricing`); OpenRouter's public model list
(`openrouter.ai/api/v1/models`); OpenRouter's reasoning-tokens guide through Context7 (`/websites/openrouter_ai`); the
saved skeleton replies' `usage` objects; `docs/spend-ledger.csv`; the TREC 2021 calls built by `all_trec_calls()`,
for counts only; `benchmark/testset/testset-v1.toml`; `docs/phases/evidence/phase-2/token-counts.json`; Horizon
Compact's Phase 3.5 IMPLEMENTATION doc, `protocol/gate.py`, `protocol/sets.py`, `prereg.lock` and `tag-record.md`.
