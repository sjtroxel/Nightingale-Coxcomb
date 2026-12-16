# Phase 3 — Official Runs, Arms 1-4 (v0.3): IMPLEMENTATION

> **Plan, and the as-built record as the build goes.** Written 2026-12-15, immediately before the build, from the
> approved scope doc `phase-3-official-runs.md` (its findings 1-7, Delivers 1-10, decisions 1-5, its amendment block
> and its "Left for the IMPLEMENTATION doc" list); `planning/07` (all of it, as locked); `planning/03` §3.1, §4, §4.1
> and §4.2; `planning/05` §3.1, §5.1 and §5.3; the Phase 4 scope doc's decision 2 (arm 5's cut rule); the Phase 1.5
> IMPLEMENTATION doc §3, §16 and §17; the Phase 2.5 IMPLEMENTATION doc (all of it) and its tag record; the code this
> phase builds on (`run/cli.py`, `run/spend.py`, `run/gate.py`, `run/backends.py`, `run/store.py`, `run/records.py`,
> `run/prices.py`, `run/lock.py`, `score.py`, and every module of `instrument/`); `benchmark/lock.json`,
> `benchmark/settings/eval-v1.toml`, `docs/spend-ledger.csv`, `docs/phases/evidence/phase-2/token-counts.json` and
> `local-token-counts.json`, `docs/phases/evidence/phase-2.5/pilot-summary.json`; and Horizon Compact's Phase 4 runs
> IMPLEMENTATION doc (§5.3 the record checks, §6.8 the reveal, §7 during the runs), read the same morning. Every
> outside fact below was checked live that day unless it says otherwise (§2). **APPROVED 2026-12-15 ~9:02 AM (his),
> D1-D7 all as recommended (§17); the amendments of §3 applied the same morning (step 0).**
> Each step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.

**The point of this doc, in his words (2026-12-15):** these runs are paid, and a run done wrong cannot simply be done
again. So everything that can be proved before a test patient is sent is proved first: on fakes, on GPT-4's saved
answers, and on a real, cent-sized rehearsal of the exact official send path against TREC patients (§9). Every
irreversible step comes after every check that could have caught a mistake in it.

## 1. What this phase delivers

**The four arms' answers to the test set, sent under `eval-v1` by code proved before the first send, and scored once by
analysis code that was frozen before any reply existed.** In detail:

- **The official send path**, which Phase 2.5 left closed: `official-submit` and `official-collect` for the Claude arms
  by Batch, `official-local` for the base arm, `official-probe` for the memorization probe, each behind the gate, each
  writing into `benchmark/runs/official/`, each reply carrying the lock's hash and its commit (§6-§8);
- **the line 2 spend check** that `spend.authorize` refuses today ("Phase 3's"), and the order check that makes
  "one arm at a time, cheapest first" code, not memory (§6.3, §6.4);
- **the rehearsal:** the same commands, the same code, the same gate, run for real against 5 TREC calls (Haiku by Batch,
  about a cent on line 1; the base model and the probe locally, free) before any test patient is sent (§9);
- **the scoring assembly**, the code that reads the official replies and hands them to the frozen parser, alignment,
  scorer, analysis and results writer, which the tag does not contain (finding 1); proved on GPT-4's saved answers
  end to end, and frozen by its own hash before the first official batch (§10, D2);
- **the runs:** the base arm, Haiku, Sonnet, Opus, the four extra Haiku runs and the probe (§4, §14);
- **the record checks** (§11), **the reveal** (the scoring, run once, §10.5), the results committed as data, the
  measured cost replacing line 2's estimate, and the plain-English explanation of paired tests (§15).

**Cost: line 2, projected $5.40 by `planning/03` §4.1's own rule (the pilot's cost per call × 210 × 1.5), $4.11 by the
pilot's scaled projection; cap $13.00.** Plus about $0.01-0.02 on line 1 for the rehearsal. The base arm and the probe
are free (electricity not counted). **No new money is needed if D1 is taken as recommended** (§6.5).

## 2. Facts checked live 2026-12-15

