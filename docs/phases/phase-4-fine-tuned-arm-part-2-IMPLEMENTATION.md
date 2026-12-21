# Phase 4 — The Fine-Tuned Arm, Part 2 (the teacher's score, its answers, training, arm 5 scored once): IMPLEMENTATION

> **Drafted 2026-12-18 ~10:15 AM (Opus). APPROVED 2026-12-18 ~11:18 AM (his), D1-D7 all as recommended (§13).**
> **CLOSED 2026-12-20 (the as-built record): every step in §15 done; arm 5 scored once, P2 +12.0, distinguishable
> (§10); DoD §12.** *As drafted:* nothing in it had run yet. Written immediately after Part 1 closed, from the scope doc `phase-4-fine-tuned-arm.md` (Delivers
> 7-13, decisions 3-5, its amendment blocks and "Left for the IMPLEMENTATION docs"); the Part 1 IMPLEMENTATION doc
> (§6, §10, §11, §16c, §19); `docs/phases/evidence/phase-4/toy-run.md` (§9's findings) and `cut-rule.md`;
> `benchmark/arm5/addendum-1.toml`, `addendum-2.toml` and their locks; `planning/07` §10; `planning/05` §2, §3.1,
> §4.5; the Phase 3 IMPLEMENTATION doc (the gate, the scoring lock, the reveal); and the code at the Part 1 close
> (`run/gate.py`, `run/official.py`, `assemble.py`, `instrument/comparisons.py`, `instrument/results.py`,
> `run/backends.py`). **Live facts are not yet re-read** (§2's last row): that is step 1, on the day.
> Each step is marked `[done]` with its date when it lands. It may turn out wrong; it may not be silently wrong.

**The point of this part, in one line:** score the teacher first and apply the teacher-beats-base rule before any
training money is spent; if it holds, answer the 3,000-call sample, train once, export arm 5 so it differs from the
base arm by the adapter alone, lock its identity, and score it once.

## 1. What this part delivers

- **The code** (step 2, Sonnet from a `scratch/` prompt, Opus reviews; $0): the gate accepts the arms `teacher` and
  `fine` against `lock.json` and the arm-5 stage locks; an official parallel runner for the teacher over the tunnel;
  the scoring assembly reads the teacher's and arm 5's runs under a **second scoring lock**, `lock-scoring-2.json`,
  committed before the teacher's first official call; stage 3's addendum and its lock's dependencies; two scoring
  commands, one for the rule and one for arm 5 (§5).
- **Rental A (the teacher):** its 210 test calls (`eval-v1-teacher`, official), **the teacher-beats-base rule applied
  on the laptop mid-rental**, then, only if it holds, the sample: 3,000 training calls and 300 validation calls (dev
  runs). Terminated when the last reply is on the laptop (§6).
- **Or, if the rule fails:** rental A is terminated at once, arm 5 is reported as uninterpretable with the teacher's
  score (`07` §10.7's wording), and the phase goes to its close (§11).
- **The training file** built on the laptop (§7); **rental B (training)**: three epochs at most, the epoch by the
  validation loss, the merge; the merged weights brought to the laptop (§8).
- **Arm 5's export on the laptop** by Phase 2's path, the tensor check against the base arm's GGUF, a TREC check call,
  **stage 3 written and locked** (§9).
- **Arm 5 scored once** (`eval-v1-fine`, official, on the laptop), P2 and the teacher's reference by the frozen
  analysis (§10).
- **The dashboard last, the release asset (the adapter), the close** (§11).

**Cost: projected $6.00 of the $7.19 left in lines 3-4** (stage 2, with the rule's 1.25 headroom); about $4.80 at
the measured rates. Worst cases by the timers: §6.5, §8.5.

## 2. What Part 1 fixed, and what is read again on the day

| Thing | Value | From |
|---|---|---|
| Teacher | `bartowski/Qwen_Qwen3.5-27B-GGUF` Q4_K_M at `d7b113c4...`, SHA-256 `81657841...`, Ollama 0.40.22, manifest digest **`7461781e...`** (expected to recur on a new pod: Ollama's digest hashes the manifest, which names the same layers; **checked before the first call**, and the gate refuses another) | stages 1-2 |
| Teacher settings | the base arm's, every one; **parallel 4** for every teacher call, the test run included | stages 1-2 |
| Sample | **N 3,000** training calls (the first 3,000 of `order-training-v1.txt`), **V 300** (the first 300 of `order-validation-v1.txt`); answered afresh, the toy's 50 included (Part 1 smaller choice 8) | stage 2 |
| Training | bf16 LoRA r 16, alpha 16, the seven modules, lr 2e-4 linear, warmup 5%, wd 0.01, `adamw_8bit`, batch 1 × 16, completion-only loss, max 16,384 tokens, **at most 3 epochs, the lowest validation loss** | stage 1 |
| Card | **community RTX 3090, $0.237/hr** | stage 2 |
| Rates | 7.37 s per valid teacher answer at P=4; 766.5 training tokens/s (understates the steady rate about 4x, `toy-run.md` §6); 89 min setup (Part 1's, the training environment included) | stage 2 |
| Money | lines 3-4: $0.81 spent, **$7.19 left**; RunPod balance $9.19 ($8 stays the stop); v1 $5.56 of $30 | ledger, 2026-12-18 |
| **Read again at step 1** | RunPod's price and availability for a 3090 (and the fallbacks, D6); Ollama 0.40.22 still downloadable; the toy's frozen training versions still installable (D5); his laptop's sleep settings | — |

## 3. What writing this doc found

1. **The frozen analysis already holds both new results.** `instrument/comparisons.py` knows `teacher` and
   `open-fine-tuned`: P2 (arm 5 minus base, 98.3%), the teacher-beats-base rule (teacher minus base at 95%, holds only
   if the interval's low is above 0), and teacher against arm 5. **No frozen file changes.** What is missing is all
   run code: the gate refuses `fine` and has no `teacher` (`gate.py` line 93), `official.py` has no such runs, and
   `assemble.py` maps only arms 1-4 (`ARM_RUNS`).
2. **Two scorings, not one reveal.** The rule must be read before the TREC answers (`07` §10.6-§10.7); P2 only after
   arm 5 runs. So the assembly runs twice under one lock: once with the teacher and arms 1-4 (it writes the teacher's
   score and the rule's outcome), once with arm 5 too (P2 and the teacher beside it). **The scoring lock is written
   before the teacher's first official call**, as Phase 3's was before the first Batch, so neither scoring's rules are
   chosen after a score exists.
3. **`eval-v1.json` is a published record.** The Phase 3 reveal wrote it, `make results-check` rebuilds it byte for
   byte, and the site reads it. If the new assembly rewrote it, Phase 3's record would change under it. **D3.**
4. **The export must not be the pod's** (`toy-run.md` §8): the pod's export of unchanged weights differs from the base
   arm's in 35 values of 21 `ssm_a` tensors (1 ULP, Intel against AMD). Arm 5 exported on the pod would differ from the
   base arm by the adapter *and* the machine. The scope doc's Delivers 10 says "on the same machine"; it was written
   before this was known. **D1.**
5. **The training file will not fit the repo.** The toy's 47 records were 397 KB; 3,000 are about 25 MB, over the
   1,024 KB large-file hook. But it is rebuilt byte for byte from committed run folders by `arm5 build-training`
   (deterministic: the frozen builder, the counter, the committed orderings). Scope decision 5 (a) published "the
   training file and raw replies"; the raw replies are committable (about 15 KB a call, **about 50 MB for 3,300 calls,
   each file small**), the file is not. **D4.**
6. **The training environment should be the one that passed the toy run.** `pod.sh train-env` installs the newest
   Unsloth; the toy ran on `benchmark/arm5/pip-freeze-train.txt` (unsloth 2026.12.10, torch 2.14.1+cu126, ...). A newer
   release between now and the rental could change a default again, as the int8 base did. **D5.**
7. **Every file stages 1 and 2 hash is now frozen in practice.** A change to `train.py`, `pod.sh`, `compare_gguf.py`,
   `export.sh`, the Modelfiles or the draws makes `lock-arm5-1-3.json` **and** `lock-arm5-2-2.json` (stage 2 names
   stage 1's current lock) and a deviations entry. Allowed, honest, and to be avoided: every Part 2 step below is
   written to need none. New files (the runner, the scripts below) are hashed by stage 3.
8. **The teacher runs are long, and the laptop runs them.** Replies are written on the laptop as they arrive through
   the tunnel: 210 + 3,300 calls at 7.37 s is about **7.2 hours**. The laptop (Windows and WSL) must not sleep; the
   SSH session needs `ServerAliveInterval`; a dropped tunnel stops the run with the calls in flight saved, and running
   the same command again **resumes** (the runner skips every request with a reply, `backends.py`), at the same
   parallel count (pinned). The dead-man timer is set for the whole job, not 240 minutes (§6.5).
9. **"The same teacher" includes the card.** At temperature 0, replies can differ with the arithmetic (17 of 20
   differed between P=1 and P=4 on one card). The teacher's test score and its training answers should come from one
   rental on one card, so the score describes the teacher whose answers the student learns. **This decides D2's
   shape: the test run and the TREC answers share rental A.**
10. **The longest training examples are unmeasured** (a 5,760-token prompt with a long reply). The toy peaked at
    18,768 MiB of 24,576. Unsloth's gradient checkpointing adapts to free memory ("keeps 3 of 32 layers' activations ...
    shorter batches keep more"), so a long example should cost time, not fail; the first epoch's log shows it, and an
    out-of-memory stop is a re-plan, never a silent truncation (`train.py` refuses a record over the maximum).
11. **The training file is built from the sample's answered calls, and some will not parse** (3 of 50 in the toy,
    6%). N = 3,000 is the calls answered; about 2,800 kept examples are expected, and the dropped count is recorded
    (`07` §10.2). The size rule counted calls, so nothing changes.

## 4. The run set, fixed now

| Run ID | Arm / model | Calls | P | Where | Kind |
|---|---|---|---|---|---|
| `eval-v1-teacher` | `teacher` (`nc-qwen3.5-27b-teacher`) | the 210 test calls | 4 | rental A, over the tunnel | **official** (gate, lock, stages 1-2) |
| `arm5-teacher-training` | the teacher | training ordering 1-3,000 | 4 | rental A | dev (TREC only) |
| `arm5-teacher-validation` | the teacher | validation ordering 1-300 | 4 | rental A | dev (TREC only) |
| `arm5-fine-check` | `nc-qwen3.5-4b-fine` | the skeleton's exclusion call | 1 | the laptop | dev |
| `eval-v1-fine` | `fine` (`nc-qwen3.5-4b-fine`) | the 210 test calls | 1 | the laptop | **official** (gate, lock, stages 1-3) |

`arm5-teacher-training` runs **only if the rule holds**. The validation run goes first of the two (it is a tenth the
size and makes the held-out split exist early; smaller choice 1).

## 5. The code (step 2): Sonnet, then an Opus review, then lock-scoring-2

All run code; **no file `lock.json` or the stage locks hash changes** (finding 7). Tests on fakes, $0.

### 5.1 The gate (`run/gate.py`)

- `ARMS` gains `teacher` and `fine`. For both, check 1 also requires **every arm-5 stage lock the arm needs** to be
  committed and to match (`lock_arm5.check`): `teacher` needs stages 1-2; `fine` needs 1-3.
- **`teacher`'s settings** are stage 1's `[teacher.settings]` with the host `http://127.0.0.1:11435` (the tunnel;
  the loopback rule refuses anything else), the model `teacher.model`, and parallel = stage 2's `teacher.parallel`.
  Check 5 reads, through the tunnel, Ollama's version (stage 1's) and the model's digest (stage 2's).
- **`fine`'s settings** are `eval-v1.toml`'s `[local]`, every value (the base arm's), with the model
  `nc-qwen3.5-4b-fine`; check 5 reads the laptop's Ollama version (the lock's) and the digest (stage 3's).
- The refusal for an unknown arm, and every existing check, unchanged; the base arm's path byte for byte (a test).

### 5.2 The runs (`run/official.py`, `run/cli.py`)

- `RunSpec("eval-v1-teacher", "teacher", "local-parallel")` and `RunSpec("eval-v1-fine", "fine", "local")`.
- `official-local --run eval-v1-teacher` sends through `run_ollama_parallel` (Part 1's, unchanged) with stage 2's
  count; `--run eval-v1-fine` through `run_ollama`, as the base arm did. Each reply records `lock.json`'s hash, as now,
  **and the current stage lock's hash** (a new provenance field, `addendum_lock_sha256`).
- `official-status` and `record-checks` know both runs; `record-checks` adds for them: every reply's digest is the
  stage's; the parallel count is the pinned one.

### 5.3 The assembly (`assemble.py`) and `lock-scoring-2.json`

- `ARM_RUNS` gains `teacher -> eval-v1-teacher` and `open-fine-tuned -> eval-v1-fine`, each **read only if its run
  folder exists**; their records must carry the lock hash and the right stage lock hash; the model rule (§3 of the
  module's rules) reads the stage's model and digest.
- **With neither run present, the build is `eval-v1.json` and `eval-v1-extras.json` byte for byte** (a test, and
  `make results-check` keeps passing unchanged).
- The outputs (D3): `reveal-teacher` writes `benchmark/results/eval-v1-teacher.json` (the teacher's accuracy over N
  with its interval, and the rule: the interval of teacher minus base at 95%, and whether its low is above 0; nothing
  else), once; `reveal-fine` writes `benchmark/results/eval-v1-arm5.json` (every result, P1-P3, the secondaries, the
  rule again), once. Neither touches `eval-v1.json`.
- Time for the teacher: each call's seconds as recorded under parallel load, reported as such, with the run's wall
  clock (the base arm's per-call compute time is not comparable, and is not compared).
- **`lock-scoring --write` writes `lock-scoring-2.json`** (the module's mechanism, Phase 3 §10.5): written from a
  commit holding the new `assemble.py`, committed and pushed, CI green, **before `eval-v1-teacher`'s first call**.

### 5.4 Stage 3 (`arm5/addendum.py`, `arm5/lock_arm5.py`)

`Stage3` exists (Part 1). Its lock's dependencies, now empty, become: `benchmark/arm5/pip-freeze-train.txt`,
`benchmark/arm5/restore_untouched.py`, `benchmark/arm5/Modelfile.fine` (the base arm's Modelfile with its `FROM`
changed), `docs/phases/evidence/phase-4/training/losses.json` and `MERGE-RECORD.json`, the training-file summary, and
`docs/phases/evidence/phase-4/arm5-export.md` (the tensor check's output). `arm5 addendum --stage 3 --write` reads
the GGUF's SHA-256, the Ollama digest, the adapter's SHA-256 and the chosen epoch from those files.

### 5.5 A guard, not a command

The pod's steps stay `pod.sh`'s, unchanged (finding 7), and every rental command is typed from a runbook
(`scratch/phase-4-part-2-runbook.md`, written at step 3) one at a time, as Part 1's were.

### 5.6 Refinements found writing step 2's prompt (2026-12-18 ~12:40 PM, Opus; his to overrule)

Reading the code for the prompt showed six places where §5 as written would not work, or left a rule unfixed that
must be fixed before `lock-scoring-2.json`:

1. **`ARM_RUNS` stays as it is.** `build()` runs `compare()` over every arm in it, so adding the two runs would change
   `eval-v1.json` the moment the teacher's folder existed (against D3). The new builds are separate functions in
   `assemble.py` (`build_teacher`, `build_arm5`), and a test proves Phase 3's pair rebuilds with both folders present.
2. **Two files per reveal, as Phase 3 wrote two**: `eval-v1-teacher.json` and `-extras.json`, `eval-v1-arm5.json` and
   `-extras.json`. The results file is the frozen writer's (`results_bytes`: for the teacher, the base arm and the
   teacher only, the rule computed by the frozen `compare`); the extras hold what its schema has no place for (the
   teacher's timing under parallel load, the card).
3. **The teacher's runs are not added to `official.OFFICIAL`**, which the record checks read as "every run complete":
   the teacher's reveal comes before arm 5 exists. Each command names the Part 2 runs it requires.
4. **Arm 5's one-time costs** (`07` §8) are fixed by rule now: one item per ledger `gpu` charge row dated on or before
   arm 5's last reply (the terminate test and Part 1's rental included), labelled from the row; never per judgment.
5. **The tensor check needs a decider.** `compare_gguf.py` only reports and is locked; a new
   `benchmark/arm5/check_export.py` applies §9.2's rule (and: at least one tensor differs; metadata differs in
   `general.name` at most, as in the toy run) and writes `arm5-export.json`, which stage 3 depends on. Stage 3 also
   records both rentals' cards (D6) from a committed `rentals.json`, and refuses unless rental B's freeze equals
   `pip-freeze-train.txt` (D5; the runbook must make that equality possible: a fresh venv installed from the freeze,
   or a freeze compared before training).
6. **A guard on the sample** (DoD 3): `local --run arm5-teacher-training|arm5-teacher-validation` is refused unless a
   committed `eval-v1-teacher.json` says the rule holds; `reveal-fine` is refused unless it does too.

Also noted: from C2 until C3, every official send is refused (`check_scoring_lock` reads `lock-scoring.json`, which no
longer matches the new `assemble.py`): the order the doc intends. Step 3 adds the deviations-log entry
`lock_scoring.py` asks for with a second scoring lock.

### 5.7 As built (step 2, 2026-12-18; Sonnet built, Opus reviewed)

Built from `scratch/p4-s2-part2-code-prompt.md` (report: `scratch/p4-s2-part2-report.md`). `make check` 3,022 to
3,154 passed, web 145, ruff and mypy strict clean; every target green **except `lock-check`**, red by design until C3
(below). Nothing was sent, written to a run folder, or locked. §5.6's six refinements are built as written.

**Departures, each kept at review:**

1. **Stage 3 is flat**: the four original values keep their place and the two rentals' six follow (`teacher_gpu`,
   `teacher_cloud`, `teacher_price_usd_per_hour`, `training_gpu`, `training_cloud`, `training_price_usd_per_hour`).
   **`rentals.json` has the same six keys, every one required** (the runbook writes it by hand).
2. **`arm5-export.json`'s keys** (the prompt fixed its content, not its keys): `fine_gguf_sha256`,
   `base_gguf_sha256`, `tensors_in_fine`, `tensors_in_base`, `tensors_in_both`, `tensors_differing`,
   `differing_tensors`, `metadata_keys_differing`, `failed_conditions`, `verdict`. `check_export.py` refuses
   unless the base file's SHA-256 is `--base-sha256` (the runbook passes `benchmark/export/record.md`'s).
3. **`build()` was refactored** (its setup shared by the two new scorings), not left byte-identical as text; what it
   produces is unchanged, proved by `assemble check` and a test with both Part 2 folders present. `ARM_RUNS` is as
   it was.
4. **Check 3 for the teacher also compares stage 1's Ollama version with `[local]`'s**, and the assembly's rule 8
   checks the version as well as the digest: wider than asked, neither can refuse what the record checks pass.
5. **The teacher's per-call seconds in its extras are the recorded `seconds` whole**, labelled "under parallel load
   (P = n)", beside each `invocation-<n>.json`'s wall clock; the teacher's `LocalTime` is `None`.
6. **The kind `local-parallel` is not used**: both runs are kind `local`, and `official-local` picks
   `run_ollama_parallel` for the teacher by arm.
7. **Three existing tests changed**: two in `test_gate.py` parametrized over `gate.PHASE3_ARMS`; the refusal of
   `fine` became the refusal of an unknown arm; `test_cli.py`'s usage-error test uses `gpt` as its invalid arm (with
   `fine` valid it would have read the laptop's Ollama).

**Noted, for the runbook:** arm 5's one-time cost labels are the ledger note's text before its first `" ("`, so a
rental's ledger row is written `<short label> (<details>)`. `record-checks` with no flag now also checks every
Part 2 run whose folder exists (complete, and carrying its stage lock's hash). The teacher's dry run with no tunnel
waits about 30 seconds and is refused as "Ollama is not answering" (WSL forwards localhost). The two reveals are
tested with the assembly and record checks stubbed. The assembly is proved on the real frozen inputs, so the first
real `reveal-teacher` is the first time they run together.

**Changed at review (Opus):** `DEPENDENCIES[3]` also hashes `docs/phases/evidence/phase-4/training/pip-freeze-train.txt`
(stage 3 compares it with the pin when written; without the hash, a later edit would go unnoticed); the deviations
log's entry 8 (the second scoring lock).

**The commits (Opus's call at his say-so, ~1:08 PM): C2 and C3 back to back, pushed once.** `lock-scoring.json` hashes
`assemble.py`, so C2 makes `lock-check` red, and `lock-scoring-2.json` can only be written from a commit holding the
new file. C2 holds the code and tests alone (`91c9cdf`); C3 the lock and every doc, since `lock-scoring --write` needs only
`assemble.py` and `lock.json` committed. Pushed together, CI runs on C3 alone, which is green; `make check` before C2 is red on that one line and no
other. Every official send and both reveals are refused in between (a test).

## 6. Rental A: the teacher

### 6.1 Bring-up

As Part 1 (§12.1 there), without `train-env`, `weights` or `export-tools`: deploy (D6's card), `deadman` (D7),
`pod.sh ollama`, `pod.sh teacher`, **the digest compared with stage 2's before anything else** (a mismatch stops the
rental: the gate would refuse anyway), `ollama-restart 4`, the tunnel, `curl` the version. About 30 minutes.

### 6.2 The test run and the rule

1. `official --arm teacher --dry-run` (free; the gate through the tunnel), then `official-local --run eval-v1-teacher`:
   210 calls, about 26 minutes.
2. `official-status`, then **his commit of the run folder** (the scoring needs a clean tree), then `reveal-teacher`.
   The pod idles meanwhile (about 15 minutes, $0.06).
3. **If the rule fails:** terminate at once (`pod.sh _fire 0`), the dashboard, and §11. **If it holds:** go on.

### 6.3 The sample

`local --settings benchmark/arm5/teacher-dev.toml --calls arm5-validation --first 300 --parallel 4 --run
arm5-teacher-validation` (about 37 minutes), then `--calls arm5-training --first 3000 --run arm5-teacher-training`
(about 6.1 hours). Walk-away; the laptop awake. A stop is resumed by the same command.

### 6.4 The end

`official-status`-style counts for both runs (a reply or a recorded non-answer for every call), the timer re-armed
at 45, **terminate**, the dashboard, the ledger's charge row. His backup commit of the run folders (about 50 MB).

### 6.5 Its timer and worst case (D7)

Expected about 8 hours (setup 0.5, test 0.5, rule 0.25, sample 6.75). **`deadman 600`** at the start, re-armed after the
rule: worst case 10 hours at $0.237, **$2.37**.

## 7. The training file (on the laptop, free)

`arm5 build-training --training arm5-teacher-training --validation arm5-teacher-validation --out ~/nc-arm5/part2-data`
(the digest now read from `addendum-2.toml`). Every refusal of Part 1 applies (SIGIR, another model, the held-out
split). Its `summary.json` is committed into `docs/phases/evidence/phase-4/training/`, with the two files' SHA-256s
added by hand to the record (D4). Expected: about 2,800 training and 280 validation records.

**As built, 2026-12-19 ~9:40 AM (Opus, his decision on the change):** **2,798 training and 285 validation records**
(training: 195 unparseable, 4 cut off, 3 tokenizer gap; validation: 15 unparseable). The first build refused: 3 of
3,300 prompts hold U+037E GREEK QUESTION MARK from trial text, which the pinned tokenizer's NFC normalizer makes ";"
and Ollama's llama.cpp does not, so the counter read 1, 1 and 5 tokens fewer than Ollama. `build_training.py` now
drops such a record (only when NFC changes the prompt and Ollama counted more; any other gap still refuses), counts
it and lists it in `summary.json`; deviations log entry 9. No test prompt holds such a character; no score moves.
Rebuilt once into a second folder: byte-identical. Record, hashes and the finding:
`docs/phases/evidence/phase-4/training/training.md`.

## 8. Rental B: training

### 8.1 Bring-up

Deploy (the same card type as A if listed, else D6), `deadman` (D7), `pod.sh train-env` **then D5's pinned install**,
the torch check (`torch.cuda.is_available()`), `pod.sh weights` (the publisher's 4B, checked). `scp` the two JSONL
files up. About 40 minutes.

### 8.2 Training

`env UNSLOTH_LORA_BASE_INT8=0 python train.py --training ... --validation ... --weights ... --out ... --addendum
addendum-1.toml` (the variable is now set by `train.py` itself; typing it too is harmless and shows in the log),
**no `--epochs`**: stage 1's three. The log is checked after the first epoch's first steps for: no `int8` line, the
collator line, memory under the card. Expected 1.5-6 hours (the 766.5 tokens/s was the toy's first-step-heavy rate).
`train.py` keeps the epoch with the lowest validation loss and merges it; `restore_untouched.py restore` after.

### 8.3 What comes down

`losses.json`, `MERGE-RECORD.json`, the chosen epoch's adapter, the logs, both freezes, and **the merged folder**
(about 9.3 GB, about 15 minutes at Part 1's 10.8 MB/s) for D1 (a). Then terminate, the dashboard, the ledger.

### 8.4 If it fails

An out-of-memory stop or a refusal: terminate (the timer would anyway), record it, and a re-plan with him. **No
second training setting is tried** (Part 1 D4: one setting). A changed setting would be a new stage-1 lock and is
his decision, never made on the pod.

### 8.5 Its timer and worst case

**`deadman 480`**: worst case 8 hours, **$1.90**. Rentals A and B together, worst case **$4.27**, inside $7.19.

**As built, 2026-12-20 (rental B, step 6; him at the terminal, Opus reading back):** community RTX 3090 at $0.231/hr,
about 8:12-11:12 AM, **$0.70**. The venv from the pin alone (not `train-env`; two passes), freeze equal to the pin; a
16-record memory probe on the longest examples passed (peak 18,222 MiB); **525 steps in 1:34:16**, validation loss
0.289 / **0.281** / 0.288, **epoch 2 kept**; nothing missing after the merge; the 9.3 GB merged folder and all three
adapters on the laptop, every file checked; terminated, HTTP 204. **setuptools 84.2.1 and wheel 0.48.0 added to the
venv** (the pin cannot hold them; the freeze unchanged). Record, hashes and every departure from §8.1:
`docs/phases/evidence/phase-4/training/training.md`, "Rental B"; `rentals.json` beside it.

## 9. Arm 5 on the laptop (free)

1. `EXPORT_WEIGHTS=~/nc-arm5/part2/merged EXPORT_NAME=fine export.sh convert`, `quantize`, `inspect` (Phase 2's path,
   on the machine the base arm's export ran on; D1 (a)).
2. **The tensor check:** `compare_gguf.py compare --allow-from-publisher fine-q4_k_m.gguf ~/nc-export/base-q4_k_m.gguf`.
   **Passes only if every differing tensor is a LoRA target** (`attn_q/k/v/output`, `ffn_gate/up/down`) and **no tensor
   outside them differs**: the `ssm_a` tensors, norms, embeddings and linear-attention projections all equal the base
   arm's byte for byte. Output into `arm5-export.md`. This is the property P2 rests on.
3. `ollama create nc-qwen3.5-4b-fine -f benchmark/arm5/Modelfile.fine`; `arm5-fine-check` (one TREC call, parses).
4. `arm5 addendum --stage 3 --write`; his commit; `lock-arm5 --stage 3 --write`; his commit, pushed, CI green.
   **Stage 3 is committed before arm 5's first test call.**
5. `official --arm fine --dry-run`, then `official-local --run eval-v1-fine` (about an hour, as the base arm's).

**As built, 2026-12-20 ~11:30 AM-12:10 PM (step 7, laptop, free; Opus ran the commands):** the export by Phase 2's
path (`fine-q4_k_m.gguf` `624d2b61...`, the base arm's size and tensor-type counts exactly; the base arm's Phase 2 logs
copied aside first, since `export.sh` rewrites them); **the tensor check passed**: 128 tensors differ, every one a LoRA
target (32 x 3 MLP + 8 x 4 attention, the adapter's modules exactly), none outside, metadata `general.name` only
(`evidence/phase-4/arm5-export.md`, `arm5-export.json`). `nc-qwen3.5-4b-fine` created from a copy of `Modelfile.fine`
in `~/nc-export` (not `export.sh load`, which rewrites `~/nc-export/Modelfile`): digest `2bb9e8d1...`, the base arm's
parameters layer. `arm5-fine-check` (new `benchmark/arm5/fine-check.toml`, `toy-check.toml` with the model changed;
tests cover it): **a reply, and it parses** (`outcome: ok`). Stage 3 written (`addendum-3.toml`), committed `7bdf8ac`;
**`lock-arm5-3.json`** (11 files) written from it.

**Found: the check call ran partly on the CPU.** `/api/ps`: 3,999,153,517 bytes, 3,352,486,214 in VRAM, about 9 tokens/s;
the base arm's 210 official calls were all fully on the GPU (3,416,417,894 of 3,416,417,894) at a median 36. Cause: an
image-generation app on Windows held about 2.5 GB of the RTX 4050's 6,141 MiB. Nothing in stage 3 reads placement, but
`eval-v1-fine` would run about 4x slower and its time per judgment would not compare with the base arm's. **Before
`eval-v1-fine`: the GPU freed, the model reloaded, and `/api/ps` showing size = size_vram** (Part 1's toy-check bar). **Done ~12:13 PM:** the app closed (GPU 2 MiB used),
the model loaded at 16,384 with an empty prompt: **3,416,417,894 of 3,416,417,894 bytes in VRAM**, the base arm's numbers
exactly. The image app stays closed through `eval-v1-fine`; `/api/ps` is read again just before it.

## 10. Arm 5 scored once

`official-status`, `record-checks`, his commit, then **`reveal-fine`, once**: `eval-v1-arm5.json` with P2 (arm 5
minus base, 98.3%, `07` §7.2's two wordings only), the teacher's reference and teacher against arm 5. Any re-train
after this is exploratory and never arm 5 (`05` §2). A short addition to `docs/lora-and-distillation-explained.md`:
what the number means, in plain words, after it exists, and said so.

**As run, 2026-12-20 (step 8; him at the terminal):** `official --arm fine --dry-run` passed the gate (lock
`c1446de3...`, stage lock `e55ec4e9...` = `lock-arm5-3.json`, 210 calls). **`eval-v1-fine` 12:29-1:19 PM: 210 sent, 0
no reply, 0 failed attempts**; all 210 fully on the GPU (3,416,417,894 of 3,416,417,894), a clean tree at `7a59616`,
digest `2bb9e8d1...`, median 36.5 tokens/s (base 36.4), 0 cut off; parser per call: ok 208, unparseable 2. His commit
`4ad2838` (421 files), pushed. **`reveal-fine`, once, ~1:36 PM**: every record check passed
(`evidence/phase-4/record-checks-arm5.md`). **N 959. P2 (fine minus base): +12.0 points, 98.3% interval 1.4 to 21.3:
distinguishable on this benchmark.** Arm 5 70.7% (678); base 58.7% (563); the teacher 70.7% (678); teacher minus arm 5
0.0 points (95% -7.3 to 6.7). **Beside the cut-off rates (`07` §7.2):** base 4 cut-off judgments, arm 5 0; the gain is
not mainly fewer cut-offs. Of the 115: wrong labels 313 to 249 (about 64), unreadable / missing / invalid 79 to 32
(about 51), cut off 4 to 0; parsed-only accuracy 64.3% to 73.1%. Noted, not argued: "not enough information" recall
62.4% to 26.3%. The explainer's addition: `docs/lora-and-distillation-explained.md`, written after the number and said
so.

## 11. The close

- The dashboard last: no pod, no network volume, $0.000/hr; the balance into the ledger.
- **The release asset** (scope decision 5 (a)): the adapter (85 MB), and the training JSONL if D4 (a), with the
  notice; his `gh release` command.
- If the teacher-beats-base rule failed: arm 5 is moved to v1.1 in `ROADMAP.md` with that condition named (the scope
  doc's definition of done), and the teacher's score and the rule's outcome are published, worded as `07` §10.7 says.
- `0.4.0`, the ROADMAP row, START HERE, DoD (§12) checked; the scope doc's Delivers 10 amended per D1.

**As built, 2026-12-20 (step 9):** the dashboard was read last at rental B's end (no pod, no network volume ever
made, $0.000/hr, $6.44 in the ledger). **The release asset** assembled at `~/nc-arm5/release-arm5-v1/`: the epoch-2
adapter (`fb65d655...`) and its config, `training.jsonl` and `validation.jsonl` (the SHA-256s `training.md` records),
Qwen's Apache-2.0 license, a `NOTICE.txt` and `SHA256SUMS`; his `gh release` command creates it (Unsloth's generated
adapter README is left out). The teacher-beats-base rule held, so nothing moves to v1.1. **`0.4.0`** (`pyproject.toml`,
`__init__.py`, `uv.lock`); ROADMAP's Phase 4 row; START HERE; DoD below. The scope doc's Delivers 10 was amended for
D1 on 2026-12-18 (its amendment block).

## 12. Definition of done

As the scope doc's (1-7), read with: (1) stage 3 committed before `eval-v1-fine`'s first call; (3) the rule applied
from `eval-v1-teacher.json` before `arm5-teacher-training`'s first reply (commit order shows it); (4) the training
file's refusals by test and its summary's counts; (5) arm 5's tensor check passed (§9.2); (6) the dashboard and
ledger inside $8; (7) `make check` and CI green.

**Checked 2026-12-20 (Opus; the close), against the scope doc's items 1-7 (arm 5 scored):**

| # | Met | Evidence |
|---|---|---|
| 1 | yes | stages 1-2 hashed before the teacher's first call (`lock-arm5-1.json` before `arm5-timing-p1`, Part 1 §16c; `lock-arm5-2.json` before `eval-v1-teacher`); **stage 3 with the exported model's digest** committed `7bdf8ac`, locked `7a59616`, pushed, CI green (runs 50661108182, 50662665163), before `eval-v1-fine`'s first call (18:29:43 UTC); all 210 records carry `7a59616` |
| 2 | yes | Part 1: the toy run passed (`evidence/phase-4/toy-run.md`); the rule's conditions recorded as met, arm 5 kept (`cut-rule.md`) |
| 3 | yes | `eval-v1-teacher` 210/210 (`44b1841`); the rule held in `eval-v1-teacher.json` (`f81212c`) before the sample's first reply (`ea260a5`); the code refuses the sample without it (§5.6 item 6) |
| 4 | yes, as D4 amended it | no SIGIR patient and only open-weights teacher provenance, by the builder's refusals and its tests (`build_training.py`; `check_calls` refuses a test patient before any request); the file itself is not committed (D4) but rebuilt byte-identical from the committed raw replies, its SHA-256s in `training/training.md`; dropped replies by kind in `training/summary.json` (195 + 15 unparseable, 4 cut off, 3 tokenizer gap) |
| 5 | yes | trained (rental B, `training/training.md`); exported by Phase 2's path on the base arm's machine, the tensor check passed (`arm5-export.md`); scored once (`reveal-fine`) under `lock.json`, `lock-scoring-2.json` and stages 1-3; **P2 +12.0, 98.3% 1.4 to 21.3, distinguishable**, and the teacher's reference (70.7%) by the frozen assembly (`eval-v1-arm5.json`) |
| 6 | yes | no pod, no volume, $0.000/hr, read last at rental B's end (11:13 AM); every GPU charge in the ledger, lines 3-4 **$3.56 of $8** |
| 7 | yes at the close commit's `make check`; **his close commit `1c6a63e` (2026-12-20 1:51 PM), pushed; CI on it to be read** (recorded 2026-12-21) | the explainer exists, with its post-reveal section (`docs/lora-and-distillation-explained.md`) |

## 13. Decisions for him

Recommendations are Claude's; each decision is his. **All seven decided 2026-12-18 ~11:18 AM (his), as
recommended: (a) each.**

**D1. Where arm 5 is exported** (finding 4).
- (a) **Recommended: on the laptop.** The merged weights come down (about 15 minutes of rental B) and `export.sh` runs
  where the base arm's did. No new code; the export path is Phase 2's exactly; §9.2's check then expects every
  non-target tensor equal, and would catch anything else.
- (b) On the pod, then the 21 `ssm_a` tensors replaced with the base arm's. Saves the download; needs new code that
  edits a GGUF, which is harder to explain on the methods page than "the same machine".

**D2. One rental or two** (finding 9).
- (a) **Recommended: two.** A: the teacher (test run, rule, sample; about 8 hours, walk-away after the first hour,
  can run overnight). B: training (about 2-7 hours). The rule's outcome and the training file sit between them on the
  laptop, and a sleep fits between. Costs about 30 minutes more setup (about $0.12).
- (b) One long rental (about 10-15 hours): no second setup, but the training environment is installed while the
  teacher is still needed, and the whole thing must run in one stretch.

**D3. Where the new results go** (finding 3).
- (a) **Recommended: new files**, `eval-v1-teacher.json` (the rule) and `eval-v1-arm5.json` (P2), each written once;
  `eval-v1.json` stays Phase 3's record, byte for byte. The site reads the new file for arm 5 (Phase 6).
- (b) `eval-v1.json` rewritten with all five arms. One file to read, but Phase 3's published record changes after the
  fact.

**D4. The training file** (finding 5).
- (a) **Recommended: not committed; rebuilt.** The raw replies are committed (the source), the builder is committed,
  and `summary.json` with both files' SHA-256 records what it built; the JSONL rides on the release beside the adapter.
  Anyone can rebuild it and check the hash.
- (b) Committed in parts under 1 MB each. About 25 files of TREC text; no gain over (a) but a browsable copy.

**D5. The training environment** (finding 6).
- (a) **Recommended: the toy's exact versions.** After `pod.sh train-env`, one typed command installs
  `pip-freeze-train.txt` (with the CUDA 12.6 index for torch), so Part 2 trains on what passed the toy run. Stage 3
  hashes the freeze.
- (b) Whatever `train-env` installs that day (newest Unsloth). A new default could change something, as int8 did.

**D6. If no community 3090 is listed.**
- (a) **Recommended: any 24 GB-or-larger card at up to $0.40/hr** (a 3090 Ti, 4090, A5000), both teacher runs on that
  one card, the card and price recorded in stage 3; the projected cost re-computed at the new price before the deploy,
  and a stop if it passes $7.19 less what is spent. A different card changes cost and speed, not the settings.
- (b) Wait for a 3090.

**D7. The timers.** (a) **Recommended: as §6.5 and §8.5** (600 and 480 minutes, re-armed at each milestone; worst
case $4.27 together). (b) Part 1's 240, re-armed by hand every few hours through the night: a missed re-arm deletes
the pod mid-run (the replies are safe on the laptop; the rental restarts at setup).

## 14. Smaller choices (any of them his to overrule)

1. The validation run before the training run (§4).
2. The teacher's per-call seconds under parallel load are reported with the run's wall clock and never compared with
   the base arm's per-call compute time (§5.3).
3. `eval-v1-teacher` and the sample in one rental with the rule between (finding 9).
4. The run folders committed in his backup commits, as Part 1's were.
5. `Modelfile.fine` is a new file, not an edit of `benchmark/export/Modelfile` (finding 7).

## 15. Order of work

| Step | What | Who | Commit |
|---|---|---|---|
| 0 **[done 2026-12-18 ~12:00 PM: D1-D7 his ~11:18 AM; the scope doc's amendment block (D1, and D4, which also supersedes its Delivers 9 "Committed" and decision 5 (a)'s training file); `planning/05` patched (§4.5 item 0, §5's Phase 4 row, status line), since it also said "exported on the rented machine"; `07` needs nothing (§10.5 names the path, not the machine)]** | He takes D1-D7; amendments (the scope doc's Delivers 10 for D1; START HERE) | him; Opus | with step 2 |
| 1 **[done 2026-12-18 ~12:05 PM, `evidence/phase-4/checks.md`'s Part 2 section: the teacher's file unchanged at its revision (ETag = stage 1's SHA-256); Ollama 0.40.22 downloadable; all 118 training pins exist (none yanked; cp311 CUDA 12.6 torch wheels); laptop on AC: sleep never, hibernate 15 min (counts from sleep on Modern Standby), screen-off and lid unsettled, so a keep-awake goes in the runbook; the RunPod price is his, at the deploy]** | The day's live checks (§2's last row) | Opus; him for the console | — |
| 2 **[done 2026-12-18 ~1:30 PM: built by Sonnet, reviewed by Opus, no defect; §5.7]** | The code (§5), on fakes; review; `make check` | **Sonnet from a `scratch/` prompt; Opus reviews** | C2 |
| 3 **[done 2026-12-18 ~1:50 PM: C3 `18ec733`, pushed with C2, CI green]** | `lock-scoring-2.json` from C2; the runbook | Opus | **C3 alone, pushed with C2 (one push), CI green: the last commit before the teacher's first official call** (the runbook is in `scratch/`, untracked) |
| 4 **[done 2026-12-18 ~9:07 PM, $2.05: `eval-v1-teacher` `44b1841`, the rule holds `f81212c`, the sample `ea260a5`]** | Rental A (§6) | him at the terminal; Opus reads back | run-folder commits as §6 says |
| 5 **[done 2026-12-19 ~9:40 AM: 2,798 + 285; the tokenizer gap, deviations entry 9; §7's as-built note]** | The training file (§7) | Opus; him | the summary |
| 6 **[done 2026-12-20 ~11:12 AM, $0.70: epoch 2 kept; §8's as-built note]** | Rental B (§8) | him; Opus | the training evidence |
| 7 **[done 2026-12-20 ~12:10 PM: tensor check passed; stage 3 `7bdf8ac`; `lock-arm5-3.json`; §9's as-built note]** | The export, the check, stage 3 (§9.1-§9.4) | Opus; him | stage 3, then its lock, pushed, CI green |
| 8 **[done 2026-12-20 ~1:36 PM: `eval-v1-fine` `4ad2838`; P2 +12.0, distinguishable; §10's as-run note]** | `eval-v1-fine`, the reveal (§9.5, §10) | him; Opus | the run, the results |
| 9 **[done 2026-12-20: §11's as-built note, DoD §12; his close commit `1c6a63e`, pushed; the `arm5-v1` tag is on it at origin (2026-12-21: his `gh release create`, which made the tag; the release page not read by Claude)]** | The close (§11) | Opus; him | C-close, `0.4.0` |

**Against the calendar:** step 2 is about a session; rental A one evening into the night; B a day's afternoon; steps
7-8 an evening. **Part 2 could close around 12/22-12/24**, before the 2027-01-04 date the rule was given and well
inside the 1/17 target. Phase 5's stories fill the waits.

## 16. Deliberately not in this part

- **A second training setting**, a re-train after the score, a second student size (`05` §2, §6; Part 1 D4).
- **Publishing the merged GGUF** (scope decision 5): rebuilt from the publisher's weights, the adapter and the path.
- **The site's presentation of arm 5**: Phase 6.

## 17. What is uncertain, named

- **Whether the teacher's manifest digest recurs on a new pod** (expected; checked first, §6.1).
- **Training time and memory on the longest examples** (finding 10).
- **Whether a 3090 is listed on the day** (D6).
- **How the laptop holds a 7-hour run** (sleep, Wi-Fi, the tunnel): the run resumes, the pod waits on the timer.
- **The rule's outcome.** Unknown by design, and either outcome ships.