| Thing | Found | Checked against |
|---|---|---|
| **Batch prices, per million tokens** | **Haiku 5.5 $0.05 in / $0.25 out** (prompts up to 100,000 tokens; $0.25 / $1.25 above); **Sonnet 5.5 $1 / $5; Opus 5.5 $2 / $10.** Standard: $0.10 / $0.50; $2 / $10; $4 / $20. **Unchanged** from `benchmark/prices.toml` (`date_read` 2026-12-10, valid to 2027-01-09 under the runner's 30-day rule) | Anthropic's pricing page, `platform.claude.com/docs/en/about-claude/pricing` |
| **How long a Batch's results are kept** | "Batch results are available for **29 days after creation**." A Batch is "scoped to a Workspace" | the Batch processing page, `platform.claude.com/docs/en/build-with-claude/batch-processing` |
| How long a Batch may take | "Batches expire if processing does not complete within **24 hours**"; most finish in under an hour; **expired requests are not billed** | the same page |
| Limits on one Batch | 100,000 requests or 256 MB | the same page |
| **Batches and the spend limit** | "Because of high throughput and concurrent processing, **batches might go slightly over the spend limit** configured in the Claude Console for your Workspace." Nothing about what happens to the rest of a batch at a limit or at a zero balance | the same page |
| Order of results | "Batch results can be returned in any order"; match by `custom_id` (`^[a-zA-Z0-9_-]{1,64}$`). The runner already matches by `custom_id`, never position, and the longest test request ID is 33 characters | the same page; `backends.batch_collect` |
| What a Batch refuses | `stream`, `speed`, `fallbacks`, `max_tokens: 0`. We send none of them. The page does not mention `output_config.effort`; **the pilot proved it works by Batch** (Haiku thought 753 tokens a call at `medium`, 968 at `high`) | the same page; `pilot-summary.json` |
| **The ledger** | Spent **$1.73 of $30**: line 0 $0.97, line 1 $0.19, line 7 $0.57. Last Anthropic balance reading **$10.85 (2026-12-07)**, $0.19 charged since: **computed balance $10.66**. Last `month_spend` reading $0.04 (2026-12-07). Both readings are more than 7 days old, so **the first official submit will ask him for fresh ones** (the existing rule) | `docs/spend-ledger.csv`; `run/spend.py` |
| **Worst case per arm at `max_tokens` 6,000** (each request's counted input × 1.05 + 100, plus 6,000, at the Batch price) | **Haiku $0.3321; Sonnet $6.6422; Opus $13.2845.** Opus in two halves of 105: **$6.6411 and $6.6434** | the 210 saved counts per model, `docs/phases/evidence/phase-2/token-counts.json` (305,851 input tokens a model; counted at `medium`; the pilot billed identical input at both levels, 9,142 tokens, so effort does not change the count) |
| **Line 2's projection, `planning/03` §4.1's rule** (pilot cost per call at `high` × 210 × 1.5) | Haiku $0.1488; Sonnet $1.2302; Opus $3.4293; each extra Haiku run $0.1488. **All of line 2: $5.40** against its $13.00 cap | `pilot-summary.json`'s `mean_cost_per_call` |
| **The base arm can never fill its window** | The largest test prompt in the model's own tokenizer plus the reply cap is **10,122 tokens**, under `num_ctx` 16,384. So a looping reply stops at 8,192 output tokens as "cut off" (`07` §6.1) and cannot trip `WindowFilled`, which would stop the run past resuming | `docs/phases/evidence/phase-2/local-token-counts.json` (`proviso`) |
| **The base arm's speed** | The bake-off's 21 export calls: median 14.8 s, longest 93 s, 445 s in all; a looped call runs to 8,192 tokens in about 203 s. **210 calls: about 1-2 hours** (scaled: about 70 minutes, plus about 10 loops at about 3.5 minutes each) | `benchmark/runs/dev/bakeoff-export/`; Phase 2.5's proof call |
| The device | RTX 4050 Laptop GPU (6,141 MiB), Ollama 0.40.22 (the Windows app), driven from WSL | `benchmark/export/record.md`; `eval-v1.toml` |
| The test set | 210 calls, **53 patients**, 1,094 criteria shown; N = 959 scored | `testset-v1.jsonl`; `07` §4 |
| **Not checked today** | The Models API (needs his key: `models-check` on the morning of each batch day, §13); Ollama's live version and digest (the gate reads both at every local start) | — |

## 3. What writing this doc found, and the amendments

1. **The tag holds every piece of the analysis but nothing that joins them to the replies, so "official scoring runs
   only from a checkout of the tag" cannot be done as written.** `instrument/` has the parser (`anthropic_view`,
   `ollama_view`, `parse`), the alignment applier (`alignment.predictions`), the scorer, the analysis, the
   comparisons, cost and time, the probe's match rule and the results writer (`results_bytes`). **Nothing at
   `eval-v1` calls `results_bytes`, and nothing reads a run folder into the parser**: `score.py` scores only GPT-4's
   saved answers (Phase 1.5 doc §17 left "reply → parse → align → `Prediction`" for later; nothing later built it
   before the lock). The joining code must be written now, after the tag, and it decides real things: which record
   of a request counts, what a "no reply" record becomes, which usages are charged, which seconds are timed, which
   patients the probe samples from. **Written before the first official batch and frozen by its own hash then, it is
   in the same position the instrument was at the tag: complete before any reply exists.** It cannot go into
   `instrument/` or `score.py` (both are in the lock; adding a file changes the instrument set's hash and closes the
   gate). **D2.** Horizon Compact did not meet this: its `hc analyze` existed at its tag and ran from a worktree of it.
2. **`07` §14 puts the deviations log "at the end of this file", and the file is frozen.** `docs/planning/07-EVAL-SPEC.md`
   is hashed in `lock.json`; one byte appended fails `lock-check`, fails CI, and closes the gate for every arm. The
   log therefore lives in its own file, `benchmark/deviations-eval-v1.md` (smaller choice 1), and the first entry
   says why. `07` is never edited again; every later "patch to `07`" in this or any phase doc is an entry there.
3. **The Opus batch will not fit the balance.** Its worst case is $13.28; the computed balance is $10.66 and will be
   about $10.00 after Haiku and Sonnet at their projected costs. `spend.authorize` refuses it, correctly. Two ways
   through: top up (about $4-5 of his money, prepaid, later spent on the demo lines anyway) or split Opus into two
   Batches of 105 (each about $6.64, each fits, no top-up). **The split changes no answer and no cost; it adds one
   round trip.** The rest of v1's Anthropic spend (line 2 about $3-4 real, lines 5-6 about $5.60) fits inside the
   current balance, so with the split **v1 may need no top-up at all**. **D1.**
4. **The ledger is a tracked file, so every charge would close the gate until he commits.** Gate check 4 refuses any
   tracked file that differs from `HEAD`, and every collect appends a charge row to `docs/spend-ledger.csv` (and a
   fresh reading appends two rows at submit). As built, the second Opus half and each extra Haiku run would need a
   commit of one ledger row first: the tiny commits he does not want. **D6.**
5. **A Batch reply's commit is read at collect, not at submit.** `cli._collect` builds its context (`git_state()`) when
   he runs `collect`; a commit made while a Batch is open would be recorded as the commit that "ran" a request built
   before it. The official path records the commit and the lock's hash **at submit**, in the Batch record, and
   `official-collect` refuses unless `HEAD` still equals it (§6.6). The rule for him: **no commit while a Batch is
   open.** (`git_clean` stays false on every Batch reply, as on the pilot's, by construction; the record checks do not
   read it. See the 2026-12-11 memory about it.)
6. **Three published figures have no definition in frozen code, and they would be defined after seeing replies if
   left to the reveal.** The extra Haiku runs' "spread" (`07` §9 names it, nothing defines it); each arm's thinking
   and visible tokens (`07` §6.3, added 2026-12-13: "mean, median and largest", read from usage, but from which
   records?); and the frozen results schema has no slot for the four extra runs or the run log. All three are
   defined now, written by the scoring assembly into a second file, and frozen with it (§10.3, D4).
7. **The probe's request is not frozen.** `instrument/memorization.py` fixes which patients (given their IDs), where the
   cut falls and what matches; **not which patient set the IDs come from, how the first half is sent, or with what
   options.** A chat request ("continue this text") is not a continuation; a raw completion is. **D5**, decided before
   any note is read.
8. **A reply from a model other than the one requested stops a run past resuming** (`check_reply`, `ModelMismatch`,
   a `NotAnAnswer`). In a development run that was right; in an official Batch it would leave a paid arm stuck with
   no rule for that call. It has never happened (the skeleton's and the pilot's 32 Claude replies all answered as
   requested; no `fallbacks` is sent), so the rule is fixed now, before it could: **the call counts as "no reply"**
   (`07` §5: "an error, not an answer"; §6.1's kind for a request that got no answer from the arm), the record is
   kept, the run continues, and the record checks list it (smaller choice 6).
9. **The spend checks can reuse nothing from the pilot path's line handling.** `authorize` refuses every line but 1,
   and `record_charge` writes line 1 unconditionally (`spend.LINE`). Both take the line as a parameter; line 2's check
   is `planning/03` §4.1's projection, and lines 1 and 2 share the three money checks (§6.3).

**The amendments, applied at step 0 once he decides** (a dated block on the scope doc; dated patches to the docs named;
never to `07`, finding 2):
- **(A1, D2)** official scoring runs from a commit whose frozen files match `lock.json` and whose scoring assembly
  matches `benchmark/lock-scoring.json`, not from a checkout of the tag: scope doc Delivers 6 and DoD 5,
  `planning/05` §3.1's row, and a deviations-log entry standing in for `07` §14.
- **(A2, finding 2)** the deviations log's file: the deviations log's first entry; `planning/05` §3.1.
- **(A3, D1)** the Opus arm in two Batches: scope doc Delivers 2.
- **(A4, D4)** the extra Haiku runs' spread, defined: a deviations-log entry recording that `07` §9 is made exact here.

## 4. The run set, fixed now

Nothing in this table changes after the first official send. A stop or a fault changes when a call runs, never which.

| Run ID (`benchmark/runs/official/<id>/`) | Arm | Calls | How | Ledger |
|---|---|---|---|---|
| `eval-v1-base` | open base (`nc-qwen3.5-4b-base`) | the 210 | Ollama, one at a time | none |
| `eval-v1-probe` | open base, the probe | 10 note halves (§8) | Ollama raw completion | none |
| `eval-v1-haiku` | Haiku 5.5 (official) | the 210 | 1 Batch | line 2 |
| `eval-v1-sonnet` | Sonnet 5.5 | the 210 | 1 Batch | line 2 |
| `eval-v1-opus` | Opus 5.5 | the 210 | 2 Batches of 105 (D1 (a)), the test set file's order: the first 105, then the rest | line 2 |
| `eval-v1-haiku-run2` ... `-run5` | Haiku 5.5, the extra runs (`07` §9) | the 210 each | 1 Batch each | line 2 |

**Order:** the Claude runs strictly in the table's order, each submitted only after the previous one is complete
(every request a reply or a "no reply" record) and its charges are in the ledger; **enforced in code** (§6.4). The base
arm and the probe have no order against the Claude arms (they spend nothing), but **the base arm runs first** (smaller
choice 3), so a local fault is found before any money goes out. The probe runs after `eval-v1-base` is complete
(`07` §11: "after its official run").

**Settings:** every value comes from `eval-v1.toml` through `gate.request_settings`, never typed: effort `high`,
`max_tokens` 6,000; the base arm's model, digest, Ollama 0.40.22, `num_ctx` 16,384, `num_predict` 8,192, seed
20261202, `top_k` 20, `top_p` 0.95, `presence_penalty` 0, thinking off; temperature 0 and the Claude arms' absent
sampling parameters from the frozen request builder.

## 5. The layout

```
benchmark/runs/official/<run-id>/          NEW: the official runs (§4); write-once records, as the dev runs are
benchmark/runs/dev/rehearsal-<arm>/        NEW: the rehearsal's runs (§9), TREC patients only
benchmark/lock-scoring.json                NEW, written once before the first official batch: the scoring
                                           assembly's hash (D2)
benchmark/deviations-eval-v1.md            NEW: the deviations log (finding 2)
benchmark/results/eval-v1.json             NEW at the reveal: schema v1, `results_bytes` (frozen writer)
benchmark/results/eval-v1-extras.json      NEW at the reveal: the run log, the Haiku runs' spread, tokens (§10.3)
src/nightingale_coxcomb/assemble.py        NEW: the scoring assembly (§10); imports instrument/ and fetch only
src/nightingale_coxcomb/run/official.py    NEW: the official send path, the order check, the status, the rehearsal
src/nightingale_coxcomb/run/probe.py       NEW: the probe's requests (§8)
src/nightingale_coxcomb/run/record_checks.py  NEW: the record checks (§11)
src/nightingale_coxcomb/run/cli.py         official-submit, official-collect, official-local, official-probe,
                                           official-status, lock-scoring, record-checks; `official` without
                                           --dry-run still refused; models-check --out
src/nightingale_coxcomb/run/spend.py       authorize(line=...) for lines 1 and 2; record_charge(line=...)
src/nightingale_coxcomb/run/gate.py        check 4 allows appended ledger rows (D6); check_scoring (D2)
src/nightingale_coxcomb/run/backends.py    the Batch record carries the submit's commit and lock hash; official
                                           mode keeps a model-mismatch reply and goes on (finding 8)
src/nightingale_coxcomb/run/records.py     BatchRecord's two optional fields; Provenance.lock_sha256 written
Makefile                                   results-check (the assembly's output against the committed file,
                                           once the file exists; Phase 6's CI check builds on it)
docs/phases/evidence/phase-3/              models-check-<date>.json, run-log.md, record-checks.md, summary.md,
                                           rehearsal.md, projection.md
docs/paired-tests-explained.md             NEW, the plain-English explanation (§15)
```

**`assemble.py` sits beside `score.py`, outside `instrument/` and outside `run/`:** it imports `instrument/` and `fetch`
only, reads every file itself (reply records as plain JSON, the test set's lines, the alignment map and the exclusion
list through the frozen readers), and so its hash, with the lock's, covers everything a published figure depends on.
`tests/test_architecture.py` gains the rule, dated.

## 6. The Claude arms: the official send path

### 6.1 The commands

- **`official-submit --run eval-v1-haiku`** (paid, his terminal). The run ID is one of §4's, never free text; the arm
  and the calls follow from it. In order, refusing at the first failure, **everything before the key prompt**: the
  key-variable refusal; the gate (`gate.check_official`, its five checks, with D6's ledger rule); the scoring
  assembly's hash against `lock-scoring.json` (D2: no official batch before the assembly is frozen); the order check
  (§6.4); the test calls read through `read_test_calls` and checked by `check_official_calls` (exactly the frozen
  210; for an Opus half, exactly that half); resume (calls with a reply file are skipped); no open Batch; the price
  file. **Then** the key (`getpass`), the free counts, the spend checks (§6.3), the printout, the typed `yes`, and the
  submit (`backends.batch_submit`, unchanged but for the two fields of §6.6).
- **`official-collect --run eval-v1-haiku`** (his terminal): refuses unless `HEAD` equals the commit the open Batch
  recorded at submit and the frozen files still match the lock; then `backends.batch_collect` as built (every result by
  `custom_id`, write-once, an interrupted collect resumable); then the charge to **line 2**, named by the Batch's ID so
  a re-collect never charges twice. An unfinished Batch prints its counts and writes nothing.
- **`official-status --run eval-v1-haiku`** (free, no key, sends nothing): replies, "no reply" records, attempts, open
  Batches, the lock hash and commit on every record, the answering model on every reply, **stop reasons and the
  parser's outcome kinds as counts**. **Never a label, a judgment or an accuracy:** nothing in this phase computes one
  before the reveal (§10.5).
- **`models-check --out docs/phases/evidence/phase-3/models-check-<date>.json`** (free read, his key): the morning of
  every day a Batch is submitted. A model whose `lifecycle` is not `active`, or that is missing, stops the arms that
  have not run (`planning/04` §1.9; a model withdrawn mid-arm is reported as a partial arm, never finished on another).

### 6.2 What each reply carries

Every official reply's provenance has **`lock_sha256` = the SHA-256 of `lock.json`'s bytes** (the gate's return value;
`None` on every reply until now) and **`git_commit` = the commit at submit** (§6.6). The run folder's `run.json` pins
the arm's settings as for every run. Request bodies are saved beside their replies, as for every run (Phase 1
amendment item 10).

### 6.3 The spend checks

`spend.authorize(line=...)` accepts lines 1 and 2 and nothing else:

| Check | Line 1 (the rehearsal) | Line 2 (the official arms) |
|---|---|---|
| against the line's room | the true worst case (as built for the pilot) | **the projection, `planning/03` §4.1:** the pilot's mean cost per call for that arm at `high` (`pilot-summary.json`) × the Batch's requests × 1.5, against $13.00 less line 2's charges |
| against the computed balance | the true worst case | the true worst case |
| against the workspace's room ($19 a 31-day window) | the true worst case | the true worst case |
| against the organization's room ($20 a calendar month, his reading) | the true worst case | the true worst case |
| fresh Console reading | as built: older than 7 days, from an earlier month, or the worst case over half of the balance or the organization's room | the same |

The printout names which check governs each line. **The two monthly limits are constants** (`WORKSPACE_LIMIT`,
`ORGANIZATION_LIMIT`); if a batch does not fit, the fix the refusal prints is his: raise that limit in the Console, then
a dated edit to the constant (scope decision 3). **The balance is never topped up past about $19.78** (`planning/03`
§4.1); with D1 (a), it should not need topping up at all.

**What the checks will ask, on the figures today** (his other projects' spend this month is unknown until he reads it):

| Batch | Worst case | Projection | Computed balance before it (projected) | Fresh reading asked? |
|---|---|---|---|---|
| `eval-v1-haiku` | $0.33 | $0.15 | $10.66 (less his other projects' spend since 12/07) | **yes**: the readings are 8 days old |
| `eval-v1-sonnet` | $6.64 | $1.23 | about $10.57 | **yes**: the worst case is over half the balance |
| `eval-v1-opus`, half 1 | $6.64 | $1.71 | about $10.00 | yes, same reason |
| `eval-v1-opus`, half 2 | $6.64 | $1.71 | about $9.13 | yes, same reason |
| each extra Haiku run | $0.33 | $0.15 | about $8.26, then less | no, unless 7 days pass |

A fresh reading takes ten seconds: the Console's billing page, two numbers, typed at the prompt. The table is a
projection; the runner computes the real figures from the ledger at each submit.

### 6.4 The order check (`official.refuse_out_of_order`)

Before the key prompt: every run before this one in §4's Claude order is **complete** (every one of its calls has a
reply or a "no reply" record, and no Batch is open) and **charged** (every collected Batch of it is named in a ledger
charge row). The same rule the pilot's `refuse_out_of_order` enforced, over the official order. For `eval-v1-opus`,
half 2 is refused until half 1 is complete and charged.

### 6.5 Opus in two Batches (D1)

Recommended (D1 (a)): **the first 105 calls in the test set file's order, then the other 105**, as two Batches of one
run. The runner already holds several Batches per run (a transport resubmission is one), the record of each is its own
`batch-<n>.json`, and the frozen time code takes a tuple of turnarounds (`costs.batch_time`). Opus's time is reported as
its two Batches' turnarounds, and the methods page says why it was split (money, decided before any reply). Nothing a
model sees differs.

### 6.6 Commits, the ledger, and an open Batch

- **At submit** the Batch record gains `git_commit` and `lock_sha256` (two optional fields, so every earlier record
  still loads), and every reply of that Batch carries them.
- **No commit while a Batch is open.** `official-collect` refuses if `HEAD` moved, naming both commits. (A commit made
  by mistake is undone with `git reset --soft` to the recorded commit, nothing lost, then the collect runs.)
- **The ledger** (D6, recommended (a)): gate check 4 allows exactly one tracked difference, `docs/spend-ledger.csv`,
  and only when `HEAD`'s version of it is a byte-for-byte prefix of the file on disk (rows appended, nothing changed).
  So Opus's second half and the extra runs need no ledger commit in between.
- **Doc edits** (START HERE, the run log) are held, uncommitted and stashed if need be, until a Batch is collected,
  and folded into the next real commit. Any other tracked change closes the gate, as it should.
- **A backup commit after each arm is recommended, not required:** the run folders are paid data, and until they are
  pushed they exist only on this laptop.

### 6.7 What stops a Claude run, and what follows

| Stop | Meaning | What happens |
|---|---|---|
| a Batch still processing | not ended yet | `official-collect` prints the counts; run it again later (results kept 29 days; collect the same day) |
| `expired` or `errored` (not `invalid_request_error`) | transport failure (`07` §6.2) | an attempt record; the next `official-submit` resends exactly those requests, identical, checked again; after the 4th attempt, "no reply" |
| `invalid_request_error` | our request | `RequestRejected`, the run stops; diagnose. A fix to run code is logged; **a fix that would change a request's bytes is a frozen-instrument change, so `eval-v2`, not a resume** (the rehearsal exists to find this first) |
| a reply from another model | not the arm's answer | kept, counted "no reply", listed; the run goes on (finding 8) |
| `refusal`, `max_tokens`, an unparseable reply | the arm's answer | **never retried**, never a stop; scored as `07` §6.1 says |
| a spend check refuses | money | nothing sent; the printout says which check and the fix |
| a model not `active` at `models-check` | `planning/04` §1.9 | the arms not yet run stop; reported to him |

## 7. The base arm (`official-local --run eval-v1-base`)

Free, his terminal or Claude's (it sends nothing that costs money, and the scope rule "no paid call without his yes"
does not reach it; **he starts it**, since it occupies his laptop for an hour or two, plugged in and awake).

- **Before the first call:** the gate with `--arm base` (its check 5 reads Ollama's version and the model's digest
  live, `/api/version` and `/api/tags`, and refuses anything but 0.40.22 and `2270a565...`); the scoring assembly's
  hash; `check_official_calls`; `run.json` pinned.
- **The calls:** `backends.run_ollama` as built: one call at a time, in the test set file's order, each request saved
  before it is sent and each reply saved before anything reads it; **the identity re-read after every call**, and any
  change of version or digest stops the run (`OllamaChanged`; scope Delivers 3); `/api/ps` read after each call for the
  memory record; the truncation check on every reply.
- **A transport failure** (Ollama stopped, a timeout at 900 s): an attempt record and the run stops; he restarts Ollama
  and runs the same command, which resumes. After the 4th failed attempt at one call, "no reply" (`07` §6.2).
- **Ollama refuses a prompt as too long (HTTP 400)**, or **a reply fills the window**: both are impossible by §2's
  figures (10,122 of 16,384). If either happens anyway, **the run stops and is never resumed past it** (scope finding
  6): it is an instrument fault, logged as a deviation, and goes to him.
- **A loop** (a reply that runs to 8,192 tokens, `done_reason` `length`) is the arm's answer, "cut off", never retried.
  About 1 in 22 TREC calls looped in testing; about 10 are expected here.
- **His laptop:** plugged in, sleep off for the run, no Windows update or Ollama "Restart to update" until Phase 4 is
  done. A sleep or restart mid-run is a transport failure; the run resumes.

## 8. The memorization probe (`official-probe --run eval-v1-probe`, D5)

After `eval-v1-base` is complete. Free, about a minute.

- **Which patients:** `memorization.probe_patients` over **the 53 test patients** (every patient in the test set file;
  each keeps at least 3 scored judgments), seed 20261202 (the frozen code's own). Their order as sampled.
- **The note:** each patient's numbered sentences **as the test set shows them to every arm** (the numbering the label
  file uses, `07` §5), numbers removed, split by the frozen `split_note`. An unprobeable note is reported as not
  probed by patient ID, never replaced (the frozen rule).
- **The request (D5 (a)):** Ollama's `/api/generate` with **`raw: true`** (no chat template, so the model continues the
  text rather than answering a request about it); the prompt is the first half's sentences joined by single spaces;
  options as the base arm's (seed, `top_k`, `top_p`, `presence_penalty`, `num_ctx`), temperature 0, **`num_predict` 50**
  (`07` §11: 50 tokens). The gate's base-arm checks run first; identity re-read after every call.
- **The match** is the frozen `match_continuation` (10 or more consecutive words shared with the held-back half,
  anywhere), applied at the reveal by the assembly, not by the probe command. The probe command never prints a
  continuation or a note: it prints counts and request IDs only.
- **Its result is published either way** (`07` §11, as narrowed: a match is evidence the model saw the 2016 notes).

## 9. The rehearsal (D3)

**The point:** every path a test patient will travel, travelled first by TREC patients, for real, on the code that
will send the official runs. The official commands take **`--rehearsal`**, which changes exactly four things and
nothing else: the calls (**the pilot's 5 TREC calls**, `pilot.toml`, the 29-criterion call included), the folder
(`benchmark/runs/dev/rehearsal-<arm>/`), the call check (`check_calls`, TREC only, instead of `check_official_calls`),
and the ledger line (**1**, the true worst case). The gate, the scoring-assembly check, the order logic, the Batch
records' commit and lock fields, the provenance, the collect, the charge, the status and the record checks all run
unchanged.

| Rehearsal | What it proves | Cost |
|---|---|---|
| `official-local --rehearsal` | the gate's live Ollama checks; the identity re-read; provenance with `lock_sha256`; resume (he stops it once with Ctrl-C mid-run, then resumes) | free |
| `official-probe --rehearsal` (5 TREC notes, the same request shape) | that `raw: true` continues text on this model and Ollama version, and stops at 50 tokens | free |
| `official-submit --rehearsal --run rehearsal-haiku`, **as two Batches** (3 calls, then 2), each collected | the Batch path end to end, the split, the order check between halves, the commit rule, the line charge, D6's ledger rule | about $0.01-0.02, line 1 (room $1.06) |
| `official-status` and `record-checks` on the rehearsal folders | the checks pass on good records and name what they check | free |
| the assembly over the rehearsal's replies, **parse and alignment only** | the reply records' shape is what the assembly reads (TREC has no criterion labels, so nothing is scored) | free |

**A rehearsal finding is fixed before any official send**, as run code, and the rehearsal run again under a new run ID
if the fix touched its path. Written up in `docs/phases/evidence/phase-3/rehearsal.md`.

*Patched 2026-12-16 (as built; §16b item 1, §16d):* there is no `--rehearsal` flag on the `official-*` commands; the
rehearsal is its own run IDs (`rehearsal-base`, `rehearsal-probe-2`, `rehearsal-haiku`), and the table's commands
read `--run <that ID>`. The record checks do **not** run unchanged: they have a rehearsal mode,
`record-checks --rehearsal` (its three runs in `benchmark/runs/dev/`, money on line 1, no scoring lock required,
print only). `rehearsal-probe` is superseded by `rehearsal-probe-2` (its run record lacked the probe's options); its
folder stays.

## 10. The scoring (D2, D4)

### 10.1 The assembly (`assemble.py`)

A pure pipeline from the official run folders to the two results files, every figure computed by frozen code:

1. **Read** each official run's reply records (plain JSON; the record's own `outcome`, `reply`, `provenance`).
   **Which record counts for a request: its one reply file** (the store allows one), whatever its outcome. A reply
   whose `answering_model` differs from the run's model counts as "no reply" (finding 8). Attempt files are never
   scored; they are counted in the run log.
2. **View and parse** with the frozen `anthropic_view` / `ollama_view` and `parse(view, kind=, criterion_count=)`, the
   kind and criterion count from the test set's own line for that request ID. A "no reply" record becomes the parser's
   "no reply" outcome for every criterion of the call.
3. **Align** with the frozen `alignment.predictions` over `alignment-v1.jsonl`, after `check_map`; **score** with the
   frozen `score` over the label file's judgments less `exclusions-v2.toml` (`exclusions.apply`): N = 959.
4. **Analyse** each arm (`analyse`, the one shared `Redraws`, seed 20261202), the floor, GPT-4's re-score, **compare**
   (`compare`: P1 and P3 at 98.3% with their wording, P2 absent and named, every secondary at 95% with the GPT-4
   caveat), the smallest detectable difference before and after.
5. **Cost and time** (frozen `costs`): each Claude arm's cost from its replies' billed usage, at the Batch and the
   standard price from `prices.toml` (`claude_cost`), over N; each Claude arm's time as its Batches' turnarounds
   (`batch_ended_utc` less `batch_created_utc`; a resubmission's Batch included); the base arm's `local_time`:
   **each call's seconds less its own `load_duration`** (so a reload after a resume never inflates a call), the load
   apart as **the largest single `load_duration` of the run** (the cold load), the device as §2 names it.
6. **The probe** (frozen `split_note`, `match_continuation`, `summarize_probe`) over `eval-v1-probe`'s replies.
7. **Write** `benchmark/results/eval-v1.json` with the frozen `results_bytes` (official runs only: `claude-haiku-5-5`,
   `claude-sonnet-5-5`, `claude-opus-5-5`, `open-base`, `gpt-4` as reference), and `eval-v1-extras.json` (§10.3).
   **Both write-once.** A `--check` mode builds the same bytes in memory and compares (Phase 6's CI check).

### 10.2 Proved before any official reply exists (no label of a test reply is ever needed to test it)

- **The known answer, end to end:** constructed reply records for the 210 test calls whose JSON carries **GPT-4's saved
  labels and sentences** on every mapped criterion (and a valid label on every unmapped one), run through the whole
  assembly as if they were an arm: accuracy over N must be **842 of 959**, ruling-out recall **27 of 32** and precision
  **27 of 40**, exactly `07` §4 and §6.3's measured figures, and every figure equal to `reference-gpt4.json`'s for the
  959. **The floor the same way:** the constant-per-type answers as constructed replies must give **624 of 959**.
- **Every failure kind through the assembly:** a "no reply" record, a cut-off reply, a refusal, an unparseable reply,
  a missing criterion, a model-mismatch reply: each lands on every criterion of its call as `07` §6.1 says.
- **Cost and time** on constructed usages and Batch times, checked against `run/prices.cost` with `billed_tokens`'s
  rule (they must agree exactly), and the local time's load rule.
- **The probe** on constructed notes and continuations: a match, a non-match, an unprobeable note.
- **Determinism:** the assembly run twice gives identical bytes; the extras file has no time, path or host in it.

### 10.3 The extras file (`eval-v1-extras.json`, D4)

Defined now, written by the assembly, frozen with it:

- **The extra Haiku runs (D4 (a)):** for each of the five Haiku runs (the official one and runs 2-5), accuracy over N
  with its 95% interval (the frozen `analyse`); **the range** (largest less smallest accuracy over N); and **the share of
  the 959 judgments on which all five runs agree** (all correct or all wrong), with its count. Descriptive; no
  comparison uses it; the official Haiku figures everywhere else are run 1's (`07` §9).
- **Each arm's tokens** (`07` §6.3, 2026-12-13): thinking and visible output (output less thinking) per call, **over its
  reply records with usage** (a "no reply" has none and is left out, counted): mean, median and largest. The base arm:
  `eval_count` (thinking is off), and `prompt_eval_count`'s largest.
- **The run log's counts:** per run, Batches (with IDs and turnarounds), attempts by kind, "no reply" calls, stops and
  resumes (from the records; the prose log is `run-log.md`).

### 10.4 Frozen before the first official batch (D2 (a))

`lock-scoring` (free) prints the SHA-256 of `assemble.py` and of every other file the assembly reads that `lock.json`
does not already hash. The label file (through the manifest), the alignment map, the exclusion list and the test set are
all in `lock.json` already, so today that list is `assemble.py` alone; the build confirms it. **`lock-scoring --write`** writes `benchmark/lock-scoring.json` once (refused if it exists, or if any named file
is untracked or modified), recording also the commit it was written from and the main lock's SHA-256. `prices.toml` is
**not** frozen by it: the price on the run date is read and recorded (`07` §8), and a price change between runs would
be published, not hidden. `make lock-check` also checks `lock-scoring.json` once it exists. **Every official command
refuses unless it matches** (§6.1), so no official reply can exist before the assembly is fixed.

### 10.5 The reveal

**After the last run and the record checks, once.** He runs `python -m nightingale_coxcomb.assemble write` from a
checkout whose frozen files match `lock.json` and whose assembly matches `lock-scoring.json` (`gate.check_scoring`, the
tag guard's sibling; the command refuses otherwise). It writes the two results files and prints
`docs/phases/evidence/phase-3/summary.md`'s table for him to read: per arm, accuracy over N with its interval and
count, the cut-off rate, the floor beside it, P1 and P3 with their wording, cost per 1,000 judgments, and time. **This
is the first time anyone sees a score.** Claude's honor statement in the close: no score computed or read before it,
and anything seen by accident disclosed.

If the assembly fails at the reveal (a bug the tests missed), the fix is run code, logged, `lock-scoring.json`
superseded by `lock-scoring-2.json` with the reason (never overwritten), and the reveal run again; if the bug was
seen only because a figure looked wrong, that is said in the log. A bug in frozen `instrument/` code is `07` §14's
case: every arm re-scored, both sets of numbers published.

## 11. The record checks (`record-checks`, scope Delivers 8)

Free, read-only, run after the last run and before the reveal. Writes `docs/phases/evidence/phase-3/record-checks.md`
(counts, IDs, hashes, dates; **never a label, a judgment or a score**). Each check is tested on a fixture built to break
it.

| Check | Passes when |
|---|---|
| **Lock** | every official reply's `lock_sha256` equals `lock.json`'s SHA-256, and its `git_commit` is a commit whose frozen files match the lock |
| **Complete** | every run of §4 has, for each of its calls, exactly one reply or "no reply" record, and no open Batch |
| **Model** | every reply's requested model is its run's; answering models listed; any mismatch named (finding 8) |
| **Settings** | every run's `run.json` equals `gate.request_settings` for its arm |
| **After the tag** | every official record was written after the archive's visit, 2026-12-14T14:42:27Z |
| **Test patients only where they belong** | no `sigir-` request ID under `benchmark/runs/dev/`; no TREC request ID under `benchmark/runs/official/` |
| **The local identity** | every `eval-v1-base` and `eval-v1-probe` reply carries Ollama 0.40.22 and digest `2270a565...` |
| **The money** | line 2's ledger charges equal, Batch by Batch, the sum the replies' billed usage implies, each rounded up to the cent as charged |
| **The records were never edited** | `runs-check` passes |
| **Frozen files** | `lock-check` passes on the tree that ran the check |

*Patched 2026-12-16 (as built, §16d):* **Settings** also covers the probe's `probe-run.json`: its `settings` equals
the base arm's and its `probe` key equals what the probe sends (`num_predict` 50, `raw` true, temperature 0).
**The records were never edited** also fails if any file under the checked runs' folders is untracked (`runs-check`
cannot vouch for a record git has never held). **Every passing check names what it read** (records per run, files
scanned, frozen files counted), so a pass on no records cannot look like a pass on all of them (the rehearsal's
finding 1). The rehearsal mode is `record-checks --rehearsal` (§9's patch).

## 12. The deviations log (`benchmark/deviations-eval-v1.md`)

Created at step 0, newest last, one entry per deviation: the date, what changed (file and commit), why, and **its
effect on the runs** ("none", or which runs ran before and after it). The first entries: this file's own location
(finding 2); official scoring from a matching commit rather than the tag (A1, D2); the extra runs' spread defined
(A4, D4). A run-code fix during the runs gets an entry; **a fix is made only for an infrastructure fault, never because
of what a model answered** (Horizon Compact's rule). The methods page (Phase 6) publishes the log.

## 13. Before the first official batch (scope Delivers 1)

Each item recorded in `docs/phases/evidence/phase-3/projection.md` before `official-submit` is first run for real.

1. **The rest of v1's spend, projected** (D7): spent $1.73; line 2 $5.40 by `03` §4.1's rule ($4.11 by the pilot's
   scaled projection); lines 3-4 $4.33 central against their pooled $8 cap; line 5 $0.50; line 6 $5.10 central against a
   $5.00 cap (one Sonnet demo build if the first costs over $2.50, already cut item 3's rule); line 7 $0.43 planned of
   $0.68 left. **Central total about $17.49 by `03` §4.1's rule, about $16.20 by the scaled one; at every cap, $29.97.**
   **No cut is forced:** the $15 re-plan point is crossed at the demo's Sonnet builds (line 6), as `03` §4 already says,
   and every line fits under the $30 at its cap.
2. **Arm 5's cut rule confirmed** as the Phase 4 scope doc writes it (its decision 2: five recorded facts, none reading
   an arm's score), on the date the calendar check moved it to, **Monday 2027-01-04** (`planning/05` status line,
   2026-12-06). Phase 3 now finishes about three weeks before that, so arm 4's score will be known then; the rule
   reads none of it, which is why it was written on 12/06.
3. **The price file re-read** that morning (§2 checked it today; unchanged).
4. **`models-check`** that morning (§6.1): all three IDs `active`.
5. **Ollama** read by `make doctor`: 0.40.22, and `nc-qwen3.5-4b-base` at `2270a565...` (the gate re-reads both).
6. **The rehearsal written up** (§9) and every finding fixed.
7. **`lock-scoring.json` committed** and CI green on it (§10.4).

## 14. The runbook

His terminal throughout for anything that needs his key or spends; Claude reads each result back before the next
step. **One command at a time; each step names the line to look for.** The exact commands are written into
`scratch/phase-3-runbook.md` at step 4, after the code exists, and read back against this list.

1. The base arm: `official-local --run eval-v1-base` (about 1-2 hours); `official-status`; then `official-probe --run
   eval-v1-probe`. *(Optional backup commit.)*
2. `models-check --out ...`; `official-submit --run eval-v1-haiku` (fresh reading; `yes`); `official-collect` until it
   ends; `official-status`. *(Backup commit.)*
3. Sonnet, the same.
4. Opus half 1, then half 2, each submitted and collected before the next (D1). *(Backup commit.)*
5. `eval-v1-haiku-run2` to `-run5`, each the same. *(Commit.)*
6. `record-checks`; Claude reads them; any failure goes to him before anything else.
7. **The reveal** (§10.5); `summary.md`.
8. The measured cost into `planning/03` §4 line 2 (a dated patch), the $15 point checked against the ledger; the close.

**Round trips:** ~~six Claude Batches plus the four extra runs, ten in all~~ *(corrected 2026-12-16: §4's table gives
**eight Batches**: Haiku, Sonnet, Opus in two parts, and the four extra Haiku runs)*; the pilot's Batches each ended in about two
minutes. If they behave alike, steps 2-5 fit in one long session; at worst a Batch takes up to 24 hours. **During
every wait:** nothing is committed while a Batch is open (§6.6), and nothing is scored.

## 15. The plain-English explanation (`docs/paired-tests-explained.md`)

Paired tests (scope Delivers 10): why comparing two setups on the same judgments sees smaller differences than two
separate intervals; why the primary comparisons get a 98.3% interval (three tries at a 5% false alarm, split three
ways); what "not distinguishable on this benchmark" does and does not mean, with the smallest detectable difference;
and why the five Haiku runs measure Haiku's noise only. With a short check. Written as the reveal approaches, from
the frozen code, never from the results.

## 16. Definition of done, and the proof of each

| # | Scope doc item | Proof |
|---|---|---|
| 1 | Projection, any cut, arm 5's rule recorded before the first batch; IDs, prices, Ollama, digest checked | `evidence/phase-3/projection.md`, dated before the first `eval-v1-*` Batch's `created_utc`; `models-check-<date>.json` |
| 2 | Haiku, Sonnet, Opus answered under `eval-v1`, one at a time, cheapest first, each after its checks and his `yes`; every request a reply or a recorded failure | the run folders; the order check's tests; ledger rows naming each Batch; record checks "Complete" and "Lock" |
| 3 | The base arm answered on the locked model and version, truncation check on every call, none failing (or each logged) | `eval-v1-base`; record check "local identity"; the run log |
| 4 | The extra Haiku runs and the probe ran (or a cut recorded) | `eval-v1-haiku-run2`-`run5`; `eval-v1-probe` |
| 5 | The frozen analysis produced every figure, once, from a matching checkout (A1); results and raw replies committed | `eval-v1.json`, `eval-v1-extras.json`; `assemble check` passes; `lock-scoring.json` dated before the first official Batch |
| 6 | The record checks pass | `evidence/phase-3/record-checks.md` |
| 7 | Measured cost replaces line 2's estimate; the $15 point checked; under $30 by the ledger | the `03` patch; `make ledger-check` |
| 8 | `make check` and CI green; the paired-tests explanation exists | CI on the close commit; `docs/paired-tests-explained.md` |

## 16a. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-15 ~9:10 AM]** | He takes D1-D7; the amendments (§3) applied; the deviations log created | him; Opus | C1 (folded into C2 if he prefers) |
| 1 **[built 2026-12-15 ~9:05 AM-10 AM by Opus, his call ~9:28 AM; §16b]** | `run/official.py`, the line 2 checks, the order check, the commit rule, D6's ledger rule, the model-mismatch rule, `official-status`, `models-check --out`, `run/probe.py`, `record-checks`, the rehearsal's runs; tests on fakes | ~~Sonnet (from a `scratch/` prompt)~~ **Opus**; **a second, separate Opus reviews** | C2 |
| 2 **[built, same; §16b]** | `assemble.py`, its known-answer tests (§10.2), `lock-scoring`, `gate.check_scoring`, `make results-check`; tests | as step 1 | C2 |
| 3 **[done 2026-12-16: run 9:09-9:36 AM; findings 1-2 fixed, §16d; `rehearsal-probe-2` and `record-checks --rehearsal`, every check passed, ~12:44 PM]** | **The rehearsal** (§9), his terminal for the Batch; findings fixed | him; Opus reads back | C3 (with step 4); *his commit of the fixes and the records comes first, because the gate refuses a modified tracked file* |
| 4 **[done 2026-12-16: the scoring lock from `a56f8ae`, `projection.md`, the runbook; C3 `ea76a84` pushed, CI green ~1:17 PM]** | `lock-scoring --write`; §13's checklist; the runbook written | him; Opus | **C3, pushed, CI green: the last commit before a test patient is sent** |
| 5 **[done 2026-12-16 1:20-4:00 PM: the base arm, the probe and all eight Batches; line 2 $3.00; `run-log.md`]** | The runs (§14 steps 1-5) | him; Opus reads back | backup commits, his choice |
| 6 **[done 2026-12-16 ~4:01-5:00 PM: record checks, the reveal (his), the close; §16e]** | Record checks, the reveal, the cost patch, the explanation, the DoD audit, START HERE, ROADMAP, version 0.3.0 | Opus; him | C-close |

**The commits are his**, each after `make check`, `phase 3: ...`. **Model choice:** Sonnet for steps 1-2's code, Opus for
the reviews, the rehearsal read-backs and anything that goes wrong mid-run.

**Against the calendar:** the calendar check (`docs/phases/calendar-check.md`, 2026-12-06) put Phase 3's batches in
week 4 (12/28-01/03); the scope doc's own line said 12/21-12/27. Starting 12/15, about two weeks early by the calendar
check; build in one or two sessions, runs in one or two more.

*2026-12-15 ~9:05-9:26 AM, Claude's departure, then his decision:* steps 1 and 2 were built by Opus in the
session, not handed to Sonnet through a `scratch/` prompt as this table and his practice say, on Claude's own call
(the paid path), announced and not asked. He objected (~9:26 AM: he should have been asked first), then agreed
with the reason (~9:28 AM, his): **Opus finishes the paid-path code, and a second, separate Opus reviews it**
before his commit.

## 16b. As built (steps 1-2, 2026-12-15, before the second Opus's review)

**`make check` green: 2,798 passed** (2,738 before the phase), web 145. Nothing sent,
nothing committed, no money spent. Built in-session by Opus (§16a's note); **not yet reviewed**.

- **Code:** `run/official.py` (the run set, `CLAUDE_ORDER`, parts, `incomplete_reason`, `refuse_out_of_order`,
  `refuse_moved_head`, `pilot_cost_per_call`, the status); `run/lock_scoring.py`; `run/probe.py`;
  `run/record_checks.py`; `assemble.py`; in `run/`: `backends.py` (`Context.lock_sha256` and `official_ids`, the
  official guard in `check_calls`, `lock_sha256` in provenance, the Batch record's commit and lock hash, the
  model-mismatch rule), `records.py` (`BatchRecord`'s two optional fields), `spend.py` (`authorize(line, projected)`
  for lines 1 and 2, `projection`, `record_charge(line)`), `gate.py` (D6's ledger exception, `check_scoring_lock`,
  `check_scoring`), `lock.py` (`bytes_at`, `head_bytes`), `cli.py` (the commands below, `summary_lines`); the
  Makefile's `results-check` in `make check`; `lock-check` also checks the scoring lock once it exists.
- **Commands:** `official-submit --run ID [--part N]`, `official-collect --run ID`, `official-local --run ID`,
  `official-probe --run ID`, `official-status --run ID`, `lock-scoring [--write]`, `record-checks [--write]`,
  `reveal`, `models-check --out PATH`.
- **Tests (new files):** `test_assemble.py` (16: the GPT-4 known answer figure for figure, 842 of 959; the floor
  624; every failure kind; cost, time, the extras, the probe, the note reader), `test_official.py` (the run set and
  parts; the whole Claude order end to end on a synthetic locked tree; the commit rule; the model-mismatch rule;
  D6; the scoring lock; the base arm; the count retries; the summary), `test_probe.py`, `test_record_checks.py`;
  `test_spend.py` (line 2); `test_architecture.py` (the test-set reader rule moved to `_official_calls`;
  `assemble.py` stdlib-only and importing only `instrument/`, `fetch`, `score`).
- **Mutation checks, each caught by a test, each restored:** another model's reply read as an answer; the consent
  sentence kept in a note; no order check; no commit rule; the ledger allowed any change; no scoring-lock check.

**Where the build differs from this doc** (each his to overrule at review):

1. **No `--rehearsal` flag:** the rehearsal is its own run IDs (`rehearsal-haiku` in 2 parts, `rehearsal-base`,
   `rehearsal-probe`), into `benchmark/runs/dev/`. The same code paths; the run ID decides the four differences
   §9 names.
2. **The rehearsal does not require the scoring lock; it reports whether it is written.** §9 said it ran
   "unchanged"; but §16a writes the scoring lock *after* the rehearsal (step 4), so a rehearsal finding in
   `assemble.py` can be fixed before it is frozen. Every official run requires it.
3. **The reveal is the runner's `reveal` command**, which runs `gate.check_scoring` and then the assembly's writer;
   `python -m nightingale_coxcomb.assemble` offers `check` only, so the writing cannot skip the gate.
4. **Notes are cut at each next number, not at each line break** (found reading the rehearsal's real TREC notes,
   free: `trec-202146`'s note has a sentence holding a line break). The 53 test notes read identically either way.
5. **The live counts pause 0.2 s apart and a failed free count is tried 3 more times** (5, 20, 60 s) before the
   submit is refused; the saved Phase 2 count is printed beside the live one (smaller choice 4).
6. **A sampled probe note whose every attempt failed** is reported as not probed and named in the extras file
   (`probe_unanswered`); §8 did not say.
7. **Two faults found by the new tests and fixed:** the record checks crashed on a collected Batch whose billed
   reply was missing (now a "Money" problem, named); and a test's made-up Batch IDs held hyphens, which the
   ledger's Batch-name match reads as word boundaries. Real Batch IDs (`msgbatch_01...`) hold letters, digits
   and underscores only, so the ledger is unaffected; the tests now use that shape.

### 16c. The second Opus's review, and the fixes (2026-12-15 ~9:40 AM-10:30 AM)

A separate Opus session reviewed steps 1-2 from `scratch/p3-s1-2-review-prompt.md` (his choice: a fresh session of
his own). **It found no path that sends an official Batch past the gate, the scoring lock, the order check or the
money checks, and none that mixes test and TREC patients.** It found ten problems (F1-F10) and 18 real test gaps;
every one was checked against the code, and **his decision (~10:09 AM) was every fix, with F2 (b)**. The review,
its brief and its mutation script are in `docs/phases/evidence/phase-3/review/`; each finding, how it was checked
and what was done is in `docs/phases/evidence/phase-3/review-resolutions.md`. The ones that change what this doc
says:

- **F1, prices:** every official Batch records its prices at submit (in `batch-<n>.json`), and the charge, the
  record checks and the assembly read those; the assembly no longer reads `prices.toml`. §10.1 item 5, §10.3 and
  §11's Money row are read that way.
- **F2 (b):** a reply from another model is "no reply" at once (smaller choice 6), now logged as the deviations
  log's entry 4.
- **F4:** the moved-HEAD refusal (§6.6) says stop and ask; the recovery goes in the runbook.
- **F6:** the reveal (§10.5) refuses unless every record check passes.
- **F9:** `models-check` on each Batch day (smaller choice 10) is enforced by `official-submit`.
- **F3, F5, F7, F8, F10:** refusals and checks added where §6, §8, §10 and §11 already said they belonged.

**The reviewer's mutation script, rerun on the fixed code (~10:17-10:35 AM):** 57 one-line breaks; **47 caught, 6
survived, 4 no longer applied** (the fixes changed their lines), against 26 caught and 31 survived before. Of the 6:
three are the before-the-key checks that `batch_submit` and `authorize` repeat after the key (the review's T2), two
are equivalent (T3), and one (the ledger rule read as "contains" instead of "starts with") is now pinned by a test.
The 4 were broken by hand at their new lines: each caught. Every source and test file was hashed before the run
and found identical after it. **`make check` green: 2,824 passed** (2,798 before the fixes), web 145.

### 16d. The rehearsal's findings, and the fixes (2026-12-16)

The rehearsal ran 2026-12-16 9:09-9:36 AM CST (his terminal, at `cbad00d`; `docs/phases/evidence/phase-3/rehearsal.md`).
Every send path worked; $0.02 booked on line 1. Two findings needed code, built by Sonnet from
`scratch/p3-s3-rehearsal-fixes-prompt.md` and reviewed by Opus (~10:00 AM, no defect found); Opus then added the
third change below at review, his yes (~10:05 AM). Run code only: no frozen file and not `assemble.py`;
`lock-check` 29 match.

1. **The probe's run record states what it sends** (finding 2). `probe-run.json` gains a `probe` key,
   `{"num_predict": 50, "raw": true, "temperature": 0}`, built by `probe.probe_options()` from the same constants
   `body_for` sends; `settings` stays the base arm's. A folder with the old pin refuses to resume
   (`RunSetupChanged`), so **`rehearsal-probe-2`** is a new run ID (kind probe, arm base, base run
   `rehearsal-base`); `rehearsal-probe` stays in `SPECS` for `official-status`, and is not checked.
2. **`record-checks --rehearsal`** (finding 1). One `run_checks`, the mode carried in `Inputs` (`specs`,
   `money_line`, `require_scoring_lock`, defaulting to the official mode; `default_inputs(rehearsal=True)` sets all
   three and scopes the untracked-file search to the checked folders). The runs are `official.REHEARSAL_CHECKED`.
   `--write` is refused with `--rehearsal`; `reveal` calls the official mode only.
3. **Every passing check names what it read** (Opus, at review): the rehearsal's table read "nothing to report" for
   Settings, After the tag, the local identity and Test patients, which a pass on no records would also print. Now
   each states its counts per run.
4. **Two tests read the disk, not git** (found by Sonnet: `make check` was red, 2 failed, with the rehearsal's
   folders untracked on disk). `test_records.py`'s real-file test expected `run.json` in every `dev/` folder; it now
   skips probe folders (probe records are checked by `record-checks` and `runs-check`, not by that test).
   `test_pilot.py` treated every non-pilot collected Batch as older than the Batch times; now only `skeleton-batch`
   is, which the official folders would also have broken.

**Before any record exists for the new probe,** the print-only `record-checks --rehearsal` on the real records
(~10:10 AM) passed Lock, Model, Settings, After the tag, Test patients, the local identity, Money and Frozen
files, and failed exactly Complete (`rehearsal-probe-2` has no folder) and Records never edited (26 rehearsal
files uncommitted). **`make check` green, 2,846 passed** (2,825 and 2 failed before), web 145.

~~**Left, in order:** his commit of all of the above with the rehearsal's records; `official-probe --run
rehearsal-probe-2`, `official-status --run rehearsal-probe-2`; his commit of that folder; `record-checks
--rehearsal`, every check passed, its table pasted into `rehearsal.md`; then step 4.~~ **[done 2026-12-16]** His
commit `e1561e3` (the fixes and the rehearsal's records); `rehearsal-probe-2` sent 4, its record carrying the
probe's options; `official-status` 4 probe records, 0 failed; his commit `a56f8ae`; `record-checks --rehearsal` at
`a56f8ae`, **every check passed**, each naming its records (table in `rehearsal.md`). **Step 3 is done; step 4 is
next.** Finding 3 decided (his, ~12:57 PM): no code change, stated in the methods. His call: the docs commit is
folded into C3 (safe: `lock-scoring --write` checks only `assemble.py` and `lock.json`, and no gated command runs
before C3). Added for C3: both pre-commit fixers exclude `benchmark/lock-scoring*.json`, written read-only by
`store.write_once` (`end-of-file-fixer` opens every file for writing, so it would crash at C3 as on tag day).

### 16e. The close (2026-12-16 ~4:05-5:00 PM): the DoD audit, and what the phase found

**Every official run ran in one afternoon, his terminal** (`docs/phases/evidence/phase-3/run-log.md`): C3 `ea76a84`
(CI green) at ~1:15 PM; the base arm 1:20-2:18 PM; the probe ~2:31 PM; eight Batches 2:42-3:59 PM, each 1.5 to 3
minutes; his commit `d6c33be`; `record-checks` and `--write` ~4:01 PM; **the reveal ~4:03 PM, once.** No official
run was stopped, resumed, resubmitted or retried; no attempt record exists; no run-code fix was made during the runs
(deviations log entry 5). Line 2 spent **$3.00** (projected $5.40 by the runner's rule, $4.11 by `03`'s); v1 **$4.75
of $30**. His three fresh Console readings during the runs (Sonnet, each Opus part) matched the ledger to the cent, or
within two cents of the Console's own lag.

#### The DoD audit (§16), before his close commit

| # | Met? | The proof |
|---|---|---|
| 1 | **yes** | `evidence/phase-3/projection.md`, committed in C3 `ea76a84` at ~1:15 PM, before the first official Batch (`created_utc` 20:42:42Z, 2:42 PM CST); `models-check-2026-12-16.json` (all three `active`); the price page re-read live ~2:40 PM, unchanged (`run-log.md`); `make doctor` 0.40.22; the gate read Ollama's version and digest at the start and after every call |
| 2 | **yes** | `benchmark/runs/official/eval-v1-{haiku,sonnet,opus}/`, 210 replies each, every one a reply (no "no reply"); submitted in order by `official-submit`'s order check (`tests/test_official.py`), each after its printout and his `yes`; Opus in two Batches (D1); ledger rows naming all four Batches; record checks Complete, Lock and Money |
| 3 | **yes** | `eval-v1-base/`, 210 replies on `nc-qwen3.5-4b-base`, Ollama 0.40.22, digest `2270a565fa0d` (record check Local identity); every reply through the truncation check, none refused, no window filled, one loop cut off at 8,192 tokens (`07` §6.1) |
| 4 | **yes** | `eval-v1-haiku-run2` to `-run5`, 210 replies each; `eval-v1-probe`, 10 of 10 probed, none unprobeable |
| 5 | **yes** | `benchmark/results/eval-v1.json` and `eval-v1-extras.json`, written once by `reveal` at `d6c33be` (both locks matching, `gate.check_scoring`); `make results-check` matches both byte for byte; `lock-scoring.json` written from `a56f8ae` and committed in C3 before the first official request. **Results and summary committed in his close commit** |
| 6 | **yes** | `evidence/phase-3/record-checks.md`: every check passed (3,806 tracked records); passed again inside the reveal |
| 7 | **yes** | `planning/03`, patched 2026-12-16: §3.1 measured table, §4 line 2 $3.00, total about $15.11, the $15 point checked (crossed, at central figures, only at the pre-launch review); `make ledger-check`: $4.75 of $30 |
| 8 | **yes, pending CI on the close commit** | `make check` exit 0 before the close commit; `docs/paired-tests-explained.md`, with a four-question check (his answers pending). **Written after the reveal, not before it as §15 planned**; its first five sections are from the frozen code only, its last is marked as reading the results. CI on the close commit is read after his push |

#### What the phase found (descriptive; the results files are the record)

1. **Both pre-registered comparisons are distinguishable on this benchmark.** P1, the free model minus Haiku, -15.3
   points (98.3% interval -22.8 to -7.6), read beside the cut-off rates as `07` §7.2 requires: 0.4% (base) and 0.6%
   (Haiku), so the gap is not the base model's loops; on the 867 judgments both parsed, 64.1% against 76.1%. P3, Opus
   minus Haiku, +5.1 points (1.2 to 9.2); its measured smallest detectable difference is 5.4 points. P2 waits on
   Phase 4.
2. **The free model scored below the floor**: 58.7% (52.5-65.1) against 65.1% for a constant answer per type. Its
   failures over N: 313 wrong labels, 47 judgments in unparseable replies, 25 invalid labels, 7 missing, 4 cut off.
   Published as it is (`00` §4 principle 6); it is the baseline Phase 4's fine-tune is measured against.
3. **Haiku's run-to-run spread is about as large as P3's gap.** The five Haiku runs scored 72.3% to 76.4% (range 4.2
   points; all five agree on 81.8% of judgments). Against each run's count, Opus's 759 would give gaps of 2.7 to 6.9
   points (simple subtraction, not a frozen figure). P3 uses run 1, as fixed in advance; the spread is a source of
   uncertainty the paired interval does not include, and **the methods page should state it beside P3** (Phase 6).
4. **Cost against accuracy:** per 1,000 judgments at the Batch price, Haiku $0.09 (74.0%), Sonnet $0.67 (77.4%), Opus
   $1.98 (79.1%); at the standard price, twice that. Sonnet thought on almost no call (mean 4 thinking tokens), as in
   the pilot.
5. **GPT-4's saved answers scored 87.8%** (83.9-91.2), above every arm; every such comparison is secondary and carries
   the anchoring caveat (`07` §2.1: the key was built from GPT-4's answers, an advantage whose size cannot be measured).
6. **The probe found no memorization**: 10 notes probed, 0 matched (`07` §11's rule: 10 or more consecutive words).
7. **The Batches were fast**: 1 m 27 s to 2 m 50 s each, against a 24-hour limit; the whole paid half took about 80
   minutes of his time.

#### Carried forward

- **Phase 6's methods page:** the GPT-4 anchoring (§2.1) and contamination (§2.2) first; rehearsal finding 3 (local
  replies record `git_clean: false` when an untracked file is in the tree; no check reads it; decided 2026-12-16);
  Haiku's spread beside P3 (finding 3 above); the 98.3% coverage caveat with 53 patients (`07` §7.1); why Opus ran in
  two Batches (money, decided before any reply); the deviations log.
- **Phase 4:** P2 and arm 5; the cut rule on Monday 2027-01-04 (`projection.md` §2), which reads no score.
- **The README's status line is his prose** and stops at Phase 2; Phases 2.5 and 3 closed on 2026-12-14 and
  2026-12-16.
- `docs/paired-tests-explained.md`'s check: his answers.

## 17. Decisions for him

Recommendations are Claude's; each decision is his. **All seven DECIDED 2026-12-15 ~9:02 AM (his): (a), as
recommended** ("yeah i'll take your recommendations").

- **D1. The Opus arm: one Batch with a top-up, or two Batches without** (finding 3).
  - (a) **Recommended: two Batches of 105**, in the test set file's order, half 2 only after half 1 is collected and
    charged. Each worst case about $6.64, inside the balance he has. No top-up now, and likely none for the rest of v1.
    Same answers, same cost; one more round trip; Opus's time reported as two turnarounds.
  - (b) One Batch of 210, after topping up the balance by about $4-5 (to at least about $13.30, never past about
    $19.78). One turnaround figure, like the other arms.
- **D2. Where the scoring assembly lives and how it is frozen** (finding 1).
  - (a) **Recommended: `assemble.py`, built and proved on GPT-4's saved answers now, frozen by `lock-scoring.json`
    before the first official batch; every official command and the reveal refuse unless it matches.** The scoring
    runs from a commit matching both locks, not from the tag (logged as a deviation, since the tag holds no assembly).
    It is the same protection the tag gave the instrument: fixed before any reply exists.
  - (b) Literal: score from a worktree of `eval-v1`, with the assembly copied in as an untracked file. The tag's
    instrument and libraries, but the assembly is still written after the tag, so it protects nothing extra, and it
    mixes two versions of the package in one run.
- **D3. The rehearsal** (§9).
  - (a) **Recommended: yes**: the official commands, for real, on 5 TREC calls, local and by Batch (about $0.01-0.02 on
    line 1), before any test patient is sent.
  - (b) No: fakes and the dry run only. Saves a cent and about an hour; the first real use of the Batch path's new
    code would be on a test patient.
- **D4. The extra Haiku runs' spread, defined now** (finding 6).
  - (a) **Recommended: each run's accuracy over N with its interval, the range, and the share of the 959 judgments all
    five runs agree on** (§10.3). Descriptive only.
  - (b) Each run's accuracy and interval only; no summary figure.
- **D5. The probe's request** (finding 7).
  - (a) **Recommended: a raw completion** (`/api/generate`, `raw: true`, the first half's sentences joined by spaces,
    50 tokens, temperature 0, the base arm's other options), over the 53 test patients.
  - (b) A chat request ("Continue this text exactly:" and the first half), thinking off. The model's chat habits
    (paraphrase, a preamble) would hide memorization the raw form shows.
- **D6. The ledger and the gate** (finding 4).
  - (a) **Recommended: the gate allows `docs/spend-ledger.csv` to differ from `HEAD` only by appended rows.** No ledger
    commit between Batches; any other tracked change still closes the gate.
  - (b) As built: a commit after every collect before the next submit (about nine commits of one ledger row each
    across the runs, or fewer if backups are taken).
- **D7. The rest of v1's spend, and the cuts** (§13 item 1; scope decision 2).
  - (a) **Recommended: confirm that no cut is forced now** (central about $16.20-17.49, every line under its cap within
    $30), recorded before the first batch; the $15 re-plan point is taken at line 6, as `03` already says.
  - (b) Cut something now regardless (the order is `05` §5.3: arm 5, then three stories, then one Sonnet build, then
    the probe).

## 18. Smaller choices made in this doc (any of them his to overrule)

1. **The deviations log is `benchmark/deviations-eval-v1.md`** (finding 2), beside the lock it amends.
2. **Line 2 is checked by `03` §4.1's literal projection** (the pilot's cost per call × requests × 1.5, $5.40 for the
   line), not the scaled one: it is the higher, so the safe direction, and the one `03` §4.1 names.
3. **The base arm runs first**, before any money is spent, so a local fault is found first.
4. **The spend check counts each Batch's inputs live** (the free endpoint, as the pilot did), and prints the saved
   count beside it; a difference is printed, never silently used.
5. **`official-status` shows stop reasons and parse-outcome counts**, never a label or an accuracy.
6. **A reply from another model counts as "no reply"** and the run goes on (finding 8).
7. **The local time excludes each call's own load and reports the run's largest load apart** (§10.1 item 5).
8. **The probe samples from the 53 test patients**, the test set's own list (§8).
9. **Every run folder, rehearsal included, is committed and published** with the methods, as the pilot's were.
10. **`models-check` on the morning of every Batch day**, not only before the first.

## 19. Deliberately not in this phase

Everything in the scope doc's "Explicitly not in this phase", and also:
- **Any score, accuracy, label or judgment read from an official reply before the reveal** (§10.5), by him or by Claude.
- **Any change to `instrument/`, `score.py`, `fetch.py`, the prompt, the test set, the alignment map, the exclusion
  list, `eval-v1.toml` or `07`.** A change there is `eval-v2`.
- **The page, the methods page, the README beyond its status line, and any public prose** (his, Phases 6-7).
- **The teacher, the export on the rented machine, arm 5's addendum:** Phase 4. (`lock-scoring.json` and arm 5's
  addendum are separate files; neither changes `lock.json`.)
- **Re-running any official call that has a record**, for any reason.

## 20. What is uncertain, named

- **What the Batch API does at a spend limit or a zero balance mid-batch.** The docs say batches "might go slightly
  over" a workspace limit and say nothing more. The worst-case checks keep every Batch inside every limit before it is
  sent, so this should never be tested.
- **His other projects' Anthropic spend since 12/07**, which lowers the balance and the organization's room. The fresh
  reading at the first submit gives it; if the balance is below about $7, Sonnet needs a top-up or a split too.
- **How long the Batches take.** The pilot's took about two minutes each; the official ones are 42 times larger.
- **Whether `raw: true` behaves on this model and Ollama version as expected** (a continuation, stopped at 50 tokens).
  The rehearsal checks it on TREC notes before the probe sends a test note.
- **Whether a test call draws more thinking than the pilot's TREC calls did.** Only the cost depends on it (the
  projection has a 1.5 margin; the worst case bounds it); `max_tokens` 6,000 is frozen either way, and a cut-off is the
  arm's answer.
- **How many base-arm calls loop.** About 10 expected; a loop is "cut off", read beside P1 (`07` §7.2).
- **Whether a model is changed or withdrawn** between today and its Batch (`models-check` each morning).

## Sources checked live 2026-12-15

Anthropic's pricing page (`platform.claude.com/docs/en/about-claude/pricing`) and Batch processing page
(`platform.claude.com/docs/en/build-with-claude/batch-processing`, the first ~40,000 characters verbatim, the rest
summarized; the spend-limit sentence and the 29-day sentence are from the verbatim part); `docs/spend-ledger.csv`;
`docs/phases/evidence/phase-2/token-counts.json` and `local-token-counts.json`; `pilot-summary.json`; the bake-off's
`bakeoff-export` reply records (timings); `benchmark/testset/testset-v1.jsonl` (53 patients); `benchmark/lock.json`;
the code named in the header; Horizon Compact's Phase 4 runs IMPLEMENTATION doc §5.3, §6.8 and §7.
